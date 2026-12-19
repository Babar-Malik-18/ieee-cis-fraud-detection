"""Generate paper/figures/fig8_devops_pipeline.png.

Top: CI/CD flow (branches -> decoupled CI -> E2E quality gate -> registry -> EC2).
Bottom: runtime topology on the EC2 host (custom bridge network fraud-net).

Run:  python paper/scripts/fig8_devops_pipeline.py
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "figures" / "fig8_devops_pipeline.png"

C_CI = "#dbeafe"
C_GATE = "#fde68a"
C_DEPLOY = "#dcfce7"
C_RT = "#f1f5f9"
C_EDGE = "#334155"


def box(ax, x, y, w, h, title, lines=(), color=C_RT, title_size=9.0, edge=C_EDGE, lw=1.2, step=0.033):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.008,rounding_size=0.015",
                                fc=color, ec=edge, lw=lw))
    ax.text(x + w / 2, y + h - 0.022, title, ha="center", va="top", fontsize=title_size, weight="bold", color="#0f172a")
    for i, line in enumerate(lines):
        ax.text(x + w / 2, y + h - 0.064 - i * step, line, ha="center", va="top", fontsize=7.4, color="#1e293b")


def arrow(ax, x1, y1, x2, y2, label=None, style="-|>", color=C_EDGE, ls="-", label_dy=0.018):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle=style, mutation_scale=12, lw=1.2, color=color, linestyle=ls))
    if label:
        ax.text((x1 + x2) / 2, (y1 + y2) / 2 + label_dy, label, ha="center", va="bottom", fontsize=7, color="#475569", style="italic")


def main() -> None:
    fig, ax = plt.subplots(figsize=(14, 8.2), dpi=200)
    ax.set_xlim(0, 1.4)
    ax.set_ylim(0, 1)
    ax.axis("off")

    # ---------------------------------------------------------------- CI/CD
    ax.text(0.01, 0.985, "(a) Continuous integration and delivery (GitHub Actions)", fontsize=11, weight="bold", va="top")

    box(ax, 0.01, 0.60, 0.16, 0.32, "Git branching",
        ["feature/*", "↓ pull request", "develop", "↓ release merge", "main"], color="#ede9fe", step=0.045)

    ci = [(0.80, "backend-ci.yml", ["paths: backend-php/**", "composer validate · php -l · PHPStan L6", "PHPUnit 36 tests · docker build"]),
          (0.65, "frontend-ci.yml", ["paths: frontend/**", "ng lint · tsc · Vitest 26 tests", "ng build · docker build"]),
          (0.50, "ml-service-ci.yml", ["paths: ml-service/**", "pytest 13 tests (model + API)", "docker build"])]
    for y, title, lines in ci:
        box(ax, 0.22, y, 0.27, 0.138, title, lines, color=C_CI, step=0.029)
        arrow(ax, 0.17, 0.76, 0.22, y + 0.069)
        arrow(ax, 0.49, y + 0.069, 0.54, y + 0.069)
    ax.text(0.355, 0.468, "independent, path-filtered pipelines", ha="center", fontsize=7.2, color="#475569", style="italic")

    box(ax, 0.54, 0.52, 0.27, 0.415, "integration-e2e.yml (gate)",
        ["docker compose up -d --build --wait", "3 services healthy (cold start 20.6 s)", "",
         "E2E suite: 38 checks", "UI proxy → PHP → ML, auth, CORS,", "leakage guard, history paging",
         "", "Ansible install_monitoring.yml ×2", "run 2 must report changed=0"], color=C_GATE, lw=1.6, step=0.036)

    box(ax, 0.87, 0.75, 0.22, 0.185, "publish-images",
        ["GHCR: frontend, backend,", "ml-service", "tags: 1.0.0 · latest · sha"], color=C_DEPLOY, step=0.036)
    box(ax, 0.87, 0.52, 0.22, 0.185, "deploy-ec2",
        ["SSH (pinned host key)", "deploy.sh <sha>: pull images", "verify /api/health"], color=C_DEPLOY, step=0.036)

    box(ax, 1.15, 0.52, 0.235, 0.415, "Evidence artifacts",
        ["JUnit + coverage reports", "frontend dist bundle", "E2E log + compose logs", "Ansible run1 / run2 logs",
         "latency benchmark JSON", "", "Gate failure ⇒ no publish,", "no deployment"], color="#fff7ed", step=0.036)

    arrow(ax, 0.81, 0.84, 0.87, 0.84, "pass")
    arrow(ax, 0.98, 0.75, 0.98, 0.705)
    arrow(ax, 1.09, 0.73, 1.15, 0.73, None, ls="--")

    # ---------------------------------------------------------------- runtime
    ax.text(0.01, 0.45, "(b) Target runtime topology on AWS EC2 (Docker Compose, bridge network fraud-net 172.28.0.0/24)",
            fontsize=11, weight="bold", va="top")

    ax.add_patch(FancyBboxPatch((0.20, 0.03), 1.0, 0.37, boxstyle="round,pad=0.01,rounding_size=0.02",
                                fc="#ffffff", ec="#94a3b8", lw=1.0, ls="--"))
    ax.text(0.21, 0.385, "EC2 t3.micro (1 GiB) · Ubuntu 24.04 · IMDSv2 · Docker Engine + Compose · images pulled from GHCR", fontsize=7.6, color="#475569", va="top")

    box(ax, 0.01, 0.17, 0.16, 0.17, "Analyst browser", ["HTTPS", "<ip>.sslip.io"], color="#ede9fe")
    box(ax, 0.01, 0.03, 0.16, 0.12, "Security Group", ["22: admin /32 only", "80, 443: public"], color="#fee2e2", title_size=8.5)

    box(ax, 0.23, 0.14, 0.16, 0.20, "caddy", ["172.28.0.40", "TLS (Let's Encrypt)", "HSTS · 80→443"], color="#e0f2fe")
    box(ax, 0.44, 0.14, 0.17, 0.20, "frontend", ["172.28.0.10 · 94.3 MB", "nginx + Angular 22", "/api proxy · rate limit"], color=C_RT)
    box(ax, 0.66, 0.14, 0.17, 0.20, "backend-php", ["172.28.0.20 · 713 MB", "PHP 8.3 REST API", "auth · SQLite volume"], color=C_RT)
    box(ax, 0.88, 0.14, 0.17, 0.20, "ml-service", ["172.28.0.30 · 729 MB", "Flask + Gunicorn", "RF-100 + Saabas"], color=C_RT)

    box(ax, 1.24, 0.14, 0.15, 0.20, "Ansible", ["control node", "community.docker", ".docker connection", "idempotent playbook"], color="#fae8ff", title_size=8.5)

    arrow(ax, 0.17, 0.25, 0.23, 0.24, "443")
    arrow(ax, 0.39, 0.24, 0.44, 0.24, "HTTP")
    arrow(ax, 0.61, 0.24, 0.66, 0.24, "/api")
    arrow(ax, 0.83, 0.24, 0.88, 0.24, "/predict")
    arrow(ax, 1.24, 0.24, 1.205, 0.24, None, ls="--", color="#a21caf")
    ax.text(1.215, 0.36, "exec into all 3\napp containers", ha="center", fontsize=6.6, color="#a21caf")

    ax.text(0.715, 0.075,
            "Only caddy publishes ports; ML service is internal-only (expose 5000); PHP bound to 127.0.0.1 for diagnostics.\n"
            "Health checks gate start-up order: ml-service (model_loaded) → backend-php → frontend → caddy.",
            ha="center", fontsize=7.4, color="#334155")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, bbox_inches="tight", facecolor="white")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
