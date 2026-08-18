"""Kinematic 3D multi-UAV deconfliction environment.

The environment is a Dec-POMDP-style simulator with local observations,
optional communication loss, and sensor noise. Dynamics are kinematic and
intentionally simplified so that safety, coordination, and explanation
modules can be unit-tested without a full physics engine.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import numpy as np

from config import SimConfig

# Discrete actions: (dv_forward, dpsi_yaw, d_alt)
ACTIONS = np.array(
    [
        [0.0, 0.0, 0.0],
        [1.5, 0.0, 0.0],
        [-1.5, 0.0, 0.0],
        [0.0, 0.35, 0.0],
        [0.0, -0.35, 0.0],
        [0.0, 0.0, 2.0],
        [0.0, 0.0, -2.0],
        [1.0, 0.25, 1.0],
        [1.0, -0.25, 1.0],
        [1.0, 0.25, -1.0],
        [1.0, -0.25, -1.0],
    ],
    dtype=np.float64,
)


@dataclass
class UAV:
    pos: np.ndarray
    vel: np.ndarray
    heading: float
    goal: np.ndarray
    alive: bool = True


class MultiUAVDeconflictEnv:
    def __init__(self, n_agents: int = 4, n_obstacles: int = 0, cfg: Optional[SimConfig] = None):
        self.n_agents = n_agents
        self.n_obstacles = n_obstacles
        self.cfg = cfg or SimConfig()
        self.rng = np.random.default_rng(self.cfg.seed)
        self.agents: List[UAV] = []
        self.obstacles: List[np.ndarray] = []
        self.t = 0

    def reset(self, scenario: str = "multi_uav", seed: Optional[int] = None) -> List[np.ndarray]:
        if seed is not None:
            self.rng = np.random.default_rng(seed)
        self.t = 0
        self.agents = []
        self.obstacles = []
        W, D, H = self.cfg.world_size

        if scenario == "two_uav":
            self.n_agents = 2
            self._head_on(W, D, H)
        elif scenario == "high_density":
            self.n_agents = max(self.n_agents, 8)
            self._random_crossing(W, D, H)
        elif scenario == "dynamic_obstacles":
            self.n_obstacles = max(self.n_obstacles, 3)
            self._random_crossing(W, D, H)
        elif scenario == "comm_uncertainty":
            self.cfg.packet_loss = 0.25
            self._random_crossing(W, D, H)
        elif scenario == "sensor_uncertainty":
            self.cfg.pos_noise_std = 1.5
            self.cfg.vel_noise_std = 0.4
            self._random_crossing(W, D, H)
        elif scenario == "multi_conflict":
            self.n_agents = 6
            self._star_conflict(W, D, H)
        elif scenario == "hitl":
            self.n_agents = 4
            self.cfg.pos_noise_std = 1.0
            self.cfg.packet_loss = 0.15
            self._random_crossing(W, D, H)
        else:
            self._random_crossing(W, D, H)

        for k in range(self.n_obstacles):
            p = np.array(
                [
                    self.rng.uniform(20, W - 20),
                    self.rng.uniform(20, D - 20),
                    self.rng.uniform(10, H - 10),
                ]
            )
            v = self.rng.normal(0, 1.5, size=3)
            v[2] *= 0.2
            self.obstacles.append(np.concatenate([p, v]))
        return self.observations()

    def _head_on(self, W, D, H):
        z = H / 2
        self.agents = [
            UAV(np.array([20.0, D / 2, z]), np.array([self.cfg.max_speed * 0.6, 0, 0]), 0.0, np.array([W - 20, D / 2, z])),
            UAV(np.array([W - 20, D / 2, z]), np.array([-self.cfg.max_speed * 0.6, 0, 0]), np.pi, np.array([20.0, D / 2, z])),
        ]

    def _star_conflict(self, W, D, H):
        center = np.array([W / 2, D / 2, H / 2])
        r = min(W, D) * 0.35
        for i in range(self.n_agents):
            ang = 2 * np.pi * i / self.n_agents
            p = center + np.array([r * np.cos(ang), r * np.sin(ang), 0])
            goal = center - np.array([r * np.cos(ang), r * np.sin(ang), 0])
            heading = np.arctan2(goal[1] - p[1], goal[0] - p[0])
            speed = self.cfg.max_speed * 0.5
            v = np.array([speed * np.cos(heading), speed * np.sin(heading), 0.0])
            self.agents.append(UAV(p, v, heading, goal))

    def _random_crossing(self, W, D, H):
        for _ in range(self.n_agents):
            p = np.array(
                [self.rng.uniform(10, W - 10), self.rng.uniform(10, D - 10), self.rng.uniform(15, H - 15)]
            )
            goal = np.array(
                [self.rng.uniform(10, W - 10), self.rng.uniform(10, D - 10), self.rng.uniform(15, H - 15)]
            )
            heading = np.arctan2(goal[1] - p[1], goal[0] - p[0])
            speed = self.cfg.max_speed * 0.5
            v = np.array([speed * np.cos(heading), speed * np.sin(heading), 0.0])
            self.agents.append(UAV(p, v, heading, goal))

    def observations(self) -> List[np.ndarray]:
        obs = []
        for i, a in enumerate(self.agents):
            pos = a.pos + self.rng.normal(0, self.cfg.pos_noise_std, size=3)
            vel = a.vel + self.rng.normal(0, self.cfg.vel_noise_std, size=3)
            neigh = []
            comm = []
            for j, b in enumerate(self.agents):
                if i == j:
                    continue
                d = np.linalg.norm(a.pos - b.pos)
                if d <= self.cfg.comm_range:
                    lost = self.rng.random() < self.cfg.packet_loss
                    rel = np.concatenate([b.pos - a.pos, b.vel - a.vel])
                    if lost:
                        rel = np.zeros_like(rel)
                        comm.append(0.0)
                    else:
                        comm.append(1.0)
                    neigh.append(rel)
            while len(neigh) < 4:
                neigh.append(np.zeros(6))
                comm.append(0.0)
            neigh = np.concatenate(neigh[:4])
            goal_vec = a.goal - a.pos
            own = np.concatenate([pos, vel, [a.heading], goal_vec])
            uncertainty = np.array(
                [self.cfg.pos_noise_std, self.cfg.packet_loss, float(np.mean(comm[:4]) if comm else 0.0)]
            )
            obs.append(np.concatenate([own, neigh, np.array(comm[:4]), uncertainty]))
        return obs

    def collision_risk(self, i: int, j: int) -> Tuple[float, float, float]:
        a, b = self.agents[i], self.agents[j]
        rel_p = b.pos - a.pos
        rel_v = b.vel - a.vel
        dist = float(np.linalg.norm(rel_p))
        closing = float(-np.dot(rel_p, rel_v) / (dist + 1e-6))
        rel_speed2 = float(np.dot(rel_v, rel_v)) + 1e-9
        ttc = float(-np.dot(rel_p, rel_v) / rel_speed2)
        if ttc < 0:
            ttc = np.inf
        return dist, closing, ttc

    def min_separation(self) -> float:
        m = np.inf
        for i in range(len(self.agents)):
            for j in range(i + 1, len(self.agents)):
                m = min(m, float(np.linalg.norm(self.agents[i].pos - self.agents[j].pos)))
        return m if m < np.inf else 0.0

    def step(self, actions: List[int]) -> Tuple[List[np.ndarray], List[float], bool, Dict]:
        cfg = self.cfg
        collisions = 0
        near = 0
        info = {"explanations": [], "confidence": [], "shielded": []}

        for i, a in enumerate(self.agents):
            act = ACTIONS[int(actions[i]) % len(ACTIONS)]
            speed = np.clip(np.linalg.norm(a.vel[:2]) + act[0], 1.0, cfg.max_speed)
            a.heading = (a.heading + act[1] + np.pi) % (2 * np.pi) - np.pi
            vz = np.clip(a.vel[2] + act[2] * 0.25, -cfg.max_climb, cfg.max_climb)
            a.vel = np.array([speed * np.cos(a.heading), speed * np.sin(a.heading), vz])
            a.pos = a.pos + a.vel * cfg.dt
            a.pos[0] = np.clip(a.pos[0], 0, cfg.world_size[0])
            a.pos[1] = np.clip(a.pos[1], 0, cfg.world_size[1])
            a.pos[2] = np.clip(a.pos[2], 5, cfg.world_size[2])

        for obs in self.obstacles:
            obs[:3] += obs[3:] * cfg.dt

        rewards = []
        for i, a in enumerate(self.agents):
            r_eff = -0.01 * np.linalg.norm(a.pos - a.goal)
            r_safe = 0.0
            for j, b in enumerate(self.agents):
                if i == j:
                    continue
                dist, _, ttc = self.collision_risk(i, j)
                if dist < cfg.d_min:
                    collisions += 1
                    r_safe -= 10.0
                elif dist < cfg.d_near:
                    near += 1
                    r_safe -= 2.0 * (cfg.d_near - dist) / cfg.d_near
                if ttc < cfg.ttc_horizon:
                    r_safe -= 0.5 * (cfg.ttc_horizon - ttc) / cfg.ttc_horizon
            for obs in self.obstacles:
                d = np.linalg.norm(a.pos - obs[:3])
                if d < cfg.d_min:
                    collisions += 1
                    r_safe -= 10.0
            done_i = np.linalg.norm(a.pos - a.goal) < 6.0
            r_goal = 5.0 if done_i else 0.0
            rewards.append(r_eff + r_safe + r_goal)

        self.t += 1
        success = all(np.linalg.norm(a.pos - a.goal) < 6.0 for a in self.agents)
        done = success or self.t >= cfg.max_steps
        info.update(
            {
                "collisions": collisions // 2,
                "near_misses": near // 2,
                "min_sep": self.min_separation(),
                "success": success,
            }
        )
        return self.observations(), rewards, done, info
