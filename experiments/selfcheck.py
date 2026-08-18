"""Unit-level checks for kinematics, shield, and explanation generation."""

import numpy as np

from esam_d import ESAMDController, time_to_collision
from uav_env import MultiUAVDeconflictEnv


def test_head_on_reset():
    env = MultiUAVDeconflictEnv(n_agents=2)
    env.reset("two_uav", seed=0)
    assert len(env.agents) == 2
    d0 = np.linalg.norm(env.agents[0].pos - env.agents[1].pos)
    assert d0 > 50


def test_ttc_closing():
    rel_p = np.array([10.0, 0.0, 0.0])
    rel_v = np.array([-2.0, 0.0, 0.0])
    ttc = time_to_collision(rel_p, rel_v)
    assert 4.5 < ttc < 5.5


def test_controller_runs():
    env = MultiUAVDeconflictEnv(n_agents=3)
    obs = env.reset("multi_uav", seed=1)
    ctrl = ESAMDController()
    actions, recs = ctrl.act(env, obs)
    assert len(actions) == len(env.agents)
    assert all(r.explanation for r in recs)
    env.step(actions)


if __name__ == "__main__":
    test_head_on_reset()
    test_ttc_closing()
    test_controller_runs()
    print("self-checks passed")
