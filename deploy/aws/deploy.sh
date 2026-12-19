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
# safe.directory: also works when run with sudo in a checkout owned by the login user.
git -c safe.directory="$APP_DIR" fetch --prune origin
git -c safe.directory="$APP_DIR" checkout --force --detach "$REF"

APP_VERSION=$(grep -E '^APP_VERSION=' .env | cut -d= -f2 || echo 1.0.0)
echo "==> Deploying $(git rev-parse --short HEAD) as version ${APP_VERSION}"

if grep -qE '^PREBUILT_IMAGES=true' .env; then
  # The gate publishes :sha-<7> before this job runs; a manual run takes :latest.
  if [[ "$REF" =~ ^[0-9a-f]{40}$ ]]; then TAG="sha-${REF::7}"; else TAG=latest; fi
  bash deploy/aws/pull-images.sh "$TAG"
  docker compose up -d --no-build --wait --wait-timeout 600 --remove-orphans
else
  docker compose up -d --build --wait --remove-orphans
fi
docker image prune -f >/dev/null

# COMPOSE_FILE in .env selects the TLS overlay automatically when enabled.
docker compose ps
docker exec fraud-frontend wget -qO- http://127.0.0.1/api/health
echo
echo "==> Deployment healthy"
