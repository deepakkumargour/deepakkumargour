"""Evaluation harness. Writes metric templates and optional smoke-test summaries.

Smoke-test numbers are written to experiments/outputs/smoke_metrics.csv and must
not be copied into the manuscript as validated scientific results. They only
demonstrate that the pipeline executes.
"""

from __future__ import annotations

import argparse
import csv
import json
import time
from pathlib import Path
from typing import Dict, List

import numpy as np

from config import EvalConfig, SimConfig
from esam_d import ESAMDController, potential_field_policy, rule_based_policy
from uav_env import MultiUAVDeconflictEnv

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "outputs"


def run_episode(method: str, scenario: str, seed: int) -> Dict:
    cfg = SimConfig(seed=seed)
    env = MultiUAVDeconflictEnv(n_agents=4, cfg=cfg)
    obs = env.reset(scenario=scenario, seed=seed)
    ctrl = ESAMDController(tau_h=cfg.tau_h)
    hitl = method == "esam_d_rule_shield" and scenario == "hitl"
    collisions = 0
    near = 0
    seps = []
    interventions = 0
    expl_len = []
    t0 = time.perf_counter()
    done = False
    steps = 0
    while not done:
        if method == "random":
            actions = [int(env.rng.integers(0, 11)) for _ in env.agents]
            recs = []
        elif method == "rule_based":
            actions = [rule_based_policy(env, i) for i in range(len(env.agents))]
            recs = []
        elif method == "potential_field":
            actions = [potential_field_policy(env, i) for i in range(len(env.agents))]
            recs = []
        else:
            actions, recs = ctrl.act(env, obs, hitl=hitl)
            interventions += sum(r.intervention for r in recs)
            expl_len.extend(len(r.explanation.split()) for r in recs)
        obs, _, done, info = env.step(actions)
        collisions += info["collisions"]
        near += info["near_misses"]
        seps.append(info["min_sep"])
        steps += 1
    latency_ms = 1000.0 * (time.perf_counter() - t0) / max(steps, 1)
    return {
        "method": method,
        "scenario": scenario,
        "seed": seed,
        "success": int(info["success"]),
        "steps": steps,
        "collisions": collisions,
        "near_misses": near,
        "min_sep": float(np.min(seps) if seps else 0.0),
        "interventions": interventions,
        "mean_explanation_tokens": float(np.mean(expl_len) if expl_len else 0.0),
        "step_latency_ms": latency_ms,
    }


def write_templates():
    OUT.mkdir(parents=True, exist_ok=True)
    headers = [
        "method",
        "scenario",
        "n_runs",
        "success_rate_mean",
        "success_rate_std",
        "collision_rate_mean",
        "collision_rate_std",
        "near_miss_mean",
        "min_sep_mean",
        "mission_time_mean",
        "latency_ms_mean",
        "ci95_low",
        "ci95_high",
    ]
    with open(OUT / "results_template.csv", "w", newline="") as f:
        csv.writer(f).writerow(headers)
        note = ["TO_BE_FILLED_AFTER_FULL_CAMPAIGN"] + [""] * (len(headers) - 1)
        csv.writer(f).writerow(note)
    metrics = {
        "safety": ["collision_rate", "near_miss_rate", "min_separation", "ttc", "safety_violations"],
        "performance": ["success_rate", "mission_time", "path_length", "energy_proxy", "latency"],
        "coordination": ["conflict_resolution_time", "coordination_efficiency", "comm_overhead"],
        "robustness": ["noise", "packet_loss", "agent_failure", "env_shift"],
        "explainability": [
            "explanation_latency",
            "completeness",
            "consistency",
            "faithfulness_proxy",
        ],
        "hitl": ["intervention_frequency", "response_time", "override_success", "workload_proxy"],
    }
    (OUT / "metric_catalog.json").write_text(json.dumps(metrics, indent=2))


def smoke(n_episodes: int = 3):
    rows = []
    for method in ["random", "rule_based", "potential_field", "esam_d_rule_shield"]:
        for scenario in ["two_uav", "multi_uav"]:
            for seed in range(42, 42 + n_episodes):
                rows.append(run_episode(method, scenario, seed))
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "smoke_metrics.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    (OUT / "SMOKE_TEST_NOT_FOR_MANUSCRIPT.txt").write_text(
        "The file smoke_metrics.csv is a pipeline demonstration only.\n"
        "Do not copy these numbers into the paper as experimental findings.\n"
    )
    return rows


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--smoke", action="store_true")
    p.add_argument("--templates-only", action="store_true")
    p.add_argument("--episodes", type=int, default=3)
    args = p.parse_args()
    write_templates()
    if args.templates_only:
        print("Wrote metric templates to", OUT)
        return
    if args.smoke:
        rows = smoke(args.episodes)
        print(f"Smoke test complete: {len(rows)} episodes. See {OUT/'smoke_metrics.csv'}")


if __name__ == "__main__":
    main()
