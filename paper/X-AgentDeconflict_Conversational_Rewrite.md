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

Drones are showing up in shared airspace faster than our coordination tools can keep up. Delivery routes, inspection flights, emergency runs—once a few vehicles share the same patch of sky, things get messy quickly. Learning-based controllers can help, but they also raise hard questions: What happens when conditions look nothing like training? Can an operator tell why a drone suddenly slowed down? And how do we handle wind, bad radio links, and no-fly zones without freezing everything in place?

We built **X-AgentDeconflict** to tackle those questions as one system. A multi-agent policy proposes moves. A Transferable Belief Model (from Dempster–Shafer theory) weighs evidence about how safe the moment really is. A runtime safety shield can veto a bad action before it happens. And an explainability layer tells a human what changed and why.

In our tests, the belief-aware shield kept collisions at zero and held a mean safety belief of about 0.91. It also cut unnecessary shield interventions by roughly half compared with shielding alone. The setup still scaled from 5 to 25 drones without collisions, and ten random seeds told the same safety story. One honest caveat: under the current heuristic controller, missions did not complete—so these results speak more to staying apart than to finishing jobs. Still, the combination of belief reasoning, shielding, and explanations feels like a practical way to make multi-drone coordination safer and easier to inspect.

**Keywords:** UAV airspace deconfliction, multi-agent reinforcement learning, Dempster–Shafer theory, safety shielding, explainable AI, Transferable Belief Model, human-in-the-loop

---

## I. Introduction

Getting lots of drones into the same airspace is no longer a future problem—it’s happening now [1], [24]. Package delivery, surveillance, emergency response, and infrastructure checks all want a piece of low-altitude sky [19]. Classic air traffic systems were built for fewer aircraft and human controllers. They were never meant to babysit hundreds of small autonomous vehicles at once [25].

Multi-agent reinforcement learning looks like a natural fit. Methods like QMIX [4], MADDPG [5], and MAPPO [6] show that agents can learn to cooperate. But airspace is unforgiving, and three issues keep coming back:

1. A policy that looks fine in training can still do something unsafe when the world shifts [14].  
2. Neural policies are hard to read, which makes trust and regulation difficult [21].  
3. Uncertainty is everywhere—noisy sensors, dropped packets, weather—and a confident wrong move can be disastrous [13].

X-AgentDeconflict is our attempt to deal with all three in one place. Around the flight policy we add:

- a Transferable Belief Model for uncertainty [2], [3],  
- a runtime safety shield that can override risky actions [7], and  
- an explainability engine that produces local, global, and “what if” explanations [8].

In this paper the onboard controller is still a heuristic stand-in. That was intentional: we wanted to study the safety and explanation layers cleanly before swapping in fully trained MARL policies.

**What we contribute**

- A single pipeline that ties belief-based uncertainty to a live safety shield for multi-UAV deconfliction  
- Multi-source evidence fusion (wind, proximity, radio quality, obstacles) using Dempster–Shafer combination  
- Explanations at three levels: local decisions, global patterns, and counterfactuals  
- Experiments across variants, density, time, and random seeds—including the limits we hit along the way

---

## II. Related Work

### A. Multi-agent RL for UAV coordination

QMIX [4], MADDPG [5], and MAPPO [6] are popular tools for cooperative control. They’re good at learning teamwork, but they rarely come with the kind of safety guarantees or uncertainty handling you’d want around real aircraft [13], [22]. Geometric methods like reciprocal velocity obstacles [11] remain useful baselines; we focus here on ablating the shield stack and leave broader baseline bake-offs for later work.

### B. Dempster–Shafer theory and belief functions

Dempster–Shafer theory [2], [12] lets you reason with incomplete evidence instead of forcing a neat probability distribution too early. The Transferable Belief Model [3] splits “what we believe” from “what we decide.” That matters in aviation: not knowing is different from thinking safe and unsafe are equally likely. Vacuous mass can say “we just don’t know yet.”

### C. Safety shielding in reinforcement learning

Shielding watches a policy and blocks actions that would break safety rules [7]. Safe RL surveys cover reward shaping, constraints, and monitors [13]. We push the idea a bit further by also listening to a fused safety belief, so the shield can step in when risk is building—even before a hard distance limit is hit.

### D. Explainable AI for safety-critical systems

If people are going to supervise autonomous flight, they need explanations they can actually use [21]. LIME [10] and SHAP [9] help attribute model outputs in general. For deconfliction we also want operational answers: which evidence mattered, which rule fired, and what would have happened if the wind had been calmer. That’s what our domain-specific XAI layer aims for.

---

## III. System Architecture

X-AgentDeconflict is built from six pieces: environment simulation, agent management, policy engine, TBM uncertainty monitor, safety shield, and explainability service. Time moves in discrete steps. Each step, every active drone proposes an action; belief checks and shielding run before anything is applied; explanations get logged for operators later.

### A. Environment model

We simulate a flat **1000 m × 1000 m** airspace with random wind, flaky communications, obstacles, and no-fly zones. Motion is a simple kinematic model—speed, turning, battery. Goals are sampled and reassigned when reached. Yes, 2D is a simplification. We used it on purpose so we could compare variants cleanly.

### B. Transferable Belief Model

The frame of discernment is \(\Omega = \{\mathrm{safe}, \mathrm{marginal}, \mathrm{unsafe}\}\), plus ignorance mass on \(\Theta\). Four evidence channels feed the model:

1. **Wind** — stronger wind raises marginal/unsafe mass  
2. **Proximity** — nearby drones raise collision risk mass  
3. **Communication** — poor links raise “we don’t know” mass  
4. **Obstacles** — close obstacles push mass toward marginal/unsafe  

Those belief assignments are fused with Dempster’s rule, then turned into pignistic probabilities. The number we care about most is \(\mathrm{BetP}(\mathrm{safe})\):

| Mode | When | What it means |
|------|------|----------------|
| Proceed | \(\mathrm{BetP}(\mathrm{safe}) \geq 0.7\) | Go ahead (still subject to hard geometric checks) |
| Caution | \(0.4 \leq \mathrm{BetP}(\mathrm{safe}) < 0.7\) | Be careful; watch more closely |
| Shield Active | \(\mathrm{BetP}(\mathrm{safe}) < 0.4\) | Let the shield intervene |

These cutoffs are engineering choices for this study. A full sensitivity sweep is still on the to-do list.

### C. Safety shield

Three layers, stacked:

1. **Collision prevention** — keep at least 30 m apart; emergency stop below 15 m  
2. **NFZ enforcement** — project the next pose and block no-fly entries  
3. **Belief-based intervention** — override when \(\mathrm{BetP}(\mathrm{safe}) < 0.4\)

Same spirit as Alshiekh et al. [7], with belief giving a graded risk signal instead of a blunt yes/no.

### D. Explainability engine

After each decision we can show:

1. **Local explanations** — why *this* drone did *this* move  
2. **Global explanations** — patterns across drones and time  
3. **Counterfactuals** — short “what if” checks (calmer wind, clearer radio, more space)

The hooks are live in our prototype. We have not yet run a formal human study on whether operators find them useful.

---

## IV. Experimental Setup

### A. Simulation configuration

Defaults: 1000×1000 m world, 0.1 s steps, 30 m minimum separation, 15 m critical separation, medium wind (up to 5 m/s), communication loss probability 0.1, 2 NFZs, 5 obstacles. Navigation is goal-directed with obstacle avoidance and neighbor spacing. Every number below comes from this simulator—no external flight logs mixed in.

### B. Experiment design

1. **Variant comparison** — five setups, 10 drones, 200 steps  
2. **Scalability** — full system with 5 to 25 drones  
3. **Temporal dynamics** — step-by-step belief and separation traces  
4. **Statistical validation** — ten random seeds  

### C. System variants

| ID | Name | What’s on |
|----|------|-----------|
| V1 | Heuristic baseline | Heuristic policy only |
| V2 | Policy only | Same heuristic policy (alias for fair naming) |
| V3 | Policy + Shield | Geometry/rule shield, no TBM |
| V4 | Policy + TBM + Shield | Belief-informed shielding |
| V5 | Full system | V4 plus XAI logging |

V1 and V2 behave the same here because both use the heuristic controller. V5 should match V4 on safety metrics because explanations don’t change control authority.

### D. Evaluation metrics

We track collisions, shield interventions, mean \(\mathrm{BetP}(\mathrm{safe})\), minimum separation, and mission completions.

---

## V. Results and Analysis

### A. Variant comparison (Experiment 1)

**Table I. Variant comparison (10 UAVs, 200 steps, seed = 42)**

| Variant | Collisions | Interventions | Min Sep (m) | BetP(safe) | Missions |
|---------|------------|---------------|-------------|------------|----------|
| Heuristic BL | 0 | 0 | 39.42 | 0.8000 | 0 |
| Policy Only | 0 | 0 | 39.42 | 0.8000 | 0 |
| Policy + Shield | 0 | 50 | 39.42 | 0.8000 | 0 |
| Policy + TBM + Shield | 0 | 23 | 42.43 | 0.9080 | 0 |
| Full System | 0 | 23 | 42.43 | 0.9080 | 0 |

Everyone stayed collision-free. The interesting part is *how*. Shielding alone jumped in 50 times. With TBM in the loop, that dropped to 23—about a **54% cut**. Belief reasoning seems to help the shield pick its battles instead of vetoing on every uneasy moment. Mean \(\mathrm{BetP}(\mathrm{safe})\) also rose from a flat 0.80 to 0.908, and closest approaches improved from 39.42 m to 42.43 m.

There’s a catch we won’t bury: **missions finished = 0** across the board. Staying apart matters, but if nobody reaches a goal, we haven’t shown operational success yet. That limit belongs in the main story, not a footnote.

### B. Scalability (Experiment 2)

**Table II. Scalability (full system, 200 steps)**

| UAVs | Collisions | Interventions | Int. rate | Min Sep (m) | BetP(safe) |
|------|------------|---------------|-----------|-------------|------------|
| 5 | 0 | 0 | 0.0000 | 159.94 | 0.9399 |
| 10 | 0 | 23 | 0.1150 | 42.43 | 0.9080 |
| 15 | 0 | 209 | 1.0450 | 45.71 | 0.8952 |
| 20 | 0 | 208 | 1.0400 | 39.75 | 0.9044 |
| 25 | 0 | 256 | 1.2800 | 39.80 | 0.8756 |

More drones, more corrections—no surprise. Collisions still stayed at zero. Safety belief drifted down a bit (0.94 → 0.88), which feels right: denser sky, more uncertainty. Closest approaches stayed well above the 15 m emergency floor.

### C. Temporal safety dynamics (Experiment 3)

Over 200 steps, mean \(\mathrm{BetP}(\mathrm{safe})\) was \(0.9080 \pm 0.0357\) (min 0.8086, max 0.9799). Most of the time the system sat in “proceed,” with some “caution” stretches. The shield fired on 23 of 200 steps (11.5%). Average closest spacing was 64.49 m; the worst moment was 42.43 m. Interventions clustered later (steps 150–200), when drones drifted toward overlapping goal areas.

### D. Statistical validation (Experiment 4)

**Table III. Ten-seed check (10 UAVs, 200 steps)**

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

Zero collisions every time. Mean \(\mathrm{BetP}(\mathrm{safe})\): \(0.8938 \pm 0.0313\). Interventions, though, bounced all over the place (\(134.8 \pm 161.97\)). Bad starts, awkward goals, and unlucky weather draws can suddenly keep the shield busy. Collision avoidance looks stable; intervention load does not—not yet.

### E. Discussion

Here’s the short version of what we think these runs show:

**TBM helps the shield calm down.** Fewer vetoes (50 → 23) without giving up clearance is the cleanest win in the study.

**Density stresses the system, but doesn’t break collision avoidance** in this simulator. Belief falls a little as the sky fills up; interventions rise. That pattern is what you’d hope for from an adaptive safety layer.

**Seeds agree on safety, not on workload.** Always collision-free is encouraging. Intervention counts from 1 to 400 say initial conditions still matter a lot.

**Limits we own up to:** 2D only; heuristic policy instead of trained MARL; simple probabilistic radios; simulated data, not real flights; missions not completed; XAI not yet tested with human operators. Those aren’t minor polish items—they shape how far the claims should go.

---

## VI. Conclusion and Future Work

X-AgentDeconflict puts three ideas in one loop: say how uncertain you are, stop unsafe moves in time, and explain the decision to a person. In simulation, the belief-aware shield kept collisions at zero, raised safety belief above a flat baseline, cut unnecessary interventions by about half versus shielding alone, and held up from 5 to 25 drones across repeated seeds.

We’re not claiming a finished MARL air-traffic manager. The present controller doesn’t finish missions, intervention counts swing with luck of the draw, and explanations still need human validation. Next up: train real cooperative policies (QMIX, MADDPG, MAPPO); move into 3D with AirSim; stress communications with NS-3; run operator studies on the XAI output; and look at formal checks on the shield’s guarantees.

The architecture is ready for those upgrades. The empirical story will get stronger with them.

---

## Data Availability Statement

All numbers in this paper come from the X-AgentDeconflict simulator. No outside datasets were mixed in. Tables I–III are direct simulation outputs. Seeds are controlled so others can rerun the statistical checks.

A live demo of the same engine is available at: https://agent-deconflict.replit.app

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
