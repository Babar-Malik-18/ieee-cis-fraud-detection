#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# Pulls the images that the Integration & E2E gate published to GHCR and tags
# them with the local names compose.yaml expects, so `docker compose up
# --no-build` runs exactly what CI tested. Used on small instances (t3.micro).
#   pull-images.sh [tag]     tag: latest (default), 1.0.0 or sha-<7 chars>
# Run from the repository root.
# ---------------------------------------------------------------------------
set -euo pipefail

TAG="${1:-latest}"
if ! [[ "$TAG" =~ ^[A-Za-z0-9._-]+$ ]]; then
  echo "pull-images.sh: invalid tag" >&2
  exit 1
fi

REGISTRY="${REGISTRY:-ghcr.io/babar-malik-18/ieee-cis-fraud-detection}"
PREFIX=$(grep -E '^IMAGE_PREFIX=' .env 2>/dev/null | cut -d= -f2 || true)
VERSION=$(grep -E '^APP_VERSION=' .env 2>/dev/null | cut -d= -f2 || true)
PREFIX="${PREFIX:-fraud-detection}"
VERSION="${VERSION:-1.0.0}"

# GHCR package name -> compose service image name
for pair in frontend:frontend backend:backend-php ml-service:ml-service; do
  pkg="${pair%%:*}"
  svc="${pair##*:}"
  docker pull "${REGISTRY}-${pkg}:${TAG}"
  docker tag "${REGISTRY}-${pkg}:${TAG}" "${PREFIX}/${svc}:${VERSION}"
  echo "==> ${REGISTRY}-${pkg}:${TAG} -> ${PREFIX}/${svc}:${VERSION}"
done
