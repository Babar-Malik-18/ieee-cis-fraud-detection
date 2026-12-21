"""Generate the three conceptual figures of the manuscript.

  fig1_research_overview.png      introductory view: one blocking threshold vs four risk tiers
  fig2_proposed_methodology.png   system diagram 1: proposed methodology (overview)
  fig3_detailed_methodology.png   system diagram 2: detailed methodology (working pipeline)

The two system diagrams show steps and flow only (no example values), as the
writing guide requires. Run:  python paper/scripts/fig_methodology.py
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle  # noqa: E402

OUT = Path(__file__).resolve().parents[1]

INK = "#0f172a"
SUB = "#334155"
EDGE = "#475569"
# stage colours (fill, border)
BLUE = ("#dbeafe", "#1d4ed8")
TEAL = ("#ccfbf1", "#0f766e")
PURPLE = ("#ede9fe", "#6d28d9")
AMBER = ("#fef3c7", "#b45309")
GREEN = ("#dcfce7", "#15803d")
ROSE = ("#ffe4e6", "#be123c")
SLATE = ("#f1f5f9", "#475569")
TIER = {"LOW": "#16a34a", "MEDIUM": "#eab308", "HIGH": "#f97316", "CRITICAL": "#dc2626"}

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})


def box(ax, x, y, w, h, title, lines=(), col=SLATE, tsize=9.2, lsize=8.4, step=None):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.004,rounding_size=0.012",
                                fc=col[0], ec=col[1], lw=1.4))
    n = len(lines)
    step = step if step is not None else min(0.052, (h - 0.06) / max(n, 1))
    title_h = 0.05
    top = y + h / 2 + (n * step + 0.012 + title_h) / 2 - title_h if n else y + h / 2 - title_h / 2
    ax.text(x + w / 2, top, title, ha="center", va="bottom", fontsize=tsize, weight="bold", color=INK)
    for i, line in enumerate(lines):
        ax.text(x + w / 2, top - 0.012 - (i + 0.5) * step, line, ha="center", va="center",
                fontsize=lsize, color=SUB)


def arrow(ax, p, q, color=EDGE, ls="-", rad=0.0, lw=1.4):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=13, lw=lw, color=color,
                                 linestyle=ls, connectionstyle=f"arc3,rad={rad}", shrinkA=2, shrinkB=2))


def lane(ax, y, h, label, col):
    ax.add_patch(FancyBboxPatch((0.005, y), 0.99, h, boxstyle="round,pad=0.0,rounding_size=0.01",
                                fc=col[0], ec=col[1], lw=1.0, alpha=0.35))
    ax.text(0.014, y + h - 0.012, label, ha="left", va="top", fontsize=10, weight="bold", color=col[1])


def research_overview() -> None:
    fig, ax = plt.subplots(figsize=(9.0, 3.3), dpi=220)
    ax.set_xlim(-0.40, 1.03)
    ax.set_ylim(-0.02, 1.10)
    ax.axis("off")

    # left: input transactions (fraud is a thin minority) and the model
    ax.add_patch(Rectangle((-0.38, 0.30), 0.06, 0.60, fc="#cbd5e1", ec=EDGE, lw=1))
    ax.add_patch(Rectangle((-0.38, 0.30), 0.06, 0.025, fc=TIER["CRITICAL"], ec=EDGE, lw=1))
    ax.text(-0.35, 0.25, "Transactions\n(fraud is rare)", ha="center", va="top", fontsize=8.6, color=SUB)
    ax.add_patch(FancyBboxPatch((-0.25, 0.42), 0.16, 0.36, boxstyle="round,pad=0.006,rounding_size=0.02",
                                fc=PURPLE[0], ec=PURPLE[1], lw=1.4))
    ax.text(-0.17, 0.60, "Model:\nfraud\nprobability\nand reasons", ha="center", va="center", fontsize=8.0,
            weight="bold", color=INK)
    arrow(ax, (-0.315, 0.60), (-0.255, 0.60))
    arrow(ax, (-0.085, 0.66), (-0.015, 0.785))
    arrow(ax, (-0.085, 0.54), (-0.015, 0.305))

    def band(y, segs, title):
        ax.text(0.0, y + 0.19, title, ha="left", va="bottom", fontsize=9.5, weight="bold", color=INK)
        for a, b, colr, lab in segs:
            ax.add_patch(Rectangle((a, y), b - a, 0.17, fc=colr, ec="white", lw=2))
            ax.text((a + b) / 2, y + 0.085, lab, ha="center", va="center", fontsize=8.2, color="white",
                    weight="bold", linespacing=1.1)

    band(0.70, [(0.0, 0.5, "#64748b", "Approve"), (0.5, 1.0, "#991b1b", "Block")],
         "Single blocking threshold (baseline)")
    band(0.22, [(0.0, 0.2, TIER["LOW"], "LOW\napprove"), (0.2, 0.5, TIER["MEDIUM"], "MEDIUM\npassive check"),
                (0.5, 0.8, TIER["HIGH"], "HIGH\nstep-up check"), (0.8, 1.0, TIER["CRITICAL"], "CRITICAL\nhold")],
         "Four risk tiers, each with an explanation (this research)")
    for xx in (0.0, 0.2, 0.5, 0.8, 1.0):
        ax.plot([xx, xx], [0.18, 0.22], color=EDGE, lw=1)
        ax.text(xx, 0.16, f"{xx:.1f}", ha="center", va="top", fontsize=8.5, color=SUB)
    ax.text(0.5, 0.06, "Predicted fraud probability", ha="center", va="top", fontsize=9, color=SUB)
    fig.savefig(OUT / "fig1_research_overview.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def proposed_methodology() -> None:
    fig, ax = plt.subplots(figsize=(9.6, 3.9), dpi=220)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    w, h, y1, y2 = 0.215, 0.30, 0.60, 0.12
    xs = [0.015, 0.265, 0.515, 0.765]
    top = [("Data acquisition", ["IEEE-CIS transactions", "identifier and target", "columns separated"], BLUE),
           ("Leakage-safe split", ["stratified train/test", "split before any", "statistic is computed"], TEAL),
           ("Feature construction", ["out-of-fold target", "encoding, frequency", "encoding, medians"], TEAL),
           ("Model training", ["class-balanced", "Random Forest;", "XGBoost for comparison"], PURPLE)]
    bot = [("Evaluation", ["accuracy, precision, recall,", "F1-score, ROC-AUC,", "alert precision"], GREEN),
           ("Deployment", ["containerized services,", "CI quality gate,", "cloud host"], SLATE),
           ("Risk tiers", ["probability mapped", "to four tiers and", "their controls"], AMBER),
           ("Explanation", ["Saabas contribution", "of each feature", "along tree paths"], ROSE)]
    for x, (t, ls, c) in zip(xs, top):
        box(ax, x, y1, w, h, t, ls, c)
    for x, (t, ls, c) in zip(xs, bot):
        box(ax, x, y2, w, h, t, ls, c)
    for i in range(3):
        arrow(ax, (xs[i] + w, y1 + h / 2), (xs[i + 1], y1 + h / 2))
        arrow(ax, (xs[i + 1], y2 + h / 2), (xs[i] + w, y2 + h / 2))
    arrow(ax, (xs[3] + w / 2, y1), (xs[3] + w / 2, y2 + h))
    fig.savefig(OUT / "fig2_proposed_methodology.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def detailed_methodology() -> None:
    fig, ax = plt.subplots(figsize=(10.0, 7.0), dpi=220)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    # lane 1: offline training
    lane(ax, 0.69, 0.30, "Offline training", TEAL)
    bw, bh, by = 0.168, 0.215, 0.71
    bx = [0.022, 0.218, 0.414, 0.610, 0.806]
    off = [("Raw dataset", ["identifier removed,", "label kept apart"]),
           ("Stratified split", ["training and", "held-out test sets"]),
           ("Train-only encoding", ["out-of-fold target", "rates, frequencies,", "medians"]),
           ("Model fitting", ["class-balanced", "Random Forest"]),
           ("Model bundle", ["forest, encoders,", "medians, column", "order"])]
    for x, (t, ls) in zip(bx, off):
        box(ax, x, by, bw, bh, t, ls, TEAL, tsize=8.2, lsize=7.8, step=0.036)
    for i in range(4):
        arrow(ax, (bx[i] + bw, by + bh / 2), (bx[i + 1], by + bh / 2))

    # lane 2: online scoring
    lane(ax, 0.355, 0.315, "Online scoring and prevention", PURPLE)
    oy, oh = 0.38, 0.235
    ox = bx
    onl = [("Analyst dashboard", ["manual entry,", "catalog or file", "upload"], BLUE),
           ("REST API", ["authenticate,", "validate input,", "strip label fields"], BLUE),
           ("Feature builder", ["apply stored", "encoders and", "medians"], PURPLE),
           ("Score and explain", ["fraud probability,", "Saabas contribution", "per feature"], ROSE),
           ("Tier and controls", ["assign risk tier,", "select controls,", "store decision"], AMBER)]
    for x, (t, ls, c) in zip(ox, onl):
        box(ax, x, oy, bw, oh, t, ls, c, tsize=8.2, lsize=7.8, step=0.036)
    for i in range(4):
        arrow(ax, (ox[i] + bw, oy + oh / 2), (ox[i + 1], oy + oh / 2))
    # bundle feeds the online scorer; analyst feedback returns to the bundle through retraining
    arrow(ax, (bx[4] + bw * 0.25, by), (ox[3] + bw * 0.55, oy + oh), color=TEAL[1], rad=0.15)
    arrow(ax, (ox[4] + bw * 0.80, oy + oh), (bx[4] + bw * 0.80, by), color=AMBER[1], ls="--")
    ax.text(bx[4] + bw * 0.76, 0.665, "feedback,\nretraining", ha="right", va="center", fontsize=7.8,
            style="italic", color=AMBER[1])

    # lane 3: delivery
    lane(ax, 0.02, 0.315, "Delivery and operation", SLATE)
    dy, dh = 0.045, 0.235
    dx = bx
    dev = [("Version control", ["feature branches,", "merge to main"], SLATE),
           ("Service pipelines", ["path-filtered tests", "per service"], SLATE),
           ("Quality gate", ["full stack started,", "end-to-end tests"], GREEN),
           ("Image registry", ["versioned images", "published only", "after the gate"], SLATE),
           ("Cloud host", ["containers on a", "private network,", "TLS, configuration"], SLATE)]
    for x, (t, ls, c) in zip(dx, dev):
        box(ax, x, dy, bw, dh, t, ls, c, tsize=8.2, lsize=7.8, step=0.036)
    for i in range(4):
        arrow(ax, (dx[i] + bw, dy + dh / 2), (dx[i + 1], dy + dh / 2))
    fig.savefig(OUT / "fig3_detailed_methodology.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    research_overview()
    proposed_methodology()
    detailed_methodology()
    print("written:", *(p.name for p in sorted(OUT.glob("fig[123]_*.png"))))
