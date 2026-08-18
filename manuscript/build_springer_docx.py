#!/usr/bin/env python3
"""Build a Springer JIRS-style Word (.docx) manuscript from the TeX source and .bib."""

from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.shared import Cm, Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parent
TEX = ROOT / "X-AgentDeconflict.tex"
BIB = ROOT / "references.bib"
OUT = ROOT / "X-AgentDeconflict_Springer_JIRS.docx"
FIG = ROOT / "figures"


def parse_bib(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    entries = {}
    for m in re.finditer(r"@(\w+)\s*\{\s*([^,]+),", text):
        etype, key = m.group(1).lower(), m.group(2).strip()
        start = m.end()
        depth, i = 1, start
        while i < len(text) and depth:
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
            i += 1
        body = text[start : i - 1]
        fields = {}
        for fm in re.finditer(
            r"(\w+)\s*=\s*\{((?:[^{}]|\{[^{}]*\})*)\}", body, re.S
        ):
            val = fm.group(2)
            val = re.sub(r"\{|\}", "", val)
            val = val.replace("--", "–")
            val = val.replace("\\\"u", "ü").replace("\\\"o", "ö").replace("\\\"a", "ä")
            val = val.replace("{\\'i}", "í").replace("{\\'a}", "á").replace("{\\'e}", "é")
            val = val.replace("{\\c{C}}", "Ç").replace("{\\c{c}}", "ç")
            val = re.sub(r"\s+", " ", val).strip()
            fields[fm.group(1).lower()] = val
        entries[key] = {"type": etype, **fields}
    return entries


def author_list(s: str) -> str:
    parts = [p.strip() for p in s.replace("\n", " ").split(" and ")]
    out = []
    for p in parts:
        if p.lower() == "others":
            out.append("et al.")
            continue
        if "," in p:
            last, first = [x.strip() for x in p.split(",", 1)]
        else:
            bits = p.split()
            last, first = bits[-1], " ".join(bits[:-1])
        inits = "".join(w[0].upper() + "." for w in first.replace("-", " ").split() if w)
        out.append(f"{last}, {inits}")
    if len(out) > 1:
        return ", ".join(out[:-1]) + ", " + out[-1] if "et al." in out[-1] else ", ".join(out[:-1]) + ", " + out[-1]
    return out[0] if out else s


def format_ref(n: int, e: dict) -> str:
    authors = author_list(e.get("author", "Unknown"))
    title = e.get("title", "").rstrip(".")
    year = e.get("year", "n.d.")
    doi = e.get("doi")
    doi_s = f" https://doi.org/{doi}" if doi else ""
    if e.get("journal"):
        j = e["journal"]
        vol = e.get("volume", "")
        num = f"({e['number']})" if e.get("number") else ""
        pages = e.get("pages", "")
        loc = f" {vol}{num}, {pages}" if vol else ""
        return f"{n}. {authors}: {title}. {j}{loc} ({year}).{doi_s}"
    if e.get("booktitle"):
        pages = e.get("pages", "")
        pg = f", pp. {pages}" if pages else ""
        pub = e.get("publisher", "")
        extra = f". {pub}" if pub else ""
        return f"{n}. {authors}: {title}. In: {e['booktitle']}{pg}{extra} ({year}).{doi_s}"
    if e.get("institution"):
        return f"{n}. {authors}: {title}. {e['institution']}, {e.get('number','')} ({year})."
    if e.get("publisher") and e.get("type") == "book":
        return f"{n}. {authors}: {title}. {e['publisher']} ({year}).{doi_s}"
    if e.get("publisher"):
        return f"{n}. {authors}: {title}. {e['publisher']} ({year}).{doi_s}"
    return f"{n}. {authors}: {title} ({year}).{doi_s}"


def citation_order(tex: str, bib: dict) -> list:
    keys = []
    for m in re.finditer(r"\\cite[pt]?\{([^}]+)\}", tex):
        for k in m.group(1).split(","):
            k = k.strip()
            if k in bib and k not in keys:
                keys.append(k)
    for k in bib:
        if k not in keys:
            keys.append(k)
    return keys


def latex_to_text(s: str, key2n: dict) -> str:
    def repl_cite(m):
        nums = []
        for k in m.group(1).split(","):
            k = k.strip()
            if k in key2n:
                nums.append(str(key2n[k]))
        return "[" + ",".join(nums) + "]"

    s = re.sub(r"\\cite[pt]?\{([^}]+)\}", repl_cite, s)
    s = s.replace("~", " ")
    s = s.replace("\\&", "&")
    s = s.replace("\\%", "%")
    s = s.replace("---", "—").replace("--", "–")
    s = s.replace("``", "“").replace("''", "”")
    s = s.replace("\\textbf{", "").replace("\\emph{", "").replace("\\textit{", "")
    s = s.replace("\\texttt{", "").replace("\\mathrm{", "").replace("\\mathcal{", "")
    s = s.replace("\\hat{", "").replace("\\tilde{", "")
    s = re.sub(r"\\[a-zA-Z]+\*?\{", "", s)
    s = s.replace("{", "").replace("}", "")
    s = s.replace("$", "")
    s = s.replace("\\,", " ").replace("\\;", " ").replace("\\!", "")
    s = s.replace("\\\\", " ")
    s = re.sub(r"\s+", " ", s)
    return s.strip()


def set_run_font(run, name="Times New Roman", size=12, bold=False, italic=False, color=None):
    run.font.name = name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color:
        run.font.color.rgb = color


def add_page_number(section):
    footer = section.footer
    footer.is_linked_to_previous = False
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    fld1 = OxmlElement("w:fldChar")
    fld1.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld2 = OxmlElement("w:fldChar")
    fld2.set(qn("w:fldCharType"), "end")
    run._r.append(fld1)
    run._r.append(instr)
    run._r.append(fld2)
    set_run_font(run, size=10)


def heading(doc, text, level):
    p = doc.add_heading(text, level=level)
    for run in p.runs:
        run.font.color.rgb = RGBColor(0, 0, 0)
        run.font.name = "Times New Roman"
        run._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
        if level == 1:
            run.font.size = Pt(14)
        elif level == 2:
            run.font.size = Pt(12)
        else:
            run.font.size = Pt(12)
    return p


def body(doc, text, first_line=True, italic=False, bold=False, size=12, align="justify"):
    p = doc.add_paragraph()
    if align == "justify":
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    elif align == "center":
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif align == "left":
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    p.paragraph_format.space_after = Pt(8)
    if first_line and align == "justify":
        p.paragraph_format.first_line_indent = Cm(0.75)
    run = p.add_run(text)
    set_run_font(run, size=size, bold=bold, italic=italic)
    return p


def eq(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(6)
    run = p.add_run(text)
    set_run_font(run, size=12, italic=True)
    return p


def add_table(doc, caption, headers, rows):
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.LEFT
    r = cap.add_run(caption)
    set_run_font(r, size=10, italic=True)
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = "Table Grid"
    for i, h in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = ""
        p = cell.paragraphs[0]
        run = p.add_run(h)
        set_run_font(run, size=9, bold=True)
    for ri, row in enumerate(rows):
        for ci, val in enumerate(row):
            cell = table.rows[ri + 1].cells[ci]
            cell.text = ""
            p = cell.paragraphs[0]
            run = p.add_run(str(val))
            set_run_font(run, size=8)
    doc.add_paragraph()


def add_figure(doc, path: Path, caption: str, width=6.3):
    if not path.exists():
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    run.add_picture(str(path), width=Inches(width))
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = cap.add_run(caption)
    set_run_font(r, size=10, italic=True)


def main():
    bib = parse_bib(BIB)
    tex = TEX.read_text(encoding="utf-8")
    order = citation_order(tex, bib)
    key2n = {k: i + 1 for i, k in enumerate(order)}

    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    for m in ("top_margin", "bottom_margin", "left_margin", "right_margin"):
        setattr(sec, m, Cm(2.5))
    add_page_number(sec)
    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(12)
    style._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    pf = style.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE

    # Title page — JIRS
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Journal of Intelligent & Robotic Systems (Springer Nature)")
    set_run_font(r, size=11, italic=True, color=RGBColor(0x33, 0x33, 0x33))

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Original Research Article  |  Categories (1), (5)")
    set_run_font(r, size=11, bold=True)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(18)
    r = p.add_run(
        "X-AgentDeconflict: An Explainable Agentic Multi-Agent Framework "
        "with Belief-Aware Safety Shielding for UAV Airspace Deconfliction"
    )
    set_run_font(r, size=16, bold=True)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(18)
    r = p.add_run("Deepak Kumar Gour")
    set_run_font(r, size=12, bold=True)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Independent Researcher")
    set_run_font(r, size=11, italic=True)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Corresponding author: deepakkumargour@gmail.com")
    set_run_font(r, size=11)

    note = (
        "This manuscript follows JIRS instructions for authors: single-blind review, "
        "150–250 word abstract, 4–6 keywords, decimal headings (≤3 levels), numbered "
        "Springer references with DOIs where available, and required statements. "
        "It is a methodological and experimental-protocol paper. A completed multi-seed "
        "MARL campaign is not reported. No numerical performance claims are made."
    )
    body(doc, note, first_line=False, italic=True, size=10)

    heading(doc, "Abstract", 1)
    abstract = (
        "Low-altitude unmanned aerial vehicle (UAV) operations are expanding in logistics, "
        "inspection, and urban air mobility, producing dense, time-varying traffic in which "
        "pairwise conflicts must be resolved under partial observability and imperfect "
        "communication. Geometric, optimization, and rule-based deconfliction methods scale "
        "poorly when trajectories, priorities, and information quality change faster than a "
        "static plan. Multi-agent reinforcement learning (MARL) can adapt, but the resulting "
        "policies are difficult to verify, explain, or override in safety-critical airspace. "
        "This paper proposes X-AgentDeconflict, an explainable agentic architecture, and the "
        "Explainable Safety-Aware Agentic MARL Deconfliction algorithm (ESAM-D). Each UAV "
        "implements a perception–belief–reasoning–planning–action loop. A decentralized "
        "partially observable Markov decision process (Dec-POMDP) is solved with "
        "centralized-training, decentralized-execution MARL; a runtime safety shield filters "
        "actions that violate a minimum-separation constraint; a belief- and uncertainty-aware "
        "confidence score Ci gates human intervention; and a causal/counterfactual explanation "
        "module emits operator-facing traces without requiring a second offline explainer at "
        "decision time. The paper states assumptions and constraints, defines multi-objective "
        "rewards and collision-risk metrics, specifies training and inference procedures with "
        "complexity, and details a reproducible evaluation protocol (scenarios, baselines, "
        "metrics, ablations, and statistics) for simulation environments such as a kinematic "
        "Dec-POMDP testbed, PettingZoo-style MARL APIs, and optional AirSim/ROS stacks. No "
        "trained-policy performance numbers are reported. The scientific contribution is a "
        "tightly coupled agentic, shielded, and explainable decision stack for tactical UAV "
        "deconfliction, together with an auditable experimental template."
    )
    body(doc, abstract, first_line=False)

    p = doc.add_paragraph()
    r = p.add_run("Keywords: ")
    set_run_font(r, size=12, bold=True)
    r = p.add_run(
        "agentic AI; explainable reinforcement learning; multi-agent reinforcement learning; "
        "UAV airspace deconfliction; safe reinforcement learning; human-in-the-loop autonomy"
    )
    set_run_font(r, size=12, italic=True)

    # --- 1 Introduction ---
    heading(doc, "1  Introduction", 1)
    t = latex_to_text
    body(
        doc,
        t(
            "Uncrewed aerial vehicles have moved from remotely piloted platforms to fleets that share "
            "low-altitude volumes with other aircraft, obstacles, and, increasingly, uncooperative traffic. "
            "Urban air mobility concepts, inspection corridors, and U-space / UAS traffic-management services "
            "all assume that many vehicles will operate beyond visual line of sight in airspace that is only "
            "partially structured \\citep{boronat2023uspace,li2022cooperative}. The resulting traffic is not a "
            "sparse sequence of pairwise encounters: it is a multi-agent dynamical system with evolving goals, "
            "heterogeneous dynamics, and communication topologies that change with range and radio conditions.",
            key2n,
        ),
    )
    body(
        doc,
        t(
            "Conventional collision avoidance and deconfliction rest on geometry, potential fields, sampling-based "
            "planning, or explicit right-of-way rules \\citep{khatib1986apf,fiorini1998vo,vandenberg2008rvo,vandenberg2011orca,hart1968astar,lavalle1998rrt,fox1997dwa}. "
            "These methods are interpretable and, under their modeling assumptions, locally effective. They become "
            "insufficient when (i) the environment is non-stationary at the timescale of a maneuver, (ii) traffic density "
            "produces coupled multi-conflict geometries, (iii) communication dropouts and sensor noise yield partial "
            "observability, (iv) mission objectives conflict with pure separation (time, energy, airspace rights), and "
            "(v) predicted trajectories of neighbors are themselves closed-loop and therefore non-ballistic. Centralized "
            "U-space conflict servers can track large fleets, but they do not replace onboard tactical resolution when "
            "links fail or latency exceeds the time-to-collision (TTC) budget \\citep{boronat2023uspace}. Decentralized "
            "rule sets scale, yet they encode limited foresight and struggle with singular geometries "
            "\\citep{yang2024indepth,yang2025c3r}.",
            key2n,
        ),
    )
    body(
        doc,
        t(
            "Learning-based control addresses adaptivity. Deep Q-networks demonstrated high-dimensional value learning "
            "\\citep{mnih2015human}; policy gradients and maximum-entropy actors stabilized continuous control "
            "\\citep{lillicrap2016ddpg,schulman2017ppo,haarnoja2018sac}. In multi-agent settings, independent learners face "
            "non-stationarity. Centralized-training, decentralized-execution (CTDE) methods such as MADDPG, COMA, QMIX, "
            "and MAPPO mitigate that pathology by exposing a critic to joint information during training while restricting "
            "execution to local actors \\citep{lowe2017maddpg,foerster2018coma,rashid2018qmix,yu2022mappo}. UAV-specific MARL "
            "has been applied to swarm coordination and separation \\citep{zhang2026hgmarl,ali2026benchmark}. In parallel, "
            "agentic aerial systems are described as closing a full perception–cognition–planning–action–feedback loop "
            "rather than mapping a single observation to a single control \\citep{sapkota2025agentic}. That loop is the right "
            "abstraction for deconfliction: the agent must estimate others, project risk, select a maneuver, and update from outcome.",
            key2n,
        ),
    )
    body(
        doc,
        t(
            "Black-box policies remain a first-order obstacle to deployment in safety-critical aviation. Operators cannot "
            "reconstruct why an altitude change was selected; certifiers cannot map network weights to airworthiness "
            "arguments; and after an incident the decision is not auditable. Surveys of explainable reinforcement learning "
            "(XRL) document post-hoc attribution, policy simplification, and human-factors gaps "
            "\\citep{heuillet2021xrl,puiutta2020xrl,bekkemoen2023xrl,gunning2019xai,miller2019explanation,langer2021xai}. "
            "UAV path-planning papers have applied feature attribution to single-agent deep RL "
            "\\citep{he2021explainable,hickling2023robust,cetin2023dasc}, and recent work studies confidence and peer "
            "verification in multi-UAV teams \\citep{chen2025trustworthy}. These lines rarely combine (a) cooperative MARL "
            "deconfliction, (b) hard runtime safety filtering, (c) real-time causal and counterfactual traces tied to the "
            "executed (possibly shielded) action, and (d) confidence-triggered human override in one closed loop.",
            key2n,
        ),
    )
    body(
        doc,
        "The research gap is therefore specific: there is no integrated agentic MARL architecture in which tactical UAV "
        "deconfliction decisions are simultaneously learned, safety-filtered, belief-calibrated, explained at action time, "
        "and optionally overridden by a human under quantified uncertainty. Existing MARL deconfliction papers typically "
        "omit operator-facing explanations or treat XAI as an offline analysis. Existing XRL-for-UAV papers typically omit "
        "multi-agent non-stationarity and runtime shields. Existing shielded RL papers typically omit aviation-specific "
        "encounter geometry and human-in-the-loop (HITL) gating. Existing HITL and trust papers typically omit a formally "
        "constrained safety layer on the same action that is explained.",
    )
    body(
        doc,
        t(
            "This paper introduces X-AgentDeconflict, a layered framework, and ESAM-D, its decision algorithm. The "
            "environment layer models UAVs, obstacles, weather/process noise, and a communication graph. The perception "
            "layer extracts pose, velocity, neighbors, and pairwise risk features. The belief layer maintains an action "
            "belief Bi(a | oi) and a scalar confidence Ci. The agentic layer proposes an action from a MARL policy. The "
            "safety layer implements a shield in the sense of \\citep{alshiekh2018shield,konighofer2022online}: unsafe "
            "proposals are blocked or repaired using predicted separation. The explainability layer emits a structured "
            "trace (decision, reasons, confidence, counterfactual). The HITL layer raises an intervention flag when "
            "Ci < τh. Execution returns a reward that can include an explanation-cost term so that verbosity is not unconstrained.",
            key2n,
        ),
    )
    body(doc, "The contributions are:", first_line=False)
    contribs = [
        "A hybrid agentic architecture that couples CTDE MARL with a formally stated separation shield and belief-based reasoning for tactical UAV deconfliction.",
        "A confidence functional Ci combining belief entropy, communication quality, sensing noise, and predicted consistency, used both for explanations and for HITL gating.",
        "An action-time explanation scheme whose objects are the executed actions (after shielding/override), including causal factors and a local counterfactual, rather than an unconstrained post-hoc surrogate of a frozen network.",
        "A HITL mechanism with an explicit threshold τh, display content, and a defined effect of override on the subsequent agent state.",
        "A complete experimental protocol (scenarios, justified baselines, metrics, ablations, statistical plan) and a public kinematic simulator plus metric templates to support reproduction.",
        "An explicit non-claim: until a full training campaign and, where applicable, human-subject study are executed and reported, no numerical superiority over MAPPO, MADDPG, or rule-based deconfliction is asserted.",
    ]
    for i, c in enumerate(contribs, 1):
        p = doc.add_paragraph(style="List Number")
        p.clear()
        run = p.add_run(c)
        set_run_font(run, size=12)
    body(
        doc,
        "The remainder of the paper is organized as follows. Section 2 reviews related work. Sections 3–5 state the "
        "problem, objectives, and questions. Sections 6–10 specify architecture, mathematics, ESAM-D, explanations, and "
        "HITL. Sections 11–16 define experiments, baselines, metrics, ablations, result templates, and statistics. "
        "Sections 17–20 discuss interpretation, validity, limitations, and future work. Section 21 concludes. "
        "Figure specifications and a reproducibility appendix follow.",
    )

    heading(doc, "2  Related work", 1)
    heading(doc, "2.1  UAV airspace deconfliction", 2)
    body(
        doc,
        t(
            "Geometric methods compute forbidden velocity sets. Velocity obstacles (VO) identify colliding constant-velocity "
            "commands \\citep{fiorini1998vo}; reciprocal VO and ORCA restore oscillation-free multi-agent navigation under "
            "reciprocal assumptions \\citep{vandenberg2008rvo,vandenberg2011orca}. Potential fields are computationally light "
            "but admit local minima \\citep{khatib1986apf}. Sampling planners (RRT/RRT*) and graph search (A*) produce global "
            "paths when the world is known and slowly varying \\citep{lavalle1998rrt,hart1968astar}. Dynamic window methods "
            "respect actuator limits for short-horizon avoidance \\citep{fox1997dwa}. In low-altitude UAV traffic, recent work "
            "emphasizes decentralized onboard coordination with right-turn style consensus and classification of singular "
            "conflicts \\citep{yang2024indepth,yang2025c3r}, cooperative detection under future communication (e.g., 6G-oriented "
            "architectures) \\citep{li2022cooperative}, and centralized U-space conflict servers whose lookahead is finite "
            "\\citep{boronat2023uspace}. These methods are the correct baselines for interpretability; they are not, by themselves, "
            "closed-loop learners under partial observability.",
            key2n,
        ),
    )
    heading(doc, "2.2  Reinforcement learning for UAV collision avoidance", 2)
    body(
        doc,
        t(
            "Single-agent deep RL (DQN, PPO, SAC, DDPG) has been used for navigation and path planning "
            "\\citep{mnih2015human,schulman2017ppo,haarnoja2018sac,lillicrap2016ddpg,he2021explainable}. Attribution and related "
            "XAI tools have been applied to UAV DRL to inspect feature relevance and to support adversarial-anomaly detection "
            "\\citep{he2021explainable,hickling2023robust,cetin2023dasc}. These studies typically train one ego vehicle against "
            "scripted or weakly interactive traffic. They do not solve a cooperative Dec-POMDP among many learning UAVs, nor "
            "do they install a hard shield on the executed command.",
            key2n,
        ),
    )
    heading(doc, "2.3  Multi-agent reinforcement learning", 2)
    body(
        doc,
        t(
            "Dec-POMDPs capture cooperative control under local observations; they are computationally hard in general "
            "\\citep{bernstein2002decpomdp,oliehoek2016decpomdp}. CTDE is the dominant practical pattern \\citep{lowe2017maddpg}. "
            "MADDPG conditions critics on joint actions \\citep{lowe2017maddpg}; COMA uses a counterfactual baseline for credit "
            "assignment \\citep{foerster2018coma}; QMIX factorizes joint values with a monotonic mixer \\citep{rashid2018qmix}; "
            "MAPPO shows that carefully implemented PPO is a strong cooperative baseline \\citep{yu2022mappo}. Hierarchical "
            "graph-attention MARL has recently been applied to heterogeneous UAV separation \\citep{zhang2026hgmarl}. Swarm "
            "studies compare centralized, decentralized, and federated RL \\citep{ali2026benchmark}. Open issues that matter for "
            "deconfliction remain: non-stationarity, communication, partial observability, and the mismatch between "
            "reward-shaped “safety” and hard constraints.",
            key2n,
        ),
    )
    heading(doc, "2.4  Agentic AI", 2)
    body(
        doc,
        t(
            "Agentic UAV surveys distinguish reactive automation from systems that perceive, reason, plan, act, and adapt "
            "with goal persistence \\citep{sapkota2025agentic}. In this paper, “agentic” is used in that systems sense: ESAM-D "
            "is not a single feed-forward policy call. It maintains beliefs, projects risk, queries a policy, applies a shield, "
            "verbalizes a trace, and may yield to a human—then writes the outcome into a replay buffer. That is a stronger "
            "claim than “we trained MAPPO.” It is also a weaker claim than large-language-model tool-using agents: no LLM is "
            "required at runtime in the specified controller.",
            key2n,
        ),
    )
    heading(doc, "2.5  Explainable AI", 2)
    body(
        doc,
        t(
            "Model-level (intrinsic) explanations constrain the hypothesis class; post-hoc methods explain a trained black box. "
            "LIME and SHAP are canonical local attribution tools \\citep{ribeiro2016lime,lundberg2017shap}. Counterfactuals answer "
            "“what would have to change” \\citep{wachter2018cf}. Social-science accounts of explanation emphasize contrastive, "
            "selected causes \\citep{miller2019explanation}. Stakeholder analyses warn that XAI must serve operators, not only "
            "researchers \\citep{langer2021xai,gunning2019xai}. XRL surveys find a bias toward mimicking complex policies rather "
            "than designing transparent decision pipelines \\citep{puiutta2020xrl,heuillet2021xrl,bekkemoen2023xrl}. Experiential "
            "explanations for RL generate human-interpretable narratives from trajectories \\citep{alabdulkarim2025experiential}. "
            "For MARL deconfliction, attribution on raw pixels or states is insufficient if the safety-corrected action differs "
            "from the policy sample; explanations must bind to σ(a).",
            key2n,
        ),
    )
    heading(doc, "2.6  Safety-critical AI and shielded RL", 2)
    body(
        doc,
        t(
            "Safe RL may shape rewards, constrain expected costs, or block actions "
            "\\citep{garcia2015safe,altman1999cmdp,achiam2017cpo,alshiekh2018shield}. Constrained policy optimization approximately "
            "enforces cost limits during training \\citep{achiam2017cpo}. Shielding uses a safety specification to filter actions "
            "online, including k-step online variants for large state spaces \\citep{alshiekh2018shield,konighofer2022online}. In "
            "aviation, a shield cannot be a complete airworthiness case: the predictor inside the shield is a model. The correct "
            "scientific stance is runtime assurance relative to an explicit kinematic/separation model, not an unbounded formal "
            "proof of the physical aircraft.",
            key2n,
        ),
    )
    heading(doc, "2.7  Human-in-the-loop autonomous systems", 2)
    body(
        doc,
        t(
            "Shared autonomy and operator trust require that interventions be selective; flooding the operator destroys the "
            "value of automation. Confidence-aware override, explainable recommendations, and peer consistency checks appear "
            "in recent multi-UAV trust work \\citep{chen2025trustworthy}. This paper uses Ci as a scarce interrupt: the human is "
            "queried when the agent is epistemically weak, not on every tick.",
            key2n,
        ),
    )
    heading(doc, "2.8  Research gap", 2)
    body(
        doc,
        "Table 1 compares representative studies. The intersection of MARL deconfliction, runtime shielding, action-time "
        "XAI, belief/confidence, and HITL remains sparsely populated. X-AgentDeconflict is positioned in that cell as an "
        "architecture and protocol, not as a completed bake-off.",
    )

    add_table(
        doc,
        "Table 1  Critical comparison of selected verified publications. A mark indicates that the cited work substantially addresses the column, not that it solves the full X-AgentDeconflict problem. †Specified algorithmically; training campaign not included in this manuscript.",
        ["Study", "Year", "UAV/MA", "MARL", "XAI", "Safety", "HITL", "Major limitation"],
        [
            ["Fiorini & Shiller", "1998", "MA geom.", "–", "–", "geom.", "–", "Constant-velocity VO; no learning"],
            ["van den Berg et al.", "2011", "MA", "–", "–", "ORCA", "–", "Reciprocity assumptions"],
            ["Lowe et al. (MADDPG)", "2017", "MA", "yes", "–", "reward", "–", "Not aviation-shielded or explained"],
            ["Rashid et al. (QMIX)", "2018", "MA", "yes", "–", "–", "–", "Value mixing; not UAV deconfliction"],
            ["Foerster et al. (COMA)", "2018", "MA", "yes", "CF credit", "–", "–", "Counterfactual for credit, not operator XAI"],
            ["Alshiekh et al.", "2018", "–", "RL", "–", "shield", "–", "Not multi-UAV airspace"],
            ["He et al.", "2021", "UAV", "DRL", "attr.", "–", "–", "Single-agent planning"],
            ["Heuillet et al.", "2021", "–", "survey", "yes", "–", "–", "Survey, not a controller"],
            ["Boronat et al.", "2023", "UAV", "–", "–", "U-space", "–", "Central server; limited onboard agency"],
            ["Hickling et al.", "2023", "UAV", "DRL", "XRL", "adv.", "–", "Not cooperative MARL deconfliction"],
            ["Çetin et al.", "2023", "UAV", "DRL", "yes", "–", "–", "Explainability study, not shielded MARL"],
            ["Yang et al.", "2024", "UAV MA", "–", "–", "rules", "–", "Hand-designed coordination"],
            ["Chen & Chu", "2025", "UAV MA", "–", "conf.", "robust", "limited", "Not MARL+shield deconfliction"],
            ["Yang et al. (C3R)", "2025", "UAV MA", "–", "–", "class.+rules", "–", "No learned policy / XAI loop"],
            ["Alabdulkarim et al.", "2025", "–", "RL", "exper.", "–", "human", "Not UAV MARL"],
            ["Ali et al.", "2026", "UAV swarm", "RL", "–", "–", "–", "Benchmarking; not XAI/HITL"],
            ["Zhang et al.", "2026", "UAV swarm", "MARL", "–", "sep.", "–", "No action-time causal HITL stack"],
            ["This work", "–", "UAV MA", "yes†", "yes", "shield", "yes", "Full MARL numbers not yet reported"],
        ],
    )

    heading(doc, "3  Problem statement", 1)
    body(doc, "Informal problem. How can autonomous UAV agents make safe, efficient, coordinated, and explainable tactical deconfliction decisions in a dynamic, partially observable, communication-imperfect multi-agent airspace, while admitting meaningful human intervention when decision confidence is low?", first_line=False, italic=True)
    body(doc, "Formal problem. Let I = {1, …, n} be the set of UAV agents. Design a decentralized controller")
    eq(doc, "Γi :  Hi  ↦  (ai, Ei, Ci, Ii)")
    body(doc, "that, given the local history Hi, outputs an action ai, an explanation Ei, a confidence Ci ∈ [0, 1], and an intervention request Ii ∈ {0, 1}, such that:", first_line=False)
    for item in [
        "(Safety) Predicted pairwise distances satisfy dij(t) ≥ dmin whenever the shield model is valid, and shield interventions are logged when the MARL proposal would violate it.",
        "(Liveness / efficiency) Agents progress toward assigned goals when safety allows.",
        "(Coordination) Joint behavior reduces unresolved multi-conflicts relative to independent reactive rules, subject to experimental confirmation in a future campaign.",
        "(Explainability) Ei is a function of the same features that influenced σ(ai), produced within a latency budget Txai.",
        "(HITL) Ii = 1 iff Ci < τh (or an equivalent calibrated rule), and an operator command, if issued, replaces ai for that step.",
    ]:
        p = doc.add_paragraph(style="List Number")
        p.clear()
        set_run_font(p.add_run(item), size=12)
    body(
        doc,
        "Assumptions. (A1) Discrete time with step Δt. (A2) Kinematic or simplified dynamic UAV model during shielding "
        "(double-integrator or constant-velocity prediction over a short horizon H). (A3) Neighbors within communication "
        "range Rc may be dropped independently with probability ploss. (A4) Positions/velocities are observed with additive "
        "noise. (A5) Training may use a centralized critic; execution uses oi only. (A6) The human, when modeled, has a "
        "finite delay Th and may be simulated by a privileged heuristic in lieu of a user study. (A7) No wind-field "
        "identification is assumed unless added as a disturbance.",
    )
    body(
        doc,
        "Constraints. Separation dij ≥ dmin; speed and climb limits; optional geofence; computational budget per Δt on an "
        "embedded-class CPU/GPU; explanation length bounded; communication payload bounded.",
    )

    heading(doc, "4  Research objectives", 1)
    for o in [
        "O1  Specify an agentic layered architecture (perception, belief, MARL, shield, XAI, HITL, execution) with explicit interfaces.",
        "O2  Instantiate CTDE MARL (MAPPO as primary learner; MADDPG/independent PPO as alternatives) on a Dec-POMDP of tactical deconfliction.",
        "O3  Define and implement Bi and Ci under sensor and communication uncertainty.",
        "O4  Enforce a runtime separation shield σ with logged repairs.",
        "O5  Generate action-time causal and counterfactual explanations bound to σ(ai).",
        "O6  Gate operator alerts with τh and define override semantics.",
        "O7  Provide a reproducible evaluation protocol and open kinematic implementation; execute the full statistical campaign as a subsequent study.",
    ]:
        p = doc.add_paragraph(style="List Number")
        p.clear()
        set_run_font(p.add_run(o), size=12)

    heading(doc, "5  Research questions", 1)
    for q in [
        "RQ1. Does agentic MARL with a shield improve conflict resolution in dynamic multi-UAV scenes relative to independent MARL and to rule/ORCA-style baselines? (To be answered experimentally.)",
        "RQ2. Does belief/confidence modeling improve robustness under noise and packet loss relative to the same policy without Ci?",
        "RQ3. Can action-time explanations be generated within real-time budgets and remain faithful to shielded actions?",
        "RQ4. How does the full stack compare with MAPPO/MADDPG without XAI or shield (ablations)?",
        "RQ5. How does HITL at Ci < τh change safety, extra path length, and operator load (simulated or human)?",
        "RQ6. How do explanation completeness and consistency trade off against compute?",
    ]:
        p = doc.add_paragraph(style="List Bullet")
        p.clear()
        set_run_font(p.add_run(q), size=12)

    heading(doc, "6  Proposed system architecture", 1)
    body(doc, "Figure 1 summarizes X-AgentDeconflict.", first_line=False)
    add_figure(
        doc,
        FIG / "fig02_architecture.png",
        "Fig. 1  Overall X-AgentDeconflict architecture. Information flows from the environment through perception, belief, agentic MARL proposal, runtime shielding, explainability and optional human intervention, then execution and learning feedback.",
    )
    layers = [
        ("Environment layer. ", "UAVs with 3-D pose and velocity; static/dynamic obstacles; wind as process noise; a time-varying unit-disk communication graph of radius Rc. This layer is the source of ground-truth s used only by the training critic and by evaluation oracles."),
        ("Perception layer. ", "Each agent i estimates (x, y, z, v, ψ) (and optionally pitch/roll), detects neighbors Ni inside sensing range, and computes pairwise features: range, bearing, relative velocity, TTC, and a well-clear residual dij − dmin."),
        ("Belief / uncertainty layer. ", "From oi, the agent forms Bi(a | oi) (policy logits or a calibrated risk-to-action distribution) and Ci = f(Bi, noise, comms, prediction consistency)."),
        ("Agentic decision layer. ", "Reasoning: rank threats. Planning: short-horizon rollout of candidate maneuvers under the kinematic model. Policy: MARL actor πθi(a | oi). Action selection: sample or arg max."),
        ("Safety layer. ", t("For each candidate a, predict d̂ij(τ) for τ ≤ HΔt. If min d̂ij < dmin, mark a unsafe. The shield returns a feasible a^safe (nearest safe action, or a conservative climb/turn). This is runtime assurance, not a substitute for CPO-style training constraints \\citep{achiam2017cpo}, which may still be used during learning.", key2n)),
        ("Explainability layer. ", "Build a trace: selected maneuver; top-k causal features (closing UAV identity, TTC, shield fire); confidence; one counterfactual (“if UAV-j were not closing, hold would remain feasible”)."),
        ("HITL layer. ", "If Ci < τh, set Ii = 1 and present the trace. The operator may accept, override, or timeout (default: shield action)."),
        ("Execution layer. ", "Apply ai; receive ri; store (o, a, r, o′, E, C, I, 1shield) for training and audit."),
    ]
    for title, txt in layers:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
        p.paragraph_format.first_line_indent = Cm(0.75)
        r = p.add_run(title)
        set_run_font(r, size=12, italic=True, bold=True)
        r = p.add_run(txt)
        set_run_font(r, size=12)

    heading(doc, "7  Mathematical formulation", 1)
    heading(doc, "7.1  Dec-POMDP", 2)
    body(doc, t("The cooperative problem is a Dec-POMDP \\citep{oliehoek2016decpomdp}", key2n))
    eq(doc, "M = ⟨ I, S, {Ai}, T, {Ri}, {Ωi}, O, γ ⟩")
    body(doc, "S is the joint physical state; Ai is agent i’s discrete (or discretized) action set; T(s′ | s, a) is the transition kernel including noise; Ωi observations; O the observation kernel; γ ∈ (0, 1) the discount.", first_line=False)
    body(doc, "State.")
    eq(doc, "si = [xi, yi, zi, vi, θi, φi, ψi, gi],    s = (s1, …, sn, senv)")
    body(doc, "gi is the current goal waypoint; senv holds obstacles and wind.", first_line=False)
    body(doc, "Observation.")
    eq(doc, "oi = [si^noisy,  Ni,  Ci^comm,  Ui]")
    body(doc, "where Ni is a padded neighbor tensor, Ci^comm are link flags, and Ui summarizes uncertainty (noise std, packet-loss estimate).", first_line=False)
    body(doc, "Actions. A compact discrete set is used in the reference implementation (hold, accelerate, decelerate, yaw ±, climb, descend, and composite maneuvers). Continuous Δv and Δψ can replace this set when using MADDPG/SAC.")
    body(doc, "Collision risk. For pair (i, j),")
    eq(doc, "dij = ‖pi − pj‖,    TTCij = −⟨pj − pi, vj − vi⟩ / ‖vj − vi‖²   (if closing; else +∞)")
    body(doc, "A scalar risk used in rewards is", first_line=False)
    eq(doc, "ρij = exp(−dij / dnear) + 1[TTCij < Th] (Th − TTCij) / Th")
    body(doc, "Reward.")
    eq(doc, "Ri = ws Rs_i + wc Rc_i + we Re_i + wr Rr_i + wx Rx_i")
    body(doc, "Rs penalizes dij < dmin and near-misses; Rc rewards resolved conflicts (e.g., reduction in the number of pairs with TTC < Th); Re is progress to goal minus path-length/energy proxies; Rr penalizes predicted ρij; Rx is a small penalty on explanation length or shield-churn. Weights are hyperparameters, not data-derived claims.", first_line=False)
    body(doc, "Belief and confidence. Let ℓi(a) be actor logits or heuristic utilities. Bi(a | oi) = softmax(ℓi / τ).")
    eq(doc, "Ci = clip[0,1]( α1 (1 − H(Bi)/log|A|) + α2 (1 − p̂loss) + α3 /(1 + σpos) + α4 ξi )")
    body(doc, "where H is Shannon entropy and ξi measures agreement between the predicted next separation under a and a short ensemble of noisy rollouts (prediction consistency).", first_line=False)
    body(doc, "Safety shield. Let Safei(oi) = { a ∈ Ai : d̂ij(τ; a) ≥ dmin  ∀ j, ∀ τ ≤ HΔt }.")
    eq(doc, "σi(a, oi) = a  if a ∈ Safei(oi);  else  arg max_{a′ ∈ Safei} d̂min(a′)  (or a reserved conservative action if Safe is empty)")
    body(doc, "Empty Safe is a residual risk event: log, climb/stop if modeled, and raise Ii = 1.", first_line=False)
    body(doc, "HITL.")
    eq(doc, "Ii = 1[Ci < τh]")

    heading(doc, "8  Proposed algorithm: ESAM-D", 1)
    body(doc, "Algorithm 1  ESAM-D (inference step for agent i)", first_line=False, italic=True, bold=True)
    steps = [
        "Require: local oi, policy πθi, shield σi, threshold τh",
        "Detect neighbors; compute risk features",
        "Bi ← softmax(ℓi(oi))",
        "Ci ← f(Bi, Ui)",
        "a^raw ∼ πθi(· | oi)   (or arg max)",
        "a ← σi(a^raw, oi)",
        "Ei ← Explain(oi, a^raw, a, Bi, Ci)",
        "If Ci < τh then Ii ← 1; display (a, Ei, Ci); a ← operator or timeout default; else Ii ← 0",
        "Execute a; observe ri, oi′",
        "Append transition and audit tuple to buffers",
    ]
    for s in steps:
        p = doc.add_paragraph(style="List Number")
        p.clear()
        set_run_font(p.add_run(s), size=11)
    body(
        doc,
        t(
            "Training procedure (CTDE). Roll out decentralized actors with the shield on (recommended) so that the policy "
            "learns in the shielded MDP, which preserves convergence conditions discussed for shields \\citep{alshiekh2018shield}. "
            "Update MAPPO-style clipped surrogates with a centralized critic Vφ(s) or counterfactual critic "
            "\\citep{yu2022mappo,foerster2018coma}. Optionally add a CPO-like cost for empirical violation rate "
            "\\citep{achiam2017cpo} as a soft complement to σ.",
            key2n,
        ),
    )
    body(
        doc,
        "Time complexity (inference, n agents, k = |A|, H horizon, m neighbors). Neighbor listing O(n²) naive or O(n log n) "
        "with a spatial hash. Per agent, shield evaluation O(k m H). Explanation O(m + k). Actor forward pass O(P) in "
        "parameter count P. Dominant term in dense traffic: O(n² + n k m H + nP).",
    )
    body(doc, "Space complexity. Policy/critic parameters P; replay/on-policy buffer O(B · dim o); per-step audit log O(n).")
    body(doc, "A reference kinematic implementation of inference (heuristic actor stand-in, shield, explanations, HITL flag) is provided in the accompanying experiments/ directory.")
    add_figure(
        doc,
        FIG / "fig04_pipeline.png",
        "Fig. 2  ESAM-D inference pipeline: observe, form beliefs, sample a policy action, apply the safety shield, generate an explanation, optionally query a human, then execute.",
    )

    heading(doc, "9  Explainability framework", 1)
    body(doc, "For each executed decision the module emits a fixed schema:", first_line=False)
    body(doc, "Decision: climb (example).", first_line=False, italic=True)
    body(doc, "Reason: UAV-03 is a right-side closer with decreasing dij; TTC below Th; the raw policy action failed the predicted dmin test; the alternative altitude command maximizes predicted d̂min among feasible actions.", first_line=False, italic=True)
    body(doc, "Confidence: Ci (displayed to two decimals).", first_line=False, italic=True)
    body(doc, "Counterfactual: If UAV-03 were not on a closing geometry, maintaining altitude would remain feasible.", first_line=False, italic=True)
    body(
        doc,
        t(
            "Generation is rule-structured over the same tensors used by σ and Bi: identity of the minimizing pair, TTC, "
            "whether the shield fired, and the top action-probability gap. This is an intrinsic, model-based explanation of "
            "the safety-aware stack, optionally supplemented by Kernel SHAP on the actor logits when compute allows "
            "\\citep{lundberg2017shap}. Faithfulness is defined as agreement between stated causes and (i) shield predicates "
            "and (ii) finite differences of ℓi under ablation of the cited neighbor. Latency is the wall-clock time of "
            "Explain(·). Completeness is the fraction of shield-fire events that mention the offending pair.",
            key2n,
        ),
    )

    heading(doc, "10  Human-in-the-loop mechanism", 1)
    add_figure(
        doc,
        FIG / "fig08_hitl.png",
        "Fig. 3  Confidence-guided human-in-the-loop gate. Intervention is requested when Ci < τh; the operator sees action, threats, confidence, and a counterfactual.",
        width=5.8,
    )
    body(
        doc,
        "When Ii = 1, the operator display contains: recommended a^safe, raw a^raw if different, neighbor tracks, Ci, Ei, "
        "and time remaining Th. Override replaces ai for that step; the tuple is stored with a human flag for optional "
        "imitation or constraint-loss terms. Trust is not claimed from Ci alone; a future user study should measure "
        "calibrated trust, NASA-TLX (or equivalent) workload, and override quality. In simulation, a privileged operator "
        "heuristic stands in for RQ5 until humans are recruited. This manuscript does not report a human-subjects study.",
    )

    heading(doc, "11  Experimental methodology", 1)
    body(doc, "Status. This section is a reproducible protocol. The accompanying code runs a kinematic environment, baselines, shield, and explanation traces. It does not complete MAPPO training in AirSim.")
    body(doc, t(
        "Tools and roles. Python/NumPy: kinematic Dec-POMDP and metrics. PyTorch: intended MAPPO/MADDPG learners (optional). "
        "Gymnasium/PettingZoo: standard MARL API wrapping \\citep{terry2021pettingzoo}. AirSim: high-fidelity vehicle rendering "
        "and simple physics when moving beyond kinematics \\citep{shah2018airsim}. ROS/ROS2: onboard software integration and "
        "MAVLink bridging. NS-3 (optional): packet-level communication impairments beyond i.i.d. loss.",
        key2n,
    ))
    body(doc, "Scenarios. (S1) two-UAV head-on; (S2) four-UAV random crossing; (S3) high-density (≥ 8 UAVs); (S4) dynamic obstacles; (S5) ploss > 0; (S6) sensor noise; (S7) star/multi-conflict; (S8) HITL-enabled with τh.")

    heading(doc, "12  Baseline algorithms", 1)
    body(doc, t(
        "Baselines are chosen because they instantiate distinct hypotheses, not to inflate a table: (B1) right-of-way / "
        "climb-turn rule-based deconfliction \\citep{yang2024indepth}; (B2) A* on a static occupancy snapshot \\citep{hart1968astar}—"
        "unfair in fully dynamic scenes, included as a planning reference; (B3) RRT in the same snapshot \\citep{lavalle1998rrt}; "
        "(B4) VO/ORCA-style velocity selection \\citep{fiorini1998vo,vandenberg2011orca}; (B5) independent DQN/PPO "
        "\\citep{mnih2015human,schulman2017ppo}; (B6) MADDPG \\citep{lowe2017maddpg}; (B7) MAPPO \\citep{yu2022mappo}; (B8) CPO or "
        "cost-shaped safe RL without an explicit shield \\citep{achiam2017cpo}; (B9) MARL without explanations; (B10) MARL without "
        "σ. Primary scientific contrasts: B1 vs. ESAM-D (learning+agency), B7 vs. ESAM-D (shield+XAI+HITL increment), B10 vs. "
        "ESAM-D (value of σ).",
        key2n,
    ))

    heading(doc, "13  Evaluation metrics", 1)
    body(
        doc,
        "Safety: collision rate, near-miss rate (dnear), minimum separation, TTC distribution, shield-detected violations. "
        "Performance: success (all goals), mission time, path length, energy proxy Σ‖a‖², decision latency. Coordination: "
        "time until all TTCij > Th, extra delay vs. unconstrained, communication bytes. Robustness: the same metrics under "
        "(S5)–(S6) and agent dropout. Explainability: explanation latency, completeness, consistency (identical o ⇒ similar E), "
        "faithfulness proxy (neighbor ablation), optional human comprehension scores. HITL: intervention frequency, simulated "
        "response delay, override success, workload proxy (alerts per minute).",
    )

    heading(doc, "14  Ablation study", 1)
    body(
        doc,
        "(A0) full stack; (A1) no XAI (silent policy); (A2) no shield; (A3) no belief, uniform Bi; (A4) no Ci (never/always "
        "interrupt); (A5) no HITL; (A6) MAPPO only. A1 tests whether explanations change control (they should not, unless Rx "
        "is active). A2 tests hard safety. A3–A4 test uncertainty. A5 tests operator gating. A6 is the MARL backbone.",
    )

    heading(doc, "15  Results", 1)
    body(
        doc,
        "No experimental campaign results are reported. Tables 2–7 are templates. Filling them with invented means, "
        "percentages, or p-values would be scientific misconduct. After a multi-seed study, authors should report mean ± std, "
        "95% confidence intervals, and tests as in Section 16.",
        first_line=False,
        bold=True,
    )

    add_table(
        doc,
        "Table 2  Simulation parameters (reference kinematic configuration; not an optimized operating point).",
        ["Parameter", "Value"],
        [
            ["Δt", "0.1 s"],
            ["Episode horizon", "400 steps"],
            ["World box", "200 × 200 × 80 m"],
            ["dmin, dnear", "8 m, 16 m"],
            ["Th (TTC horizon)", "8 s"],
            ["vmax, climb limit", "12 m/s, 4 m/s"],
            ["Rc", "60 m"],
            ["τh", "0.55 (to be calibrated)"],
            ["Intended evaluation seeds", "10 independent seeds (protocol)"],
        ],
    )
    add_table(
        doc,
        "Table 3  Template: comparison with baselines (mean ± std over seeds). Cells remain empty until the campaign is run.",
        ["Method", "Success ↑", "Collisions ↓", "Min sep. ↑", "Latency ↓"],
        [
            ["Rule-based", "—", "—", "—", "—"],
            ["ORCA/VO", "—", "—", "—", "—"],
            ["Independent PPO", "—", "—", "—", "—"],
            ["MADDPG", "—", "—", "—", "—"],
            ["MAPPO", "—", "—", "—", "—"],
            ["MAPPO+CPO-style cost", "—", "—", "—", "—"],
            ["ESAM-D (proposed)", "—", "—", "—", "—"],
        ],
    )
    add_table(
        doc,
        "Table 4  Template: safety performance by scenario.",
        ["Scenario", "Collision rate", "Near-miss rate", "Min dij"],
        [["S1–S8", "—", "—", "—"]],
    )
    add_table(
        doc,
        "Table 5  Template: computational performance.",
        ["Component", "Mean latency (ms)", "Notes"],
        [["Actor", "—", ""], ["Shield", "—", ""], ["Explain", "—", ""]],
    )
    add_table(
        doc,
        "Table 6  Template: explainability metrics.",
        ["Setting", "Latency", "Completeness", "Consistency", "Faithfulness"],
        [["Full XAI", "—", "—", "—", "—"]],
    )
    add_table(
        doc,
        "Table 7  Template: ablation study.",
        ["Variant", "Safety", "Success", "Interventions"],
        [["A0–A6", "—", "—", "—"]],
    )

    heading(doc, "16  Statistical validation", 1)
    body(doc, t(
        "MARL is seed-sensitive \\citep{yu2022mappo}. A credible study must: fix a seed list; report mean and standard "
        "deviation; compute t- or Mann–Whitney intervals as appropriate; pre-register the primary metric (e.g., collision "
        "rate on S7); control family-wise error if many scenarios are tested; and publish learning curves. Effect sizes "
        "(e.g., Cliff’s δ or Cohen’s d on a pre-specified contrast) should accompany p-values. Without this, “MARL improved "
        "safety” is anecdotal.",
        key2n,
    ))

    heading(doc, "17  Discussion", 1)
    body(doc, t(
        "Interpretation in this manuscript is architectural, not empirical. Relative to rule/ORCA methods, ESAM-D is "
        "designed to adapt when neighbors are learning and when information is missing—at the cost of training burden and "
        "weaker a priori guarantees. Relative to bare MAPPO, the shield shifts failures from hard collisions toward extra "
        "path length and shield-churn; whether that trade-off is acceptable is an experimental question. Explainability "
        "adds latency; the design keeps Explain linear in neighbors so that XAI is not a SHAP-only path. Communication loss "
        "should depress Ci and increase Ii, which is a testable robustness signature. Scalability is limited by O(n²) naive "
        "sensing; graph attention as in \\citep{zhang2026hgmarl} is a compatible upgrade. None of these statements is a "
        "measured finding of the present text.",
        key2n,
    ))

    heading(doc, "18  Threats to validity", 1)
    body(doc, t(
        "Internal: kinematic truth, seed sets, and τh can dominate outcomes; shield horizon H can hide collisions beyond "
        "HΔt. External: sim-to-real gap (aerodynamics, GNSS, downwash, visual tracking). Construct: token-level explanation "
        "metrics may not equal operator understanding \\citep{miller2019explanation,langer2021xai}. Reproducibility: depends "
        "on releasing seeds, configs, and code (this repository’s kinematic layer is a start).",
        key2n,
    ))

    heading(doc, "19  Limitations", 1)
    body(
        doc,
        "The work is simulation-oriented; no flight-test is reported. The shield’s guarantees are relative to its predictor, "
        "not to the physical vehicle. Discrete actions under-represent continuous inner-loop control. HITL evaluation is "
        "specified, not conducted with humans. Certification (e.g., DAL arguments, DO-178C, aviation authorities) is out of "
        "scope. Generalization to mixed manned/unmanned airspace and non-cooperative fast jets is not claimed. Agentic "
        "behavior here does not include open-ended tool use or natural-language mission negotiation.",
    )

    heading(doc, "20  Future work", 1)
    body(doc, t(
        "Hardware-in-the-loop and outdoor flights; digital twins of a specific vertiport; larger n with graph MARL; 5G/6G "
        "models as in cooperative CDR studies \\citep{li2022cooperative}; federated MARL \\citep{ali2026benchmark}; tighter "
        "integration with temporal-logic shields; neuro-symbolic rules inside σ; causal XAI beyond local counterfactuals; "
        "adaptive τh; and systematic sim-to-real.",
        key2n,
    ))

    heading(doc, "21  Conclusion", 1)
    body(
        doc,
        "Tactical deconfliction among autonomous UAVs is a partially observable, safety-critical multi-agent problem in "
        "which purely geometric rules lack adaptivity and purely neural policies lack operational transparency. This paper "
        "presented X-AgentDeconflict and ESAM-D: a Dec-POMDP formulation, a CTDE learning path, a runtime separation shield, "
        "belief-based confidence, action-time explanations bound to executed commands, and confidence-gated human "
        "intervention. The evaluation design, baselines, metrics, and open kinematic implementation make the proposal "
        "testable. No numerical superiority is claimed in this manuscript. Completing the multi-seed MARL campaign, "
        "high-fidelity simulation, and—if humans are involved—an ethically approved user study is the necessary next step "
        "before any deployment argument.",
    )

    heading(doc, "Appendix A  Reproducibility protocol", 1)
    body(doc, "Hardware (to be recorded on the training machine): CPU/GPU model, RAM, CUDA version.")
    body(doc, "Software: Python 3.10+; NumPy; matplotlib for schematics; optional PyTorch, Gymnasium, PettingZoo, AirSim, ROS2.")
    body(doc, t(
        "Hyperparameters (MAPPO training—intended, not tuned here). Follow \\citep{yu2022mappo} as a starting point: "
        "clipping ε = 0.2, GAE λ = 0.95, γ = 0.99, actor/critic MLPs (e.g., 128–128), Adam learning rates on the order of "
        "10⁻⁴ to 5·10⁻⁴, batch size equal to rollout length × parallel environments, 10 evaluation seeds.",
        key2n,
    ))
    body(doc, "Evaluation protocol. For each method × scenario × seed, Nep rollouts (protocol suggestion: 50). Primary safety metric: collisions per episode on S7. Secondary: success, min separation, explanation latency. Do not cherry-pick seeds.")

    heading(doc, "Statements and declarations", 1)
    for title, txt in [
        ("Funding. ", "The author received no specific funding for this work."),
        ("Competing interests. ", "The author declares no competing interests."),
        ("Author contributions. ", "D.K.G. conceived the architecture, wrote the manuscript, and implemented the kinematic reference software."),
        ("Data availability. ", "No experimental datasets are reported. Scenario generators and metric templates are in the accompanying repository."),
        ("Code availability. ", "Reference code is provided in the experiments/ directory of the project repository."),
        ("Ethics approval. ", "No human participants, identifiable data, or animal studies are reported. A future operator study would require institutional ethics review and informed consent."),
        ("Use of large language models. ", "Large language models were used to assist with drafting, structuring, and code scaffolding, consistent with Springer Nature guidance that LLMs do not qualify as authors. Bibliographic records were checked against publisher metadata. The corresponding author remains accountable for the text, mathematics, and the absence of fabricated results."),
    ]:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
        r = p.add_run(title)
        set_run_font(r, size=12, bold=True)
        r = p.add_run(txt)
        set_run_font(r, size=12)

    heading(doc, "References", 1)
    for i, k in enumerate(order, 1):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.75)
        p.paragraph_format.first_line_indent = Cm(-0.75)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.15
        run = p.add_run(format_ref(i, bib[k]))
        set_run_font(run, size=10)

    doc.save(OUT)
    print(f"Wrote {OUT} ({OUT.stat().st_size} bytes), {len(order)} references")


if __name__ == "__main__":
    main()
