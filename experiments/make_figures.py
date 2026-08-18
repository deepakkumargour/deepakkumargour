"""Publication-style schematic figures (architecture, not experimental results)."""

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

FIG = Path(__file__).resolve().parents[1] / "manuscript" / "figures"
FIG.mkdir(parents=True, exist_ok=True)


def box(ax, x, y, w, h, text, fc="#dbeafe", ec="#1e3a5f"):
    p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                       facecolor=fc, edgecolor=ec, linewidth=1.4)
    ax.add_patch(p)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=8,
            color="#0f172a", wrap=True)


def arrow(ax, x1, y1, x2, y2):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="->", mutation_scale=10,
                                 linewidth=1.1, color="#334155"))


def fig_architecture():
    fig, ax = plt.subplots(figsize=(11.2, 7.2))
    ax.set_xlim(0, 11)
    ax.set_ylim(0, 7.2)
    ax.axis("off")
    ax.set_title("X-AgentDeconflict: layered architecture", fontsize=12, pad=8)
    layers = [
        (0.3, 6.2, "Environment layer\nUAVs, obstacles, weather, comms, dynamic airspace", "#fee2e2"),
        (0.3, 5.2, "Perception layer\npose, velocity, neighbors, collision-risk features", "#ffedd5"),
        (0.3, 4.2, "Belief / uncertainty layer\nB_i(a|o_i), sensor/comm uncertainty, confidence C_i", "#fef9c3"),
        (0.3, 3.2, "Agentic decision layer\nreason–plan–MAPPO policy–action proposal", "#dcfce7"),
        (0.3, 2.2, "Safety layer\nseparation constraints, runtime shield, action repair", "#e0e7ff"),
        (0.3, 1.2, "Explainability + HITL layer\ncausal/counterfactual text, confidence alerts, override", "#f3e8ff"),
        (0.3, 0.25, "Execution layer\ntrajectory command, reward, policy update", "#e2e8f0"),
    ]
    for y, (x, yy, t, c) in enumerate(layers):
        box(ax, 0.4, yy, 6.4, 0.85, t, c)
        if y < len(layers) - 1:
            arrow(ax, 3.6, yy, 3.6, layers[y + 1][1] + 0.85)
    box(ax, 7.2, 4.6, 3.4, 1.6, "Centralized training\n(shared critic / MAPPO)\nDecentralized execution\n(local actor + shield)", "#dbeafe")
    box(ax, 7.2, 2.4, 3.4, 1.6, "Logs for audit\ndecision trace, C_i,\nshield events, operator I_i", "#f8fafc")
    box(ax, 7.2, 0.4, 3.4, 1.5, "Feedback\nR = weighted safety,\ncoordination, efficiency,\nrisk, explanation cost", "#f1f5f9")
    fig.tight_layout()
    fig.savefig(FIG / "fig02_architecture.png", dpi=200)
    fig.savefig(FIG / "fig02_architecture.pdf")
    plt.close()


def fig_pipeline():
    fig, ax = plt.subplots(figsize=(11, 3.8))
    ax.set_xlim(0, 11)
    ax.set_ylim(0, 4)
    ax.axis("off")
    ax.set_title("ESAM-D inference pipeline", fontsize=12)
    items = [
        (0.2, "Observe\no_i"),
        (1.9, "Belief\nB_i"),
        (3.6, "Policy\na~π"),
        (5.3, "Shield\nσ(a)"),
        (7.0, "Explain\nE_i"),
        (8.7, "HITL\nI_i"),
    ]
    for i, (x, t) in enumerate(items):
        box(ax, x, 1.4, 1.5, 1.3, t, "#dbeafe")
        if i < len(items) - 1:
            arrow(ax, x + 1.5, 2.05, items[i + 1][0], 2.05)
    box(ax, 3.2, 0.25, 4.6, 0.85, "Execute a_i^safe  →  environment transition  →  reward / trace", "#e2e8f0")
    fig.tight_layout()
    fig.savefig(FIG / "fig04_pipeline.png", dpi=200)
    fig.savefig(FIG / "fig04_pipeline.pdf")
    plt.close()


def fig_hitl():
    fig, ax = plt.subplots(figsize=(8.5, 4.2))
    ax.set_xlim(0, 8.5)
    ax.set_ylim(0, 4.2)
    ax.axis("off")
    ax.set_title("Confidence-guided human intervention", fontsize=12)
    box(ax, 0.4, 2.5, 2.2, 1.2, "Compute C_i", "#dbeafe")
    box(ax, 3.2, 2.5, 2.2, 1.2, "C_i ≥ τ_h\nautonomy", "#dcfce7")
    box(ax, 6.0, 2.5, 2.1, 1.2, "C_i < τ_h\nalert operator", "#fee2e2")
    box(ax, 2.0, 0.4, 4.5, 1.4, "Operator display: action, threats, TTC,\nconfidence, counterfactual, override", "#f8fafc")
    arrow(ax, 2.6, 3.1, 3.2, 3.1)
    fig.tight_layout()
    fig.savefig(FIG / "fig08_hitl.png", dpi=200)
    fig.savefig(FIG / "fig08_hitl.pdf")
    plt.close()


if __name__ == "__main__":
    fig_architecture()
    fig_pipeline()
    fig_hitl()
    print("Wrote figures to", FIG)
