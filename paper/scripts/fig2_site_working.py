"""Generate paper/figures/fig2_site_working.png (operational workflow of the web platform).

Run:  python paper/scripts/fig2_site_working.py
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "figures" / "fig2_site_working.png"

COLUMNS = [
    ("1. Angular 22 SPA (nginx)", "#2563eb", "#eff6ff", [
        ("Analyze", True),
        ("- 68 features in 6 tabs, auto log_amt", False),
        ("- Presets: Authentic | Your Own Data |", False),
        ("  Fraud | Medians | dataset catalog", False),
        ("Your Own Data", True),
        ("- paste / upload JSON or CSV", False),
        ("- batch scoring, accuracy, confusion", False),
        ("  matrix vs. optional is_fraud labels", False),
        ("Catalog & History", True),
        ("- 240 labelled IEEE-CIS records", False),
        ("- paged, filterable prediction history", False),
        ("- Approve / Block / Escalate + note", False),
    ]),
    ("2. PHP 8.3 REST API", "#ea580c", "#fff7ed", [
        ("Endpoints (/api)", True),
        ("- auth: register, login, logout, me", False),
        ("- transactions (paged, label filter)", False),
        ("- predictions: create, list (paged)", False),
        ("- decision, stats, health", False),
        ("Guardrails", True),
        ("- bearer tokens, SHA-256 at rest", False),
        ("- login throttling, bcrypt cost 12", False),
        ("- CORS allow-list, JSON validation", False),
        ("- strips is_fraud / label / target", False),
        ("Persistence", True),
        ("- SQLite: users, predictions, decisions", False),
    ]),
    ("3. Flask ML Service", "#7c3aed", "#f5f3ff", [
        ("POST /predict (internal only)", True),
        ("- frequency encoding of 6 categoricals", False),
        ("- training-median imputation (68-D)", False),
        ("Ensemble scoring", True),
        ("- Random Forest, 100 trees", False),
        ("- P(fraud) and P(authentic)", False),
        ("Saabas path attribution", True),
        ("- exact per-split probability deltas", False),
        ("- top-8 signed risk drivers", False),
        ("Prevention engine", True),
        ("- LOW / MEDIUM / HIGH / CRITICAL", False),
        ("- tier + dominant factors -> actions", False),
    ]),
    ("4. Decision-Support Output", "#16a34a", "#f0fdf4", [
        ("Rendered result", True),
        ("- FRAUD / AUTHENTIC badge", False),
        ("- calibrated probability meter", False),
        ("- risk-tier pill and factor cards", False),
        ("- prevention checklist", False),
        ("Audit trail", True),
        ("- every result stored per analyst", False),
        ("- ground truth for catalog rows", False),
        ("- decision + note + timestamp", False),
        ("Example (catalog fraud record)", True),
        ("- 94.62% fraud | CRITICAL tier", False),
        ("- automated hold + out-of-band MFA", False),
    ]),
]


def main() -> None:
    fig, ax = plt.subplots(figsize=(16, 7.2), dpi=180)
    ax.set_xlim(0, 16)
    ax.set_ylim(0, 7.2)
    ax.axis("off")
    ax.text(8, 6.95, "Interactive Web Platform Operational Workflow", ha="center", va="top", fontsize=15, weight="bold", color="#0f172a")

    w, gap, top, h = 3.2, 0.93, 6.35, 4.35
    xs = [0.3 + i * (w + gap) for i in range(4)]
    for x, (title, edge, fill, lines) in zip(xs, COLUMNS):
        ax.add_patch(FancyBboxPatch((x, top - h), w, h, boxstyle="round,pad=0.02,rounding_size=0.12", fc=fill, ec=edge, lw=2))
        ax.add_patch(FancyBboxPatch((x, top - 0.45), w, 0.45, boxstyle="round,pad=0.02,rounding_size=0.12", fc=edge, ec=edge, lw=2))
        ax.text(x + w / 2, top - 0.225, title, ha="center", va="center", fontsize=11, weight="bold", color="white")
        for i, (text, bold) in enumerate(lines):
            ax.text(x + 0.15, top - 0.72 - i * 0.305, text, ha="left", va="center", fontsize=8.5,
                    weight="bold" if bold else "normal", color=edge if not bold else "#0f172a")

    labels = [("/api", "Bearer"), ("/predict", "68-D"), ("JSON", "result")]
    for i, (a, b) in enumerate(labels):
        x1 = xs[i] + w + 0.04
        x2 = xs[i + 1] - 0.04
        y = top - h / 2
        ax.add_patch(FancyArrowPatch((x1, y), (x2, y), arrowstyle="-|>", mutation_scale=16, lw=1.8, color="#334155"))
        ax.text((x1 + x2) / 2, y + 0.25, a, ha="center", fontsize=8, weight="bold", color="#334155")
        ax.text((x1 + x2) / 2, y - 0.32, b, ha="center", fontsize=7.6, color="#475569")

    ax.add_patch(FancyBboxPatch((0.3, 0.15), 15.4, 1.45, boxstyle="round,pad=0.02,rounding_size=0.12", fc="#f8fafc", ec="#64748b", lw=1.2))
    ax.text(8, 1.42, "Operational safeguards", ha="center", va="center", fontsize=11, weight="bold", color="#0f172a")
    notes = [
        "Health polling every 15 s reports PHP API and model readiness in the header; there is no client-side simulation, every score comes from the deployed model.",
        "The ML service publishes no port: it is reachable only from the PHP API on the private Compose network; nginx rate-limits /api/auth and Caddy terminates TLS.",
        "The API base URL is injected at container start (env.js), so one immutable image serves local Compose, CI and the EC2 deployment.",
    ]
    for i, note in enumerate(notes):
        ax.text(0.55, 1.08 - i * 0.3, "• " + note, ha="left", va="center", fontsize=8.8, color="#334155")

    fig.savefig(OUT, bbox_inches="tight", facecolor="white")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
