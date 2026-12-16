#!/usr/bin/env bash
# Runs install_monitoring.yml against all running containers and saves the log.
# Uses a local ansible-playbook when available, otherwise the bundled control-node image.
set -euo pipefail

cd "$(dirname "$0")"
mkdir -p logs
LOG="logs/install_monitoring_$(date +%Y%m%d_%H%M%S).log"

if command -v ansible-playbook >/dev/null 2>&1 && ansible-galaxy collection list community.docker >/dev/null 2>&1; then
  ansible-playbook -i inventory.ini install_monitoring.yml "$@" | tee "$LOG"
else
  docker build -q -t fraud-ansible . >/dev/null
  MSYS_NO_PATHCONV=1 docker run --rm \
    -v /var/run/docker.sock:/var/run/docker.sock \
    -v "$(pwd):/ansible" -w /ansible \
    fraud-ansible ansible-playbook -i inventory.ini install_monitoring.yml "$@" | tee "$LOG"
fi
echo "Log saved to ansible/$LOG"
