# IEEE-CIS Fraud Detection — Explainable ML Platform with a Full DevOps Pipeline

[![backend-ci](https://github.com/Babar-Malik-18/ieee-cis-fraud-detection/actions/workflows/backend-ci.yml/badge.svg)](https://github.com/Babar-Malik-18/ieee-cis-fraud-detection/actions/workflows/backend-ci.yml)
[![frontend-ci](https://github.com/Babar-Malik-18/ieee-cis-fraud-detection/actions/workflows/frontend-ci.yml/badge.svg)](https://github.com/Babar-Malik-18/ieee-cis-fraud-detection/actions/workflows/frontend-ci.yml)
[![ml-service-ci](https://github.com/Babar-Malik-18/ieee-cis-fraud-detection/actions/workflows/ml-service-ci.yml/badge.svg)](https://github.com/Babar-Malik-18/ieee-cis-fraud-detection/actions/workflows/ml-service-ci.yml)
[![integration-e2e](https://github.com/Babar-Malik-18/ieee-cis-fraud-detection/actions/workflows/integration-e2e.yml/badge.svg)](https://github.com/Babar-Malik-18/ieee-cis-fraud-detection/actions/workflows/integration-e2e.yml)

BSSE VII · DevOps Lab semester project. This repository takes a fraud-detection research model and turns it into a deployable system:

- **Frontend:** an Angular 22 dashboard for fraud analysts.
- **Backend:** a PHP 8.3 REST API that handles accounts, the dataset catalog, prediction history and decisions.
- **ML service:** a Python microservice that runs the Random Forest model and explains each prediction.

It is built, tested and released by GitHub Actions, run with Docker Compose, configured with Ansible, and ships scripts that deploy it to AWS EC2.

| | |
|---|---|
| **Manuscript** | [paper/main.tex](paper/main.tex) · compiled PDF [paper/232048-Babar Ali-Research Paper.pdf](<paper/232048-Babar Ali-Research Paper.pdf>) · Overleaf steps in [paper/OVERLEAF_GUIDE.md](paper/OVERLEAF_GUIDE.md) |
| **Assignment brief** | [docs/assignment/](docs/assignment/) |
| **Run it locally** | `cp .env.example .env && docker compose up -d --build --wait` then open http://localhost:8080 |

## Contents

1. [Research contribution and dataset](#1-research-contribution-and-dataset)
2. [Architecture](#2-architecture)
3. [Running locally (Docker Compose)](#3-running-locally-docker-compose)
4. [Using the application](#4-using-the-application)
5. [CI/CD pipelines and evidence](#5-cicd-pipelines-and-evidence)
6. [Ansible configuration management](#6-ansible-configuration-management)
7. [AWS EC2 deployment](#7-aws-ec2-deployment)
8. [Repository layout](#8-repository-layout)
9. [Manuscript](#9-manuscript)

---

## 1. Research contribution and dataset

**Base paper.** Darwish, Salama & Elzoghabi, *Intelligent approach to detecting online fraudulent trading with solution for imbalanced data in fintech forensics*, Scientific Reports 15, 17983 (2025), [doi:10.1038/s41598-025-01223-8](https://doi.org/10.1038/s41598-025-01223-8). The prevention layer follows the multi-layer fraud-detection-system model of Dal Pozzolo et al. (2018).

**Dataset.** IEEE-CIS Fraud Detection (Vesta), 590,540 card-not-present transactions, 3.50 % fraud. After removing IDs and timestamps there are 68 predictors. Six categorical columns are frequency-encoded and missing values are filled with training medians. The data is split 80/20 with stratification (118,108 test records). The full CSVs are too large for git and live in the ignored `dataset/raw/`. The repository ships:

| File | Contents |
|---|---|
| [dataset/ieee_cis_sample_10k.csv](dataset/ieee_cis_sample_10k.csv) | 10,000-row stratified sample (3.50 % fraud) |
| [backend-php/database/seed/transactions_catalog.csv](backend-php/database/seed/transactions_catalog.csv) | 240 labelled records (160 authentic, 80 fraud) seeded into the API |
| [dataset/data_dictionary.md](dataset/data_dictionary.md) | All 68 features |
| [dataset/scripts/build_samples.py](dataset/scripts/build_samples.py) | Regenerates both CSVs deterministically (fixed seeds) |

**Results.** These come from the held-out test set with leakage-free features (see *Leakage audit* below), and the full analysis is in the manuscript.

| Metric | Random Forest | XGBoost (benchmark) |
|---|---|---|
| Accuracy | **94.93 %** | 89.96 % |
| Precision (fraud) | **38.86 %** | 23.50 % |
| Recall (fraud) | 78.22 % | **82.87 %** |
| F1 | **51.93 %** | 36.61 % |
| ROC-AUC | **0.9505** | 0.9417 |
| PR-AUC | **0.6989** | 0.6443 |

Random Forest was chosen for deployment because it has the best accuracy, precision, F1, ROC-AUC and PR-AUC. XGBoost catches slightly more fraud (higher recall) but raises far more false alarms.

**Notebooks: baseline vs. novelty on the same Random Forest.** Both are executed and saved with their outputs.

| Notebook | What it does |
|---|---|
| [notebooks/01_baseline_reproduction.ipynb](notebooks/01_baseline_reproduction.ipynb) | Splits the raw data first (80/20 stratified, seed 42), rebuilds every derived feature from training rows only, trains the Random Forest, blocks at P ≥ 0.50, and compares with Darwish et al. It also retrains on the original features to measure the leakage. |
| [notebooks/02_proposed_framework.ipynb](notebooks/02_proposed_framework.ipynb) | Loads the same model and adds Saabas explanations, the four risk tiers and alert ranking. |

| Hard-block decision | Darwish et al. (IEEE-CIS, Table 11) | Notebook 1: block at P ≥ 0.50 | Notebook 2: hold at P ≥ 0.80 |
|---|---|---|---|
| Accuracy | 93.60 % | 94.93 % | **97.93 %** |
| Precision | **87.50 %** | 38.86 % | 81.88 % |
| Recall | **82.00 %** | 78.22 % | 52.38 % |
| F1 | **84.70 %** | 51.93 % | 63.89 % |

With the tiers, frauds that meet at least one control rise from 78.22 % to 95.14 %, legitimate transactions hard-blocked fall from 5,086 to 479, and legitimate transactions with no added check fall from 95.54 % to 71.52 %.

**Leakage audit.** The downloaded features `card1_historical_fraud_rate` and `email_historical_fraud_rate` were the mean fraud label over *all* rows of a card or e-mail domain, test rows and the row's own label included. The notebooks rebuild them from training rows only. That changed each headline measure by at most 2.64 points (ROC-AUC 0.9582 → 0.9505). [paper/scripts/clean_results.py](paper/scripts/clean_results.py) produces the results and Figs. 3–7 of the manuscript from the same leakage-free features. [paper/scripts/bootstrap_ci.py](paper/scripts/bootstrap_ci.py) adds bootstrap 95% confidence intervals (1,000 resamples of the test set); every comparison's interval excludes zero, for example F1 of the blocking decision +12.0 points (10.7 to 13.3) with the tiers. The deployed `model_bundle.joblib` is retrained by [dataset/scripts/prepare_model.py](dataset/scripts/prepare_model.py) with the same pipeline. The raw data in `dataset/raw/` is not in the repository (see the Kaggle link in the manuscript).

**Contributions beyond the base paper:**

- **Explanations.** Saabas tree-path attribution over all 100 trees gives an exact per-transaction breakdown: P(fraud) = bias + Σ φⱼ.
- **Risk tiers and actions.** Each transaction gets a LOW / MEDIUM / HIGH / CRITICAL tier, and the tier plus the dominant factors choose the prevention action. On the test set, the share of frauds that meet at least one control rose from 78.22 % to 95.14 %, and hard blocks of legitimate transactions fell by 90.58 % (5,086 to 479). How many of those frauds the controls would actually stop was not measured.
- **Speed.** Scoring, explanation and prevention mapping take 46.77 ms per transaction in process (mean of 500 test transactions, Notebook 2).
- **Deployment.** The model is shipped as a reproducible three-service system, covered in the rest of this README and in the manuscript section *System Architecture, DevOps Pipeline & Reproducibility*.

## 2. Architecture

![DevOps pipeline and runtime topology](paper/fig8_devops_pipeline.png)

| Service | Folder | Technology | Address on `fraud-net` (172.28.0.0/24) | Exposure |
|---|---|---|---|---|
| `frontend` | [frontend/](frontend/) | Angular 22 (standalone, signals, zoneless) built into `nginx:1.29-alpine`; nginx proxies `/api` to PHP and rate-limits `/api/auth/` | 172.28.0.10 | `FRONTEND_PORT` (8080 locally, 80 on EC2), or only through Caddy when TLS is on |
| `backend-php` | [backend-php/](backend-php/) | PHP 8.3 + Apache, Composer, PSR-4, SQLite (PDO); bearer tokens stored as SHA-256 hashes, login throttling, CORS allow-list | 172.28.0.20 | `127.0.0.1:8000` only (diagnostics) |
| `ml-service` | [ml-service/](ml-service/) | Flask + Gunicorn, scikit-learn Random Forest, Saabas attribution, prevention engine; runs as non-root | 172.28.0.30 | internal only (`expose: 5000`) |
| `caddy` *(optional)* | [deploy/tls/](deploy/tls/) | Caddy 2: Let's Encrypt TLS, HTTP→HTTPS redirect, HSTS (`compose.tls.yaml`) | 172.28.0.40 | 80/443 |

Request path: browser → nginx (`/api/*`) → PHP REST API (auth, validation, label stripping, persistence) → `POST /predict` on the ML service → JSON back to the dashboard.

Health checks control start-up order: `ml-service` must report `model_loaded`, then `backend-php`, then `frontend`.

API reference: [docs/api.md](docs/api.md). Component notes: [docs/architecture.md](docs/architecture.md).

## 3. Running locally (Docker Compose)

Prerequisites: Docker Desktop or Docker Engine with Compose v2, and Python 3 for the test scripts.

```bash
cp .env.example .env                       # never commit .env
docker compose up -d --build --wait        # builds 3 images and waits until all are healthy
docker compose ps
python tests/e2e/e2e_test.py               # 38 end-to-end checks against http://localhost:8080
```

Open **http://localhost:8080**, create an analyst account and analyse transactions.

Captured output of `docker compose ps`, the image tags, the `fraud-net` addresses and the health check is in [docs/evidence/docker-compose-ps.txt](docs/evidence/docker-compose-ps.txt):

```text
NAME                IMAGE                               STATUS                    PORTS
fraud-backend-php   fraud-detection/backend-php:1.0.0   Up 18 seconds (healthy)   127.0.0.1:8000->80/tcp
fraud-frontend      fraud-detection/frontend:1.0.0      Up 12 seconds (healthy)   0.0.0.0:8080->80/tcp
fraud-ml-service    fraud-detection/ml-service:1.0.0    Up 27 seconds (healthy)   5000/tcp
```

Images are tagged `${IMAGE_PREFIX}/<service>:${APP_VERSION}`, for example `fraud-detection/frontend:1.0.0`. Stop the stack with `docker compose down` (add `-v` to also delete the SQLite volume).

<details>
<summary>Running each service without Docker (development)</summary>

```bash
# ML service (port 5000)
cd ml-service && python -m venv .venv && .venv/Scripts/activate   # Windows; use bin/activate on Linux/macOS
pip install -r requirements.txt && python app.py

# PHP API (port 8000)
cd backend-php && composer install
ML_SERVICE_URL=http://127.0.0.1:5000 php -S 127.0.0.1:8000 -t public

# Angular (port 4200; proxy.conf.json forwards /api to the PHP API on :8000)
cd frontend && npm ci && npx ng serve
```
</details>

### Tests and static analysis

| Component | Command | Result |
|---|---|---|
| PHP API | `composer validate`, `php -l`, `vendor/bin/phpstan analyse` (level 6), `vendor/bin/phpunit` | 36 tests, 0 PHPStan errors |
| Angular | `npx ng lint`, `npx tsc -p tsconfig.app.json --noEmit`, `npx ng test --watch=false`, `npx ng build` | 25 tests, lint clean |
| ML service | `cd ml-service && python -m pytest` | 12 tests |
| Full stack | `python tests/e2e/e2e_test.py` | 38 checks |
| Latency | `python tests/e2e/latency_benchmark.py -n 50` | mean 145.5 ms, p95 170.8 ms (local) |

## 4. Using the application

| Page | What it does |
|---|---|
| **Analyze** | Edit all 68 features in six tabs, or start from a preset: *Authentic Sample*, **Your Own Data**, *High-Risk Fraud Sample*, *Baseline Medians* or a dataset record. The result shows the prediction, probability, risk tier, Saabas factor cards and a prevention checklist, and is saved to History. |
| **Your Own Data** | Paste or upload **JSON or CSV** (*Download CSV template* lists every feature name). One row loads into the form. Several rows (up to 100) run as a **batch analysis**, which reports the flag rate and mean probability. If you include an `is_fraud` column, it also reports **accuracy, precision, recall and a confusion matrix**. The label never reaches the model. Missing features use the training medians. |
| **Dataset Catalog** | The 240 labelled records, filterable by label and searchable by transaction ID. Each record's detail page compares the model's prediction with the real label. |
| **History & Decisions** | Paginated history (10/25/50 per page) filtered by prediction and decision status. You can review any result and record *Approve / Block / Escalate* with a note. |

| | |
|---|---|
| ![Analyze](docs/screenshots/ui-analyze-fraud.png) | ![Your own data — batch analysis](docs/screenshots/ui-own-data-batch.png) |
| Fraud sample scored 94.62 % (CRITICAL) with explanations | 30 real labelled records uploaded as CSV: 93.3 % accuracy, 100 % precision, 86.7 % recall |
| ![History paging](docs/screenshots/ui-history-paging.png) | ![Catalog](docs/screenshots/ui-catalog.png) |
| Paginated, filterable history with analyst decisions | Labelled dataset catalog |

## 5. CI/CD pipelines and evidence

Branches: `feature/*` → pull request → `develop` → release merge → `main`. The three component pipelines are **path-filtered**, so a change in one service never runs or blocks another service's pipeline.

| Workflow | Runs when | Steps |
|---|---|---|
| [backend-ci.yml](.github/workflows/backend-ci.yml) | `backend-php/**` | composer validate/install → `php -l` → PHPStan → PHPUnit (JUnit + coverage) → no-dev build artifact → `docker build` |
| [frontend-ci.yml](.github/workflows/frontend-ci.yml) | `frontend/**` | `npm ci` → ng lint → type-check → Vitest → `ng build` → `docker build` → dist artifact |
| [ml-service-ci.yml](.github/workflows/ml-service-ci.yml) | `ml-service/**` | pytest → `docker build` |
| [integration-e2e.yml](.github/workflows/integration-e2e.yml) | push / PR to `develop`, `main`, tags `v*.*.*` | **Quality gate:** `docker compose up --wait` → 38 E2E checks → Ansible run twice (run 2 must be `changed=0`) → **publish-images** to GHCR (`1.0.0`, `latest`, `sha`) → **deploy-ec2** (only when `vars.EC2_HOST` is set) |

If any E2E check fails, images are not published and nothing is deployed (`needs:` dependencies).

**Evidence**

- Each run uploads its reports as artifacts: JUnit, coverage, E2E log, compose logs and Ansible logs.
- Local evidence already in the repo: [ansible/logs/](ansible/logs/), [paper/metrics/local_compose_latency.json](paper/metrics/local_compose_latency.json), [docs/evidence/](docs/evidence/) and [docs/screenshots/](docs/screenshots/).
- Green runs on `main`, captured from the public [Actions page](https://github.com/Babar-Malik-18/ieee-cis-fraud-detection/actions) on 19 December 2026:

| Backend CI (PHP) | Frontend CI (Angular) |
|---|---|
| ![backend-ci.yml run](docs/screenshots/ci/backend-ci.png) | ![frontend-ci.yml run](docs/screenshots/ci/frontend-ci.png) |
| **ML Service CI (Python)** | **Integration & E2E Quality Gate** |
| ![ml-service-ci.yml run](docs/screenshots/ci/ml-service-ci.png) | ![integration-e2e.yml run](docs/screenshots/ci/integration-e2e.png) |

The gate run shows the order of the jobs: E2E tests and Ansible pass, then the images are published, and `deploy-ec2` is skipped until an EC2 host is configured. [docs/screenshots/ci/actions-overview.png](docs/screenshots/ci/actions-overview.png) lists all runs on `main`, including one earlier failed publish run that was fixed in the next commit.

## 6. Ansible configuration management

- [ansible/inventory.ini](ansible/inventory.ini) reaches the three running containers through the `community.docker.docker` connection plugin, in groups `frontend`, `backend` and `ml`.
- [ansible/install_monitoring.yml](ansible/install_monitoring.yml) detects `apk` or `apt`, installs `htop`, `net-tools` and `curl` only if they are missing, and checks that each tool runs.

```bash
./ansible/run-monitoring.sh      # uses local ansible-playbook, or the bundled control-node image (ansible/Dockerfile)
```

The idempotency proof is in two saved logs:

| Run | Log | Result (each of the 3 hosts) |
|---|---|---|
| 1 | [run1_install_monitoring.log](ansible/logs/run1_install_monitoring.log) | `ok=8 changed=1 failed=0` |
| 2 | [run2_idempotency_check.log](ansible/logs/run2_idempotency_check.log) | `ok=7 changed=0 failed=0` |

[ansible/ec2_host_setup.yml](ansible/ec2_host_setup.yml) is an alternative to cloud-init for an EC2 host. It installs Docker, clones the repo, configures `.env` with HTTPS, starts the stack and checks health.

## 7. AWS EC2 deployment

**Live:** https://fraudsense-ai.duckdns.org (EC2 `t3.micro`, ap-southeast-2, Ubuntu 26.04.1 LTS, Let's Encrypt HTTPS). The instance is temporary and will be terminated after grading. Evidence: [docs/evidence/ec2-deployment.txt](docs/evidence/ec2-deployment.txt) and [docs/screenshots/aws/](docs/screenshots/aws/).

| Measured on EC2 (2026-12-19) | Value |
|---|---|
| Scoring latency on the instance over HTTPS (50 requests) | mean 127.1 ms, median 111.1 ms, p95 184.2 ms |
| Scoring latency from a client in Pakistan | mean 696.3 ms (about 0.6 s of it is network round trips to Sydney) |
| Memory (4 containers) | 232.7 MiB of 908.6 MiB; ML service 190.6 MiB |
| Containers | frontend, backend-php, ml-service, caddy: all healthy |

| EC2 instance and Security Group inbound rules | Live site on its public HTTPS URL |
|---|---|
| ![EC2 instance and security group](docs/screenshots/aws/01-ec2-instance-and-security-group.png) | ![Live site](docs/screenshots/aws/04-site-fraudsense-ai-https.png) |
| **Instance details** | **`docker compose ps`, latency and memory on the instance** |
| ![EC2 instance details](docs/screenshots/aws/02-ec2-instance-details.png) | ![Compose, latency and memory on EC2](docs/screenshots/aws/03-ec2-compose-latency-memory.png) |

**Security Group (least privilege):**

| Port | Source | Purpose |
|---|---|---|
| 22 | your public IP `/32` only | SSH administration |
| 80 | 0.0.0.0/0 | HTTP (redirects to HTTPS) |
| 443 | 0.0.0.0/0 | HTTPS (Caddy) |

The PHP (8000) and ML (5000) ports are never opened.

**1. Provision.** This needs AWS CLI v2 configured with EC2 permissions.

```bash
REGION=eu-north-1 INSTANCE_TYPE=t3.small ./deploy/aws/provision-ec2.sh
```

The script creates the key pair, the Security Group above and an Ubuntu 24.04 instance with IMDSv2 required. The instance's user data ([deploy/aws/user-data.sh](deploy/aws/user-data.sh)) then:

- installs Docker,
- clones this repo to `/opt/fraud-detection`,
- turns on the **HTTPS overlay** with hostname `<public-ip-with-dashes>.sslip.io` and a Let's Encrypt certificate,
- starts the stack.

If no hostname can be determined, it stops rather than falling back to plain HTTP. Follow progress with `sudo tail -f /var/log/cloud-init-output.log`.

**Small instances (t3.micro, 1 GiB RAM).** By default (`PREBUILT_IMAGES=true`) the instance does not build images. [deploy/aws/pull-images.sh](deploy/aws/pull-images.sh) pulls the images the gate published to GHCR and tags them with the names `compose.yaml` expects, then the stack starts with `docker compose up --no-build`. The instance therefore runs the same images that passed the E2E tests. The running stack used about 455 MiB in local measurement (ML service 411 MiB), and user data adds 2 GiB of swap. Set `PREBUILT_IMAGES=false` at the top of the user data to build on the instance instead (t3.small or larger).

**Without the AWS CLI** the same instance can be launched from the EC2 console (this is how the live instance was made): Ubuntu Server 24.04 or 26.04 LTS, `t3.micro`, a new ED25519 key pair, a Security Group with the three rules above (SSH source "My IP"), 20 GiB gp3, *Metadata version: V2 only*, and the contents of `deploy/aws/user-data.sh` pasted into *User data*.

**2. Continuous deployment.** Set these in the GitHub repository settings:

| Kind | Name | Value |
|---|---|---|
| Variable | `EC2_HOST` | the public IP |
| Variable | `PUBLIC_URL` *(optional)* | e.g. `https://1-2-3-4.sslip.io/` |
| Secret | `EC2_SSH_KEY` | the private key |
| Secret | `EC2_KNOWN_HOSTS` | output of `ssh-keyscan <ip>` |

Every push to `main` that passes the gate runs [deploy/aws/deploy.sh](deploy/aws/deploy.sh) `<sha>` on the instance and then checks the public `/api/health` endpoint.

**3. Own hostname (free).** The live instance uses a DuckDNS name instead of `<ip>.sslip.io`. Point the DuckDNS name at the instance's public IP, then on the instance:

```bash
cd /opt/fraud-detection
sed -i 's/^DOMAIN=.*/DOMAIN=<name>.duckdns.org/' .env
sed -i 's#^CORS_ALLOWED_ORIGINS=.*#CORS_ALLOWED_ORIGINS=https://<name>.duckdns.org#' .env
docker compose up -d --no-build --wait
```

Caddy obtains a new certificate on start. If the instance is stopped and started, its public IP changes: update the DuckDNS record.

**4. Proof checklist.**

- [x] EC2 instance details and the Security Group inbound rules (screenshot)
- [x] The app on its public `https://` URL (screenshot)
- [x] `curl https://<host>/api/health` output
- [x] Latency and memory on the instance: [paper/metrics/ec2_latency.json](paper/metrics/ec2_latency.json)
- [ ] A green `deploy-ec2` job (needs the repository variables and secrets above)

## 8. Repository layout

```
backend-php/        PHP 8.3 REST API (src/, public/, tests/, Dockerfile, composer.json, phpunit.xml.dist, phpstan.neon)
ml-service/         Flask ML microservice (app.py, models/, tests/, scripts/, Dockerfile, requirements.txt)
frontend/           Angular 22 dashboard (src/, docker/ nginx templates, Dockerfile)
dataset/            10k stratified sample, data dictionary, build/prepare scripts (raw CSVs git-ignored)
ansible/            inventory.ini, install_monitoring.yml, ec2_host_setup.yml, control-node Dockerfile, logs/
deploy/aws/         provision-ec2.sh, user-data.sh, deploy.sh
deploy/tls/         Caddyfile for the optional HTTPS edge
.github/workflows/  backend-ci, frontend-ci, ml-service-ci, integration-e2e
tests/e2e/          e2e_test.py (quality gate), latency_benchmark.py
paper/              main.tex (Springer Nature sn-jnl), figure PNGs, scripts/, metrics/, compiled PDF
docs/               API & architecture notes, UI and CI screenshots, evidence/ (compose output), assignment brief, journal template
compose.yaml        3 services on the custom bridge network fraud-net
compose.tls.yaml    optional Caddy HTTPS overlay
.env.example        configuration template (copy to .env)
```

## 9. Manuscript

**Compiled PDF: [paper/232048-Babar Ali-Research Paper.pdf](<paper/232048-Babar Ali-Research Paper.pdf>)** (LaTeX source: [paper/main.tex](paper/main.tex), references included in `main.tex`, figure PNGs next to it in [paper/](paper/)).

| | |
|---|---|
| Title | *An Explainable Multi-Layer Fraud Detection and Prevention Framework for Imbalanced E-Commerce Transactions* |
| Author | Babar Malik, Air University, Islamabad |
| Target journal | *Scientific Reports* (Springer Nature, ISSN 2045-2322), the journal of the base paper |
| Template | Springer Nature `sn-jnl` class, `sn-nature` reference style |
| Status | Manuscript prepared; not yet submitted |

Suggested citation: B. Malik, "An Explainable Multi-Layer Fraud Detection and Prevention Framework for Imbalanced E-Commerce Transactions", manuscript prepared for *Scientific Reports*, 2026. Source: https://github.com/Babar-Malik-18/ieee-cis-fraud-detection

To edit in Overleaf, upload `paper/overleaf_bundle.zip` as a new project (steps in [paper/OVERLEAF_GUIDE.md](paper/OVERLEAF_GUIDE.md)). The manuscript follows the template manual for Nature Portfolio journals: unstructured abstract under 200 words; Introduction, Results, Discussion and Methods; about 2,000 words of main text with 8 display items; no footnotes; supplementary material in an appendix. The Methods subsection *System Architecture, DevOps Pipeline & Reproducibility* documents the pipeline and reports measured operational metrics. EC2 measurements are only added after the deployment has actually been run.

Rebuild the PDF without a local LaTeX install:

```bash
docker run --rm -v "$PWD/paper:/work" -w /work texlive/texlive:latest latexmk -pdf main.tex
```

---

*Academic project. Predictions are probabilistic and do not guarantee fraud prevention. The dataset is the public IEEE-CIS benchmark; no real customer data is used.*
