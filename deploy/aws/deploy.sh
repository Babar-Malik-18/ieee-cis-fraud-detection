#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# Redeploys the stack on the EC2 host (called by the integration-e2e pipeline
# over SSH after the E2E quality gate passes, or run manually on the instance).
#   deploy.sh [git-ref]      default: origin/main
# ---------------------------------------------------------------------------
set -euo pipefail

APP_DIR="${APP_DIR:-/opt/fraud-detection}"
REF="${1:-origin/main}"

# Accept only safe ref characters (the ref arrives from CI).
if ! [[ "$REF" =~ ^[A-Za-z0-9._/-]+$ ]]; then
  echo "deploy.sh: invalid git ref" >&2
  exit 1
fi

cd "$APP_DIR"
git fetch --prune origin
git checkout --force --detach "$REF"

APP_VERSION=$(grep -E '^APP_VERSION=' .env | cut -d= -f2 || echo 1.0.0)
echo "==> Deploying $(git rev-parse --short HEAD) as version ${APP_VERSION}"

docker compose up -d --build --wait --remove-orphans
docker image prune -f >/dev/null

# COMPOSE_FILE in .env selects the TLS overlay automatically when enabled.
docker compose ps
docker exec fraud-frontend wget -qO- http://127.0.0.1/api/health
echo
echo "==> Deployment healthy"
