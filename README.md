# X-AgentDeconflict

Manuscript and reference implementation for:

**X-AgentDeconflict: An Explainable Agentic Multi-Agent Framework with Belief-Aware Safety Shielding for UAV Airspace Deconfliction**

Target: Springer *Journal of Intelligent & Robotic Systems* (single-blind; numbered references; abstract 150–250 words).

## Important

This repository does **not** contain fabricated experimental results. Result tables in the paper are **templates**. Do not copy `experiments/outputs/smoke_metrics.csv` into the manuscript.

## Layout

- `manuscript/X-AgentDeconflict_Springer_JIRS.docx` — **Word (.docx) manuscript** formatted for JIRS (Times New Roman, 1.5 line spacing, A4, numbered Springer references, required statements)
- `manuscript/build_springer_docx.py` — regenerates the Word file
- `manuscript/X-AgentDeconflict.tex` — LaTeX source
- `manuscript/references.bib` — bibliography (publisher-verified where DOIs exist)
- `manuscript/REVIEWER_REPORT.md` — pre-submission reviewer-style checklist
- `manuscript/figures/` — architecture schematics
- `experiments/` — kinematic simulator, ESAM-D inference, evaluation templates

## Build the PDF (local TeX)

```bash
cd manuscript
pdflatex X-AgentDeconflict.tex
bibtex X-AgentDeconflict
pdflatex X-AgentDeconflict.tex
pdflatex X-AgentDeconflict.tex
```

## Run the experimental template

```bash
cd experiments
python3 selfcheck.py
python3 evaluate.py --templates-only
python3 make_figures.py
```
