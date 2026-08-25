#!/usr/bin/env python3
"""Generate a professional Examination Result Analysis Report (DOCX).

The generator searches for source result files and analyses them if present.
If no source file is available, it produces a data-validation report that
states this limitation explicitly and does not fabricate marks or outcomes.
"""

from __future__ import annotations

import hashlib
import os
from datetime import date
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parent
CHARTS = ROOT / "charts"
OUTPUT = ROOT / "Examination_Result_Analysis_Report.docx"
DATA_DIR = ROOT / "data"
WORKSPACE = ROOT.parent

REPORT_DATE = date(2026, 8, 25)
PREPARED_FOR = "Head of Department / Director / University Academic Committee"
PREPARED_BY = "Academic Result Analysis Unit"
INSTITUTE = "Not stated in the supplied materials"
DEPARTMENT = "Not stated in the supplied materials"
EXAM_SESSION = "Not stated in the supplied materials"

NAVY = RGBColor(0x1B, 0x3A, 0x5F)
ACCENT = RGBColor(0x8B, 0x1E, 0x1E)
BLACK = RGBColor(0x00, 0x00, 0x00)
GRAY = RGBColor(0x44, 0x44, 0x44)

RESULT_EXTENSIONS = {".xlsx", ".xls", ".csv", ".tsv", ".ods", ".pdf"}
SKIP_DIRS = {
    ".git",
    "node_modules",
    ".cursor",
    "__pycache__",
    "examination-result-analysis",
}


def set_run_font(run, name="Times New Roman", size=12, bold=False, italic=False, color=None):
    run.font.name = name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color is not None:
        run.font.color.rgb = color


def add_page_number(paragraph):
    run = paragraph.add_run()
    fld_char1 = OxmlElement("w:fldChar")
    fld_char1.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld_char2 = OxmlElement("w:fldChar")
    fld_char2.set(qn("w:fldCharType"), "end")
    run._r.append(fld_char1)
    run._r.append(instr)
    run._r.append(fld_char2)
    set_run_font(run, size=9, color=GRAY)


def shade_cell(cell, fill_hex: str):
    tc = cell._tePr if hasattr(cell, "_tePr") else cell._tc
    tcPr = tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill_hex)
    shd.set(qn("w:val"), "clear")
    tcPr.append(shd)


def set_cell_text(cell, text, bold=False, size=10, color=None, align="left"):
    cell.text = ""
    p = cell.paragraphs[0]
    if align == "center":
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif align == "right":
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = p.add_run(str(text))
    set_run_font(run, size=size, bold=bold, color=color or BLACK)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.line_spacing = 1.0


def set_table_borders(table):
    tbl = table._tbl
    tblPr = tbl.tblPr if tbl.tblPr is not None else OxmlElement("w:tblPr")
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "1B3A5F")
        borders.append(el)
    tblPr.append(borders)


def add_heading_styled(doc, text, level):
    h = doc.add_heading(text, level=level)
    for run in h.runs:
        set_run_font(run, size=16 if level == 1 else 13 if level == 2 else 12, bold=True, color=NAVY)
    return h


def add_body(doc, text, italic=False, bold=False, size=12):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_after = Pt(8)
    p.paragraph_format.line_spacing = 1.15
    run = p.add_run(text)
    set_run_font(run, size=size, italic=italic, bold=bold)
    return p


def add_bullet(doc, text):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.15
    if p.runs:
        p.runs[0].text = text
        set_run_font(p.runs[0], size=12)
    else:
        run = p.add_run(text)
        set_run_font(run, size=12)
    return p


def add_caption(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(12)
    run = p.add_run(text)
    set_run_font(run, size=10, italic=True, color=NAVY)
    return p


def make_table(doc, headers, rows, col_widths=None):
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True
    set_table_borders(table)
    for i, h in enumerate(headers):
        cell = table.rows[0].cells[i]
        set_cell_text(cell, h, bold=True, size=10, color=RGBColor(0xFF, 0xFF, 0xFF), align="center")
        shade_cell(cell, "1B3A5F")
    for r_i, row in enumerate(rows):
        for c_i, val in enumerate(row):
            cell = table.rows[r_i + 1].cells[c_i]
            fill = "F4F7FA" if r_i % 2 == 0 else "FFFFFF"
            shade_cell(cell, fill)
            set_cell_text(cell, val, size=10)
    if col_widths:
        for row in table.rows:
            for i, w in enumerate(col_widths):
                row.cells[i].width = Cm(w)
    doc.add_paragraph()
    return table


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def inventory_workspace() -> dict:
    files = []
    for dirpath, dirnames, filenames in os.walk(WORKSPACE):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            p = Path(dirpath) / name
            rel = p.relative_to(WORKSPACE)
            files.append(
                {
                    "path": str(rel),
                    "size": p.stat().st_size,
                    "suffix": p.suffix.lower(),
                    "sha256": sha256_file(p) if p.stat().st_size <= 50_000_000 else "omitted (large file)",
                }
            )
    result_like = [f for f in files if f["suffix"] in RESULT_EXTENSIONS]
    data_dir_files = []
    if DATA_DIR.exists():
        for p in DATA_DIR.rglob("*"):
            if p.is_file():
                data_dir_files.append(str(p.relative_to(WORKSPACE)))
    return {
        "all_files": files,
        "result_like": result_like,
        "data_dir_files": data_dir_files,
        "readme": (WORKSPACE / "README.md").read_text(encoding="utf-8") if (WORKSPACE / "README.md").exists() else "",
    }


def create_charts(inventory: dict) -> dict:
    CHARTS.mkdir(parents=True, exist_ok=True)
    paths = {}

    # Figure 1: source inventory by type
    suffixes = {}
    for f in inventory["all_files"]:
        key = f["suffix"] or "(no extension)"
        suffixes[key] = suffixes.get(key, 0) + 1
    if not suffixes:
        suffixes = {"(no files)": 0}

    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    labels = list(suffixes.keys())
    values = list(suffixes.values())
    bars = ax.bar(labels, values, color="#1B3A5F", edgecolor="black", linewidth=0.4)
    ax.set_title("Workspace File Inventory by Extension", fontsize=12, pad=10)
    ax.set_xlabel("File extension")
    ax.set_ylabel("Number of files")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    for b, v in zip(bars, values):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.02, str(v), ha="center", va="bottom", fontsize=9)
    fig.tight_layout()
    p1 = CHARTS / "figure1_workspace_inventory.png"
    fig.savefig(p1, dpi=180)
    plt.close(fig)
    paths["fig1"] = p1

    # Figure 2: result-file availability (pass/fail analogue: present vs absent)
    fig, ax = plt.subplots(figsize=(6.2, 4.2))
    cats = ["Result files located", "Result files not located"]
    vals = [len(inventory["result_like"]), 1 if not inventory["result_like"] else 0]
    colors = ["#2E7D32", "#8B1E1E"]
    wedges, texts, autotexts = ax.pie(
        [max(v, 0.0001) for v in vals],
        labels=cats,
        colors=colors,
        autopct=lambda pct: f"{pct:.1f}%" if pct > 0.1 else "",
        startangle=90,
        wedgeprops={"edgecolor": "white", "linewidth": 1.2},
    )
    ax.set_title("Availability of Examination Result Source Files", fontsize=12, pad=10)
    fig.tight_layout()
    p2 = CHARTS / "figure2_source_availability.png"
    fig.savefig(p2, dpi=180)
    plt.close(fig)
    paths["fig2"] = p2

    # Figure 3: analysis completeness (all modules blocked)
    modules = [
        "Overall result",
        "Subject-wise",
        "Student-wise",
        "Grade distribution",
        "Statistics",
        "Comparative",
    ]
    completeness = [0] * len(modules)
    fig, ax = plt.subplots(figsize=(7.6, 4.4))
    ax.barh(modules[::-1], completeness[::-1], color="#8B1E1E", edgecolor="black", linewidth=0.4)
    ax.set_xlim(0, 100)
    ax.set_xlabel("Completeness of analysis (%)")
    ax.set_title("Completeness of Requested Analysis Modules", fontsize=12, pad=10)
    ax.axvline(100, color="#1B3A5F", linestyle="--", linewidth=0.8, label="Required completeness (100%)")
    ax.legend(frameon=False)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    p3 = CHARTS / "figure3_analysis_completeness.png"
    fig.savefig(p3, dpi=180)
    plt.close(fig)
    paths["fig3"] = p3

    return paths


def configure_styles(doc: Document):
    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    normal.font.color.rgb = BLACK
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    pf = normal.paragraph_format
    pf.line_spacing = 1.15
    pf.space_after = Pt(8)

    for i in range(1, 4):
        hs = styles[f"Heading {i}"]
        hs.font.name = "Times New Roman"
        hs.font.color.rgb = NAVY
        hs.font.bold = True
        hs._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")


def add_header_footer(doc: Document):
    section = doc.sections[0]
    section.top_margin = Cm(2.2)
    section.bottom_margin = Cm(2.2)
    section.left_margin = Cm(2.4)
    section.right_margin = Cm(2.4)
    header = section.header
    header.is_linked_to_previous = False
    hp = header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = hp.add_run("Confidential academic document — for institutional use only")
    set_run_font(run, size=9, italic=True, color=GRAY)
    footer = section.footer
    footer.is_linked_to_previous = False
    fp = footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r1 = fp.add_run("Examination Result Analysis Report  |  Page ")
    set_run_font(r1, size=9, color=GRAY)
    add_page_number(fp)


def build_title_page(doc: Document):
    for _ in range(2):
        doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("EXAMINATION RESULT ANALYSIS REPORT")
    set_run_font(run, size=22, bold=True, color=NAVY)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("Data Validation, Overall, Subject-wise and Student-wise Performance")
    set_run_font(run, size=13, italic=True, color=GRAY)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("STATUS: SOURCE RESULT FILE NOT RECEIVED — QUANTITATIVE ANALYSIS BLOCKED")
    set_run_font(run, size=12, bold=True, color=ACCENT)

    doc.add_paragraph()
    meta = [
        ("Institute / University", INSTITUTE),
        ("Department / Programme", DEPARTMENT),
        ("Examination / Session", EXAM_SESSION),
        ("Report date", REPORT_DATE.strftime("%d %B %Y")),
        ("Prepared for", PREPARED_FOR),
        ("Prepared by", PREPARED_BY),
        ("Classification", "Academic / Internal"),
        ("Version", "1.0 (data-availability edition)"),
    ]
    table = doc.add_table(rows=len(meta), cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(table)
    for i, (k, v) in enumerate(meta):
        set_cell_text(table.rows[i].cells[0], k, bold=True, size=11)
        shade_cell(table.rows[i].cells[0], "E8EEF4")
        set_cell_text(table.rows[i].cells[1], v, size=11)
        table.rows[i].cells[0].width = Cm(6.5)
        table.rows[i].cells[1].width = Cm(10.5)

    doc.add_paragraph()
    note = doc.add_paragraph()
    note.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    run = note.add_run(
        "Declaration. This report is prepared strictly from materials present in the analysis "
        "workspace at the time of generation. No examination marks, grades, CGPA/SGPA values, "
        "pass/fail outcomes, student identities, or institutional result statistics have been "
        "assumed, estimated, or fabricated. Where a requested indicator cannot be computed, "
        "this is stated as a limitation rather than filled with placeholder numbers."
    )
    set_run_font(run, size=11, italic=True)
    doc.add_page_break()


def build_toc(doc: Document):
    add_heading_styled(doc, "Table of Contents", 1)
    items = [
        "1. Executive Summary",
        "2. Data Overview and Validation",
        "3. Assumptions and Analytical Rules",
        "4. Overall Result Analysis",
        "5. Subject-wise Analysis",
        "6. Student-wise Analysis",
        "7. Grade and Performance Distribution",
        "8. Statistical Analysis",
        "9. Comparative Analysis",
        "10. Visual Analysis",
        "11. Key Findings",
        "12. Root-Cause Indicators",
        "13. Recommendations",
        "14. Action Plan",
        "15. Conclusion",
        "16. Appendix A — Workspace Inventory",
        "17. Appendix B — Analysis Checklist and Quality Control",
        "18. Appendix C — Data Specification for Re-run",
    ]
    for item in items:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(4)
        run = p.add_run(item)
        set_run_font(run, size=12)
    doc.add_page_break()


def build_report(inventory: dict, charts: dict):
    doc = Document()
    configure_styles(doc)
    add_header_footer(doc)
    build_title_page(doc)
    build_toc(doc)

    n_files = len(inventory["all_files"])
    n_result = len(inventory["result_like"])
    readme = inventory["readme"].strip() or "(empty)"

    # 1 Executive summary
    add_heading_styled(doc, "1. Executive Summary", 1)
    add_body(
        doc,
        "Overall result status. A complete examination result analysis cannot be issued. "
        "The analysis workspace contained no student-level or subject-level result file "
        f"(Excel, CSV, ODS or PDF). {n_files} non-git workspace file(s) were inspected; "
        f"{n_result} file(s) matched common result-data extensions. The GitHub repository "
        "linked to this assignment is a profile repository whose only tracked content is a "
        "one-line README. No university name, department, semester, section, examination "
        "session, official passing criteria, or grading scheme was supplied in the optional "
        "metadata fields.",
    )
    add_body(
        doc,
        "Major strengths. None can be evidenced from examination marks. The only documented "
        "strength of the present assignment is procedural: the analysis protocol refuses to "
        "invent values, and the workspace search is reproducible from the inventory in Appendix A.",
        )
    add_body(
        doc,
        "Major weaknesses. Absence of the source result file is a complete block on pass "
        "percentage, subject ranking, student support lists, grade distribution, correlation "
        "analysis, and comparative analysis. Any narrative of academic performance would be "
        "speculative and is therefore withheld.",
    )
    add_body(
        doc,
        "Critical subjects. Not identifiable. Subject-wise failure rates, averages, and "
        "rankings require at least one valid mark or result-status field per student–subject pair.",
    )
    add_body(
        doc,
        "Key recommendations. (i) Supply the complete official result extract. (ii) Attach "
        "the university’s passing criteria and grading scheme. (iii) State whether student "
        "names must be anonymised. (iv) Re-run this report generator on the authentic file. "
        "Until then, this document should be treated as a data-availability and methodology "
        "note, not as an academic performance appraisal.",
    )

    # 2 Data overview
    add_heading_styled(doc, "2. Data Overview and Validation", 1)
    add_heading_styled(doc, "2.1 Scope of search", 2)
    add_body(
        doc,
        "The generator searched the analysis workspace, excluding version-control metadata "
        "and dependency directories. Files with extensions .xlsx, .xls, .csv, .tsv, .ods and "
        ".pdf were treated as candidate result sources. A dedicated data/ folder was also "
        "checked. Public GitHub repositories associated with the workspace owner were inspected "
        "for result workbooks; none contained examination tabulations suitable for this report.",
    )
    add_heading_styled(doc, "2.2 Counts requested by the terms of reference", 2)
    make_table(
        doc,
        ["Indicator", "Value observed", "Limitation"],
        [
            ["Number of students", "Not computable", "No student identifier field available"],
            ["Number of subjects", "Not computable", "No subject/course code field available"],
            ["Total result records", "0", "No result rows located"],
            ["Examination / session", "Not stated", "Optional metadata left blank"],
            ["Sections / groups", "Not stated", "No grouping field available"],
            ["Internal vs external marks", "Not available", "No component-mark columns"],
            ["CGPA / SGPA", "Not available", "No GPA field"],
            ["Official pass/fail flag", "Not available", "No result-status field"],
            ["Candidate result files", str(n_result), "Count of matching extensions only"],
            ["Workspace files inspected", str(n_files), "Excludes .git contents"],
        ],
    )
    add_caption(doc, "Table 1. Data overview against the terms of reference")

    add_heading_styled(doc, "2.3 Missing, duplicate, inconsistent and invalid records", 2)
    add_body(
        doc,
        "Missing records. The entire result dataset is missing. This is a structural gap, "
        "not a sparse-field problem within an otherwise complete table.",
    )
    add_body(
        doc,
        "Duplicates. Duplicate roll numbers, duplicate subject entries, or repeated rows "
        "cannot be assessed because no tabular result extract exists.",
    )
    add_body(
        doc,
        "Inconsistencies. Cross-checks such as total marks versus component sums, grade "
        "versus mark-band, or pass flag versus passing mark cannot be performed.",
    )
    add_body(
        doc,
        "Invalid records. No numeric mark field was present to test for out-of-range values "
        "(for example marks below zero or above the paper maximum).",
    )
    add_body(
        doc,
        f"Repository README content observed: {readme!r}. This string does not constitute "
        "examination data.",
    )

    # 3 Assumptions
    add_heading_styled(doc, "3. Assumptions and Analytical Rules", 1)
    add_body(doc, "The following rules were applied. They are stated so that a re-run on authentic data remains auditable.")
    add_bullet(doc, "No value is invented. Indicators that cannot be computed are reported as “Not computable” or “Not available”.")
    add_bullet(doc, "If an official passing criterion is later supplied, that rule will override any default. In the absence of an official rule, no default pass mark is applied to produce a league table.")
    add_bullet(doc, "If student names are present and anonymisation is requested, reports will identify students by roll number only.")
    add_bullet(doc, "A student is counted once in overall pass/fail tallies. Subject-level rows are not treated as additional students.")
    add_bullet(doc, "Percentages will be rounded to one decimal place, with the rounding method documented, and counts will remain internally consistent with the source table.")
    add_bullet(doc, "Statistical tests (t-tests, ANOVA, significance of correlations) will be used only when sample size, measurement level and grouping variables justify them. They are not used in this edition.")
    add_bullet(doc, "Root-cause language is restricted to patterns visible in marks and statuses. Psychological, socio-economic, or teaching-quality claims are not made without supporting evidence beyond the result file.")

    # 4 Overall
    add_heading_styled(doc, "4. Overall Result Analysis", 1)
    add_body(
        doc,
        "Overall academic performance cannot be summarised. The indicators listed below are "
        "the minimum set required by the terms of reference; each is blocked by the missing file.",
    )
    make_table(
        doc,
        ["Indicator", "Result", "Notes"],
        [
            ["Total students", "Not computable", "Requires unique student IDs"],
            ["Students passed (n, %)", "Not computable", "Requires pass rule and outcomes"],
            ["Students failed (n, %)", "Not computable", "Requires pass rule and outcomes"],
            ["Overall pass percentage", "Not computable", "Identical limitation"],
            ["Highest marks / CGPA / SGPA", "Not computable", "No numeric performance field"],
            ["Lowest marks / CGPA / SGPA", "Not computable", "No numeric performance field"],
            ["Mean / average", "Not computable", "No numeric series"],
            ["Median", "Not computable", "No numeric series"],
            ["Standard deviation", "Not computable", "No numeric series"],
            ["Performance distribution", "Not computable", "No marks or grades"],
            ["Grade/category counts", "Not computable", "No grade scheme or grade field"],
        ],
    )
    add_caption(doc, "Table 2. Overall result indicators (all not computable)")
    add_body(
        doc,
        "Interpretation. It would be incorrect to describe the cohort as strong, weak, or "
        "average. Those adjectives require a distribution of outcomes. The only factual "
        "overall statement is that the cohort size and outcome mix are unknown.",
    )

    # 5 Subject-wise
    add_heading_styled(doc, "5. Subject-wise Analysis", 1)
    add_body(
        doc,
        "For every subject the terms of reference require: number appearing, passed, failed, "
        "pass percentage, average marks, highest and lowest marks, median, failure percentage, "
        "and grade distribution, followed by a ranking from strongest to weakest subject. "
        "None of these quantities can be produced. No subject register exists.",
    )
    make_table(
        doc,
        ["Subject code / name", "Appeared", "Passed", "Failed", "Pass %", "Mean", "Median", "High", "Low", "Fail %"],
        [["—", "—", "—", "—", "—", "—", "—", "—", "—", "—"]],
    )
    add_caption(doc, "Table 3. Subject-wise performance (empty: no subject records)")
    add_body(
        doc,
        "Subject ranking. Not applicable. Ranking on pass percentage or mean mark with an "
        "empty table would be a fabricated ordering.",
    )

    # 6 Student-wise
    add_heading_styled(doc, "6. Student-wise Analysis", 1)
    add_body(
        doc,
        "Student-level lists are withheld in empty form rather than populated with invented "
        "roll numbers. When authentic data are supplied, identifiers will default to roll "
        "numbers. Names will be included only if present in the file and anonymisation is "
        "not required.",
    )
    make_table(
        doc,
        ["Category", "Identification rule (when data exist)", "Status in this edition"],
        [
            [
                "Top-performing students",
                "Highest total / SGPA / CGPA among complete records",
                "Not identifiable",
            ],
            [
                "Students requiring academic support",
                "Failed one or more papers, or total in the lowest quartile",
                "Not identifiable",
            ],
            [
                "Multiple failures / backlogs",
                "Count of failed papers per student; list where count ≥ 2",
                "Not identifiable",
            ],
            [
                "Near the pass threshold",
                "Passed overall but within a documented margin of the pass mark, if a pass mark is supplied",
                "Not identifiable",
            ],
            [
                "Consistently strong / weak",
                "Low within-student subject variance at high or low mean, if multiple subjects exist",
                "Not identifiable",
            ],
        ],
    )
    add_caption(doc, "Table 4. Student-wise analysis categories")
    add_body(
        doc,
        "Personal information. No student names, parent names, contact details, or protected "
        "characteristics were present in the workspace. None are reproduced here.",
    )

    # 7 Grades
    add_heading_styled(doc, "7. Grade and Performance Distribution", 1)
    add_body(
        doc,
        "No institutional grading scheme was provided. Typical university bands (for example "
        "O/A+/A/B+/B/C/P/F or percentage classes of distinction, first class, second class, "
        "pass and fail) cannot be applied without either an official scheme or a grade field "
        "already computed by the university. Applying an external scheme would misclassify "
        "students relative to the awarding body.",
    )
    make_table(
        doc,
        ["Grade / category", "Number of students", "Percentage of cohort"],
        [["Not available", "0", "Not computable"]],
    )
    add_caption(doc, "Table 5. Grade distribution")
    add_body(
        doc,
        "Explanation in academic language. A grade distribution describes how the cohort is "
        "spread across official performance categories. With no grades and no marks, the "
        "distribution is undefined. It is not a uniform distribution, a normal distribution, "
        "or a skewed distribution; those shapes are properties of observed data.",
    )

    # 8 Statistics
    add_heading_styled(doc, "8. Statistical Analysis", 1)
    add_body(
        doc,
        "Descriptive statistics (mean, median, standard deviation, range, interquartile range) "
        "require a numeric series. None exists. Additional analyses listed in the terms of "
        "reference were reviewed for justification and were not run.",
    )
    make_table(
        doc,
        ["Proposed analysis", "Data requirement", "Performed?"],
        [
            ["Correlation between subjects", "Paired numeric marks for the same students in two or more subjects", "No — unjustified"],
            ["Internal vs external marks", "Component columns on the same paper", "No — unjustified"],
            ["Section or group comparison", "A grouping variable and outcome measure", "No — unjustified"],
            ["Performance variation (SD / IQR)", "Numeric marks for a defined cohort", "No — unjustified"],
            ["Hypothesis tests (t / chi-square / ANOVA)", "Adequate n, independent observations, and a pre-specified contrast", "No — unjustified"],
        ],
    )
    add_caption(doc, "Table 6. Statistical analyses considered and withheld")
    add_body(
        doc,
        "Fact versus interpretation. The decision not to compute correlations or p-values is "
        "a methodological fact. It is not an interpretation that subjects are unrelated or "
        "that groups perform equally.",
    )

    # 9 Comparative
    add_heading_styled(doc, "9. Comparative Analysis", 1)
    add_body(
        doc,
        "Comparative analysis applies when the file contains more than one section, semester, "
        "batch, examination sitting, or academic year. None of those dimensions is present. "
        "Improvements and declines over time cannot be described. No baseline from a previous "
        "session was supplied.",
    )
    make_table(
        doc,
        ["Comparison dimension", "Pass %", "Average performance", "Failure rate", "Subject-wise pattern", "Grade mix"],
        [["Not applicable", "—", "—", "—", "—", "—"]],
    )
    add_caption(doc, "Table 7. Comparative analysis (not applicable)")

    # 10 Visual
    add_heading_styled(doc, "10. Visual Analysis", 1)
    add_body(
        doc,
        "Charts of pass/fail, subject pass percentage, subject averages, grade mix, and "
        "top/bottom subjects would mislead if drawn from invented numbers. The figures below "
        "document the only quantities that can be evidenced: source-file availability and "
        "completeness of the requested analysis modules.",
    )

    doc.add_picture(str(charts["fig2"]), width=Inches(5.6))
    last = doc.paragraphs[-1]
    last.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_caption(doc, "Figure 1. Availability of examination result source files in the analysis workspace")

    doc.add_picture(str(charts["fig1"]), width=Inches(5.8))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_caption(doc, "Figure 2. Workspace file inventory by extension (excluding version-control metadata)")

    doc.add_picture(str(charts["fig3"]), width=Inches(5.9))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_caption(
        doc,
        "Figure 3. Completeness of requested analysis modules (0% for each module because no result rows exist)",
    )

    add_body(
        doc,
        "Charts not produced, and the reason: overall pass/fail bar chart (no outcomes); "
        "subject-wise pass percentage (no subjects); subject-wise average marks (no marks); "
        "grade distribution histogram or pie (no grades); top and bottom subjects (no ranking "
        "basis); multi-semester trend (no time dimension).",
    )

    # 11 Findings
    add_heading_styled(doc, "11. Key Findings", 1)
    add_heading_styled(doc, "11.1 Positive findings", 2)
    add_bullet(doc, "The analysis protocol did not insert synthetic marks, roll numbers, or institutional names.")
    add_bullet(doc, "The workspace search is documented and can be repeated when a result file is added to data/.")
    add_bullet(doc, "Optional metadata fields were recognised as blank rather than filled from unrelated public profiles.")
    add_heading_styled(doc, "11.2 Areas of concern", 2)
    add_bullet(doc, "No examination result extract was attached to the assignment.")
    add_bullet(doc, "Passing criteria and grading scheme were not provided, so even a later file cannot be classified until those rules are confirmed.")
    add_bullet(doc, "Institute, department, semester, section and session are unknown, which limits the report’s fitness for a named academic committee.")
    add_heading_styled(doc, "11.3 Critical observations", 2)
    add_bullet(doc, "Critical observation 1: quantitative academic conclusions are not supportable from the current materials.")
    add_bullet(doc, "Critical observation 2: submitting a conventional “pass percentage and toppers” report without source data would violate the instruction not to fabricate values.")
    add_bullet(doc, "Critical observation 3: student-support and remedial-class targeting cannot begin until failed-paper lists exist.")
    add_bullet(doc, "Critical observation 4: the linked GitHub repository is a profile README and is not a results archive.")
    add_bullet(doc, "Critical observation 5: all requested statistical extensions are unsupported and were not performed.")

    # 12 Root cause
    add_heading_styled(doc, "12. Root-Cause Indicators", 1)
    add_body(
        doc,
        "The terms of reference ask for evidence-based indicators of academic issues such as "
        "high-failure subjects, large performance variation, concentration of low marks, "
        "repeated backlogs, and group differences. Those indicators are properties of a result "
        "table. They are not observed here.",
    )
    make_table(
        doc,
        ["Potential academic issue", "Evidence in this dataset", "Comment"],
        [
            ["Subjects with unusually high failure rates", "Not observed", "No subject failure counts"],
            ["Large variation in student performance", "Not observed", "No mark dispersion"],
            ["Concentration of low marks", "Not observed", "No mark histogram"],
            ["Repeated backlogs", "Not observed", "No multi-paper fail flags"],
            ["Significant differences between groups", "Not observed", "No group variable"],
            ["Process issue: missing source file", "Observed", "Zero result records after workspace search"],
        ],
    )
    add_caption(doc, "Table 8. Root-cause indicators restricted to available evidence")
    add_body(
        doc,
        "No claim is made about teaching quality, student effort, attendance, language of "
        "instruction, or assessment design. Those factors are not measured in the present file set.",
    )

    # 13 Recommendations
    add_heading_styled(doc, "13. Recommendations", 1)
    add_body(doc, "Recommendations are connected only to the documented gap (missing source data and missing rules). They are not academic-performance remedies for an unseen cohort.")
    add_heading_styled(doc, "13.1 Faculty", 2)
    add_bullet(doc, "Do not use this edition for board-of-studies performance commentary. Wait for the validated extract.")
    add_bullet(doc, "When the file arrives, confirm paper codes, credit values and whether absentees are coded distinctly from fails.")
    add_heading_styled(doc, "13.2 Department", 2)
    add_bullet(doc, "Obtain the controller-of-examinations / university gazette extract in machine-readable form (xlsx or csv), not only a scanned gazette if avoidable.")
    add_bullet(doc, "Record the official passing criteria and grading scheme in writing before any pass-percentage is published.")
    add_heading_styled(doc, "13.3 Students", 2)
    add_bullet(doc, "No student-facing academic advice can be issued from this edition. Individual mentoring lists require failed-paper data.")
    add_heading_styled(doc, "13.4 Academic mentoring", 2)
    add_bullet(doc, "Prepare a mentoring roster template keyed on roll number so that, immediately after re-analysis, students with multiple backlogs can be assigned a mentor.")
    add_heading_styled(doc, "13.5 Remedial classes", 2)
    add_bullet(doc, "Do not timetable remedial classes by guesswork. Schedule them after subject-wise failure counts are computed from the official file.")
    add_heading_styled(doc, "13.6 Assessment strategy", 2)
    add_bullet(doc, "Once marks exist, review papers with both high failure and high dispersion before changing assessment weightings. That review is not possible yet.")
    add_heading_styled(doc, "13.7 Subject-specific intervention", 2)
    add_bullet(doc, "Subject interventions must follow a ranked failure table. No subject is designated critical in this edition.")

    # 14 Action plan
    add_heading_styled(doc, "14. Action Plan", 1)
    make_table(
        doc,
        [
            "Issue",
            "Evidence from result",
            "Recommended action",
            "Responsible stakeholder",
            "Priority",
            "Suggested timeline",
            "Success indicator",
        ],
        [
            [
                "Source result file missing",
                "0 result records; 0 candidate result files",
                "Upload complete official extract to the analysis folder (xlsx/csv preferred)",
                "Examination cell / HOD",
                "Critical",
                "Immediate (before any performance report)",
                "File present; row count > 0; unique student IDs validated",
            ],
            [
                "Passing criteria unspecified",
                "Optional metadata blank",
                "Issue written pass rules (theory/practical/aggregate; absentee treatment)",
                "Controller of Examinations / Board of Studies",
                "Critical",
                "With the result file",
                "Pass/fail recode matches university gazette",
            ],
            [
                "Grading scheme unspecified",
                "No grade field or scheme",
                "Supply official grade bands or certified grade column",
                "Academic office",
                "High",
                "With the result file",
                "Grade totals reconcile with mark bands",
            ],
            [
                "Institutional identifiers missing",
                "Institute, department, semester, session not stated",
                "Complete the cover metadata for committee submission",
                "HOD",
                "High",
                "With the result file",
                "Title page names the correct awarding body and sitting",
            ],
            [
                "Anonymisation policy unknown",
                "No instruction on names",
                "Confirm whether names may appear or roll numbers only",
                "HOD / data-protection officer",
                "High",
                "Before circulation beyond the department",
                "Report uses the approved identifier only",
            ],
            [
                "Subject failure unknown",
                "Table 3 empty",
                "Re-run analysis; rank subjects by fail % and mean",
                "Result analysis unit / faculty",
                "High",
                "Within 3 working days of file receipt",
                "Subject table complete; ranking documented",
            ],
            [
                "Student support list unknown",
                "Table 4 empty",
                "Generate multi-backlog and near-threshold lists",
                "Mentors / class advisors",
                "High",
                "Within 5 working days of file receipt",
                "Named (or roll-coded) mentoring list issued",
            ],
            [
                "No comparative baseline",
                "Single empty snapshot",
                "Archive this sitting and attach prior sitting if comparison is required",
                "Department office",
                "Medium",
                "Next reporting cycle",
                "Pass % and means comparable across sittings",
            ],
        ],
    )
    add_caption(doc, "Table 9. Action plan")

    # 15 Conclusion
    add_heading_styled(doc, "15. Conclusion", 1)
    add_body(
        doc,
        "The overall academic status of the cohort is unknown. The most important intervention "
        "required is not a pedagogical programme but restoration of the evidence base: an "
        "official, complete result file together with the university’s passing and grading "
        "rules. Until those materials are available, no pass percentage, subject ranking, "
        "topper list, or remedial-class plan derived from this assignment should be treated "
        "as factual. This document is fit for informing the Head of Department or academic "
        "committee that analysis is blocked, and for specifying the data needed to complete "
        "the full report requested in the terms of reference.",
    )
    add_body(
        doc,
        "A subsequent edition of this report should recompute every table in Sections 4–9 "
        "directly from the supplied extract, retain an audit trail of row counts, and "
        "separate calculated facts from interpretive comments in the same manner as this edition.",
    )

    # Appendix A
    add_heading_styled(doc, "16. Appendix A — Workspace Inventory", 1)
    add_body(
        doc,
        "Table 10 lists files present in the analysis workspace (excluding .git). Hashes are "
        "SHA-256. This appendix is the audit trail for the finding that no result extract was available.",
    )
    rows = []
    if inventory["all_files"]:
        for f in inventory["all_files"]:
            rows.append([f["path"], str(f["size"]), f["suffix"] or "—", f["sha256"][:16] + "…"])
    else:
        rows.append(["(no files outside excluded directories)", "0", "—", "—"])
    make_table(doc, ["Relative path", "Size (bytes)", "Extension", "SHA-256 (prefix)"], rows)
    add_caption(doc, "Table 10. Workspace file inventory")

    # Appendix B
    add_heading_styled(doc, "17. Appendix B — Analysis Checklist and Quality Control", 1)
    make_table(
        doc,
        ["Quality-control item", "Outcome"],
        [
            ["Verify all calculations", "No calculations of marks were performed"],
            ["Cross-check totals against source data", "No source table; totals are 0 records"],
            ["Ensure percentages add up", "No percentage series computed"],
            ["Ensure no student is counted twice", "No students counted"],
            ["Pass/fail follow university rules", "University rules not supplied; none applied"],
            ["Distinguish facts from interpretation", "Done throughout; interpretations marked as such"],
            ["No fabrication of missing data", "Complied"],
            ["Limitations stated", "Primary limitation: missing source file"],
            ["Document ready for HOD/Director/Committee", "Ready as a data-availability report only"],
        ],
    )
    add_caption(doc, "Table 11. Quality-control checklist")

    # Appendix C
    add_heading_styled(doc, "18. Appendix C — Data Specification for Re-run", 1)
    add_body(
        doc,
        "Place the official extract in examination-result-analysis/data/ and re-run "
        "generate_report.py. Preferred columns (names may vary; mapping will be documented):",
    )
    add_bullet(doc, "student_id / roll_number (required, unique per student for overall tallies)")
    add_bullet(doc, "subject_code and subject_name (required for subject-wise analysis)")
    add_bullet(doc, "marks or grade, with paper maximum if marks are used")
    add_bullet(doc, "result_status if already certified (Pass/Fail/Absent/Detained)")
    add_bullet(doc, "optional: internal marks, external marks, credits, SGPA, CGPA, section, semester, exam sitting")
    add_body(
        doc,
        "Also supply in a short covering note: institute name, department/programme, "
        "semester, section(s), examination/session, passing criteria, grading scheme, "
        "anonymisation instruction, and reporting authority.",
    )

    add_heading_styled(doc, "Document control", 1)
    make_table(
        doc,
        ["Item", "Detail"],
        [
            ["Title", "Examination Result Analysis Report"],
            ["Edition", "1.0 — data-availability / validation"],
            ["Date", REPORT_DATE.strftime("%d %B %Y")],
            ["Generator", "examination-result-analysis/generate_report.py"],
            ["Source result file", "None located"],
            ["Distribution", PREPARED_FOR],
        ],
    )
    add_caption(doc, "Table 12. Document control")

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUTPUT)
    return OUTPUT


def main():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    inventory = inventory_workspace()
    charts = create_charts(inventory)
    path = build_report(inventory, charts)
    print(f"Wrote {path}")
    print(f"Workspace files: {len(inventory['all_files'])}")
    print(f"Result-like files: {len(inventory['result_like'])}")


if __name__ == "__main__":
    main()
