#!/bin/sh
# Writes the Angular runtime configuration from environment variables at container start.
# API_BASE_URL defaults to the same-origin "/api" path proxied by nginx to the PHP backend.
set -eu

API_BASE_URL="${API_BASE_URL:-/api}"
# Reject characters that could break out of the JS string literal.
case "$API_BASE_URL" in
  *\'* | *\"* | *\\* | *'<'* | *'>'*)
    echo "30-runtime-env.sh: invalid API_BASE_URL" >&2
    exit 1
    ;;
esac

cat > /usr/share/nginx/html/env.js <<EOF
// Generated at container start by 30-runtime-env.sh
window.__APP_CONFIG__ = { apiBaseUrl: '${API_BASE_URL}' };
EOF
echo "30-runtime-env.sh: apiBaseUrl=${API_BASE_URL}, backend=${BACKEND_UPSTREAM:-unset}"
