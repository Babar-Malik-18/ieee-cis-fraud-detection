# Project walkthrough

This document follows the eight stages of the capstone workflow in order. For each stage it lists the files that implement it and the commands that show it working. All commands are for Windows PowerShell, run from the repository root:

```powershell
cd "d:\DevOps Web"
```

In Windows PowerShell 5.1, `curl` is an alias for `Invoke-WebRequest`, so the commands below call `curl.exe`.

## The whole flow in one paragraph

The IEEE-CIS dataset is cleaned and the Random Forest is trained in `dataset/scripts/prepare_model.py`, which saves `ml-service/models/model_bundle.joblib`. Three services run that model. The Angular dashboard in `frontend/` sends every request to `/api`. Its nginx forwards `/api` to the PHP API in `backend-php/`. The API authenticates the analyst, validates the 68 features, removes any label field, and calls the Flask service in `ml-service/`. The Flask service returns the fraud probability, the Saabas explanation and the risk tier, and PHP stores the result in SQLite. Each service has its own Dockerfile, and `compose.yaml` starts all three on the bridge network `fraud-net` with one command. On GitHub, each service has its own path-filtered CI workflow. A fourth workflow, the quality gate, starts the whole stack, runs 38 end-to-end checks and runs Ansible twice. Only when the gate passes does it publish the images to the GitHub Container Registry. The AWS EC2 instance pulls those images and serves the site over HTTPS. Ansible installs and checks monitoring tools in every container. The paper in `paper/` reports the research results and the DevOps measurements.

## Stage 1. Research and dataset

| What | Where |
|---|---|
| 10,000-row stratified sample of the dataset | `dataset/ieee_cis_sample_10k.csv` |
| Column descriptions | `dataset/data_dictionary.md` |
| Leakage-free feature rebuild | `dataset/scripts/clean_features.py` |
| Model training and bundle export | `dataset/scripts/prepare_model.py` |
| Notebook 1: baseline reproduction with a single 0.50 threshold | `notebooks/01_baseline_reproduction.ipynb` |
| Notebook 2: Saabas explanations and four risk tiers | `notebooks/02_proposed_framework.ipynb` |
| Trained model used by the service | `ml-service/models/model_bundle.joblib` |

Show it:

```powershell
Get-Content dataset\ieee_cis_sample_10k.csv -TotalCount 3
Get-Content notebooks\results\notebook2_proposed.json -TotalCount 30
```

## Stage 2. Multi-technology stack

| Tier | Folder | Main files |
|---|---|---|
| Angular 22 dashboard | `frontend/` | `src/app/app.routes.ts`, `src/app/pages/`, `docker/default.conf.template` (nginx with the `/api` proxy) |
| PHP 8.3 REST API | `backend-php/` | `public/index.php`, `src/Http/Router.php`, `src/Http/Cors.php`, `src/Service/AuthService.php`, `src/Service/FeatureValidator.php`, `src/Service/HttpMlClient.php` |
| Flask ML service | `ml-service/` | `app.py` (scoring, Saabas, tiers) |

A request travels: browser → nginx `/api` → PHP API → Flask ML service → PHP stores the result in SQLite → JSON back to the browser.

Show it:

```powershell
curl.exe http://localhost:8080/api/health
Start-Process http://localhost:8080
```

## Stage 3. Git and the GitHub repository

| What | Where |
|---|---|
| Branches | `main`, `develop`, `feature/angular-ui`, `feature/php-backend`, `feature/cicd-ansible-aws`, `feature/restructure-monorepo` |
| Release tag | `v1.0.0` |
| Files kept out of git (keys, `.env`, `vendor/`, `node_modules/`) | `.gitignore` |
| Configuration template with no secrets | `.env.example` |

Show it:

```powershell
git branch -a
git log --oneline --graph -15
git tag
```

## Stage 4. Decoupled CI and the end-to-end quality gate

| Workflow | Runs when | Steps |
|---|---|---|
| `.github/workflows/backend-ci.yml` | only `backend-php/**` changes | composer validate and install, `php -l`, PHPStan level 6, 36 PHPUnit tests, Docker build, artifact upload |
| `.github/workflows/frontend-ci.yml` | only `frontend/**` changes | `npm ci`, angular-eslint, TypeScript check, 26 Vitest tests, production build, Docker build, artifact upload |
| `.github/workflows/ml-service-ci.yml` | only `ml-service/**` or `dataset/**` changes | 12 pytest tests and a direct inference check |
| `.github/workflows/integration-e2e.yml` | every push or pull request to `main` or `develop` | `docker compose up`, 38 end-to-end checks (`tests/e2e/e2e_test.py`), Ansible twice, then image publishing; the deploy job runs only when EC2 settings exist |

The `paths:` filter at the top of each service workflow keeps failures separate: a broken PHP test never starts or fails the frontend pipeline. In `integration-e2e.yml`, the `publish-images` job has `needs: e2e`, so a failed end-to-end check blocks publishing and deployment.

Show it:

```powershell
gh workflow list
gh run list --limit 8
Start-Process https://github.com/Babar-Malik-18/ieee-cis-fraud-detection/actions
python tests\e2e\e2e_test.py
```

The last command runs the 38 end-to-end checks against the local stack and ends with `RESULT: 38 passed, 0 failed`.

## Stage 5. Docker images and Docker Compose

| Image | Built from | Base images |
|---|---|---|
| `fraud-detection/frontend:1.0.0` | `frontend/Dockerfile` | `node:22-alpine` builds the Angular bundle, `nginx:1.29-alpine` serves it |
| `fraud-detection/backend-php:1.0.0` | `backend-php/Dockerfile` | `composer:2` installs dependencies, `php:8.3-apache` runs the API |
| `fraud-detection/ml-service:1.0.0` | `ml-service/Dockerfile` | `python:3.12-slim`, runs as the unprivileged user `mlsvc` with Gunicorn |

Each folder also has a `.dockerignore`. `compose.yaml` defines the three services, the bridge network `fraud-net` (`172.28.0.0/24`), health checks, start-up order and the SQLite volume. The version tag comes from `APP_VERSION` in `.env`. The quality gate also publishes each image to GHCR as `:1.0.0`, `:latest` and `:sha-<commit>`.

Show it:

```powershell
docker compose up -d --build
docker compose ps
docker images "fraud-detection/*"
docker image history fraud-detection/frontend:1.0.0
docker network inspect fraud-net --format "{{range .Containers}}{{.Name}} {{.IPv4Address}}{{println}}{{end}}"
docker stats --no-stream
docker compose logs --tail 20 backend-php
```

To show that the ML service is internal only:

```powershell
curl.exe -m 3 http://localhost:5000/health
docker exec fraud-backend-php curl -s http://ml-service:5000/health
```

The first command fails because port 5000 is not published to the host. The second works because the PHP container reaches the ML service over `fraud-net`.

## Stage 6. AWS EC2

| What | Where |
|---|---|
| Server setup script (installs Docker, clones the repo, pulls images, starts the stack with HTTPS) | `deploy/aws/user-data.sh` |
| Pull the published images from GHCR | `deploy/aws/pull-images.sh` |
| Redeploy a commit on the server | `deploy/aws/deploy.sh` |
| Create the instance from the command line | `deploy/aws/provision-ec2.sh` |
| HTTPS overlay (Caddy and Let's Encrypt) | `compose.tls.yaml`, `deploy/tls/Caddyfile` |
| Evidence | `docs/evidence/ec2-deployment.txt`, `docs/screenshots/aws/`, `paper/metrics/ec2_latency.json` |

The instance is a `t3.micro` in `ap-southeast-2` running Ubuntu 26.04.1 LTS. The security group allows SSH (22) only from the administrator's IP, and HTTP (80) and HTTPS (443) from anywhere. The PHP and ML ports are never opened. The live site is https://fraudsense-ai.duckdns.org.

Show it:

```powershell
Start-Process https://fraudsense-ai.duckdns.org
curl.exe https://fraudsense-ai.duckdns.org/api/health
ssh -i C:\Users\babar\.ssh\fraud-detection-key.pem ubuntu@52.64.237.137
```

Then on the server:

```bash
cd /opt/fraud-detection
docker compose ps
free -m
exit
```

## Stage 7. Ansible

| What | Where |
|---|---|
| Inventory: the three containers, reached through the Docker API | `ansible/inventory.ini` |
| Playbook: detects `apk` or `apt`, installs only missing `htop`, `net-tools` and `curl`, then runs each tool | `ansible/install_monitoring.yml` |
| Control-node image with Ansible and the `community.docker` collection | `ansible/Dockerfile`, `ansible/requirements.yml` |
| Saved runs: run 1 `changed=1`, run 2 `changed=0` | `ansible/logs/` |
| Optional playbook to set up an EC2 host over SSH | `ansible/ec2_host_setup.yml` |

Show it (two runs; the second proves idempotency):

```powershell
cd "d:\DevOps Web\ansible"
docker build -t fraud-ansible .
docker run --rm -v /var/run/docker.sock:/var/run/docker.sock -v "${PWD}:/ansible" -w /ansible fraud-ansible ansible-playbook -i inventory.ini install_monitoring.yml
docker run --rm -v /var/run/docker.sock:/var/run/docker.sock -v "${PWD}:/ansible" -w /ansible fraud-ansible ansible-playbook -i inventory.ini install_monitoring.yml
cd "d:\DevOps Web"
```

The first run on fresh containers reports `changed=1` for each container, and the second run reports `changed=0`. To start again from fresh containers, run `docker compose up -d --force-recreate --wait`. The warning about a "world writable directory" appears because Windows folders look world-writable inside Linux containers, and it does not affect the run.

## Stage 8. The paper

| What | Where |
|---|---|
| LaTeX source (Springer Nature template, Nature Portfolio style for *Scientific Reports*) | `paper/main.tex` |
| Compiled PDF | `paper/232048-Babar Ali-Research Paper.pdf` |
| Section *System Architecture, DevOps Pipeline & Reproducibility* | `paper/main.tex`, Methods, line 221 |
| Scripts for results, figures and confidence intervals | `paper/scripts/` |
| Measured numbers | `paper/metrics/` |
| Overleaf upload package | `paper/overleaf_bundle.zip` (built locally, not in git) |

Show it:

```powershell
Start-Process "paper\232048-Babar Ali-Research Paper.pdf"
code paper\main.tex
```
