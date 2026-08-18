"""Default simulation and evaluation configuration for X-AgentDeconflict.

These values define a reproducible experimental template. They are not tuned
performance claims; they document the intended evaluation protocol.
"""

from dataclasses import dataclass, field
from typing import List, Tuple


@dataclass
class SimConfig:
    dt: float = 0.1
    max_steps: int = 400
    world_size: Tuple[float, float, float] = (200.0, 200.0, 80.0)
    d_min: float = 8.0
    d_near: float = 16.0
    ttc_horizon: float = 8.0
    max_speed: float = 12.0
    max_climb: float = 4.0
    comm_range: float = 60.0
    packet_loss: float = 0.0
    pos_noise_std: float = 0.0
    vel_noise_std: float = 0.0
    tau_h: float = 0.55
    seed: int = 42


@dataclass
class EvalConfig:
    n_episodes: int = 50
    seeds: List[int] = field(default_factory=lambda: list(range(42, 52)))
    scenarios: List[str] = field(
        default_factory=lambda: [
            "two_uav",
            "multi_uav",
            "high_density",
            "dynamic_obstacles",
            "comm_uncertainty",
            "sensor_uncertainty",
            "multi_conflict",
            "hitl",
        ]
    )
    methods: List[str] = field(
        default_factory=lambda: [
            "random",
            "rule_based",
            "potential_field",
            "esam_d_rule_shield",
        ]
    )
