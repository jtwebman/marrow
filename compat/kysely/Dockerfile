FROM node:26-bookworm-slim@sha256:91800df00693b328158b9ed5ed77eb28d63afdba500fed37789eed57dc17e214
WORKDIR /app
COPY kysely/package.json kysely/package-lock.json ./
RUN npm ci --ignore-scripts --no-audit --no-fund
COPY shared/steps.mjs kysely/app.mjs ./
COPY kysely/migrations ./migrations
ENTRYPOINT ["node", "app.mjs"]
