# Humanization & Revision Changelog

What changed between the original PDF draft and `X-AgentDeconflict_Humanized_Revision.md`.

## Voice and readability

- Replaced template openers (“This paper presents…”, stacked “demonstrates…”) with direct academic prose.
- Varied sentence length; kept technical terms precise without stuffing them into every clause.
- Turned bullet laundry lists into short paragraphs where argument flow matters (intro motivation, discussion).
- Softened absolute marketing tone while keeping measured claims tied to tables.

## Intellectual honesty (content improvements)

- Clarified that the **current controller is heuristic**, with MARL as the intended plug-in—not an already-trained result.
- Surfaced **missions completed = 0** as a first-class finding, not a silent table cell.
- Explained why Full System matches Policy+TBM+Shield (XAI is non-intervening).
- Called out **high intervention variance** across seeds as an open issue.
- Scoped the conclusion away from “finished MARL UTM” toward a shield + belief + XAI architecture paper.
- Trimmed loosely related references that were not used in the argument.

## Structure preserved

- Same section skeleton (Abstract → Intro → Related → Architecture → Setup → Results → Conclusion).
- Same experimental numbers and tables (I–III) so claims remain auditable against the original simulation.

## Still needed before formal submission (not invented in prose)

- BBA construction equations and conflict-mass handling.
- Trained MARL policies and geometric baselines (e.g., ORCA).
- Mission success / efficiency metrics once the controller progresses.
- At least one concrete XAI example figure and a human evaluation plan.
