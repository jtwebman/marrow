FROM php:8.5.14-cli-bookworm@sha256:a46a30aa1caf32c10565e24aba8c311842c48befea929bfe8881f4aaa6dd056d
RUN apt-get update && apt-get install -y --no-install-recommends libpq-dev && rm -rf /var/lib/apt/lists/* \
 && docker-php-ext-install pdo_pgsql
WORKDIR /app
COPY shared/steps.php pdo/app.php postgres-js/*.sql ./
ENTRYPOINT ["php", "-d", "display_errors=stderr", "app.php"]
