# Live Experiment Comparison: agent-deconflict.replit.app

**Live URL:** https://agent-deconflict.replit.app  
**Compared against:** original paper Tables I–III and prior critical opinion in `ANALYSIS_AND_OPINION.md`  
**Method:** UI runs (computer use), `/api/history/*` inspection, `/api/simulation/init`, and Experiments → Variant Comparison (seed 42).

---

## Verdict after live check

The hosted demo **is the same simulation stack the paper reports**. Seed-42 variant numbers match Table I exactly. That strengthens reproducibility of the *reported tables*, and it **confirms**—does not remove—the methodological concerns from the earlier review (especially zero missions and weak policy distinction).

---

## What the live system is

Interactive dashboard for X-AgentDeconflict:

- Controls: UAV count, max steps, seed, Safety Shield toggle, Explanations toggle  
- Map: 1000×1000 airspace, NFZs, obstacles, colored UAVs  
- Tabs: Metrics, Charts (per-UAV BetP), XAI (local + counterfactuals), Report (NL summary)  
- Experiments: Variant Comparison, Scalability/Capacity, Seed Consistency  
- History: prior simulations and batch experiments  

Backend routes observed in the client bundle include `/api/simulation/init|run|step|reset`, `/api/experiment/run`, `/api/shield/toggle`, `/api/xai/toggle`, `/api/history/*`.

Variant keys in API data: `heuristic_baseline`, `policy_only`, `policy_shield`, `policy_tbm_shield`, `full_system`.

---

## Paper Table I vs live experiment (seed 42, 10 UAVs, 200 steps)

| Variant | Paper | Live Experiments page / API | Match |
|---------|-------|-----------------------------|-------|
| Heuristic BL | 0 coll, 0 int, min sep 39.4, BetP 0.8000, missions 0 | 0, 0, **39.42**, **0.8000**, 0 | Exact |
| Policy Only | same as Heuristic | identical to Heuristic | Exact |
| Policy+Shield | 0, **50**, 39.4, 0.8000, 0 | 0, **50**, 39.42, 0.8000, 0 | Exact |
| P+TBM+Shield | 0, **23**, 42.4, **0.9080**, 0 | 0, **23**, **42.43**, **0.9080**, 0 | Exact |
| Full System | same as P+TBM+Shield | identical | Exact |

Also matching paper Experiment 3 detail from API: avg min separation **64.49**, min BetP **0.8086**, std BetP **0.0357**, intervention rate **0.115**.

**Manual interactive runs (seed 42, 10 UAVs, 200 steps):**

| Setting | Collisions | Interventions | Min sep (ever) | Missions | Notes |
|---------|------------|---------------|----------------|----------|-------|
| Shield ON + XAI | 0 | **23** | **42.4 m** | 0 | Matches Full / P+TBM+Shield |
| Shield OFF + XAI | 0 | **0** | **39.4 m** | 0 | Matches Policy Only geometry |

So the live demo faithfully reproduces the paper’s primary ablation.

---

## Extra live evidence (beyond the PDF)

### 1. Missions stay at zero — confirmed in product, not only in a table cell

Across interactive runs, history simulations, and variant experiments, `missions_completed` / `mission_completion_count` remained **0**. UAVs do have goal coordinates in init state (`goal: {x,y,z}`), so mission tracking exists in the data model but is not succeeding under the current controller/horizon.

This validates the earlier critique: **zero collisions ≠ successful deconfliction operations**.

### 2. Shield OFF can still be collision-free

With seed 42 and shield disabled: **0 collisions**, 0 interventions, min sep ≈ 39.4 m.  
With another seed (3849), shield OFF over 200 steps also stayed at 0 collisions even while TBM flagged low BelP (e.g. UAV-5 BelP ≈ 0.19).

Implication for the paper’s “safety-critical” framing:

- The shield **does** intervene and can be useful (NFZ overrides, belief overrides).  
- In these scenarios it is **not shown to be necessary** to prevent collisions—the base policy is already conservative enough that collisions do not appear.  
- A stronger paper needs failure cases where shield OFF collides and shield ON does not.

### 3. Interventions are often NFZ-driven, not only collision belief

Live report for seed-42 shield ON:

- 23 corrections  
- Dominant reason quoted: **“Action would enter no-fly zone” (19/23 ≈ 83%)**  
- Remaining few: BetP(safe) below 0.4  

So the celebrated 54% intervention reduction (50 → 23) when adding TBM is real in this engine, but much of the shield workload is **geo-fence enforcement**, not pairwise collision rescue. The paper should break down intervention *causes* the way the live Report tab already does.

### 4. XAI is real in the demo (paper under-showed it)

Live XAI tab shows:

- Per-UAV actions (`move_north`, `move_east`, `slow_down`, …)  
- BelP values and override badges  
- Proximity / comm-quality factors  
- Counterfactuals (e.g. lower wind or more conservative policy → higher BelP / decision change)  

Earlier critique that “XAI is described but not evaluated” still holds for *human evaluation*, but the live system proves the engine is implemented and inspectable—stronger than the PDF alone suggested.

### 5. UI language softens “MARL”

Product copy uses friendly labels (“Smart Decisions”, “Uncertainty Awareness”, “Safety Guard”). API still exposes `heuristic_baseline` vs `policy_only`, and those two produce **identical metrics**—consistent with the paper limitation that a trained MARL policy is not what is being ablated here.

### 6. Auto-generated reports oversell slightly

Example: “Excellent… safety system worked well” appears even when missions = 0 and (in shield-OFF cases) the shield never acted. Useful for demos; too glowing for academic claims without the mission metric.

### 7. Longer runs show heavy intervention load

Example interactive run: 10 UAVs, 300 steps, shield ON → **247 interventions**, final safety confidence ~66%, still 0 collisions / 0 missions. Matches the paper’s seed-validation theme: collision-free but intervention load can explode.

---

## Updated opinion vs prior analysis

| Prior claim from PDF-only review | After live experiment |
|----------------------------------|------------------------|
| Tables may be hard to trust without code | **Tables are reproducible** on the public demo |
| Missions = 0 is a red flag | **Confirmed** in UI, history, and API |
| Heuristic ≈ Policy Only | **Confirmed** identical rows |
| XAI may be vapor | **Implemented** with counterfactuals; still unevaluated scientifically |
| Shield’s value unclear without hard failure cases | **Supported**: shield OFF often still 0 collisions; shield mostly NFZ + belief |
| 54% fewer interventions with TBM | **Confirmed** live (50 → 23) |
| Framing as trained MARL is overstated | **Still overstated**; demo does not expose a trained QMIX/MADDPG/MAPPO agent |

**Revised overall take:**  
The experiment site is a credible companion artifact. It makes the paper’s numbers believable and the XAI stack tangible. It also makes the gaps harder to ignore: no mission progress, policy_only indistinguishable from heuristic baseline, and safety claims that need adversarial scenarios where the shield is actually load-bearing.

---

## Recommendations informed by the live system

1. Put the live URL in the paper’s artifact / data-availability section.  
2. Add an intervention-cause breakdown (NFZ vs BelP vs separation)—the Report tab already computes this.  
3. Report mission success or explain why goals are never reached (speed, horizon, over-caution, goal sampling).  
4. Include a shield-OFF collision scenario or stress test where the base policy fails.  
5. Rename or clearly label `policy_only` until a trained MARL checkpoint exists.  
6. Tone down auto-report “Excellent” language when missions remain zero.
