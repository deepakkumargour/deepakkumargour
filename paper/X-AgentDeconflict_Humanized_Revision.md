# X-AgentDeconflict: An Explainable Agentic AI Framework for Safety-Critical Multi-Agent UAV Airspace Deconfliction

**Pooja Verma**  
Research Scholar, Department of Computer Science  
Vikrant University, Gwalior, India  
poojaverma137@gmail.com  

**Dr. Sanmati Kumar Jain**  
Associate Professor, Department of Computer Science  
Vikrant University, Gwalior, India  
sanmati.jain@vikrantuniversity.in  

---

## Abstract

As drones move from isolated missions into crowded low-altitude corridors, coordination stops being a convenience and becomes a safety requirement. Controllers built only on Multi-Agent Reinforcement Learning (MARL) can look competent in simulation and still fail when wind, radio dropouts, or unfamiliar geometries appear. Operators and regulators also need to understand *why* an aircraft slowed, diverted, or stopped—not merely that a neural policy produced an action.

This paper introduces **X-AgentDeconflict**, a modular framework that keeps a multi-agent flight policy in the loop while surrounding it with three safeguards: (i) Transferable Belief Model (TBM) reasoning grounded in Dempster–Shafer evidence fusion, (ii) a runtime safety shield that can veto unsafe commands, and (iii) an explainability service that exposes local, global, and counterfactual rationales for human oversight. In our current study the onboard controller is a cooperative heuristic baseline intended as a stand-in for trained MARL policies; the scientific focus is the uncertainty-aware shield and the explanation layer around it.

Across five system variants in a 1 km × 1 km simulated airspace, the TBM-shielded configuration recorded **zero collisions** and a mean safety belief \(\mathrm{BetP}(\mathrm{safe}) = 0.908 \pm 0.036\), while cutting shield interventions by **54%** relative to shielding without belief reasoning (50 → 23). Scaling from 5 to 25 UAVs preserved collision-free runs. Ten randomized seeds again showed zero collisions (\(0.0 \pm 0.0\)) with mean \(\mathrm{BetP}(\mathrm{safe}) = 0.894 \pm 0.031\). We also report a critical caveat: **no missions completed** under the present heuristic controller, so the results speak to collision avoidance under restraint rather than full operational throughput. Taken together, the study argues that belief-theoretic uncertainty, runtime shielding, and structured explanations form a practical path toward safer—and more inspectable—multi-UAV coordination.

**Keywords:** UAV airspace deconfliction; multi-agent reinforcement learning; Dempster–Shafer theory; safety shielding; explainable AI; Transferable Belief Model; human-in-the-loop

---

## I. Introduction

Putting large numbers of Unmanned Aerial Vehicles (UAVs) into the same patch of sky is no longer a thought experiment. Delivery fleets, inspection sorties, emergency relays, and surveillance orbits all compete for low-altitude volume that was never designed for dense autonomy [1], [19], [24]. Conventional air traffic management assumes comparatively few aircraft and human controllers in the loop. That model does not stretch gracefully to hundreds of small vehicles negotiating wind, temporary no-fly zones, and imperfect links [25].

Multi-agent reinforcement learning offers an appealing story for coordination. Methods such as QMIX [4], MADDPG [5], and MAPPO [6] show that agents can learn cooperative behavior from interaction. Safety-critical airspace, however, exposes three recurring weaknesses. First, a policy that behaves well on the training distribution can still propose dangerous actions when conditions drift [14]. Second, opaque networks make it hard for operators—and for regulators—to trust or audit decisions [21]. Third, uncertainty is not a minor nuisance: sensor noise, communication loss, and weather can turn a confident action into a collision risk [13].

X-AgentDeconflict answers those pressures with a hybrid design. A multi-agent policy proposes motion; a Dempster–Shafer Transferable Belief Model [2], [3] fuses heterogeneous evidence into an explicit safety belief; a runtime shield [7] blocks or replaces commands that violate separation, no-fly rules, or belief thresholds; and an explanation engine [8] records why the system proceeded, cautioned, or intervened. The architecture is deliberately policy-agnostic: today’s experiments use a heuristic cooperative controller so that we can isolate the contribution of belief-aware shielding; tomorrow’s work can drop in trained MARL policies without redesigning the safety stack.

**Contributions.**  
(a) A unified pipeline that couples belief-theoretic uncertainty with runtime shielding for multi-UAV deconfliction.  
(b) Multi-source Dempster–Shafer fusion over wind, proximity, link quality, and obstacle distance, mapped to pignistic decision thresholds.  
(c) A three-tier explanation interface—local, global, and counterfactual—aimed at human supervisors.  
(d) An experimental study across variants, density, time, and random seeds, including an explicit discussion of where the current controller still falls short (notably mission completion).

---

## II. Related Work

### A. Multi-Agent RL for UAV Coordination

Value factorization (QMIX) [4], centralized-training actor–critic methods (MADDPG) [5], and strong PPO variants (MAPPO) [6] have become standard tools for cooperative control. In UAV settings they are often evaluated on throughput or formation metrics. Formal safety guarantees and principled uncertainty handling remain comparatively thin [13], [22]. Geometric multi-agent collision avoidance such as reciprocal velocity obstacles [11] remains a strong classical baseline; our present experiments prioritize ablations of the shield stack, with classical and learned baselines reserved for follow-on work.

### B. Dempster–Shafer Theory and Belief Functions

Dempster–Shafer theory [2], [12] represents evidence as belief masses rather than forcing a single probability distribution up front. The Transferable Belief Model [3] separates the *credal* level—where ignorance can remain explicit—from the *pignistic* level used at decision time. That distinction matters in aviation: “we do not yet know” is different from “safe and unsafe look equally likely,” and vacuous mass can express the former without inventing false confidence.

### C. Safety Shielding in Reinforcement Learning

Shielding monitors a learner (or any policy) and overrides actions that would violate a safety specification [7]. Surveys of safe RL catalog reward shaping, constrained optimization, and formal monitors [13]. We extend the shielding idea by tying intervention not only to geometric rules but also to a fused safety belief, so the shield can act early when evidence of risk accumulates—even before a hard distance threshold is crossed.

### D. Explainable AI for Safety-Critical Systems

Trust and compliance arguments for autonomous aviation lean heavily on explainability [21]. Model-agnostic tools such as LIME [10] and SHAP [9] help attribute predictions, yet UAV deconfliction also needs operational narratives: which evidence source dominated, which constraint fired, and what would have happened under a milder wind or a clearer radio link. Our engine is domain-specific by design—causal tracing of shield decisions, evidence attribution from the TBM, and simple counterfactual probes.

---

## III. System Architecture

X-AgentDeconflict runs as a discrete-time loop over six modules: environment simulation, agent management, policy engine, TBM uncertainty monitor, safety shield, and explainability service. At each step every active UAV proposes an action; belief assessment and shielding run before the action is applied; explanations are logged for operators and later analysis.

### A. Environment Model

We simulate a **1000 m × 1000 m** planar airspace with stochastic wind, probabilistic communication degradation, static obstacles, and no-fly zones (NFZs). Vehicle motion uses a simplified kinematic model with configurable speed, turning limits, and battery drain. Mission goals are sampled and reassigned when completed. The 2D abstraction is intentional for controlled ablations; it is not a substitute for 3D flight dynamics.

### B. Transferable Belief Model

The frame of discernment is \(\Omega = \{\mathrm{safe}, \mathrm{marginal}, \mathrm{unsafe}\}\), with additional mass on ignorance (\(\Theta\)). Four evidence channels build basic belief assignments (BBAs):

1. Wind magnitude  
2. Distance to the nearest other UAV  
3. Communication link quality  
4. Distance to the nearest obstacle  

BBAs are fused with Dempster’s rule and converted to pignistic probabilities. Operating modes follow \(\mathrm{BetP}(\mathrm{safe})\):

| Mode | Condition | Intent |
|------|-----------|--------|
| Proceed | \(\mathrm{BetP}(\mathrm{safe}) \geq 0.7\) | Accept policy action (subject to hard geometric checks) |
| Caution | \(0.4 \leq \mathrm{BetP}(\mathrm{safe}) < 0.7\) | Prefer conservative options; heighten monitoring |
| Shield Active | \(\mathrm{BetP}(\mathrm{safe}) < 0.4\) | Authorize belief-triggered intervention |

Thresholds are engineering choices for this study; sensitivity analysis remains future work.

### C. Safety Shield

The shield has three layers:

- **L1 — Collision prevention:** enforce a 30 m minimum separation and a 15 m emergency-stop threshold.  
- **L2 — NFZ enforcement:** project the next pose and block entries into restricted regions.  
- **L3 — Belief-based intervention:** override when \(\mathrm{BetP}(\mathrm{safe}) < 0.4\).

This follows the shielding philosophy of Alshiekh et al. [7], with belief mass providing a graded risk signal rather than a purely binary automaton.

### D. Explainability Engine

After each decision the XAI service can emit:

1. **Local explanations** — which evidence sources and constraints most influenced *this* step for *this* UAV.  
2. **Global explanations** — recurring patterns across agents and time (for example, interventions clustering near NFZ boundaries under high wind).  
3. **Counterfactual explanations** — concise “what if” probes (clearer link, lower wind, larger separation) and the predicted mode change.

In the present experiments the explainability path is instrumented and logged; human-subject evaluation of explanation usefulness is left to future studies.

---

## IV. Experimental Setup

### A. Simulation Configuration

Default settings: world 1000×1000 m; \(\Delta t = 0.1\) s; minimum separation 30 m; critical separation 15 m; medium wind (up to 5 m/s); communication loss probability 0.1; 2 NFZs; 5 obstacles. All quantitative figures come from the X-AgentDeconflict simulation engine—no external flight logs were mixed in.

### B. Experiment Design

We run four complementary studies:

- **E1 — Variant comparison:** five configurations with 10 UAVs over 200 steps.  
- **E2 — Scalability:** full system with 5–25 UAVs.  
- **E3 — Temporal dynamics:** step-wise safety belief and separation traces.  
- **E4 — Statistical validation:** ten random seeds.

**Variants (E1):** Heuristic baseline; Policy only; Policy + Shield; Policy + TBM + Shield; Full system (Policy + TBM + Shield + XAI logging). Because XAI does not alter control authority, Full system is expected to match Policy + TBM + Shield on safety metrics; it exists to confirm that explanation hooks impose no hidden behavioral change.

---

## V. Results and Analysis

### A. Variant Comparison (Experiment 1)

Table I summarizes 10-UAV runs (200 steps, seed 42).

**Table I. Variant comparison (10 UAVs, 200 steps, seed = 42)**

| Variant | Collisions | Interventions | Min Sep (m) | BetP(safe) | Missions |
|---------|------------|---------------|-------------|------------|----------|
| Heuristic BL | 0 | 0 | 39.4 | 0.8000 | 0 |
| Policy Only | 0 | 0 | 39.4 | 0.8000 | 0 |
| Policy + Shield | 0 | 50 | 39.4 | 0.8000 | 0 |
| Policy + TBM + Shield | 0 | 23 | 42.4 | 0.9080 | 0 |
| Full System | 0 | 23 | 42.4 | 0.9080 | 0 |

Two readings matter. First, adding TBM to the shield **cuts interventions from 50 to 23 (54%)** while raising mean \(\mathrm{BetP}(\mathrm{safe})\) from a flat 0.80 baseline to 0.908 and lifting minimum separation from 39.4 m to 42.4 m. Belief fusion appears to suppress *unnecessary* vetoes without giving up geometric clearance. Second, **mission count remains zero** for every row. Collision-free flight under a non-progressing controller is a limited success: the shield can keep vehicles apart, but the present policy does not yet deliver operational value. We treat that as a first-order limitation, not a footnote.

### B. Scalability Analysis (Experiment 2)

**Table II. Scalability (full system, 200 steps)**

| UAVs | Collisions | Interventions | Int. rate | Min Sep (m) | BetP(safe) |
|------|------------|---------------|-----------|-------------|------------|
| 5 | 0 | 0 | 0.0000 | 159.9 | 0.9399 |
| 10 | 0 | 23 | 0.1150 | 42.4 | 0.9080 |
| 15 | 0 | 209 | 1.0450 | 45.7 | 0.8952 |
| 20 | 0 | 208 | 1.0400 | 39.8 | 0.9044 |
| 25 | 0 | 256 | 1.2800 | 39.8 | 0.8756 |

Collision counts stay at zero as density rises. Interventions climb sharply beyond 10 UAVs, which is expected when pairwise encounters multiply. Mean safety belief drifts downward from 0.9399 to 0.8756 (about 6.8%), yet remains well above the shield-active threshold on average. Density stresses the shield; it does not, in these runs, break collision avoidance.

### C. Temporal Safety Dynamics (Experiment 3)

Over 200 steps, mean \(\mathrm{BetP}(\mathrm{safe})\) was \(0.9080 \pm 0.0357\) (min 0.8086, max 0.9799). The shield fired on 23 of 200 steps (11.5%). Mean instantaneous minimum separation was 64.49 m; the global minimum was 42.43 m—still above the 30 m soft floor.

### D. Statistical Validation (Experiment 4)

**Table III. Ten-seed validation (10 UAVs, 200 steps)**

| Seed | Collisions | Interventions | BetP(safe) |
|------|------------|---------------|------------|
| 0 | 0 | 16 | 0.8763 |
| 1 | 0 | 4 | 0.8644 |
| 2 | 0 | 2 | 0.9117 |
| 3 | 0 | 395 | 0.8531 |
| 4 | 0 | 323 | 0.8485 |
| 5 | 0 | 3 | 0.9094 |
| 6 | 0 | 138 | 0.9433 |
| 7 | 0 | 1 | 0.9367 |
| 8 | 0 | 66 | 0.9000 |
| 9 | 0 | 400 | 0.8948 |

Every seed remains collision-free (\(0.0 \pm 0.0\)). Mean \(\mathrm{BetP}(\mathrm{safe})\) is \(0.8938 \pm 0.0313\). Intervention counts, however, swing widely (\(134.8 \pm 161.97\)). That spread likely reflects unlucky initial geometries and weather draws that push many agents into caution or shield-active regimes at once. Consistency of *collision avoidance* is encouraging; consistency of *intervention load* is not yet solved and deserves scenario-conditioned analysis.

### E. Discussion

The clearest positive result is that **belief-aware shielding reduces frantic intervention** compared with geometry-only shielding, while holding collision counts at zero in our scenarios. Scalability tests and multi-seed checks support robustness of that safety property under the current simulator.

The clearest negative—or unfinished—result is **task progress**. Zero completed missions across Table I means we have not yet demonstrated efficient deconfliction in the operational sense. Related gaps include the heuristic (not learned) policy, planar dynamics, simulated rather than flight-test evidence, and explainability without human evaluation. Until trained MARL policies and stronger baselines (including geometric methods such as [11]) are in place, claims should stay scoped to the shield-and-belief stack rather than to end-to-end autonomous UTM performance.

---

## VI. Conclusion and Future Work

X-AgentDeconflict assembles three ideas that safety-critical multi-UAV systems will likely need together: explicit uncertainty via Dempster–Shafer/TBM fusion, a runtime shield that can say no, and explanations that make those refusals inspectable. In simulation, the TBM-shielded stack achieved zero collisions, improved safety belief relative to a fixed baseline, cut unnecessary interventions by roughly half versus shielding alone, and held up from 5 to 25 vehicles across repeated seeds.

We do not claim a finished MARL airspace manager. The present controller does not complete missions, intervention counts vary sharply with initialization, and XAI awaits human validation. Next steps are therefore concrete: train cooperative policies (QMIX, MADDPG, MAPPO); move to 3D evaluation (e.g., AirSim); stress communication with network simulation (NS-3); run operator studies on explanation quality; add classical and learned baselines; and pursue formal verification of shield properties. The architecture is ready for those upgrades; the empirical story will mature with them.

---

## Data Availability Statement

All experimental data were generated with the X-AgentDeconflict simulation platform. No external datasets were used. Tables I–III report direct simulation outputs. Controlled random seeds support reproducibility of the statistical validation.

---

## References

[1] P. Kopardekar et al., “Unmanned Aircraft System Traffic Management (UTM) Concept of Operations,” NASA, 2016.  
[2] G. Shafer, *A Mathematical Theory of Evidence*. Princeton University Press, 1976.  
[3] P. Smets and R. Kennes, “The Transferable Belief Model,” *Artificial Intelligence*, vol. 66, no. 2, pp. 191–234, 1994.  
[4] T. Rashid et al., “QMIX: Monotonic Value Function Factorisation for Deep Multi-Agent Reinforcement Learning,” in *Proc. ICML*, 2018, pp. 4295–4304.  
[5] R. Lowe et al., “Multi-Agent Actor-Critic for Mixed Cooperative-Competitive Environments,” in *Proc. NeurIPS*, 2017, pp. 6379–6390.  
[6] C. Yu et al., “The Surprising Effectiveness of PPO in Cooperative Multi-Agent Games,” in *Proc. NeurIPS*, 2022.  
[7] M. Alshiekh et al., “Safe Reinforcement Learning via Shielding,” in *Proc. AAAI*, 2018, pp. 2669–2678.  
[8] A. Adadi and M. Berrada, “Peeking Inside the Black-Box: A Survey on Explainable Artificial Intelligence (XAI),” *IEEE Access*, vol. 6, pp. 52138–52160, 2018.  
[9] S. M. Lundberg and S.-I. Lee, “A Unified Approach to Interpreting Model Predictions,” in *Proc. NeurIPS*, 2017, pp. 4765–4774.  
[10] M. T. Ribeiro, S. Singh, and C. Guestrin, “Why Should I Trust You?: Explaining the Predictions of Any Classifier,” in *Proc. KDD*, 2016, pp. 1135–1144.  
[11] J. van den Berg, S. J. Guy, M. Lin, and D. Manocha, “Reciprocal n-body Collision Avoidance,” in *Robotics Research*. Springer, 2011, pp. 3–19.  
[12] A. P. Dempster, “Upper and Lower Probabilities Induced by a Multivalued Mapping,” *Annals of Mathematical Statistics*, vol. 38, no. 2, pp. 325–339, 1967.  
[13] J. García and F. Fernández, “A Comprehensive Survey on Safe Reinforcement Learning,” *Journal of Machine Learning Research*, vol. 16, pp. 1437–1480, 2015.  
[14] D. Amodei et al., “Concrete Problems in AI Safety,” arXiv:1606.06565, 2016.  
[15] D. Floreano and R. J. Wood, “Science, Technology and the Future of Small Autonomous Drones,” *Nature*, vol. 521, no. 7553, pp. 460–466, 2015.  
[16] A. B. Arrieta et al., “Explainable Artificial Intelligence (XAI): Concepts, Taxonomies, Opportunities and Challenges toward Responsible AI,” *Information Fusion*, vol. 58, pp. 82–115, 2020.  
[17] S. Shalev-Shwartz, S. Shammah, and A. Shashua, “Safe, Multi-Agent, Reinforcement Learning for Autonomous Driving,” arXiv:1610.03295, 2017.  
[18] R. S. Sutton and A. G. Barto, *Reinforcement Learning: An Introduction*, 2nd ed. MIT Press, 2018.  
[19] Federal Aviation Administration, “Unmanned Aircraft Systems (UAS) Traffic Management: Concept of Operations v2.0,” FAA, 2020.  
[20] EASA, “U-space Concept of Operations,” European Union Aviation Safety Agency, 2019.  

*Note: Relative to the original manuscript, unused or loosely related citations (context-aware computing, DBSCAN, swarm intelligence monograph padding, and an unrelated river-mapping robotics paper) were removed to keep the reference list focused. Original numbering is remapped above for the revised narrative.*
