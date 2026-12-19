#!/bin/bash
# ---------------------------------------------------------------------------
# EC2 user-data (cloud-init) for Ubuntu 24.04 LTS.
# Installs Docker Engine + Compose plugin, clones the repository and starts the
# full stack on port 80. Progress: /var/log/cloud-init-output.log
# ---------------------------------------------------------------------------
set -euxo pipefail

REPO_URL="${REPO_URL:-https://github.com/Babar-Malik-18/ieee-cis-fraud-detection.git}"
REPO_BRANCH="${REPO_BRANCH:-main}"
APP_DIR=/opt/fraud-detection
# HTTPS via the Caddy overlay (Let's Encrypt). Hostname defaults to <ip>.sslip.io.
ENABLE_TLS="${ENABLE_TLS:-true}"
DOMAIN="${DOMAIN:-}"
ACME_EMAIL="${ACME_EMAIL:-}"
# true: pull the CI-tested images from GHCR instead of building on the instance.
# Needed on t3.micro (1 GiB RAM), where the Angular build runs out of memory.
PREBUILT_IMAGES="${PREBUILT_IMAGES:-true}"

export DEBIAN_FRONTEND=noninteractive
apt-get update -y
apt-get install -y ca-certificates curl git gnupg

# Docker Engine + Compose plugin from the official Docker repository
install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
chmod a+r /etc/apt/keyrings/docker.asc
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" \
  > /etc/apt/sources.list.d/docker.list
apt-get update -y
apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
systemctl enable --now docker
usermod -aG docker ubuntu

# Small instances (t3.micro/t3.small): add swap so the Angular build has headroom
if [ ! -f /swapfile ]; then
  fallocate -l 2G /swapfile && chmod 600 /swapfile && mkswap /swapfile && swapon /swapfile
  echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi

# Application
git clone --branch "$REPO_BRANCH" "$REPO_URL" "$APP_DIR"
chown -R ubuntu:ubuntu "$APP_DIR"
cd "$APP_DIR"
cp -n .env.example .env
sed -i 's/^FRONTEND_PORT=.*/FRONTEND_PORT=80/' .env
IMDS_TOKEN=$(curl -fsS -X PUT http://169.254.169.254/latest/api/token -H 'X-aws-ec2-metadata-token-ttl-seconds: 60' || true)
PUBLIC_IP=$(curl -fsS -H "X-aws-ec2-metadata-token: ${IMDS_TOKEN}"   http://169.254.169.254/latest/meta-data/public-ipv4 || true)
if [[ ! "$PUBLIC_IP" =~ ^([0-9]{1,3}\.){3}[0-9]{1,3}$ ]]; then
  PUBLIC_IP=""
fi

if [ "$ENABLE_TLS" = "true" ]; then
  # Fail closed: never fall back to plain HTTP when TLS was requested.
  if [ -z "$DOMAIN" ] && [ -z "$PUBLIC_IP" ]; then
    echo "ERROR: ENABLE_TLS=true but no DOMAIN given and no public IPv4 found; refusing to start over plain HTTP." >&2
    exit 1
  fi
  DOMAIN="${DOMAIN:-${PUBLIC_IP//./-}.sslip.io}"
  {
    echo "COMPOSE_FILE=compose.yaml:compose.tls.yaml"
    echo "DOMAIN=${DOMAIN}"
    echo "ACME_EMAIL=${ACME_EMAIL}"
  } >> .env
  sed -i "s#^CORS_ALLOWED_ORIGINS=.*#CORS_ALLOWED_ORIGINS=https://${DOMAIN}#" .env
  echo "Public URL: https://${DOMAIN}/"
else
  # Explicit opt-out (ENABLE_TLS=false): credentials travel unencrypted - demo use only.
  echo "WARNING: TLS disabled; the application is served over plain HTTP." >&2
  if [ -n "$PUBLIC_IP" ]; then
    sed -i "s#^CORS_ALLOWED_ORIGINS=.*#CORS_ALLOWED_ORIGINS=http://${PUBLIC_IP}#" .env
    echo "Public URL: http://${PUBLIC_IP}/"
  fi
fi
echo "PREBUILT_IMAGES=${PREBUILT_IMAGES}" >> .env
# .env is created by root after the chown above; give it to the login user so
# `docker compose` works over SSH without sudo (still readable only by its owner).
chown ubuntu:ubuntu .env
chmod 600 .env

if [ "$PREBUILT_IMAGES" = "true" ]; then
  bash deploy/aws/pull-images.sh latest
  docker compose up -d --no-build --wait --wait-timeout 600
else
  docker compose up -d --build --wait
fi
docker compose ps
docker exec fraud-frontend wget -qO- http://127.0.0.1/api/health
