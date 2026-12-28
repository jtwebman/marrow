FROM composer:2@sha256:e9b7acaf51666397cca0df2e570b7e1bf01a3bb8154737244025b6e215baaa0e AS packages
WORKDIR /app
COPY laravel/composer.json laravel/composer.lock ./
RUN composer install --no-dev --no-scripts --no-plugins --no-interaction --prefer-dist --ignore-platform-req=ext-* --optimize-autoloader

FROM php:8.5.14-cli-bookworm@sha256:a46a30aa1caf32c10565e24aba8c311842c48befea929bfe8881f4aaa6dd056d
RUN apt-get update && apt-get install -y --no-install-recommends libpq-dev libicu-dev && rm -rf /var/lib/apt/lists/* \
 && docker-php-ext-install pdo_pgsql intl
WORKDIR /app
ENV APP_ENV=local APP_KEY=base64:AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA= DB_CONNECTION=pgsql CACHE_STORE=array LOG_CHANNEL=stderr
COPY --from=packages /app/vendor ./vendor
COPY laravel/ shared/steps.php ./
RUN mkdir -p bootstrap/cache storage/framework/views storage/logs
ENTRYPOINT ["bash", "-c", "export DB_HOST=$PGHOST DB_PORT=$PGPORT DB_DATABASE=$PGDATABASE DB_USERNAME=$PGUSER DB_PASSWORD=$PGPASSWORD; exec php -d display_errors=stderr app.php \"$1\"", "app"]
