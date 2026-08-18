# X-AgentDeconflict experiments

This directory contains a **reproducible experimental template**, not a completed
training campaign.

## What is implemented

- Kinematic 3D multi-UAV Dec-POMDP-style simulator (`uav_env.py`)
- Belief, confidence, runtime safety shield, explanations, and HITL hooks (`esam_d.py`)
- Rule-based and potential-field baselines
- Metric CSV templates (`evaluate.py --templates-only`)
- Optional smoke test (`evaluate.py --smoke`) whose numbers **must not** be treated
  as scientific results

## What is not claimed

Full MAPPO/MADDPG training, AirSim/ROS closed-loop flights, and human-subject
studies are specified in the manuscript as required future/full-campaign work.
They are not executed in this repository snapshot.

## Run

```bash
cd experiments
python3 selfcheck.py
python3 evaluate.py --templates-only
python3 evaluate.py --smoke --episodes 3
python3 make_figures.py
```
