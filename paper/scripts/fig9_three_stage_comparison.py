"""Fig. 9: results reported by Darwish et al. (2025), reproduced locally, and
after adding the four-tier prevention engine.

All values come from Tables 3, 5 and 6 of the manuscript (IEEE-CIS test set,
N = 118,108, 3.50 % fraud). Run from the repository root:
    python paper/scripts/fig9_three_stage_comparison.py
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "figures" / "fig9_three_stage_comparison.png"

plt.rcParams.update({
    "font.family": ["Arial", "DejaVu Sans"],
    "font.size": 10,
    "axes.edgecolor": "#334155",
    "axes.labelcolor": "#1e293b",
    "xtick.color": "#1e293b",
    "ytick.color": "#475569",
})

C_REPORTED = "#0284c7"   # Darwish et al., Table 11 (IEEE-CIS)
C_REPRO = "#15803d"      # Stage 2: local RF, block at P >= 0.50
C_TIERS = "#7c3aed"      # Stage 3: same RF, auto-hold at P >= 0.80

# (a) Hard-block decision metrics, %
metrics = ["Accuracy", "Precision", "Recall", "F1-score"]
stages = [
    ("Stage 1: Darwish et al., IEEE-CIS (Table 11)", C_REPORTED, [93.60, 87.50, 82.00, 84.70]),
    ("Stage 2: Notebook 1, block at P \u2265 0.50", C_REPRO, [94.93, 38.86, 78.22, 51.93]),
    ("Stage 3: Notebook 2, tiers, hold at P \u2265 0.80", C_TIERS, [97.93, 81.88, 52.38, 63.89]),
]

# (b) Operational effect on the test set, % (Stage 1 does not report these)
ops = [
    ("Frauds routed\nto a control", 78.22, 95.14),
    ("Legitimate txns\nhard-blocked", 4.46, 0.42),
    ("Legitimate txns with\nno added check", 95.54, 71.52),
]

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.2), gridspec_kw={"width_ratios": [1.35, 1]})
fig.suptitle("Reported, Reproduced and Extended Results on IEEE-CIS",
             fontsize=14, fontweight="bold", color="#0f172a", y=0.995)

width = 0.26
for i, (label, color, vals) in enumerate(stages):
    xs = [m + (i - 1) * width for m in range(len(metrics))]
    bars = ax1.bar(xs, vals, width * 0.92, color=color, label=label, zorder=3)
    for b, v in zip(bars, vals):
        ax1.text(b.get_x() + b.get_width() / 2, v + 1.2, f"{v:.1f}", ha="center",
                 va="bottom", fontsize=8.5, fontweight="bold", color="#1e293b")
ax1.set_xticks(range(len(metrics)), metrics, fontweight="bold")
ax1.set_ylim(0, 112)
ax1.set_yticks(range(0, 101, 20), [f"{t}%" for t in range(0, 101, 20)])
ax1.set_ylabel("Hard-block decision (%)", fontweight="bold")
ax1.set_title("(a) Blocking decision: reported vs. reproduced vs. with tiers",
              fontsize=11, fontweight="bold", color="#1e293b")
ax1.grid(axis="y", color="#e2e8f0", zorder=0)
ax1.legend(loc="upper center", bbox_to_anchor=(0.5, -0.09), ncol=1, frameon=False, fontsize=9)

w2 = 0.36
for j, (name, before, after) in enumerate(ops):
    for k, (v, color) in enumerate([(before, C_REPRO), (after, C_TIERS)]):
        x = j + (k - 0.5) * w2
        ax2.bar(x, v, w2 * 0.92, color=color, zorder=3)
        ax2.text(x, v + 1.2, f"{v:.2f}%", ha="center", va="bottom", fontsize=8.5,
                 fontweight="bold", color="#1e293b")
ax2.set_xticks(range(len(ops)), [o[0] for o in ops], fontweight="bold", fontsize=9)
ax2.set_ylim(0, 112)
ax2.set_yticks(range(0, 101, 20), [f"{t}%" for t in range(0, 101, 20)])
ax2.set_ylabel("Share of test transactions (%)", fontweight="bold")
ax2.set_title("(b) Operational effect of the tiers (N = 118,108)",
              fontsize=11, fontweight="bold", color="#1e293b")
ax2.grid(axis="y", color="#e2e8f0", zorder=0)
handles = [plt.Rectangle((0, 0), 1, 1, color=C_REPRO), plt.Rectangle((0, 0), 1, 1, color=C_TIERS)]
ax2.legend(handles, ["Stage 2: Notebook 1, one threshold", "Stage 3: Notebook 2, four tiers"],
           loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=2, frameon=False, fontsize=9)

for ax in (ax1, ax2):
    ax.spines[["top", "right"]].set_visible(False)

fig.text(0.5, 0.005, "Stage 1 values from Darwish et al. (2025), Table 11; it does not report the "
         "operational measures in (b). Stages 2 and 3: same Random Forest and scores, leakage-free features (Notebooks 1 and 2).",
         ha="center", fontsize=8.5, color="#64748b")
fig.tight_layout(rect=(0, 0.03, 1, 0.97))
fig.savefig(OUT, dpi=200)
print(f"wrote {OUT}")
