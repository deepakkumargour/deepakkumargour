# X-AgentDeconflict manuscript (JIRS)

This folder contains a **methodological / experimental-protocol** manuscript prepared for the *Journal of Intelligent & Robotic Systems* (Springer Nature).

## Deliverable

- `X-AgentDeconflict_JIRS_Manuscript.docx` — publication-oriented Word file (A4, Times New Roman, 1-inch margins, numbered Springer-style references).
- `build_jirs_manuscript.py` — generator used to rebuild the `.docx`.
- `figures/` — architecture, pipeline, and human-in-the-loop schematics.

Rebuild:

```bash
python3 manuscript/build_jirs_manuscript.py
```

In Microsoft Word, right-click the Table of Contents and choose **Update Field**.

## What is and is not claimed

The paper specifies architecture, mathematics, ESAM-D, baselines, metrics, ablations, and statistical design. It does **not** report a completed multi-seed MARL campaign. Result tables use `[TO BE PROVIDED]` rather than synthetic numbers.

Kinematic reference code lives in `experiments/` at the repository root. Smoke-test outputs must not be copied into the manuscript tables.

## Journal notes

- Categories indicated on the title page: (1) and (5).
- Abstract length is within 150–250 words.
- Six keywords (journal asks for 4–6).
- Declarations follow Springer “Statements & Declarations”.
- The journal is open access; APC and license details are `[TO BE PROVIDED]` at submission.
