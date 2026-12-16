# syntax=docker/dockerfile:1
# ---------------------------------------------------------------------------
# PHP backend API: PHP 8.3 + Apache (mod_php), Composer dependencies, SQLite.
# ---------------------------------------------------------------------------

# Stage 1: install production Composer dependencies
FROM composer:2 AS vendor
WORKDIR /app
COPY composer.json composer.lock ./
RUN composer install --no-dev --no-interaction --no-progress --prefer-dist --no-scripts --optimize-autoloader

# Stage 2: runtime image
FROM php:8.3-apache

ARG APP_VERSION=1.0.0
LABEL org.opencontainers.image.title="fraud-backend-php" \
      org.opencontainers.image.description="PHP REST API for the IEEE-CIS Fraud Detection platform" \
      org.opencontainers.image.version="${APP_VERSION}"

ENV APP_VERSION=${APP_VERSION} \
    DB_PATH=/var/www/html/var/app.sqlite \
    CATALOG_SEED_PATH=/var/www/html/database/seed/transactions_catalog.csv

RUN a2enmod rewrite headers \
    && mv "$PHP_INI_DIR/php.ini-production" "$PHP_INI_DIR/php.ini" \
    && printf 'expose_php = Off\nmemory_limit = 256M\n' > "$PHP_INI_DIR/conf.d/zz-app.ini" \
    && sed -ri 's/^ServerTokens .*/ServerTokens Prod/; s/^ServerSignature .*/ServerSignature Off/' /etc/apache2/conf-available/security.conf

COPY docker/apache-vhost.conf /etc/apache2/sites-available/000-default.conf

WORKDIR /var/www/html
COPY --from=vendor /app/vendor ./vendor
COPY composer.json ./
COPY src ./src
COPY public ./public
COPY database ./database

RUN mkdir -p var && chown -R www-data:www-data var

EXPOSE 80

HEALTHCHECK --interval=15s --timeout=5s --start-period=10s --retries=5 \
    CMD php -r 'exit(@file_get_contents("http://127.0.0.1/api/health") === false ? 1 : 0);'
