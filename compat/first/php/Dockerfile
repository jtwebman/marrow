FROM composer:2@sha256:e9b7acaf51666397cca0df2e570b7e1bf01a3bb8154737244025b6e215baaa0e AS packages
WORKDIR /app
COPY php/composer.json php/composer.lock ./
RUN composer install --no-interaction --ignore-platform-req=ext-*

FROM php:8.5.14-cli-bookworm@sha256:a46a30aa1caf32c10565e24aba8c311842c48befea929bfe8881f4aaa6dd056d
RUN apt-get update && apt-get install -y --no-install-recommends libpq-dev && rm -rf /var/lib/apt/lists/* && docker-php-ext-install pdo_pgsql pgsql
WORKDIR /app
COPY --from=packages /app/ ./
COPY php/app.php ./
ENTRYPOINT ["php", "-d", "display_errors=stderr", "app.php"]
