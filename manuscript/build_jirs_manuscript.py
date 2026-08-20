#!/usr/bin/env python3
"""Build the X-AgentDeconflict JIRS manuscript as a formatted .docx file."""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor, Emu
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.style import WD_STYLE_TYPE


ROOT = Path(__file__).resolve().parent
OUT = ROOT / "X-AgentDeconflict_JIRS_Manuscript.docx"
FIG = ROOT / "figures"


def set_run_font(run, name="Times New Roman", size=12, bold=False, italic=False, color=None):
    run.font.name = name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color is not None:
        run.font.color.rgb = color


def set_paragraph_format(p, size=12, bold=False, align="justify", space_after=8, space_before=0, first_line=True):
    pf = p.paragraph_format
    pf.space_after = Pt(space_after)
    pf.space_before = Pt(space_before)
    pf.line_spacing = 1.15
    if align == "justify":
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    elif align == "center":
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif align == "left":
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    elif align == "right":
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    if first_line and align == "justify":
        pf.first_line_indent = Cm(0.75)
    else:
        pf.first_line_indent = Cm(0)
    for r in p.runs:
        set_run_font(r, size=size, bold=bold)


def add_page_number(paragraph):
    run = paragraph.add_run()
    fld_char_begin = OxmlElement("w:fldChar")
    fld_char_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld_char_sep = OxmlElement("w:fldChar")
    fld_char_sep.set(qn("w:fldCharType"), "separate")
    fld_char_end = OxmlElement("w:fldChar")
    fld_char_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_char_begin)
    run._r.append(instr)
    run._r.append(fld_char_sep)
    run._r.append(fld_char_end)
    set_run_font(run, size=10)


def add_toc_field(paragraph):
    run = paragraph.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = ' TOC \\o "1-3" \\h \\z \\u '
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_sep)
    hint = paragraph.add_run(
        "Right-click and select Update Field in Microsoft Word to populate the table of contents."
    )
    set_run_font(hint, size=11, italic=True)
    run._r.append(fld_end)


def shade_cell(cell, hex_color="1F4E79"):
    tc = cell._tePr if hasattr(cell, "_tePr") else cell._tc
    tcPr = tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), hex_color)
    shd.set(qn("w:val"), "clear")
    tcPr.append(shd)


def set_cell_border(cell):
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    tcBorders = OxmlElement("w:tcBorders")
    for edge in ("top", "left", "bottom", "right"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:color"), "666666")
        tcBorders.append(el)
    tcPr.append(tcBorders)


def add_table(doc, headers, rows, caption, col_widths=None):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(6)
    r = p.add_run(caption)
    set_run_font(r, size=11, bold=True)

    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = table.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = ""
        para = hdr[i].paragraphs[0]
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = para.add_run(h)
        set_run_font(run, size=9, bold=True, color=RGBColor(255, 255, 255))
        shade_cell(hdr[i], "1F4E79")
        set_cell_border(hdr[i])
    for ri, row in enumerate(rows):
        cells = table.rows[ri + 1].cells
        bg = "F2F2F2" if ri % 2 == 1 else "FFFFFF"
        for ci, val in enumerate(row):
            cells[ci].text = ""
            para = cells[ci].paragraphs[0]
            para.alignment = WD_ALIGN_PARAGRAPH.LEFT
            run = para.add_run(str(val))
            set_run_font(run, size=8)
            shade_cell(cells[ci], bg)
            set_cell_border(cells[ci])
    if col_widths:
        for row in table.rows:
            for i, w in enumerate(col_widths):
                row.cells[i].width = Inches(w)
    note = doc.add_paragraph()
    note.paragraph_format.first_line_indent = Cm(0)
    note.paragraph_format.space_after = Pt(10)
    nr = note.add_run("Note. ")
    set_run_font(nr, size=9, italic=True, bold=True)
    nr2 = note.add_run("Cells marked [TO BE PROVIDED] are reserved for a completed multi-seed campaign and are not filled with synthetic numbers.")
    set_run_font(nr2, size=9, italic=True)
    return table


def P(doc, text, *, first=True, space_after=8, italic=False, bold=False, align="justify", size=12):
    p = doc.add_paragraph()
    run = p.add_run(text)
    set_run_font(run, size=size, italic=italic, bold=bold)
    set_paragraph_format(p, size=size, align=align, space_after=space_after, first_line=first)
    return p


def mixed(doc, parts, *, first=True, space_after=8, align="justify", size=12):
    """parts: list of (text, bold, italic)."""
    p = doc.add_paragraph()
    for text, bold, italic in parts:
        run = p.add_run(text)
        set_run_font(run, size=size, bold=bold, italic=italic)
    set_paragraph_format(p, size=size, align=align, space_after=space_after, first_line=first)
    return p


def eq(doc, text, number=None):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(8)
    run = p.add_run(text)
    set_run_font(run, size=12, italic=True)
    if number:
        run2 = p.add_run(f"    ({number})")
        set_run_font(run2, size=12, italic=False)
    return p


def bullet(doc, text, level=0):
    p = doc.add_paragraph(style="List Bullet")
    p.clear()
    run = p.add_run(text)
    set_run_font(run, size=12)
    p.paragraph_format.left_indent = Cm(1.0 + 0.5 * level)
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.15
    return p


def numbered_item(doc, text):
    p = doc.add_paragraph(style="List Number")
    p.clear()
    run = p.add_run(text)
    set_run_font(run, size=12)
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.15
    return p


def caption_fig(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(12)
    r = p.add_run(text)
    set_run_font(r, size=11, bold=True)
    return p


def add_picture_if_exists(doc, path, width=6.3):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(8)
    if path.exists():
        run = p.add_run()
        run.add_picture(str(path), width=Inches(width))
    else:
        run = p.add_run("[FIGURE TO BE PROVIDED]")
        set_run_font(run, size=11, italic=True)
    return p


def placeholder_box(doc, title, description):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run(f"[FIGURE PLACEHOLDER: {title}]")
    set_run_font(r, size=11, italic=True, color=RGBColor(80, 80, 80))
    d = doc.add_paragraph()
    d.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    d.paragraph_format.first_line_indent = Cm(0)
    dr = d.add_run(description)
    set_run_font(dr, size=10, italic=True)


def configure_styles(doc):
    section = doc.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)

    footer = section.footer
    footer.is_linked_to_previous = False
    fp = footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_page_number(fp)

    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    normal.paragraph_format.line_spacing = 1.15
    normal.paragraph_format.space_after = Pt(8)

    for style_name, size, space_before, space_after in [
        ("Heading 1", 14, 16, 8),
        ("Heading 2", 12, 12, 6),
        ("Heading 3", 12, 10, 4),
    ]:
        st = styles[style_name]
        st.font.name = "Times New Roman"
        st.font.size = Pt(size)
        st.font.bold = True
        st.font.color.rgb = RGBColor(0, 0, 0)
        st.font.italic = False
        st._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
        st.paragraph_format.space_before = Pt(space_before)
        st.paragraph_format.space_after = Pt(space_after)
        st.paragraph_format.line_spacing = 1.15
        st.paragraph_format.first_line_indent = Cm(0)


def build():
    doc = Document()
    configure_styles(doc)

    # Title page
    cat = doc.add_paragraph()
    cat.alignment = WD_ALIGN_PARAGRAPH.LEFT
    cat.paragraph_format.first_line_indent = Cm(0)
    r = cat.add_run(
        "Target journal: Journal of Intelligent & Robotic Systems (Springer Nature). "
        "Categories (1) Artificial Intelligence / planning / explanation and "
        "(5) Intelligent systems / robot motion planning. "
        "Reference style: Springer numbered. Abstract length: 150–250 words."
    )
    set_run_font(r, size=11, italic=True)

    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.paragraph_format.space_before = Pt(24)
    title.paragraph_format.space_after = Pt(18)
    title.paragraph_format.first_line_indent = Cm(0)
    tr = title.add_run(
        "X-AgentDeconflict: An Explainable Agentic Multi-Agent Framework "
        "with Belief-Aware Safety Shielding for UAV Airspace Deconfliction"
    )
    set_run_font(tr, size=16, bold=True)

    for line in [
        "Deepak Kumar Gour",
        "Independent Researcher",
        "City, Country: [TO BE PROVIDED]",
        "Email: deepakkumargour@gmail.com",
        "ORCID: [TO BE PROVIDED]",
    ]:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.first_line_indent = Cm(0)
        run = p.add_run(line)
        set_run_font(run, size=12)

    note = doc.add_paragraph()
    note.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    note.paragraph_format.space_before = Pt(18)
    note.paragraph_format.first_line_indent = Cm(0)
    nr = note.add_run(
        "Manuscript type. Methodological and experimental-protocol paper. Architecture, "
        "mathematics, algorithms, baselines, metrics, and a kinematic reference implementation "
        "are specified in full. A completed multi-seed multi-agent reinforcement learning (MARL) "
        "campaign in AirSim/ROS is not reported. No numerical performance claims are made. "
        "Missing campaign outputs are marked [TO BE PROVIDED]."
    )
    set_run_font(nr, size=11, italic=True)

    ack = doc.add_paragraph()
    ack.paragraph_format.first_line_indent = Cm(0)
    ack.paragraph_format.space_before = Pt(12)
    ar = ack.add_run("Acknowledgments. ")
    set_run_font(ar, size=12, bold=True)
    ar2 = ack.add_run("[TO BE PROVIDED]")
    set_run_font(ar2, size=12)

    doc.add_heading("Table of Contents", level=1)
    toc_p = doc.add_paragraph()
    toc_p.paragraph_format.first_line_indent = Cm(0)
    add_toc_field(toc_p)

    # Abstract
    doc.add_heading("Abstract", level=1)
    P(
        doc,
        "Low-altitude unmanned aerial vehicle operations are expanding in logistics, inspection, "
        "and urban air mobility, producing dense and time-varying traffic in which pairwise and "
        "multi-vehicle conflicts must be resolved under partial observability and imperfect "
        "communication. Geometric, optimization, and rule-based deconfliction methods remain "
        "interpretable, yet they become insufficient when trajectories, priorities, and information "
        "quality change faster than a static plan. Multi-agent reinforcement learning can adapt to "
        "non-stationary neighbors, but the resulting policies are difficult to verify, explain, or "
        "override in safety-critical airspace. This paper proposes X-AgentDeconflict, an explainable "
        "agentic architecture, and the Explainable Safety-Aware Agentic MARL Deconfliction algorithm "
        "(ESAM-D). Each vehicle implements a perception–belief–reasoning–planning–action loop. A "
        "decentralized partially observable Markov decision process is solved with centralized training "
        "and decentralized execution. A runtime safety shield filters actions that violate a predicted "
        "minimum-separation constraint. A belief- and uncertainty-aware confidence score gates human "
        "intervention. A causal and counterfactual explanation module emits operator-facing traces "
        "bound to the executed, and possibly shielded, action. The paper states assumptions and "
        "constraints, defines multi-objective rewards and collision-risk metrics, specifies training "
        "and inference procedures with complexity, and details a reproducible evaluation protocol for "
        "a kinematic testbed and optional higher-fidelity stacks. No trained-policy performance numbers "
        "are reported. The scientific contribution is a tightly coupled agentic, shielded, and "
        "explainable decision stack for tactical unmanned aerial vehicle deconfliction, together with "
        "an auditable experimental template.",
        first=False,
    )
    kw = doc.add_paragraph()
    kw.paragraph_format.first_line_indent = Cm(0)
    k1 = kw.add_run("Keywords: ")
    set_run_font(k1, size=12, bold=True)
    k2 = kw.add_run(
        "agentic AI; explainable reinforcement learning; multi-agent reinforcement learning; "
        "UAV airspace deconfliction; safe reinforcement learning; human-in-the-loop autonomy"
    )
    set_run_font(k2, size=12, italic=True)

    # 1 Introduction
    doc.add_heading("1. Introduction", level=1)
    P(
        doc,
        "Uncrewed aerial vehicles have moved from remotely piloted platforms to fleets that share "
        "low-altitude volumes with other aircraft, obstacles, and, increasingly, uncooperative traffic. "
        "Urban air mobility concepts, inspection corridors, and U-space / unmanned aircraft system "
        "traffic-management services all assume that many vehicles will operate beyond visual line of "
        "sight in airspace that is only partially structured [1, 2]. The resulting traffic is not a "
        "sparse sequence of pairwise encounters. It is a multi-agent dynamical system with evolving "
        "goals, heterogeneous dynamics, and communication topologies that change with range and radio "
        "conditions.",
    )
    P(
        doc,
        "The practical importance of tactical deconfliction follows directly from that density. A "
        "missed conflict at low altitude can produce loss of separation, cascade into neighboring "
        "vehicles, and, in urban settings, create ground risk. Centralized conflict-management servers "
        "can track large fleets, but they do not replace onboard resolution when links fail or when "
        "latency exceeds the remaining time-to-collision budget [1]. Operators, regulators, and "
        "incident investigators additionally require that automated maneuvers be reconstructable. "
        "A controller that separates vehicles yet cannot say why an altitude change was selected is "
        "difficult to certify, difficult to supervise, and difficult to improve after a near miss.",
    )
    P(
        doc,
        "Current challenges therefore combine geometry, learning, communications, and human factors. "
        "Encounters are coupled rather than independent. Neighbors may themselves be closed-loop "
        "learners, so ballistic trajectory predictions are misspecified. Sensing is noisy and "
        "communication is lossy. Mission progress, energy, and airspace rights compete with pure "
        "separation. Finally, the decision loop must remain fast enough for inner-loop guidance while "
        "still producing an explanation that an operator can use within a few seconds.",
    )
    P(
        doc,
        "Established deconfliction and collision-avoidance methods rest on geometry, potential fields, "
        "sampling-based planning, or explicit right-of-way rules [3–9]. Velocity obstacles identify "
        "colliding constant-velocity commands [4]; reciprocal formulations restore oscillation-free "
        "multi-agent navigation under reciprocity assumptions [5, 6]. Potential fields are "
        "computationally light but admit local minima [3]. Graph search and rapidly exploring random "
        "trees produce global paths when the world is known and slowly varying [7, 8]. Dynamic-window "
        "methods respect actuator limits for short-horizon avoidance [9]. In low-altitude unmanned "
        "traffic, recent work emphasizes decentralized onboard coordination, classification of "
        "singular conflicts, cooperative detection under future communication architectures, and "
        "centralized U-space servers with finite lookahead [1, 2, 10, 11]. These methods are the "
        "correct baselines for interpretability. They are not, by themselves, closed-loop learners "
        "under partial observability.",
    )
    P(
        doc,
        "Learning-based control addresses adaptivity. Deep Q-networks demonstrated high-dimensional "
        "value learning [12]; policy gradients and maximum-entropy actors stabilized continuous "
        "control [13–15]. In multi-agent settings, independent learners face non-stationarity. "
        "Centralized-training, decentralized-execution methods such as multi-agent deep deterministic "
        "policy gradient (MADDPG), counterfactual multi-agent policy gradients (COMA), monotonic "
        "value factorization (QMIX), and multi-agent proximal policy optimization (MAPPO) mitigate "
        "that pathology by exposing a critic to joint information during training while restricting "
        "execution to local actors [16–19]. Unmanned-aerial-vehicle-specific multi-agent reinforcement "
        "learning has been applied to swarm coordination and separation [20, 21]. In parallel, "
        "agentic aerial systems are described as closing a full perception–cognition–planning–action–"
        "feedback loop rather than mapping a single observation to a single control [22]. That loop "
        "is the right abstraction for deconfliction: the agent must estimate others, project risk, "
        "select a maneuver, and update from outcome.",
    )
    P(
        doc,
        "Black-box policies remain a first-order obstacle to deployment in safety-critical aviation. "
        "Surveys of explainable reinforcement learning document post-hoc attribution, policy "
        "simplification, and human-factors gaps [23–28]. Path-planning papers have applied feature "
        "attribution to single-agent deep reinforcement learning [29–31], and recent work studies "
        "confidence and peer verification in multi-vehicle teams [32]. These lines rarely combine "
        "cooperative multi-agent deconfliction, hard runtime safety filtering, real-time causal and "
        "counterfactual traces tied to the executed action, and confidence-triggered human override "
        "in one closed loop. Shielded reinforcement learning provides a complementary safety "
        "mechanism by filtering actions against a specification [33, 34], yet published shields are "
        "seldom specialized to aviation encounter geometry and operator-facing explanation.",
    )
    P(
        doc,
        "The research gap is therefore specific. There is no integrated agentic multi-agent "
        "architecture in which tactical unmanned aerial vehicle deconfliction decisions are "
        "simultaneously learned, safety-filtered, belief-calibrated, explained at action time, and "
        "optionally overridden by a human under quantified uncertainty. Existing multi-agent "
        "deconfliction papers typically omit operator-facing explanations or treat explainability as "
        "an offline analysis. Existing explainable-reinforcement-learning papers for aerial vehicles "
        "typically omit multi-agent non-stationarity and runtime shields. Existing shielded "
        "reinforcement-learning papers typically omit aviation-specific encounter geometry and "
        "human-in-the-loop gating. Existing trust and intervention papers typically omit a formally "
        "constrained safety layer on the same action that is explained.",
    )
    P(
        doc,
        "This paper introduces X-AgentDeconflict, a layered framework, and ESAM-D, its decision "
        "algorithm. The environment layer models vehicles, obstacles, process noise, and a "
        "communication graph. The perception layer extracts pose, velocity, neighbors, and pairwise "
        "risk features. The belief layer maintains an action belief and a scalar confidence. The "
        "agentic layer proposes an action from a multi-agent policy. The safety layer implements a "
        "shield in the sense of Alshiekh et al. and subsequent online variants [33, 34]: unsafe "
        "proposals are blocked or repaired using predicted separation. The explainability layer "
        "emits a structured trace. The human-in-the-loop layer raises an intervention flag when "
        "confidence falls below a threshold. Execution returns a reward that can include an "
        "explanation-cost term so that verbosity is not unconstrained.",
    )
    P(
        doc,
        "The major contributions of this paper, distinguished from established knowledge and from "
        "prior experimental findings in the cited literature, are as follows.",
        first=True,
    )
    numbered_item(
        doc,
        "A hybrid agentic architecture that couples centralized-training, decentralized-execution "
        "multi-agent reinforcement learning with a formally stated separation shield and "
        "belief-based reasoning for tactical unmanned aerial vehicle deconfliction.",
    )
    numbered_item(
        doc,
        "A confidence functional that combines belief entropy, communication quality, sensing noise, "
        "and predicted consistency, used both for explanations and for human-in-the-loop gating.",
    )
    numbered_item(
        doc,
        "An action-time explanation scheme whose objects are the executed actions after shielding or "
        "override, including causal factors and a local counterfactual, rather than an unconstrained "
        "post-hoc surrogate of a frozen network.",
    )
    numbered_item(
        doc,
        "A human-in-the-loop mechanism with an explicit threshold, display content, and a defined "
        "effect of override on the subsequent agent state.",
    )
    numbered_item(
        doc,
        "A complete experimental protocol (scenarios, justified baselines, metrics, ablations, "
        "statistical plan) and a public kinematic simulator plus metric templates to support "
        "reproduction.",
    )
    numbered_item(
        doc,
        "An explicit non-claim: until a full training campaign and, where applicable, a human-subject "
        "study are executed and reported, no numerical superiority over MAPPO, MADDPG, or rule-based "
        "deconfliction is asserted.",
    )
    P(
        doc,
        "The remainder of the paper is organized as follows. Section 2 reviews related work "
        "thematically. Section 3 states the research gap. Section 4 formulates the problem. "
        "Sections 5 and 6 list objectives, questions, and testable hypotheses. Sections 7–9 specify "
        "methodology, architecture, and ESAM-D. Sections 10–12 define the experimental setup, "
        "baselines, and metrics. Sections 13–15 present result templates, ablation design, and the "
        "statistical plan without fabricated numbers. Sections 16–19 discuss limitations, "
        "implications, conclusions, and future work. Section 20 provides declarations. Section 21 "
        "lists references.",
    )

    # 2 Related work
    doc.add_heading("2. Related Work", level=1)
    P(
        doc,
        "This section organizes prior work by theme rather than by chronology. For each line of "
        "research, the discussion identifies method, typical environment, findings that are "
        "established in the source papers, and limitations relative to the deconfliction problem "
        "studied here. Table 1 summarizes a selected, verified comparison set.",
        first=True,
    )

    doc.add_heading("2.1 Geometric, rule-based, and planning-based deconfliction", level=2)
    P(
        doc,
        "Fiorini and Shiller introduced velocity obstacles as the set of constant velocities that "
        "would lead to collision with a moving obstacle, providing a geometrically transparent "
        "filter for pairwise encounters [4]. van den Berg, Lin, and Manocha formulated reciprocal "
        "velocity obstacles to reduce oscillation in multi-agent navigation [5], and the optimal "
        "reciprocal collision-avoidance construction further constrained feasible velocities under "
        "reciprocity [6]. Khatib’s artificial potential fields remain a computationally cheap "
        "reactive baseline, with the well-known limitation of local minima [3]. Hart, Nilsson, and "
        "Raphael’s A* algorithm and LaValle’s rapidly exploring random trees supply global paths "
        "when a map is available [7, 8]. Fox, Burgard, and Thrun’s dynamic window approach couples "
        "short-horizon search to actuator limits [9].",
    )
    P(
        doc,
        "Yang et al. studied decentralized onboard conflict resolution in low-altitude airspace, "
        "emphasizing in-depth coordination and extension of right-of-way style rules, and later "
        "proposed C3R, a classification-model-based coordination method for online multi-vehicle "
        "conflict resolution [10, 11]. Datasets and environments in these papers are typically "
        "simulation scenarios with scripted or rule-following traffic rather than jointly learning "
        "neighbors. Major findings include improved handling of selected singular geometries and "
        "the feasibility of onboard consensus-like rules. Limitations relative to the present work "
        "are the absence of learned policies under partial observability, the absence of a "
        "belief-calibrated explanation channel, and limited treatment of communication dropouts as "
        "first-class uncertainty. Boronat et al. assessed centralized unmanned aerial vehicle "
        "conflict management in U-space and documented finite lookahead and scaling limits of a "
        "central server [1]. Li et al. examined cooperative conflict detection and resolution in a "
        "sixth-generation-communication-oriented setting [2]. Those studies motivate onboard agency "
        "when the center is delayed or unreachable; they do not specify an explainable multi-agent "
        "learner with a runtime shield.",
    )

    doc.add_heading("2.2 Reinforcement learning for aerial collision avoidance", level=2)
    P(
        doc,
        "Watkins and Dayan’s Q-learning established off-policy value iteration from samples [35]. "
        "Mnih et al. scaled value learning with deep networks [12]. Lillicrap et al., Schulman et al., "
        "and Haarnoja et al. provided the actor-critic and maximum-entropy tools now standard in "
        "continuous control [13–15]. He, Aouf, and Song applied explainable deep reinforcement "
        "learning to unmanned aerial vehicle path planning, using attribution to inspect feature "
        "relevance [29]. Hickling, Aouf, and Spencer studied robust adversarial-attack detection "
        "using explainable deep reinforcement learning for guidance and planning [30]. Çetin, "
        "Barrado, and Pastor examined explainability of deep reinforcement learning with drones in "
        "a digital avionics setting [31]. Typical environments are single-ego simulators with "
        "scripted traffic. Findings support the claim that attribution can highlight spatially "
        "relevant inputs. Limitations include weak multi-agent non-stationarity, no hard runtime "
        "separation shield on the executed command, and explanations that are not required to bind "
        "to a repaired action when the policy sample is unsafe.",
    )

    doc.add_heading("2.3 Multi-agent reinforcement learning", level=2)
    P(
        doc,
        "Bernstein et al. established the computational hardness of decentralized control of Markov "
        "decision processes [36]. Oliehoek and Amato provide the standard concise treatment of "
        "decentralized partially observable Markov decision processes [37]. Lowe et al. introduced "
        "MADDPG, conditioning critics on joint actions [16]. Foerster et al. used a counterfactual "
        "baseline for credit assignment in COMA [17]. Rashid et al. proposed QMIX for monotonic "
        "value factorization [18]. Yu et al. showed that a carefully implemented proximal policy "
        "optimization baseline is surprisingly strong in cooperative games [19]. Zhang et al. "
        "applied hierarchical graph-attention multi-agent reinforcement learning to "
        "safe-separation-and-collision-avoidance coordination of heterogeneous swarms, combining "
        "hierarchy, graph attention, and safety-aware training in simulation [20]. Ali et al. "
        "benchmarked centralized, decentralized, and federated reinforcement learning for swarm "
        "control [21]. Major findings in this cluster are that centralized-training, "
        "decentralized-execution reduces independent-learner non-stationarity, and that graph "
        "structure helps under changing communication topology. Limitations relative to this paper "
        "are that operator-facing action-time explanations, confidence-gated human override, and an "
        "aviation-style kinematic shield bound to the explained action are not jointly specified.",
    )

    doc.add_heading("2.4 Agentic aerial systems", level=2)
    P(
        doc,
        "Sapkota, Roumeliotis, and Karkee survey unmanned aerial vehicles meeting agentic artificial "
        "intelligence, distinguishing reactive automation from systems that perceive, reason, plan, "
        "act, and adapt with goal persistence [22]. In this paper, “agentic” is used in that systems "
        "sense: ESAM-D is not a single feed-forward policy call. It maintains beliefs, projects risk, "
        "queries a policy, applies a shield, verbalizes a trace, and may yield to a human, then "
        "writes the outcome into a replay buffer. That is a stronger claim than training MAPPO. It "
        "is also a weaker claim than large-language-model tool-using agents: no language model is "
        "required at runtime in the specified controller. The survey is not itself a deconfliction "
        "controller; its relevance is definitional and architectural.",
    )

    doc.add_heading("2.5 Explainable artificial intelligence and explainable reinforcement learning", level=2)
    P(
        doc,
        "DARPA’s explainable artificial intelligence program framed the operational need for models "
        "that users can understand [26]. Miller argued that explanations are contrastive and "
        "selected, drawing on social science rather than purely algorithmic attribution [27]. Langer "
        "et al. analyzed stakeholder requirements and warned that explainability must serve "
        "operators, not only researchers [28]. Ribeiro et al. introduced LIME as a local surrogate "
        "[38]. Lundberg and Lee introduced SHAP as a unified additive attribution method [39]. "
        "Wachter, Mittelstadt, and Russell formulated counterfactual explanations in a legal and "
        "automated-decision context [40]. Puiutta and Veith, Heuillet et al., and Bekkemoen surveyed "
        "explainable reinforcement learning and documented a bias toward mimicking complex policies "
        "rather than designing transparent decision pipelines [23–25]. Alabdulkarim et al. generated "
        "experiential explanations as human-interpretable narratives from trajectories [41]. For "
        "multi-agent deconfliction, attribution on raw states is insufficient if the safety-corrected "
        "action differs from the policy sample; explanations must bind to the shielded action.",
    )

    doc.add_heading("2.6 Safe reinforcement learning and shielding", level=2)
    P(
        doc,
        "Altman formulated constrained Markov decision processes [42]. García and Fernández surveyed "
        "safe reinforcement learning, covering reward shaping, constrained optimization, and related "
        "families [43]. Achiam et al. proposed constrained policy optimization to approximately "
        "enforce cost limits during training [44]. Alshiekh et al. introduced shielding as a "
        "specification-based filter on actions [33]. Könighofer et al. developed online shielding "
        "for large state spaces [34]. Major findings are that hard filters can prevent specified "
        "violations relative to the model used by the shield, and that training in the shielded "
        "Markov decision process changes the policy’s effective action set. Limitations for aviation "
        "are that a kinematic predictor is not an airworthiness case, and that published shields "
        "rarely emit operator-facing reasons when they fire.",
    )

    doc.add_heading("2.7 Human-in-the-loop autonomy", level=2)
    P(
        doc,
        "Shared autonomy requires that interventions be selective; flooding the operator destroys "
        "the value of automation. Chen and Chu studied trustworthy multi-vehicle collaboration with "
        "confidence-related and robustness elements in a workshop paper [32]. Relevance to this work "
        "is the use of confidence as a scarce interrupt. The limitation is that that study is not a "
        "shielded multi-agent deconfliction controller with action-time causal traces. Human-subject "
        "workload instruments such as NASA-TLX are specified later as future evaluation tools; they "
        "are not executed in this manuscript.",
    )

    doc.add_heading("2.8 Simulation platforms used as experimental environments", level=2)
    P(
        doc,
        "Shah et al. introduced AirSim as a high-fidelity visual and physical simulation stack for "
        "autonomous vehicles [45]. Terry et al. introduced PettingZoo as a multi-agent application "
        "programming interface analogous to Gym [46]. These platforms are treated here as optional "
        "evaluation environments, not as competing algorithms. Their limitation is that platform "
        "availability does not substitute for a specified safety–explainability–intervention loop.",
    )

    add_table(
        doc,
        [
            "Reference",
            "Year",
            "Method",
            "Dataset / environment",
            "Major finding",
            "Limitation",
            "Research gap vs. this work",
        ],
        [
            [
                "Fiorini and Shiller [4]",
                "1998",
                "Velocity obstacles",
                "Dynamic motion-planning simulation",
                "Constant-velocity colliding commands identified geometrically",
                "Ballistic assumption; no learning",
                "No partial-observability MARL, shield+XAI+HITL stack",
            ],
            [
                "van den Berg et al. [6]",
                "2011",
                "ORCA",
                "Multi-agent navigation simulation",
                "Reciprocal n-body avoidance without oscillation under assumptions",
                "Reciprocity; limited uncertainty learning",
                "No belief-calibrated explanations or HITL gate",
            ],
            [
                "Lowe et al. [16]",
                "2017",
                "MADDPG",
                "Mixed cooperative-competitive particle environments",
                "Centralized critics stabilize multi-agent actor-critic learning",
                "Not aviation-shielded or operator-explained",
                "No tactical UAV shield bound to explanations",
            ],
            [
                "Rashid et al. [18]",
                "2018",
                "QMIX",
                "StarCraft-style micromanagement",
                "Monotonic mixing of agent values",
                "Not UAV deconfliction",
                "No separation shield or HITL",
            ],
            [
                "Foerster et al. [17]",
                "2018",
                "COMA",
                "Cooperative MARL benchmarks",
                "Counterfactual baseline improves credit assignment",
                "Counterfactuals for credit, not operator XAI",
                "No aviation encounter geometry",
            ],
            [
                "Alshiekh et al. [33]",
                "2018",
                "Shielded RL",
                "Grid/safety-specification domains",
                "Specification filters unsafe actions at runtime",
                "Not multi-UAV airspace",
                "No action-time causal traces for UAV operators",
            ],
            [
                "He et al. [29]",
                "2021",
                "Explainable DRL path planning",
                "UAV planning simulation",
                "Attribution highlights relevant spatial features",
                "Single-agent; scripted traffic",
                "No cooperative MARL deconfliction shield",
            ],
            [
                "Hickling et al. [30]",
                "2023",
                "XRL + adversarial detection",
                "UAV guidance simulation",
                "Explanations support anomaly detection",
                "Not cooperative MARL deconfliction",
                "No HITL confidence gate on shielded actions",
            ],
            [
                "Çetin et al. [31]",
                "2023",
                "DRL explainability study",
                "Drone DRL / DASC setting",
                "Explores operator-facing explainability of DRL",
                "Not shielded MARL",
                "No multi-agent shield+explanation binding",
            ],
            [
                "Boronat et al. [1]",
                "2023",
                "Central U-space conflict management",
                "U-space simulation assessment",
                "Central servers have finite lookahead and scaling limits",
                "Limited onboard agency when links fail",
                "No onboard explainable MARL controller",
            ],
            [
                "Yang et al. [10]",
                "2024",
                "Decentralized rule coordination",
                "Low-altitude UAV simulation",
                "Onboard coordination handles selected conflict classes",
                "Hand-designed rules; limited learning",
                "No learned policy under Dec-POMDP uncertainty",
            ],
            [
                "Chen and Chu [32]",
                "2025",
                "Trustworthy multi-UAV collaboration",
                "Multi-UAV collaboration setting",
                "Confidence and robustness elements for team decisions",
                "Not MARL+shield deconfliction",
                "No separation shield bound to ESAM-D traces",
            ],
            [
                "Yang et al. [11]",
                "2025",
                "C3R classification + coordination",
                "Multi-UAV online conflict simulation",
                "Classification-based coordination for online resolution",
                "No learned MARL / XAI loop",
                "No belief-gated HITL",
            ],
            [
                "Alabdulkarim et al. [41]",
                "2025",
                "Experiential RL explanations",
                "RL trajectory explanation studies",
                "Narrative explanations from experience",
                "Not UAV MARL",
                "No tactical airspace shield",
            ],
            [
                "Ali et al. [21]",
                "2026",
                "Centralized/decentralized/federated RL benchmark",
                "UAV swarm control simulation",
                "Compares organizational RL strategies for swarms",
                "Benchmarking; not XAI/HITL",
                "No action-time causal HITL stack",
            ],
            [
                "Zhang et al. [20]",
                "2026",
                "Hierarchical graph-attention MARL",
                "Heterogeneous swarm separation simulation",
                "Hierarchy and graph attention aid safe-separation coordination",
                "No action-time causal HITL stack as specified here",
                "No operator explanations bound to a kinematic shield",
            ],
            [
                "This work",
                "—",
                "X-AgentDeconflict / ESAM-D",
                "Kinematic Dec-POMDP template; optional AirSim/ROS",
                "Integrated MARL + shield + belief + XAI + HITL protocol",
                "Full MARL numbers not yet reported",
                "Empirical bake-off remains [TO BE PROVIDED]",
            ],
        ],
        "Table 1. Literature comparison for tactical UAV deconfliction, MARL, shielding, and explainability.",
        col_widths=[1.05, 0.45, 1.05, 1.05, 1.15, 1.05, 1.15],
    )

    # 3 Research gap
    doc.add_heading("3. Research Gap", level=1)
    P(
        doc,
        "The literature in Section 2 is technically mature in pieces and incomplete as a system. "
        "The gaps below are stated as absences in published controllers and evaluation designs, not "
        "as rhetorical claims of uniqueness for their own sake.",
    )
    doc.add_heading("3.1 Methodological limitations", level=2)
    P(
        doc,
        "Geometric and rule-based methods assume reciprocity, slowly varying maps, or scripted "
        "neighbors [3–11]. Multi-agent reinforcement learning methods assume that reward-shaped "
        "safety is an adequate proxy for operational constraints [16–21]. Explainability methods "
        "often assume that explaining the policy network is equivalent to explaining the executed "
        "command [23–31, 38–41]. Human-in-the-loop methods often assume that the operator is queried "
        "on a schedule rather than when epistemic confidence is low [32]. No reviewed method jointly "
        "rejects those four assumptions.",
    )
    doc.add_heading("3.2 Algorithmic limitations", level=2)
    P(
        doc,
        "Independent deep Q-learning and independent proximal policy optimization are poorly matched "
        "to simultaneous learning among neighbors [12, 14, 35]. Centralized-training methods improve "
        "credit assignment but do not encode hard pairwise separation [16–19]. Constrained policy "
        "optimization encodes expected costs, not a per-step kinematic predicate [44]. Shields encode "
        "predicates, not aviation-specific time-to-collision structure and explanation schemas "
        "[33, 34].",
    )
    doc.add_heading("3.3 Scalability, accuracy, and real-time capability", level=2)
    P(
        doc,
        "Naive neighbor search is quadratic in fleet size. Central U-space servers scale in a "
        "different way but introduce communications delay [1]. Attribution methods such as Kernel "
        "SHAP can exceed a tactical decision budget if used as the only explainer [39]. The gap is a "
        "stack whose dominant inference cost is linear in neighbors and discrete actions for the "
        "shield and the intrinsic explanation, with optional SHAP as a non-blocking supplement.",
    )
    doc.add_heading("3.4 Explainability, robustness, safety, and generalization", level=2)
    P(
        doc,
        "Post-hoc explainers can disagree with a shield that later repairs the action. Robustness "
        "under packet loss and sensor noise is often reported as a separate experiment rather than "
        "as an input to a confidence score that changes the control mode. Safety is frequently a "
        "penalty, not a filter. Generalization from particle environments [16] or micromanagement "
        "maps [18] to three-dimensional well-clear geometry is not automatic.",
    )
    doc.add_heading("3.5 Dataset and experimental limitations", level=2)
    P(
        doc,
        "There is no widely accepted public benchmark that jointly scores collision rate, "
        "explanation faithfulness to shielded actions, intervention load, and communication "
        "impairment for tactical unmanned deconfliction. AirSim and PettingZoo provide substrates "
        "[45, 46], not that joint score. This paper therefore contributes a protocol and a kinematic "
        "generator rather than a claimed leaderboard.",
    )
    P(
        doc,
        "How the proposed research addresses the gaps. X-AgentDeconflict places perception, belief, "
        "policy, shield, explanation, and human-in-the-loop gating on one action path. ESAM-D binds "
        "explanations to executed actions, uses confidence both as an explanation attribute and as an "
        "interrupt, and trains, by protocol, in the shielded decision process. The kinematic "
        "implementation makes those interfaces executable. The remaining empirical gap—whether the "
        "stack improves safety and efficiency with acceptable latency—is left as a campaign to be "
        "filled in Tables 4–8 rather than as a fabricated result.",
    )

    # 4 Problem
    doc.add_heading("4. Problem Statement", level=1)
    P(
        doc,
        "Informal problem. How can autonomous unmanned aerial vehicle agents make safe, efficient, "
        "coordinated, and explainable tactical deconfliction decisions in a dynamic, partially "
        "observable, communication-imperfect multi-agent airspace, while admitting meaningful human "
        "intervention when decision confidence is low?",
    )
    P(
        doc,
        "System and environment. Let I = {1, …, n} be the set of vehicles. Time is discrete with step "
        "Δt. The physical state of agent i includes position p_i ∈ ℝ³, speed, heading, and a goal "
        "waypoint g_i. The environment state additionally contains obstacles and a process-noise "
        "term representing unmodeled wind. Communication is a time-varying unit-disk graph of radius "
        "R_c with independent packet loss probability p_loss. Positions and velocities are observed "
        "with additive noise.",
    )
    P(
        doc,
        "Input. Each agent i receives a local history H_i of observations o_i, previous actions, "
        "explanations, confidence values, intervention flags, and shield indicators.",
    )
    P(
        doc,
        "Decision variables. At each step the controller selects a maneuver a_i from a discrete "
        "action set A_i (hold, accelerate, decelerate, yaw left/right, climb, descend, and selected "
        "composites) or, in a continuous variant, increments (Δv, Δψ). Auxiliary decision variables "
        "are the explanation object E_i, confidence C_i ∈ [0, 1], and intervention request I_i ∈ {0, 1}.",
    )
    P(
        doc,
        "Constraints. Predicted pairwise distances must satisfy d_ij(t) ≥ d_min whenever the shield "
        "model is valid. Speed and climb limits apply. An optional geofence may restrict position. "
        "Computation per Δt is bounded by an embedded-class budget. Explanation length and "
        "communication payload are bounded. Existing limitations of controllers that ignore these "
        "constraints are: unconstrained neural actions can violate d_min; purely geometric actions "
        "can deadlock; unconstrained explanations can miss the decision deadline.",
    )
    P(
        doc,
        "Optimization objectives. In the cooperative decentralized partially observable Markov "
        "decision process, agents maximize expected discounted return of a weighted reward that "
        "encodes safety, conflict resolution, efficiency, residual risk, and explanation cost. "
        "Safety is lexicographically prior in the shield: infeasible policy samples are not executed.",
    )
    P(
        doc,
        "Expected output. A decentralized controller Γ_i maps H_i to (a_i, E_i, C_i, I_i) such that "
        "(i) the shield logs and repairs predicted separation violations, (ii) agents progress toward "
        "goals when safety allows, (iii) explanations are functions of the same features that "
        "influenced the executed action and are produced within latency budget T_xai, and (iv) "
        "I_i = 1 if and only if C_i < τ_h (or an equivalent calibrated rule), with an operator "
        "command replacing a_i when issued.",
    )
    eq(doc, "Γ_i : H_i ↦ (a_i, E_i, C_i, I_i)", "1")
    P(
        doc,
        "Assumptions. (A1) Discrete time. (A2) Kinematic or simplified dynamic prediction inside the "
        "shield over a short horizon H. (A3) Independent packet loss within range R_c. (A4) Additive "
        "sensing noise. (A5) Training may use a centralized critic; execution uses o_i only. "
        "(A6) The human, when modeled, has finite delay T_h and may be simulated by a privileged "
        "heuristic until a user study is approved. (A7) No wind-field identification unless added as "
        "disturbance. These assumptions delimit the claim: runtime assurance is relative to the "
        "predictor, not an unbounded proof of the physical aircraft.",
        first=True,
    )

    # 5 Objectives
    doc.add_heading("5. Research Objectives", level=1)
    P(
        doc,
        "Each objective is measurable against an artifact (specification, algorithm, log schema, or "
        "experiment) and maps onto the protocol in Sections 10–15.",
        first=True,
    )
    numbered_item(
        doc,
        "O1. Specify an agentic layered architecture (perception, belief, multi-agent policy, shield, "
        "explainability, human-in-the-loop, execution) with explicit interfaces and logged fields.",
    )
    numbered_item(
        doc,
        "O2. Instantiate centralized-training, decentralized-execution learning (MAPPO as primary "
        "learner; MADDPG and independent proximal policy optimization as alternatives) on the "
        "tactical deconfliction decentralized partially observable Markov decision process.",
    )
    numbered_item(
        doc,
        "O3. Define and implement action belief B_i and confidence C_i under sensor noise and "
        "packet loss, with all terms appearing in the audit log.",
    )
    numbered_item(
        doc,
        "O4. Enforce a runtime separation shield σ with logged repairs and a defined residual-risk "
        "behavior when the feasible set is empty.",
    )
    numbered_item(
        doc,
        "O5. Generate action-time causal and counterfactual explanations bound to σ(a_i), with "
        "latency, completeness, consistency, and faithfulness metrics defined in Section 12.",
    )
    numbered_item(
        doc,
        "O6. Gate operator alerts with threshold τ_h and define override semantics, including timeout "
        "defaults to the shielded action.",
    )
    numbered_item(
        doc,
        "O7. Provide a reproducible evaluation protocol and open kinematic implementation; execute "
        "the full statistical campaign as a subsequent study whose cells remain [TO BE PROVIDED] here.",
    )
    numbered_item(
        doc,
        "O8. Document threats to validity and certification non-claims so that later flight tests "
        "are not over-interpreted as airworthiness arguments.",
    )

    # 6 RQ and hypotheses
    doc.add_heading("6. Research Questions and Hypotheses", level=1)
    P(
        doc,
        "Research questions are stated first. Where a question is quantitative, a null hypothesis "
        "and an alternative hypothesis are paired so that a multi-seed campaign can reject or fail "
        "to reject the null without changing the question after seeing the data. Primary contrasts "
        "and scenarios should be pre-registered before training seeds are examined.",
    )
    mixed(
        doc,
        [
            ("RQ1. ", True, False),
            (
                "Does agentic multi-agent reinforcement learning with a shield improve conflict "
                "resolution in dynamic multi-vehicle scenes relative to independent learners and to "
                "rule-based or optimal-reciprocal-collision-avoidance baselines?",
                False,
                False,
            ),
        ],
    )
    mixed(
        doc,
        [
            ("H0,1. ", True, False),
            (
                "On scenario S7 (star / multi-conflict), mean collisions per episode of ESAM-D equal "
                "those of MAPPO without a shield and those of the rule-based baseline.",
                False,
                False,
            ),
        ],
        first=True,
    )
    mixed(
        doc,
        [
            ("H1,1. ", True, False),
            (
                "Mean collisions per episode of ESAM-D are lower than both comparators on S7.",
                False,
                False,
            ),
        ],
        first=True,
    )
    mixed(
        doc,
        [
            ("RQ2. ", True, False),
            (
                "Does belief and confidence modeling improve robustness under noise and packet loss "
                "relative to the same policy without C_i?",
                False,
                False,
            ),
        ],
    )
    mixed(
        doc,
        [
            ("H0,2. ", True, False),
            (
                "Under scenarios S5–S6, mean minimum separation of the full stack equals that of the "
                "ablation without C_i.",
                False,
                False,
            ),
        ],
        first=True,
    )
    mixed(
        doc,
        [
            ("H1,2. ", True, False),
            (
                "Mean minimum separation is higher, or collision rate is lower, with C_i enabled.",
                False,
                False,
            ),
        ],
        first=True,
    )
    mixed(
        doc,
        [
            ("RQ3. ", True, False),
            (
                "Can action-time explanations be generated within real-time budgets and remain "
                "faithful to shielded actions?",
                False,
                False,
            ),
        ],
    )
    mixed(
        doc,
        [
            ("H0,3. ", True, False),
            (
                "Median explanation latency exceeds T_xai, or faithfulness (neighbor-ablation "
                "agreement with stated causes) is no better than a chance baseline.",
                False,
                False,
            ),
        ],
        first=True,
    )
    mixed(
        doc,
        [
            ("H1,3. ", True, False),
            (
                "Median explanation latency is at most T_xai and faithfulness exceeds the chance "
                "baseline.",
                False,
                False,
            ),
        ],
        first=True,
    )
    mixed(
        doc,
        [
            ("RQ4. ", True, False),
            (
                "How does the full stack compare with MAPPO or MADDPG without explainability or "
                "shield (ablations A1, A2, A6)?",
                False,
                False,
            ),
        ],
    )
    mixed(
        doc,
        [
            ("H0,4. ", True, False),
            (
                "Safety and success metrics of A0 equal those of A2 and A6 on the pre-registered "
                "primary scenario.",
                False,
                False,
            ),
        ],
        first=True,
    )
    mixed(
        doc,
        [
            ("H1,4. ", True, False),
            (
                "A0 improves the pre-registered primary safety metric relative to A2 and A6, with "
                "success not collapsing below a pre-specified floor.",
                False,
                False,
            ),
        ],
        first=True,
    )
    mixed(
        doc,
        [
            ("RQ5. ", True, False),
            (
                "How does human-in-the-loop gating at C_i < τ_h change safety, extra path length, "
                "and operator load (simulated or human)?",
                False,
                False,
            ),
        ],
    )
    mixed(
        doc,
        [
            ("H0,5. ", True, False),
            (
                "Intervention-enabled ESAM-D equals A5 (no human-in-the-loop) on collisions and "
                "alerts per minute.",
                False,
                False,
            ),
        ],
        first=True,
    )
    mixed(
        doc,
        [
            ("H1,5. ", True, False),
            (
                "Gating reduces collisions and/or changes alert rate in the direction predicted by "
                "the calibration of τ_h.",
                False,
                False,
            ),
        ],
        first=True,
    )
    mixed(
        doc,
        [
            ("RQ6. ", True, False),
            (
                "How do explanation completeness and consistency trade off against compute?",
                False,
                False,
            ),
        ],
    )
    mixed(
        doc,
        [
            ("H0,6. ", True, False),
            (
                "Adding optional SHAP on actor logits does not increase latency and does not change "
                "completeness relative to the intrinsic explainer alone.",
                False,
                False,
            ),
        ],
        first=True,
    )
    mixed(
        doc,
        [
            ("H1,6. ", True, False),
            (
                "Optional SHAP increases latency; completeness of shield-fire mentions is already "
                "carried by the intrinsic explainer.",
                False,
                False,
            ),
        ],
        first=True,
    )
    P(
        doc,
        "Status. None of H0,1–H0,6 is tested in this manuscript. p-values, effect sizes, and "
        "confidence intervals remain [TO BE PROVIDED].",
        first=True,
    )

    # 7 Methodology
    doc.add_heading("7. Proposed Methodology", level=1)
    P(
        doc,
        "The methodology is a closed research framework: formalize a decentralized partially "
        "observable Markov decision process; implement a layered controller; train with "
        "centralized-training, decentralized-execution; evaluate with a pre-registered protocol; "
        "and refuse to report numbers that have not been produced by that protocol. Large language "
        "models were used to assist with drafting and code scaffolding; bibliographic records were "
        "checked against publisher metadata for the cited works; the author remains accountable for "
        "the mathematics and for the absence of fabricated results [journal requirement on "
        "generative tools].",
    )
    doc.add_heading("7.1 Overall research framework", level=2)
    P(
        doc,
        "Stage 1 specifies the encounter model and logging schema. Stage 2 implements perception "
        "features, belief, shield, explainer, and human-in-the-loop hooks on a kinematic testbed. "
        "Stage 3 trains MAPPO (primary) and selected ablations. Stage 4 evaluates scenarios S1–S8 "
        "against baselines B1–B10. Stage 5 runs statistics and sensitivity. This paper completes "
        "Stages 1–2 and the specification of Stages 3–5. Stage 3–5 numerical outputs are [TO BE PROVIDED].",
    )
    placeholder_box(
        doc,
        "Research framework",
        "A left-to-right flowchart with five stages: problem formalization; kinematic controller "
        "implementation; CTDE training; multi-scenario evaluation; statistical reporting. Feedback "
        "arrows from evaluation to shield parameters and to τ_h calibration. A red box labeled "
        "“no fabricated metrics” sits under Stages 4–5.",
    )
    caption_fig(doc, "Figure 1. Research framework for X-AgentDeconflict (schematic specification).")

    doc.add_heading("7.2 Input/output flow and preprocessing", level=2)
    P(
        doc,
        "Raw inputs are noisy pose, velocity, neighbor messages, and link flags. Preprocessing "
        "clips speeds to [0, v_max], converts neighbor lists to a padded tensor of fixed width m, "
        "computes range, bearing, relative velocity, time-to-collision, and well-clear residual "
        "d_ij − d_min, and estimates p_loss by an exponential moving average of dropped heartbeats. "
        "There is no image backbone in the reference controller; camera features, if added later, "
        "must be named as an extension. Feature extraction is therefore geometric and kinematic, "
        "not learned convolutional.",
    )
    doc.add_heading("7.3 Model design: Dec-POMDP, risk, reward, belief, shield", level=2)
    P(
        doc,
        "The cooperative problem is a decentralized partially observable Markov decision process "
        "[36, 37]",
    )
    eq(doc, "M = ⟨ I, S, {A_i}, T, {R_i}, {Ω_i}, O, γ ⟩", "2")
    P(
        doc,
        "S is the joint physical state; A_i is agent i’s action set; T(s′ | s, a) is the transition "
        "kernel including noise; Ω_i are observations; O is the observation kernel; γ ∈ (0, 1) is "
        "the discount. The local state and observation are",
        first=True,
    )
    eq(doc, "s_i = [x_i, y_i, z_i, v_i, θ_i, φ_i, ψ_i, g_i],    s = (s_1, …, s_n, s_env)", "3")
    eq(doc, "o_i = [s_i^{noisy}, N_i, C_i^{comm}, U_i]", "4")
    P(
        doc,
        "N_i is the padded neighbor tensor, C_i^{comm} are link flags, and U_i summarizes uncertainty "
        "(noise standard deviation and packet-loss estimate). For pair (i, j),",
        first=True,
    )
    eq(
        doc,
        "d_ij = ∥p_i − p_j∥,    TTC_ij = −⟨p_j − p_i, v_j − v_i⟩ / ∥v_j − v_i∥²   if closing, else +∞",
        "5",
    )
    eq(
        doc,
        "ρ_ij = exp(−d_ij / d_near) + 1[TTC_ij < T_h] · (T_h − TTC_ij) / T_h",
        "6",
    )
    P(
        doc,
        "The scalar reward is a weighted sum, with weights treated as hyperparameters rather than "
        "data-derived claims:",
        first=True,
    )
    eq(
        doc,
        "R_i = w_s R_i^s + w_c R_i^c + w_e R_i^e + w_r R_i^r + w_x R_i^x",
        "7",
    )
    P(
        doc,
        "R^s penalizes d_ij < d_min and near-misses; R^c rewards reduction in the number of pairs "
        "with TTC < T_h; R^e is goal progress minus path-length and energy proxies; R^r penalizes "
        "predicted ρ_ij; R^x is a small penalty on explanation length or shield-churn. Let ℓ_i(a) be "
        "actor logits or heuristic utilities. Belief and confidence are",
        first=True,
    )
    eq(doc, "B_i(a | o_i) = softmax(ℓ_i / τ)", "8")
    eq(
        doc,
        "C_i = clip_[0,1]( α_1 (1 − H(B_i)/log|A|) + α_2 (1 − p̂_loss) + α_3 / (1 + σ_pos) + α_4 ξ_i )",
        "9",
    )
    P(
        doc,
        "H is Shannon entropy and ξ_i measures agreement between predicted next separation under a "
        "and a short ensemble of noisy rollouts. Let Safe_i(o_i) = { a ∈ A_i : d̂_ij(τ; a) ≥ d_min "
        "for all neighbors j and all τ ≤ H Δt }. The shield is",
        first=True,
    )
    eq(
        doc,
        "σ_i(a, o_i) = a if a ∈ Safe_i(o_i); else argmax_{a′ ∈ Safe_i} d̂_min(a′) (or a reserved conservative action if Safe is empty)",
        "10",
    )
    eq(doc, "I_i = 1[C_i < τ_h]", "11")
    P(
        doc,
        "Empty Safe is a residual-risk event: log, climb or stop if modeled, and raise I_i = 1.",
        first=True,
    )

    doc.add_heading("7.4 Training procedure", level=2)
    P(
        doc,
        "Roll out decentralized actors with the shield on, so that the policy learns in the shielded "
        "Markov decision process, consistent with the shielding literature [33]. Update MAPPO-style "
        "clipped surrogates with a centralized critic V_φ(s) or a counterfactual critic [17, 19]. "
        "Optionally add a constrained-policy-optimization-like cost on empirical violation rate [44] "
        "as a soft complement to σ. Transitions stored in the buffer include (o, a, r, o′, E, C, I, "
        "1_shield) so that explanations and interventions remain auditable and, if desired, "
        "imitation terms can be added for human overrides. Independent learners and MADDPG are "
        "trained with the same environment wrappers for fair comparison, not because they are "
        "hypothesized to win.",
    )
    doc.add_heading("7.5 Decision-making, optimization, and evaluation procedures", level=2)
    P(
        doc,
        "Decision-making at runtime is sequential: detect, believe, sample or argmax, shield, "
        "explain, maybe query the human, execute. There is no second optimization loop online except "
        "the discrete argmax inside σ. Offline optimization is the MARL update plus optional "
        "calibration of {α_k} and τ_h on a held-out seed group. Evaluation follows Section 10: "
        "fixed scenario generators, frozen policies, identical seeds across methods, and the metrics "
        "of Section 12. Smoke tests in the accompanying kinematic code are explicitly excluded from "
        "scientific tables.",
    )

    # 8 Architecture
    doc.add_heading("8. Proposed System Architecture", level=1)
    P(
        doc,
        "Figure 2 shows the implemented schematic of X-AgentDeconflict. The architecture is layered "
        "so that each layer has a typed interface and a log record. Layers may be ablated without "
        "rewriting the environment.",
    )
    add_picture_if_exists(doc, FIG / "fig02_architecture.png", 6.3)
    caption_fig(
        doc,
        "Figure 2. Overall X-AgentDeconflict architecture. Information flows from the environment "
        "through perception, belief, agentic multi-agent proposal, runtime shielding, explainability "
        "and optional human intervention, then execution and learning feedback.",
    )
    doc.add_heading("8.1 Input layer", level=2)
    P(
        doc,
        "The input layer is the environment interface: three-dimensional pose and velocity, static "
        "and dynamic obstacles, wind as process noise, and the communication graph. Ground-truth s "
        "is available only to the training critic and to evaluation oracles, never to decentralized "
        "actors at execution.",
    )
    doc.add_heading("8.2 Processing layer", level=2)
    P(
        doc,
        "The processing (perception) layer estimates (x, y, z, v, ψ) and optionally attitude, "
        "detects neighbors inside sensing range, and computes pairwise risk features listed in "
        "Section 7.2. This layer is deterministic given o_i and does not sample actions.",
    )
    doc.add_heading("8.3 Artificial intelligence / machine learning layer", level=2)
    P(
        doc,
        "The learning layer contains local actors π_θi(a | o_i) and, during training, a centralized "
        "critic. Reasoning ranks threats by TTC and ρ_ij. Planning performs a short-horizon kinematic "
        "rollout of candidate maneuvers. Action selection samples or takes argmax of the actor. This "
        "is the only stochastic learned component at inference when sampling is enabled.",
    )
    doc.add_heading("8.4 Decision-making layer", level=2)
    P(
        doc,
        "The decision-making layer commits to a_raw from the actor and then to a from the shield, "
        "possibly replaced by a human. Commitment is atomic per Δt: one executed command, one "
        "explanation, one confidence, one intervention flag.",
    )
    doc.add_heading("8.5 Safety / control layer", level=2)
    P(
        doc,
        "For each candidate a, the layer predicts d̂_ij(τ) for τ ≤ H Δt. If the minimum predicted "
        "distance is below d_min, a is marked unsafe. The shield returns a feasible a_safe (nearest "
        "safe action or a conservative climb/turn). This is runtime assurance relative to an explicit "
        "kinematic model, not a substitute for constrained training [44], which may still be used "
        "during learning.",
    )
    doc.add_heading("8.6 Explanation layer", level=2)
    P(
        doc,
        "The explanation layer builds a trace: selected maneuver; top-k causal features (closing "
        "vehicle identity, TTC, shield fire); confidence; one counterfactual of the form “if vehicle "
        "j were not closing, hold would remain feasible.” Optional Kernel SHAP on actor logits is "
        "allowed when compute remains [39], but is not required for the intrinsic schema.",
    )
    doc.add_heading("8.7 Output layer", level=2)
    P(
        doc,
        "The output layer applies a_i to the inner-loop velocity command, receives r_i, and stores "
        "the audit tuple. Operator displays, when I_i = 1, are part of the output contract.",
    )
    P(
        doc,
        "Architecture-diagram conversion notes. A professional redraw of Figure 2 should keep eight "
        "horizontal layers, left-to-right arrows for the forward path, a downward arrow from the "
        "critic labeled “training only,” and a dashed box around shield plus explainer labeled "
        "“binds E_i to σ(a).” Colors should remain print-safe (no decorative gradients).",
        first=True,
    )

    add_picture_if_exists(doc, FIG / "fig04_pipeline.png", 6.3)
    caption_fig(
        doc,
        "Figure 3. ESAM-D inference pipeline: observe, form beliefs, sample a policy action, apply "
        "the safety shield, generate an explanation, optionally query a human, then execute.",
    )

    # 9 Algorithm
    doc.add_heading("9. Proposed Algorithm", level=1)
    P(
        doc,
        "Algorithm name. Explainable Safety-Aware Agentic Multi-Agent Reinforcement Learning "
        "Deconfliction (ESAM-D).",
        first=True,
    )
    P(
        doc,
        "Inputs (inference). Local observation o_i; policy π_θi; shield σ_i; threshold τ_h; "
        "uncertainty summary U_i.",
        first=True,
    )
    P(
        doc,
        "Outputs. Executed action a; explanation E_i; confidence C_i; intervention flag I_i; "
        "updated buffers.",
        first=True,
    )
    P(
        doc,
        "Initialization (episode). Reset kinematics, goals, communication graph, moving-average "
        "p̂_loss, and empty audit list. Load frozen θ_i at evaluation time.",
        first=True,
    )
    P(
        doc,
        "Publication-quality pseudocode for one inference step is given below. Decision rules are "
        "explicit in lines 5–9. Termination of an episode occurs when all goals are reached, a "
        "collision is declared, or the horizon T_ep is exhausted. Training termination occurs after "
        "a pre-specified environment-step budget, not after peeking at test seeds.",
        first=True,
    )

    pseudo = """Algorithm ESAM-D (inference step for agent i)
Require: o_i, π_θi, σ_i, τ_h
 1: Detect neighbors; compute risk features (range, bearing, TTC, ρ)
 2: B_i ← softmax(ℓ_i(o_i))
 3: C_i ← f(B_i, U_i)                          // Eq. (9)
 4: a_raw ∼ π_θi(· | o_i)                      // or argmax
 5: a ← σ_i(a_raw, o_i)                        // Eq. (10)
 6: E_i ← Explain(o_i, a_raw, a, B_i, C_i)
 7: if C_i < τ_h then
 8:     I_i ← 1; display (a, E_i, C_i); a ← operator command or timeout default
 9: else
10:     I_i ← 0
11: end if
12: Execute a; observe r_i, o_i′
13: Append (o_i, a, r_i, o_i′, E_i, C_i, I_i, 1[a ≠ a_raw]) to buffers
14: return a, E_i, C_i, I_i"""
    pre = doc.add_paragraph()
    pre.paragraph_format.first_line_indent = Cm(0)
    pre.paragraph_format.left_indent = Cm(0.5)
    pre.paragraph_format.space_before = Pt(8)
    pre.paragraph_format.space_after = Pt(8)
    run = pre.add_run(pseudo)
    set_run_font(run, name="Courier New", size=9)

    P(
        doc,
        "Computational complexity (inference). Let n be the number of agents, k = |A|, H the shield "
        "horizon, m the neighbor cap, and P the actor parameter count. Neighbor listing is O(n²) "
        "naive or O(n log n) with a spatial hash. Per agent, shield evaluation is O(k m H). "
        "Explanation is O(m + k). The actor forward pass is O(P). The dominant term in dense traffic "
        "is O(n² + n k m H + n P). Space complexity is O(P) parameters, O(B · dim o) for the "
        "on-policy buffer of size B, and O(n) per-step audit records.",
        first=True,
    )
    P(
        doc,
        "A reference kinematic implementation of inference (heuristic actor stand-in, shield, "
        "explanations, human-in-the-loop flag) is provided in the experiments directory of the "
        "accompanying repository. That stand-in is not a trained MAPPO policy and must not be quoted "
        "as a learned-performance result.",
    )

    add_picture_if_exists(doc, FIG / "fig08_hitl.png", 5.8)
    caption_fig(
        doc,
        "Figure 4. Confidence-guided human-in-the-loop gate. Intervention is requested when "
        "C_i < τ_h; the operator sees action, threats, confidence, and a counterfactual.",
    )

    doc.add_heading("9.1 Explainability schema and faithfulness", level=2)
    P(
        doc,
        "For each executed decision the module emits a fixed schema: Decision (maneuver name); "
        "Reason (identity of the minimizing pair, TTC, whether the shield fired, top action-probability "
        "gap); Confidence (C_i); Counterfactual (feature change that would have kept a_raw feasible). "
        "Faithfulness is defined as agreement between stated causes and (i) shield predicates and "
        "(ii) finite differences of ℓ_i under ablation of the cited neighbor. Completeness is the "
        "fraction of shield-fire events that mention the offending pair. Consistency requires that "
        "identical o_i yield similar E_i under a stated distance on the schema. Latency is wall-clock "
        "time of Explain(·).",
    )

    # 10 Experimental setup
    doc.add_heading("10. Experimental Setup", level=1)
    P(
        doc,
        "This section is written for reproducibility. Values in Table 2 are the reference kinematic "
        "configuration, not an optimized operating point. Hardware identifiers of the machine that "
        "will run the full campaign remain [TO BE PROVIDED].",
    )
    doc.add_heading("10.1 Hardware, software, and environments", level=2)
    bullet(doc, "Hardware: [TO BE PROVIDED: CPU model, GPU model, RAM, storage].")
    bullet(doc, "Operating system: [TO BE PROVIDED].")
    bullet(doc, "Programming language: Python 3.10 or newer.")
    bullet(doc, "Core libraries: NumPy; matplotlib for schematics; optional PyTorch for learners.")
    bullet(doc, "Multi-agent application programming interface: Gymnasium / PettingZoo wrappers [46].")
    bullet(doc, "Optional high-fidelity stack: AirSim [45]; ROS/ROS 2 with MAVLink bridging.")
    bullet(doc, "Optional packet-level impairments: NS-3 [TO BE PROVIDED if used].")
    bullet(doc, "Version pins: see experiments/requirements.txt in the accompanying repository.")
    P(
        doc,
        "Simulation environment (reference). A kinematic three-dimensional multi-vehicle testbed "
        "with discrete-time double-integrator or constant-velocity prediction for shielding, world "
        "box 200 × 200 × 80 m, and unit-disk communication. High-fidelity AirSim/ROS closed-loop "
        "flights are specified but not executed in this manuscript.",
        first=True,
    )
    doc.add_heading("10.2 Dataset and scenarios", level=2)
    P(
        doc,
        "There is no external labeled dataset. Encounters are generated procedurally. Scenario "
        "family: (S1) two-vehicle head-on; (S2) four-vehicle random crossing; (S3) high density "
        "(n ≥ 8); (S4) dynamic obstacles; (S5) p_loss > 0; (S6) sensor noise; (S7) star / "
        "multi-conflict; (S8) human-in-the-loop enabled with τ_h. Scenario seeds, start poses, and "
        "goal sets for the campaign are [TO BE PROVIDED as a frozen generator file].",
    )
    add_table(
        doc,
        ["Parameter", "Reference value", "Status"],
        [
            ["Δt", "0.1 s", "specified"],
            ["Episode horizon", "400 steps", "specified"],
            ["World box", "200 × 200 × 80 m", "specified"],
            ["d_min, d_near", "8 m, 16 m", "specified"],
            ["T_h (TTC horizon)", "8 s", "specified"],
            ["v_max, climb limit", "12 m/s, 4 m/s", "specified"],
            ["R_c", "60 m", "specified"],
            ["τ_h", "0.55 (to be calibrated)", "provisional"],
            ["Intended evaluation seeds", "10 independent seeds", "protocol"],
            ["Episodes per method × scenario × seed", "50 (suggested)", "protocol"],
            ["MAPPO clip ε, GAE λ, γ", "0.2, 0.95, 0.99 (starting point from [19])", "intended, not tuned here"],
            ["Actor/critic MLP width", "128–128 (example)", "intended"],
            ["Adam learning rate", "1×10⁻⁴ to 5×10⁻⁴", "intended"],
            ["CUDA / GPU hours", "[TO BE PROVIDED]", "missing"],
        ],
        "Table 2. Parameter configuration for the reference kinematic protocol.",
    )
    add_table(
        doc,
        ["Item", "Description"],
        [
            ["Data type", "Procedural kinematic encounters; no public labeled corpus"],
            ["Train / test split", "[TO BE PROVIDED: disjoint seed groups]"],
            ["n range", "2 (S1) to ≥ 8 (S3)"],
            ["Observation noise", "Additive; magnitude swept in S6"],
            ["Communication", "Unit disk + i.i.d. loss in S5"],
            ["Human operator", "Privileged heuristic stand-in until ethics-approved study"],
        ],
        "Table 3. Dataset / environment characteristics.",
    )
    doc.add_heading("10.3 Number of experiments and evaluation protocol", level=2)
    P(
        doc,
        "Planned factorial design: methods × {S1–S8} × seeds × episodes. With seven reported "
        "methods, eight scenarios, ten seeds, and fifty episodes, the protocol implies 7 × 8 × 10 × 50 "
        "evaluation episodes plus training runs. None of those evaluation episodes is reported here. "
        "For each method × scenario × seed, policies are frozen. Primary safety metric: collisions "
        "per episode on S7. Secondary: success, minimum separation, explanation latency. Seeds are "
        "not to be cherry-picked. Smoke tests with a handful of episodes exist only as software "
        "self-checks and are excluded.",
    )
    placeholder_box(
        doc,
        "Experimental environment",
        "A diagram with three stacked boxes: (top) kinematic Dec-POMDP testbed; (middle) optional "
        "PettingZoo API; (bottom) optional AirSim/ROS vehicles. Side annotation: NS-3 for radio. "
        "A clipboard icon lists frozen YAML: seeds, d_min, τ_h.",
    )
    caption_fig(doc, "Figure 5. Experimental environment and tool stack (specification).")
    placeholder_box(
        doc,
        "Encounter geometries",
        "Two panels: S1 head-on with well-clear cylinders; S7 star conflict with multiple closing "
        "pairs and dashed communication links that can drop.",
    )
    caption_fig(doc, "Figure 6. Representative UAV deconfliction geometries for S1 and S7.")

    # 11 Baselines
    doc.add_heading("11. Baseline Methods", level=1)
    P(
        doc,
        "Baselines are selected because they instantiate distinct hypotheses, not to inflate a "
        "table. Traditional geometry and search methods test whether learning is necessary. "
        "Independent deep reinforcement learning tests whether multi-agent critics are necessary. "
        "MADDPG and MAPPO test whether the shield, explanations, and human-in-the-loop increment "
        "matter beyond a strong cooperative learner. Constrained or cost-shaped safe learning "
        "without an explicit shield tests whether expected-cost constraints substitute for σ.",
    )
    add_table(
        doc,
        ["ID", "Method", "Family", "Why selected"],
        [
            ["B1", "Right-of-way / climb-turn rules [10]", "Traditional / rule-based", "Onboard interpretable coordination"],
            ["B2", "A* on a static occupancy snapshot [7]", "Traditional / planning", "Global path reference; unfair in fully dynamic scenes, included as such"],
            ["B3", "RRT on the same snapshot [8]", "Traditional / sampling", "Sampling planner reference"],
            ["B4", "VO / ORCA-style velocity selection [4, 6]", "Traditional / geometric", "Standard reciprocal avoidance"],
            ["B5", "Independent DQN / PPO [12, 14]", "Deep RL (independent)", "Non-stationarity control"],
            ["B6", "MADDPG [16]", "MARL", "Off-policy CTDE continuous-control family"],
            ["B7", "MAPPO [19]", "MARL", "Strong cooperative on-policy backbone"],
            ["B8", "CPO or cost-shaped safe RL without σ [44]", "Safe RL", "Expected-cost alternative to a hard filter"],
            ["B9", "MARL without explanations", "Ablation-as-baseline", "Isolates XAI latency and R^x"],
            ["B10", "MARL without σ", "Ablation-as-baseline", "Isolates the shield"],
        ],
        "Table 4. Baseline methods and selection rationale.",
    )
    P(
        doc,
        "Primary scientific contrasts after the campaign should be B1 versus ESAM-D (learning plus "
        "agency), B7 versus ESAM-D (shield plus explainability plus human-in-the-loop increment), "
        "and B10 versus ESAM-D (value of σ). Hierarchical graph-attention multi-agent learning [20] "
        "and federated swarm reinforcement learning [21] are related state-of-the-art systems; they "
        "may be added as optional extra baselines if re-implemented under the same encounter "
        "generator, otherwise they remain literature comparators only.",
        first=True,
    )

    # 12 Metrics
    doc.add_heading("12. Evaluation Metrics", level=1)
    P(
        doc,
        "Only metrics that map onto the problem in Section 4 are defined. Classification accuracy, "
        "precision, recall, and F1-score are omitted because the task is sequential control, not "
        "binary labeling of a static dataset. Root-mean-square error of state estimation is omitted "
        "unless a separate estimator module is introduced.",
    )
    P(
        doc,
        "Let N_ep be the number of evaluation episodes, 1_coll,e the indicator of any pairwise "
        "distance below d_min in episode e, d_min,e the realized infimum of d_ij, L_e path length, "
        "T_e mission time, and λ_e mean wall-clock decision latency. Energy proxy E_e = Σ_t ∥a_t∥². "
        "Reward G_e is undiscounted or discounted return as pre-specified.",
        first=True,
    )
    eq(doc, "CollisionRate = (1 / N_ep) Σ_e 1_coll,e", "12")
    eq(doc, "NearMissRate = (1 / N_ep) Σ_e 1[ inf d_ij ∈ [d_min, d_near) ]", "13")
    eq(doc, "SuccessRate = (1 / N_ep) Σ_e 1[all goals reached ∧ ¬1_coll,e]", "14")
    P(
        doc,
        "Safety. Collision rate, near-miss rate, minimum separation, TTC distribution, and "
        "shield-detected predicted violations (even when repaired). Performance. Success, mission "
        "time, path length, energy proxy, decision latency. Coordination. Time until all TTC_ij > T_h, "
        "extra delay versus an unconstrained straight line, communication bytes. Robustness. The same "
        "metrics under S5–S6 and agent dropout. Explainability. Explanation latency, completeness, "
        "consistency, faithfulness proxy, optional human comprehension scores [TO BE PROVIDED if a "
        "user study runs]. Human-in-the-loop. Intervention frequency, simulated response delay, "
        "override success, alerts per minute as a workload proxy. Scalability. Wall-clock time versus "
        "n. Convergence (training only). Learning curves of return and collision rate versus "
        "environment steps; not a deployment metric. Safety violations. Count of residual-risk "
        "events where Safe was empty.",
        first=True,
    )

    # 13 Results
    doc.add_heading("13. Results and Discussion", level=1)
    P(
        doc,
        "No experimental campaign results are reported. Filling the following tables with invented "
        "means, percentages, or p-values would be scientific misconduct. After a multi-seed study, "
        "authors should report mean ± standard deviation, 95% confidence intervals, and tests as in "
        "Section 15. Pipeline smoke tests under experiments/outputs/ are software checks and are "
        "excluded from this section.",
    )
    P(
        doc,
        "Interpretive stance while numbers are absent. Relative to rule and ORCA methods, ESAM-D is "
        "designed to adapt when neighbors are learning and when information is missing, at the cost "
        "of training burden and weaker a priori guarantees. Relative to bare MAPPO, the shield is "
        "designed to shift failures from hard collisions toward extra path length and shield-churn; "
        "whether that trade-off is acceptable is an experimental question, not a finding of this "
        "text. Explainability adds latency; the design keeps Explain linear in neighbors so that "
        "explainability is not a SHAP-only path. Communication loss should depress C_i and increase "
        "I_i, which is a testable robustness signature. Scalability is limited by O(n²) naive "
        "sensing; graph attention as in Zhang et al. is a compatible upgrade [20]. None of these "
        "statements is a measured finding.",
    )
    add_table(
        doc,
        ["Method", "Success ↑", "Collisions ↓", "Min separation ↑", "Latency ↓"],
        [
            ["Rule-based (B1)", "[TO BE PROVIDED]", "[TO BE PROVIDED]", "[TO BE PROVIDED]", "[TO BE PROVIDED]"],
            ["ORCA/VO (B4)", "[TO BE PROVIDED]", "[TO BE PROVIDED]", "[TO BE PROVIDED]", "[TO BE PROVIDED]"],
            ["Independent PPO (B5)", "[TO BE PROVIDED]", "[TO BE PROVIDED]", "[TO BE PROVIDED]", "[TO BE PROVIDED]"],
            ["MADDPG (B6)", "[TO BE PROVIDED]", "[TO BE PROVIDED]", "[TO BE PROVIDED]", "[TO BE PROVIDED]"],
            ["MAPPO (B7)", "[TO BE PROVIDED]", "[TO BE PROVIDED]", "[TO BE PROVIDED]", "[TO BE PROVIDED]"],
            ["MAPPO + CPO-style cost (B8)", "[TO BE PROVIDED]", "[TO BE PROVIDED]", "[TO BE PROVIDED]", "[TO BE PROVIDED]"],
            ["ESAM-D (proposed)", "[TO BE PROVIDED]", "[TO BE PROVIDED]", "[TO BE PROVIDED]", "[TO BE PROVIDED]"],
        ],
        "Table 5. Template: comparison with baselines (mean ± std over seeds).",
    )
    add_table(
        doc,
        ["Scenario", "Collision rate", "Near-miss rate", "Min d_ij"],
        [
            ["S1 head-on", "[TO BE PROVIDED]", "[TO BE PROVIDED]", "[TO BE PROVIDED]"],
            ["S2 crossing", "[TO BE PROVIDED]", "[TO BE PROVIDED]", "[TO BE PROVIDED]"],
            ["S3 high density", "[TO BE PROVIDED]", "[TO BE PROVIDED]", "[TO BE PROVIDED]"],
            ["S4 dynamic obstacles", "[TO BE PROVIDED]", "[TO BE PROVIDED]", "[TO BE PROVIDED]"],
            ["S5 packet loss", "[TO BE PROVIDED]", "[TO BE PROVIDED]", "[TO BE PROVIDED]"],
            ["S6 sensor noise", "[TO BE PROVIDED]", "[TO BE PROVIDED]", "[TO BE PROVIDED]"],
            ["S7 multi-conflict", "[TO BE PROVIDED]", "[TO BE PROVIDED]", "[TO BE PROVIDED]"],
            ["S8 HITL enabled", "[TO BE PROVIDED]", "[TO BE PROVIDED]", "[TO BE PROVIDED]"],
        ],
        "Table 6. Template: safety performance by scenario for ESAM-D.",
    )
    add_table(
        doc,
        ["Component", "Mean latency (ms)", "Notes"],
        [
            ["Actor", "[TO BE PROVIDED]", "Forward pass"],
            ["Shield", "[TO BE PROVIDED]", "k·m·H rollouts"],
            ["Explain", "[TO BE PROVIDED]", "Intrinsic schema; optional SHAP separate"],
            ["End-to-end decision", "[TO BE PROVIDED]", "Must be compared with Δt"],
        ],
        "Table 7. Template: computational performance.",
    )
    add_table(
        doc,
        ["Setting", "Latency", "Completeness", "Consistency", "Faithfulness"],
        [
            ["Intrinsic XAI", "[TO BE PROVIDED]", "[TO BE PROVIDED]", "[TO BE PROVIDED]", "[TO BE PROVIDED]"],
            ["Intrinsic + SHAP", "[TO BE PROVIDED]", "[TO BE PROVIDED]", "[TO BE PROVIDED]", "[TO BE PROVIDED]"],
        ],
        "Table 8. Template: explainability metrics.",
    )
    P(
        doc,
        "For each future filled row, the discussion template is: what happened (point estimate and "
        "interval); why it happened (mechanism: shield fires, entropy, packet loss); how it compares "
        "with B1/B4/B7; why it matters (operational risk, operator load, or compute). Failure cases "
        "to be catalogued include empty Safe sets, reciprocal climb into the same altitude band, "
        "and explanation traces that cite a neighbor that was not the minimizing pair. Sensitivity "
        "sweeps of d_min, H, τ_h, and p_loss are mandatory before any deployment language. "
        "Robustness and scalability plots remain [TO BE PROVIDED].",
        first=True,
    )
    placeholder_box(
        doc,
        "Comparative performance",
        "Grouped bar chart of collision rate and success rate for B1, B4, B5, B6, B7, B8, and "
        "ESAM-D on S7, with 95% confidence intervals. Do not draw this chart with synthetic bars.",
    )
    caption_fig(doc, "Figure 7. Comparative performance on the primary scenario (reserved for campaign data).")
    placeholder_box(
        doc,
        "Sensitivity analysis",
        "Line plots of collision rate versus p_loss and versus τ_h, one curve per method. Reserved "
        "for campaign data.",
    )
    caption_fig(doc, "Figure 8. Sensitivity of safety metrics to packet loss and to τ_h (reserved).")

    # 14 Ablation
    doc.add_heading("14. Ablation Study", level=1)
    P(
        doc,
        "Ablations isolate components rather than re-tuning the entire system. Variants: (A0) full "
        "stack; (A1) no explainability (silent policy; R^x off); (A2) no shield; (A3) no belief, "
        "uniform B_i; (A4) no C_i (never interrupt or always interrupt, reported separately); "
        "(A5) no human-in-the-loop; (A6) MAPPO only. A1 tests whether explanations change control "
        "(they should not, unless R^x is active). A2 tests hard safety. A3–A4 test uncertainty. A5 "
        "tests operator gating. A6 is the multi-agent backbone.",
    )
    add_table(
        doc,
        ["Variant", "Safety (collisions)", "Success", "Interventions / min"],
        [
            ["A0 full stack", "[TO BE PROVIDED]", "[TO BE PROVIDED]", "[TO BE PROVIDED]"],
            ["A1 without XAI", "[TO BE PROVIDED]", "[TO BE PROVIDED]", "[TO BE PROVIDED]"],
            ["A2 without shield", "[TO BE PROVIDED]", "[TO BE PROVIDED]", "[TO BE PROVIDED]"],
            ["A3 without belief", "[TO BE PROVIDED]", "[TO BE PROVIDED]", "[TO BE PROVIDED]"],
            ["A4 without C_i", "[TO BE PROVIDED]", "[TO BE PROVIDED]", "[TO BE PROVIDED]"],
            ["A5 without HITL", "[TO BE PROVIDED]", "[TO BE PROVIDED]", "[TO BE PROVIDED]"],
            ["A6 MAPPO only", "[TO BE PROVIDED]", "[TO BE PROVIDED]", "[TO BE PROVIDED]"],
        ],
        "Table 9. Template: ablation results on the pre-registered primary scenario.",
    )
    P(
        doc,
        "Expected mechanistic ranking, stated as a prediction to be tested rather than as a result: "
        "A2 is predicted to dominate collisions if the kinematic predictor is even moderately "
        "accurate; A6 should resemble B7; A1 should match A0 on control metrics if R^x is zero; A4 "
        "always-interrupt should inflate operator load. Which component contributes most is an "
        "empirical question. No ranking is claimed now.",
        first=True,
    )
    placeholder_box(
        doc,
        "Ablation study",
        "Horizontal bar chart of collisions for A0–A6 with confidence intervals. Reserved for "
        "campaign data.",
    )
    caption_fig(doc, "Figure 9. Ablation of X-AgentDeconflict components (reserved).")

    # 15 Statistics
    doc.add_heading("15. Statistical Analysis", level=1)
    P(
        doc,
        "Multi-agent reinforcement learning is seed-sensitive [19]. A credible study must fix a seed "
        "list; report mean and standard deviation; compute t-intervals or Mann–Whitney tests as "
        "appropriate to normality; pre-register the primary metric (collisions per episode on S7); "
        "control family-wise error if many scenarios are tested; and publish learning curves. Effect "
        "sizes (Cohen’s d or Cliff’s δ on a pre-specified contrast) should accompany p-values. "
        "Without this, “MARL improved safety” is anecdotal.",
    )
    add_table(
        doc,
        ["Quantity", "Value"],
        [
            ["Mean (primary metric)", "[TO BE PROVIDED]"],
            ["Standard deviation", "[TO BE PROVIDED]"],
            ["95% confidence interval", "[TO BE PROVIDED]"],
            ["Statistical test", "[TO BE PROVIDED: e.g., paired Wilcoxon across seeds]"],
            ["p-value (primary contrast)", "[TO BE PROVIDED]"],
            ["Effect size", "[TO BE PROVIDED]"],
            ["Multiple-comparison correction", "[TO BE PROVIDED: e.g., Holm]"],
        ],
        "Table 10. Template: statistical analysis for the primary contrast.",
    )
    P(
        doc,
        "No statistical values are invented. Software self-check episodes are not a sample for "
        "inference.",
        first=True,
    )

    # 16 Limitations
    doc.add_heading("16. Limitations", level=1)
    P(
        doc,
        "Dataset limitations. Encounters are procedural and kinematic. They do not capture visual "
        "tracking failures, downwash, or GNSS multipath. There is no public mixed-traffic corpus.",
    )
    P(
        doc,
        "Computational limitations. Full MAPPO training, large n, and Kernel SHAP on every step may "
        "exceed embedded budgets. Complexity is stated; wall-clock numbers are [TO BE PROVIDED].",
    )
    P(
        doc,
        "Simulation limitations. The shield’s guarantees are relative to its predictor, not to the "
        "physical vehicle. Discrete actions under-represent continuous inner-loop control. AirSim/ROS "
        "closed-loop results are not reported. Horizon H can hide collisions beyond H Δt.",
    )
    P(
        doc,
        "Generalization limitations. Transfer to mixed manned/unmanned airspace, non-cooperative "
        "fast jets, or different vehicle classes is not claimed. Graph-attention upgrades [20] are "
        "compatible but unimplemented here.",
    )
    P(
        doc,
        "Real-world deployment and safety limitations. Certification arguments (design assurance "
        "levels, DO-178C, aviation authorities) are out of scope. Runtime assurance is not an "
        "airworthiness case. Residual-risk events when Safe is empty remain.",
    )
    P(
        doc,
        "Human and explanation limitations. Human-in-the-loop evaluation is specified, not conducted "
        "with humans. Token-level explanation metrics may not equal operator understanding [27, 28]. "
        "Agentic behavior here does not include open-ended tool use or natural-language mission "
        "negotiation.",
    )
    P(
        doc,
        "Assumptions. Section 4 (A1)–(A7) are load-bearing. If packet loss is correlated, if the "
        "kinematic model is badly biased, or if operators ignore alerts, the design can fail in "
        "ways the shield does not log as specification violations.",
    )

    # 17 Implications
    doc.add_heading("17. Practical and Research Implications", level=1)
    P(
        doc,
        "Industry. Fleet operators and unmanned traffic-management vendors can treat the shield-plus-"
        "explanation log as an audit artifact for incident review, and can treat τ_h as a tunable "
        "workload valve rather than an always-on chat stream. The architecture is compatible with "
        "onboard tactical loops when a U-space center is delayed [1].",
    )
    P(
        doc,
        "Academia. The protocol offers a joint score that existing particle and micromanagement "
        "benchmarks do not provide. It also clarifies that counterfactual credit assignment [17] is "
        "not the same object as an operator counterfactual.",
    )
    P(
        doc,
        "Real-world applications. Inspection corridors, warehouse yards, and vertiport approaches "
        "are candidate settings after high-fidelity and hardware-in-the-loop work. They are not "
        "validated here.",
    )
    P(
        doc,
        "Policy and standards. The work does not propose a regulation. It does argue that "
        "explainability requirements should bind to executed, possibly repaired, commands, and that "
        "runtime filters should be documented as model-relative. Those points may inform later "
        "discussions of unmanned aviation procedures [journal unmanned-systems scope], but they are "
        "not standards text.",
    )
    P(
        doc,
        "Future artificial-intelligence systems. Coupling learning, shielding, belief, and selective "
        "human control is a template for other safety-critical multi-agent robots (ground, marine) "
        "with the same caveat: the predictor must be named, and empty feasible sets must be logged.",
    )

    # 18 Conclusion
    doc.add_heading("18. Conclusion", level=1)
    P(
        doc,
        "Tactical deconfliction among autonomous unmanned aerial vehicles is a partially observable, "
        "safety-critical multi-agent problem in which purely geometric rules lack adaptivity and "
        "purely neural policies lack operational transparency. This paper presented X-AgentDeconflict "
        "and ESAM-D: a decentralized partially observable Markov decision process formulation, a "
        "centralized-training decentralized-execution learning path, a runtime separation shield, "
        "belief-based confidence, action-time explanations bound to executed commands, and "
        "confidence-gated human intervention. The evaluation design, baselines, metrics, and open "
        "kinematic implementation make the proposal testable. No numerical superiority is claimed. "
        "The main contribution is the integrated stack and the auditable protocol, not a leaderboard "
        "result. Practical significance, if later experiments confirm the hypotheses, would lie in "
        "safer adaptive deconfliction that remains inspectable. Limitations include kinematic "
        "simulation, unimplemented full training, and the absence of human-subject data. Completing "
        "the multi-seed campaign, high-fidelity simulation, and—if humans are involved—an ethically "
        "approved user study is the necessary next step before any deployment argument.",
    )

    # 19 Future work
    doc.add_heading("19. Future Work", level=1)
    P(
        doc,
        "Future work is restricted to items implied by the limitations and gaps above.",
        first=True,
    )
    bullet(doc, "Execute the multi-seed MAPPO/MADDPG campaign and fill Tables 5–10 without selective reporting.")
    bullet(doc, "Hardware-in-the-loop and outdoor flights; digital twins of a specific vertiport.")
    bullet(doc, "Larger n with graph multi-agent reinforcement learning [20]; federated variants [21].")
    bullet(doc, "Richer radio models, including cooperative detection architectures studied for future communications [2].")
    bullet(doc, "Tighter integration with temporal-logic shields; neuro-symbolic rules inside σ.")
    bullet(doc, "Causal explainability beyond local counterfactuals; adaptive τ_h with operator studies under ethics review.")
    bullet(doc, "Systematic sim-to-real: aerodynamics, GNSS, visual tracking, and downwash.")
    bullet(doc, "Certification-oriented evidence packages that the present paper explicitly does not provide.")

    # 20 Declarations
    doc.add_heading("20. Declarations", level=1)
    mixed(
        doc,
        [
            ("Funding. ", True, False),
            (
                "The author received no specific funding for this work. Any later grant numbers remain "
                "[TO BE PROVIDED].",
                False,
                False,
            ),
        ],
        first=False,
    )
    mixed(
        doc,
        [
            ("Competing interests. ", True, False),
            ("The author declares no competing interests.", False, False),
        ],
        first=False,
    )
    mixed(
        doc,
        [
            ("Data availability. ", True, False),
            (
                "No experimental campaign datasets are reported. Scenario generators and metric "
                "templates are in the accompanying repository. Frozen campaign logs are [TO BE PROVIDED].",
                False,
                False,
            ),
        ],
        first=False,
    )
    mixed(
        doc,
        [
            ("Code availability. ", True, False),
            (
                "Reference kinematic code is provided in the experiments directory of the accompanying "
                "repository. Trained policy checkpoints are [TO BE PROVIDED].",
                False,
                False,
            ),
        ],
        first=False,
    )
    mixed(
        doc,
        [
            ("Ethics approval. ", True, False),
            (
                "No human participants, identifiable data, or animal studies are reported. A future "
                "operator study would require institutional ethics review.",
                False,
                False,
            ),
        ],
        first=False,
    )
    mixed(
        doc,
        [
            ("Consent to participate. ", True, False),
            ("Not applicable.", False, False),
        ],
        first=False,
    )
    mixed(
        doc,
        [
            ("Consent for publication. ", True, False),
            ("Not applicable.", False, False),
        ],
        first=False,
    )
    mixed(
        doc,
        [
            ("Author contributions. ", True, False),
            (
                "Conceptualization, methodology, software, writing—original draft, writing—review and "
                "editing: Deepak Kumar Gour. Additional co-authors: [TO BE PROVIDED].",
                False,
                False,
            ),
        ],
        first=False,
    )
    mixed(
        doc,
        [
            ("Use of generative tools. ", True, False),
            (
                "Large language models assisted with drafting, structuring, and code scaffolding. They "
                "do not meet authorship criteria. The author is accountable for the text, mathematics, "
                "citations, and the decision not to fabricate results.",
                False,
                False,
            ),
        ],
        first=False,
    )

    # Figure/table inventory
    doc.add_heading("List of Recommended Figures and Tables", level=1)
    P(
        doc,
        "Figures 2–4 are included as working schematics. Remaining figures are specified for "
        "production after the campaign or by a professional illustrator from the placeholders.",
        first=False,
    )
    bullet(doc, "Figure 1. Research framework (placeholder description in Section 7).")
    bullet(doc, "Figure 2. System architecture (included).")
    bullet(doc, "Figure 3. ESAM-D workflow / data flow (included).")
    bullet(doc, "Figure 4. Human-in-the-loop gate (included).")
    bullet(doc, "Figure 5. Experimental environment (placeholder).")
    bullet(doc, "Figure 6. Encounter geometries (placeholder).")
    bullet(doc, "Figure 7. Comparative performance (reserved; no synthetic curves).")
    bullet(doc, "Figure 8. Sensitivity analysis (reserved).")
    bullet(doc, "Figure 9. Ablation study (reserved).")
    bullet(doc, "Figure 10. [Optional] Belief and confidence composition diagram.")
    bullet(doc, "Figure 11. [Optional] Shield feasible-set illustration.")
    bullet(doc, "Table 1. Literature comparison.")
    bullet(doc, "Table 2. Parameter configuration.")
    bullet(doc, "Table 3. Dataset / environment characteristics.")
    bullet(doc, "Table 4. Baseline methods.")
    bullet(doc, "Tables 5–8. Experimental result templates.")
    bullet(doc, "Table 9. Ablation template.")
    bullet(doc, "Table 10. Statistical analysis template.")

    doc.add_heading("Appendix A. Reproducibility checklist", level=1)
    bullet(doc, "Record CPU/GPU, RAM, CUDA, and wall-clock on the training machine [TO BE PROVIDED].")
    bullet(doc, "Pin Python and library versions; store YAML of all hyperparameters.")
    bullet(doc, "Publish seed lists and do not retune after test-seed inspection.")
    bullet(doc, "Keep smoke-test outputs out of manuscript tables.")
    bullet(doc, "If a preprint is posted, declare it on the first page per journal editorial policy.")

    # 21 References — Springer numbered, first-appearance order matching in-text [1]...
    doc.add_heading("21. References", level=1)

    refs = [
        "1. Boronat, P., Pérez-Francisco, M., Wubben, J., Calafate, C.T., Cano, J.C., Casado, R.: Assessing the limits of centralized unmanned aerial vehicle conflict management in U-Space. IET Intell. Transp. Syst. 17(12), 2493–2504 (2023). https://doi.org/10.1049/itr2.12426",
        "2. Li, S., Cheng, X., Huang, X., Otaibi, S.A., Wang, H.: Cooperative conflict detection and resolution and safety assessment for 6G enabled unmanned aerial vehicles. IEEE Trans. Intell. Transp. Syst. (2022). https://doi.org/10.1109/TITS.2021.3137458",
        "3. Khatib, O.: Real-time obstacle avoidance for manipulators and mobile robots. Int. J. Robot. Res. 5(1), 90–98 (1986). https://doi.org/10.1177/027836498600500106",
        "4. Fiorini, P., Shiller, Z.: Motion planning in dynamic environments using velocity obstacles. Int. J. Robot. Res. 17(7), 760–772 (1998). https://doi.org/10.1177/027836499801700706",
        "5. van den Berg, J., Lin, M., Manocha, D.: Reciprocal velocity obstacles for real-time multi-agent navigation. In: 2008 IEEE International Conference on Robotics and Automation, pp. 1928–1935. IEEE (2008)",
        "6. van den Berg, J., Guy, S.J., Lin, M., Manocha, D.: Reciprocal n-body collision avoidance. In: Robotics Research, Springer Tracts in Advanced Robotics, vol. 70, pp. 3–19. Springer (2011). https://doi.org/10.1007/978-3-642-19457-3_1",
        "7. Hart, P.E., Nilsson, N.J., Raphael, B.: A formal basis for the heuristic determination of minimum cost paths. IEEE Trans. Syst. Sci. Cybern. 4(2), 100–107 (1968). https://doi.org/10.1109/TSSC.1968.300136",
        "8. LaValle, S.M.: Rapidly-exploring random trees: a new tool for path planning. Tech. Rep. TR 98-11, Iowa State University, Computer Science Department (1998)",
        "9. Fox, D., Burgard, W., Thrun, S.: The dynamic window approach to collision avoidance. IEEE Robot. Autom. Mag. 4(1), 23–33 (1997). https://doi.org/10.1109/100.580977",
        "10. Yang, J., Hu, Y., Yu, Z., Chen, F., Xu, X.: In-depth coordination and extension: decentralized onboard conflict resolution of UAVs in the low altitude airspace. IEEE Trans. Intell. Veh. 9(1), 2780–2793 (2024). https://doi.org/10.1109/TIV.2023.3313599",
        "11. Yang, J., Yang, F., Xu, X., Zhang, K., Wang, X., Yang, G.: C3R: a novel classification model-based coordination method for online conflict resolution of multiple unmanned aerial vehicles. IEEE Trans. Veh. Technol. 74(2), 2366–2378 (2025). https://doi.org/10.1109/TVT.2024.3420154",
        "12. Mnih, V., Kavukcuoglu, K., Silver, D., Rusu, A.A., Veness, J., Bellemare, M.G., Graves, A., Riedmiller, M., Fidjeland, A.K., Ostrovski, G., et al.: Human-level control through deep reinforcement learning. Nature 518(7540), 529–533 (2015). https://doi.org/10.1038/nature14236",
        "13. Lillicrap, T.P., Hunt, J.J., Pritzel, A., Heess, N., Erez, T., Tassa, Y., Silver, D., Wierstra, D.: Continuous control with deep reinforcement learning. In: International Conference on Learning Representations (2016)",
        "14. Schulman, J., Wolski, F., Dhariwal, P., Radford, A., Klimov, O.: Proximal policy optimization algorithms. arXiv:1707.06347 (2017)",
        "15. Haarnoja, T., Zhou, A., Abbeel, P., Levine, S.: Soft actor-critic: off-policy maximum entropy deep reinforcement learning with a stochastic actor. In: Proceedings of the 35th International Conference on Machine Learning, PMLR, vol. 80, pp. 1861–1870 (2018)",
        "16. Lowe, R., Wu, Y., Tamar, A., Harb, J., Abbeel, P., Mordatch, I.: Multi-agent actor-critic for mixed cooperative-competitive environments. In: Advances in Neural Information Processing Systems, vol. 30, pp. 6379–6390 (2017)",
        "17. Foerster, J., Farquhar, G., Afouras, T., Nardelli, N., Whiteson, S.: Counterfactual multi-agent policy gradients. In: Proceedings of the AAAI Conference on Artificial Intelligence, vol. 32, no. 1, pp. 2974–2982 (2018)",
        "18. Rashid, T., Samvelyan, M., Schroeder de Witt, C., Farquhar, G., Foerster, J., Whiteson, S.: QMIX: monotonic value function factorisation for deep multi-agent reinforcement learning. In: Proceedings of the 35th International Conference on Machine Learning, PMLR, vol. 80, pp. 4295–4304 (2018)",
        "19. Yu, C., Velu, A., Vinitsky, E., Gao, J., Wang, Y., Bayen, A., Wu, Y.: The surprising effectiveness of PPO in cooperative multi-agent games. In: Advances in Neural Information Processing Systems, vol. 35, pp. 24611–24624 (2022)",
        "20. Zhang, X., Bai, J., Chen, K., Chen, X.: Hierarchical graph-attention multi-agent reinforcement learning for safe-separation-and-collision-avoidance coordination of heterogeneous UAV swarms. Drones 10(7), 508 (2026). https://doi.org/10.3390/drones10070508",
        "21. Ali, M.A., Maqsood, A., Athar, U., Ali, S.: Benchmarking control strategies for UAV swarms: centralized, decentralized, or federated reinforcement learning. Aerosp. Sci. Technol. 170, 111539 (2026). https://doi.org/10.1016/j.ast.2025.111539",
        "22. Sapkota, R., Roumeliotis, K.I., Karkee, M.: UAVs meet agentic AI: a multidomain survey of autonomous aerial intelligence and agentic UAVs. arXiv:2506.08045 (2025)",
        "23. Heuillet, A., Couthouis, F., Díaz-Rodríguez, N.: Explainability in deep reinforcement learning. Knowl.-Based Syst. 214, 106685 (2021). https://doi.org/10.1016/j.knosys.2020.106685",
        "24. Puiutta, E., Veith, E.M.S.P.: Explainable reinforcement learning: a survey. In: Machine Learning and Knowledge Extraction, LNCS, pp. 77–95. Springer (2020). https://doi.org/10.1007/978-3-030-57321-8_5",
        "25. Bekkemoen, Y.: Explainable reinforcement learning (XRL): a systematic literature review and taxonomy. Mach. Learn. 113(1), 355–441 (2024). https://doi.org/10.1007/s10994-023-06479-7",
        "26. Gunning, D., Aha, D.: DARPA’s explainable artificial intelligence (XAI) program. AI Mag. 40(2), 44–58 (2019). https://doi.org/10.1609/aimag.v40i2.2850",
        "27. Miller, T.: Explanation in artificial intelligence: insights from the social sciences. Artif. Intell. 267, 1–38 (2019). https://doi.org/10.1016/j.artint.2018.07.007",
        "28. Langer, M., Oster, D., Speith, T., Hermanns, H., Kästner, L., Schmidt, E., Sesing, A., Baum, K.: What do we want from Explainable Artificial Intelligence (XAI)? — A stakeholder perspective on XAI and a conceptual model guiding interdisciplinary XAI research. Artif. Intell. 296, 103473 (2021). https://doi.org/10.1016/j.artint.2021.103473",
        "29. He, L., Aouf, N., Song, B.: Explainable deep reinforcement learning for UAV autonomous path planning. Aerosp. Sci. Technol. 118, 107052 (2021). https://doi.org/10.1016/j.ast.2021.107052",
        "30. Hickling, T., Aouf, N., Spencer, P.: Robust adversarial attacks detection based on explainable deep reinforcement learning for UAV guidance and planning. IEEE Trans. Intell. Veh. 8(10), 4381–4394 (2023). https://doi.org/10.1109/TIV.2023.3296227",
        "31. Çetin, E., Barrado, C., Pastor, E.: Explainability of deep reinforcement learning method with drones. In: 2023 IEEE/AIAA 42nd Digital Avionics Systems Conference (DASC), pp. 1–9. IEEE (2023). https://doi.org/10.1109/DASC58513.2023.10311156",
        "32. Chen, Y., Chu, S.: Trustworthy multi-UAV collaboration: a self-supervised framework for explainable and adversarially robust decision-making. In: Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR) Workshops (2025)",
        "33. Alshiekh, M., Bloem, R., Ehlers, R., Könighofer, B., Niekum, S., Topcu, U.: Safe reinforcement learning via shielding. In: Proceedings of the AAAI Conference on Artificial Intelligence, vol. 32, no. 1 (2018). https://doi.org/10.1609/aaai.v32i1.11797",
        "34. Könighofer, B., Rudolf, J., Palmisano, A., Tappler, M., Bloem, R.: Online shielding for reinforcement learning. Innov. Syst. Softw. Eng. 19(4), 379–394 (2022). https://doi.org/10.1007/s11334-022-00480-4",
        "35. Watkins, C.J.C.H., Dayan, P.: Q-learning. Mach. Learn. 8, 279–292 (1992). https://doi.org/10.1007/BF00992698",
        "36. Bernstein, D.S., Givan, R., Immerman, N., Zilberstein, S.: The complexity of decentralized control of Markov decision processes. Math. Oper. Res. 27(4), 819–840 (2002). https://doi.org/10.1287/moor.27.4.819.297",
        "37. Oliehoek, F.A., Amato, C.: A Concise Introduction to Decentralized POMDPs. Springer (2016). https://doi.org/10.1007/978-3-319-28929-8",
        "38. Ribeiro, M.T., Singh, S., Guestrin, C.: “Why should I trust you?”: explaining the predictions of any classifier. In: Proceedings of the 22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining, pp. 1135–1144 (2016). https://doi.org/10.1145/2939672.2939778",
        "39. Lundberg, S.M., Lee, S.-I.: A unified approach to interpreting model predictions. In: Advances in Neural Information Processing Systems, vol. 30, pp. 4765–4774 (2017)",
        "40. Wachter, S., Mittelstadt, B., Russell, C.: Counterfactual explanations without opening the black box: automated decisions and the GDPR. Harv. J. Law Technol. 31(2), 841–887 (2018)",
        "41. Alabdulkarim, A., Singh, M., Mansi, G., Hall, K., Ehsan, U., Riedl, M.O.: Experiential explanations for reinforcement learning. Neural Comput. Appl. 37(26), 22255–22285 (2025). https://doi.org/10.1007/s00521-024-10951-3",
        "42. Altman, E.: Constrained Markov Decision Processes. Chapman & Hall/CRC (1999)",
        "43. García, J., Fernández, F.: A comprehensive survey on safe reinforcement learning. J. Mach. Learn. Res. 16(42), 1437–1480 (2015)",
        "44. Achiam, J., Held, D., Tamar, A., Abbeel, P.: Constrained policy optimization. In: Proceedings of the 34th International Conference on Machine Learning, PMLR, vol. 70, pp. 22–31 (2017)",
        "45. Shah, S., Dey, D., Lovett, C., Kapoor, A.: AirSim: high-fidelity visual and physical simulation for autonomous vehicles. In: Field and Service Robotics, pp. 621–635. Springer (2018)",
        "46. Terry, J.K., Black, B., Grammel, N., Jayakumar, M., Hari, A., Sullivan, R., Santos, L., Dieffendahl, C., Horsch, C., Perez-Vicente, R., Williams, N., Lokesh, Y., Ravi, P.: PettingZoo: Gym for multi-agent reinforcement learning. In: Advances in Neural Information Processing Systems, vol. 34 (2021)",
    ]
    for ref in refs:
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(-0.75)
        p.paragraph_format.left_indent = Cm(0.75)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.line_spacing = 1.15
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        run = p.add_run(ref)
        set_run_font(run, size=11)

    doc.save(OUT)
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    build()
