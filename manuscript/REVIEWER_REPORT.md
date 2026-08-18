# Independent reviewer-style assessment (pre-submission)

This assessment treats the manuscript as a submission to *Journal of Intelligent & Robotic Systems* (Springer Nature). **It is not a prediction of acceptance.**

## Overall score: **6.5 / 10** (major revision as a full research article; potentially suitable as a methods / framework paper if the journal allows non-empirical contributions)

The score reflects a technically coherent architecture and an honest experimental stance, offset by the absence of a completed MARL evaluation—which JIRS typically expects for a standard research article on controllers.

## Novelty

**Partially new as an integration, not as a single primitive.** CTDE MARL, shielding, XAI, and HITL each exist. The manuscript’s claim is the *closed-loop binding* of these pieces to tactical UAV deconfliction, with explanations defined on *shielded* actions and confidence used as an interrupt. That integration is a legitimate research contribution if empirically substantiated. Without measurements, novelty is architectural.

## Technical soundness

- Dec-POMDP statement, TTC, softmax belief, and shield semantics are standard and internally consistent.
- Complexity discussion is plausible.
- The shield is correctly described as model-relative runtime assurance, not a physical proof.
- Reward weight $w_x$ is optional and could confound control if set large; the paper notes this.

No fabricated equations were used to imply theorems that were not proved. No convergence proof for shielded MAPPO is given (acceptable if labeled; Alshiekh et al. discuss related conditions).

## Research gap

Supported by a comparison table grounded in verifiable literature (VO/ORCA, MADDPG, MAPPO, QMIX, COMA, shielding, UAV CDR, XRL surveys, recent swarm MARL). The gap statement is specific rather than “XAI is important.”

## Experimental validity

**Insufficient for a results-driven JIRS paper.** The protocol is reproducible and baselines are scientifically justified. Templates are clearly labeled. Smoke-test CSVs are quarantined. This is ethically correct and scientifically incomplete.

## Baseline selection

Justified (rules, geometric VO/ORCA, independent RL, MADDPG, MAPPO, cost-constrained RL, ablations). A* / RRT are correctly scoped as limited dynamic baselines.

## Explainability

Not merely a SHAP dump: traces are specified to use shield predicates and neighbor identity. Optional SHAP is secondary. This is stronger than “add LIME.” Human comprehension is not measured.

## Safety

Formally represented as $d_{ij}\ge d_{\min}$ on a predicted trajectory. Not experimentally evaluated on a trained policy in this version.

## Agentic AI

The loop (perceive–believe–propose–shield–explain–optional override–execute–log) is agentic in the systems sense used by recent agentic-UAV surveys. It is not an LLM agent. The manuscript is explicit about that—good.

## Reproducibility

Kinematic environment, ESAM-D inference, metric templates, and figure schematics are provided. Full MAPPO/AirSim scripts are specified but not fully trained.

## Publication quality

Writing is academic and cautious. JIRS formatting (abstract length, keywords count, numbered refs, statements, LLM disclosure, categories 1 and 5) is addressed. Some figures remain specifications rather than plots.

## Major strengths

1. Honest separation of method vs.\ unrun experiments.
2. Coherent safety + XAI + HITL interfaces.
3. Literature table with recent (2022–2026) and foundational citations that were metadata-checked.
4. Open evaluation template.

## Major weaknesses

1. No trained MARL results, learning curves, or statistical tests.
2. HITL is simulated/specified only.
3. Shield uses kinematic prediction; residual risk not quantified.
4. Several production figures are not yet drawn from data.
5. Single-author independent-researcher affiliation may invite questions about operational UAV validation.

## Technical corrections before submission

1. Recalibrate $\tau_h$ on a held-out reliability diagram once $C_i$ is computed from a trained actor (do not leave 0.55 as if validated).
2. State empty-Safe residual behavior in the same section as completeness metrics.
3. Align PettingZoo citation with the exact NeurIPS/JMLR version used in code.
4. If AirSim is promised, include a minimum closed-loop script or demote AirSim to “optional future.”
5. Double-check Li et al. (TITS) page numbers when the article is assigned a final volume/issue.

## Missing experiments (required for a standard research article)

- Multi-seed MAPPO vs.\ ESAM-D vs.\ rules vs.\ ORCA on S1–S7.
- Ablations A0–A6.
- Noise and packet-loss sweeps.
- Explanation latency/faithfulness on the trained actor.
- Optional: small within-subjects operator study (ethics approval).

## Missing references (recommended, not invented here)

Consider, after verification: ACAS Xu / airborne collision-avoidance learning literature; additional U-space/UTM standards papers; runtime assurance / simplex architecture papers. Do not add unverified 2026 preprints.

## Recommended revisions

**Major revision** as an empirical JIRS article: run the protocol in Section 13–18, fill Tables 2–7, add Figures 11–13 from real logs.  
**Alternatively** retitle/reposition as a *framework and benchmark protocol* paper and keep empty result tables.

## Potential Springer journal categories

1. *Journal of Intelligent & Robotic Systems* (primary; unmanned systems).
2. *Autonomous Robots*.
3. *Neural Computing and Applications* (if the empirical XAI/MARL results become the center).
4. *Machine Learning* (less likely without large-scale MARL benchmarks).
5. *Journal of Intelligent Information Systems* (poor fit).

Open-access APCs apply for JIRS; authors must budget accordingly.

## Verdict

Technically serious and ethically written. **Not submission-ready as a completed experimental study.** Ready as a public preprint / working paper and as the specification for a follow-on empirical manuscript.
