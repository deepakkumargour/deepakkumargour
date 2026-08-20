"""ESAM-D inference stack: belief, confidence, safety shield, explanations, HITL.

The MARL policy is abstracted as a callable that maps local observations to
action indices. This module is policy-agnostic so that MAPPO/MADDPG/PPO
implementations can be plugged in later without changing the safety or XAI layers.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Tuple

import numpy as np

from uav_env import ACTIONS, MultiUAVDeconflictEnv


PolicyFn = Callable[[np.ndarray, int], int]


def softmax(x: np.ndarray, t: float = 1.0) -> np.ndarray:
    z = (x - x.max()) / max(t, 1e-6)
    e = np.exp(z)
    return e / e.sum()


def time_to_collision(rel_p: np.ndarray, rel_v: np.ndarray) -> float:
    rel_speed2 = float(np.dot(rel_v, rel_v)) + 1e-9
    ttc = float(-np.dot(rel_p, rel_v) / rel_speed2)
    return ttc if ttc > 0 else np.inf


@dataclass
class DecisionRecord:
    agent_id: int
    raw_action: int
    shielded_action: int
    confidence: float
    intervention: int
    explanation: str
    counterfactual: str
    risk_terms: Dict[str, float]


class SafetyShield:
    def __init__(self, d_min: float, ttc_horizon: float):
        self.d_min = d_min
        self.ttc_horizon = ttc_horizon

    def predicted_sep(self, env: MultiUAVDeconflictEnv, i: int, action: int, horizon: int = 8) -> float:
        a = env.agents[i]
        act = ACTIONS[action]
        pos = a.pos.copy()
        heading = a.heading
        speed = np.clip(np.linalg.norm(a.vel[:2]) + act[0], 1.0, env.cfg.max_speed)
        heading = heading + act[1]
        vz = np.clip(a.vel[2] + act[2] * 0.25, -env.cfg.max_climb, env.cfg.max_climb)
        vel = np.array([speed * np.cos(heading), speed * np.sin(heading), vz])
        min_d = np.inf
        for h in range(1, horizon + 1):
            p = pos + vel * env.cfg.dt * h
            for j, b in enumerate(env.agents):
                if j == i:
                    continue
                q = b.pos + b.vel * env.cfg.dt * h
                min_d = min(min_d, float(np.linalg.norm(p - q)))
            for obs in env.obstacles:
                q = obs[:3] + obs[3:] * env.cfg.dt * h
                min_d = min(min_d, float(np.linalg.norm(p - q)))
        return min_d

    def filter(self, env: MultiUAVDeconflictEnv, i: int, raw: int) -> Tuple[int, bool]:
        if self.predicted_sep(env, i, raw) >= self.d_min:
            return raw, False
        best, best_d = raw, -np.inf
        for a in range(len(ACTIONS)):
            d = self.predicted_sep(env, i, a)
            if d > best_d:
                best, best_d = a, d
        return best, best != raw


class BeliefConfidence:
    """Action belief from a heuristic risk model (stand-in for policy logits)."""

    def score_actions(self, env: MultiUAVDeconflictEnv, i: int) -> np.ndarray:
        a = env.agents[i]
        scores = []
        for act_id in range(len(ACTIONS)):
            act = ACTIONS[act_id]
            heading = a.heading + act[1]
            speed = np.clip(np.linalg.norm(a.vel[:2]) + act[0], 1.0, env.cfg.max_speed)
            vel = np.array([speed * np.cos(heading), speed * np.sin(heading), a.vel[2] + act[2] * 0.25])
            nxt = a.pos + vel * env.cfg.dt * 4
            goal_term = -np.linalg.norm(nxt - a.goal)
            risk = 0.0
            for j, b in enumerate(env.agents):
                if j == i:
                    continue
                rel_p = b.pos - nxt
                dist = np.linalg.norm(rel_p)
                ttc = time_to_collision(b.pos - a.pos, b.vel - vel)
                risk += np.exp(-dist / env.cfg.d_near)
                if ttc < env.cfg.ttc_horizon:
                    risk += (env.cfg.ttc_horizon - ttc) / env.cfg.ttc_horizon
            scores.append(goal_term - 8.0 * risk)
        return softmax(np.array(scores), t=1.5)

    def confidence(self, belief: np.ndarray, env: MultiUAVDeconflictEnv, i: int) -> float:
        entropy = -float(np.sum(belief * np.log(belief + 1e-9)))
        h_max = np.log(len(belief))
        cert = 1.0 - entropy / h_max
        comm_quality = 1.0 - env.cfg.packet_loss
        noise_pen = 1.0 / (1.0 + env.cfg.pos_noise_std)
        min_sep = np.inf
        a = env.agents[i]
        for j, b in enumerate(env.agents):
            if i == j:
                continue
            min_sep = min(min_sep, float(np.linalg.norm(a.pos - b.pos)))
        sep_term = np.clip((min_sep - env.cfg.d_min) / (env.cfg.d_near + 1e-6), 0.0, 1.0)
        c = 0.45 * cert + 0.20 * comm_quality + 0.15 * noise_pen + 0.20 * sep_term
        return float(np.clip(c, 0.0, 1.0))


class ExplanationEngine:
    def explain(self, env: MultiUAVDeconflictEnv, i: int, raw: int, shielded: int, conf: float, belief: np.ndarray) -> Tuple[str, str, Dict[str, float]]:
        a = env.agents[i]
        threats = []
        for j, b in enumerate(env.agents):
            if i == j:
                continue
            dist = float(np.linalg.norm(a.pos - b.pos))
            ttc = time_to_collision(b.pos - a.pos, b.vel - a.vel)
            closing = float(np.dot(a.vel - b.vel, b.pos - a.pos))
            threats.append((j, dist, ttc, closing))
        threats.sort(key=lambda x: (x[2], x[1]))
        j, dist, ttc, _ = threats[0] if threats else (-1, np.inf, np.inf, 0.0)
        act_name = self._name(shielded)
        reason = [
            f"Decision: {act_name} (action index {shielded}).",
            f"Nearest traffic: UAV-{j:02d} at {dist:.1f} m, TTC={ttc if np.isfinite(ttc) else float('inf'):.2f} s.",
        ]
        if shielded != raw:
            reason.append("Safety shield replaced the MARL/heuristic action because predicted separation violated d_min.")
        if dist < env.cfg.d_near:
            reason.append("Current predicted trajectory approaches the well-clear threshold.")
        reason.append(f"Decision confidence C_i={conf:.2f} (belief entropy-aware).")
        expl = " ".join(reason)
        cf = (
            f"If UAV-{j:02d} were not on a closing geometry, maintaining the previous heading would remain feasible."
            if j >= 0
            else "If no traffic were present, the goal-seeking action would be selected."
        )
        terms = {"nearest_dist": dist, "ttc": 0.0 if not np.isfinite(ttc) else ttc, "p_max": float(belief.max())}
        return expl, cf, terms

    def _name(self, a: int) -> str:
        names = {
            0: "hold",
            1: "speed up",
            2: "slow down",
            3: "yaw left",
            4: "yaw right",
            5: "climb",
            6: "descend",
        }
        return names.get(a, f"composite maneuver {a}")


class ESAMDController:
    def __init__(self, policy: Optional[PolicyFn] = None, tau_h: float = 0.55):
        self.policy = policy
        self.tau_h = tau_h
        self.shield = SafetyShield(d_min=8.0, ttc_horizon=8.0)
        self.belief = BeliefConfidence()
        self.xai = ExplanationEngine()

    def act(self, env: MultiUAVDeconflictEnv, obs: List[np.ndarray], hitl: bool = False) -> Tuple[List[int], List[DecisionRecord]]:
        actions, records = [], []
        for i, o in enumerate(obs):
            b = self.belief.score_actions(env, i)
            if self.policy is None:
                raw = int(np.argmax(b))
            else:
                raw = int(self.policy(o, i))
            shielded, corrected = self.shield.filter(env, i, raw)
            conf = self.belief.confidence(b, env, i)
            intervene = int(conf < self.tau_h) if hitl else 0
            if intervene:
                # Simulated operator: choose the shield-feasible action with highest goal progress.
                shielded = self._operator_choice(env, i)
            expl, cf, terms = self.xai.explain(env, i, raw, shielded, conf, b)
            records.append(
                DecisionRecord(i, raw, shielded, conf, intervene, expl, cf, terms)
            )
            actions.append(shielded)
        return actions, records

    def _operator_choice(self, env: MultiUAVDeconflictEnv, i: int) -> int:
        best, score = 0, -np.inf
        a = env.agents[i]
        for act_id in range(len(ACTIONS)):
            if self.shield.predicted_sep(env, i, act_id) < env.cfg.d_min:
                continue
            act = ACTIONS[act_id]
            heading = a.heading + act[1]
            speed = np.clip(np.linalg.norm(a.vel[:2]) + act[0], 1.0, env.cfg.max_speed)
            nxt = a.pos + np.array([speed * np.cos(heading), speed * np.sin(heading), 0]) * env.cfg.dt * 5
            s = -np.linalg.norm(nxt - a.goal)
            if s > score:
                best, score = act_id, s
        return best


def rule_based_policy(env: MultiUAVDeconflictEnv, i: int) -> int:
    """Right-turn / climb heuristic similar to classical deconfliction rules."""
    a = env.agents[i]
    threat = None
    best_t = np.inf
    for j, b in enumerate(env.agents):
        if i == j:
            continue
        ttc = time_to_collision(b.pos - a.pos, b.vel - a.vel)
        dist = np.linalg.norm(a.pos - b.pos)
        if dist < env.cfg.d_near * 1.5 and ttc < best_t:
            best_t, threat = ttc, b
    if threat is None:
        heading_err = np.arctan2(a.goal[1] - a.pos[1], a.goal[0] - a.pos[0]) - a.heading
        heading_err = (heading_err + np.pi) % (2 * np.pi) - np.pi
        if heading_err > 0.15:
            return 3
        if heading_err < -0.15:
            return 4
        return 1
    # Right-of-way style: yaw right and optionally climb
    if a.pos[2] < threat.pos[2]:
        return 6
    return 4


def potential_field_policy(env: MultiUAVDeconflictEnv, i: int) -> int:
    a = env.agents[i]
    f = (a.goal - a.pos)
    f = f / (np.linalg.norm(f) + 1e-6)
    for j, b in enumerate(env.agents):
        if i == j:
            continue
        d = a.pos - b.pos
        dist = np.linalg.norm(d) + 1e-6
        f += 4.0 * d / dist**2
    desired = np.arctan2(f[1], f[0]) - a.heading
    desired = (desired + np.pi) % (2 * np.pi) - np.pi
    climb = 5 if f[2] > 0.4 else (6 if f[2] < -0.4 else 1)
    if desired > 0.2:
        return 3
    if desired < -0.2:
        return 4
    return climb
