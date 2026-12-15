# syntax=docker/dockerfile:1
# ---------------------------------------------------------------------------
# Angular UI: multi-stage build (Node 22) -> static bundle served by nginx,
# which also reverse-proxies /api to the PHP backend.
# ---------------------------------------------------------------------------

FROM node:22-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY . .
RUN npx ng build --configuration production

FROM nginx:1.29-alpine

ARG APP_VERSION=1.0.0
LABEL org.opencontainers.image.title="fraud-frontend" \
      org.opencontainers.image.description="Angular UI for the IEEE-CIS Fraud Detection platform" \
      org.opencontainers.image.version="${APP_VERSION}"

# Runtime configuration (override in compose / .env)
ENV API_BASE_URL=/api \
    BACKEND_UPSTREAM=http://backend-php:80

RUN rm /etc/nginx/conf.d/default.conf
COPY docker/default.conf.template /etc/nginx/templates/default.conf.template
COPY docker/proxy_params.inc /etc/nginx/conf.d/proxy_params.inc
COPY --chmod=0755 docker/30-runtime-env.sh /docker-entrypoint.d/30-runtime-env.sh
COPY --from=build /app/dist/frontend/browser /usr/share/nginx/html

EXPOSE 80

HEALTHCHECK --interval=15s --timeout=5s --start-period=5s --retries=5 \
    CMD wget -q -O /dev/null http://127.0.0.1/nginx-health || exit 1
