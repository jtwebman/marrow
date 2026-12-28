FROM node:26-bookworm-slim@sha256:91800df00693b328158b9ed5ed77eb28d63afdba500fed37789eed57dc17e214
WORKDIR /app
ENV NO_COLOR=1 DRIVER=postgres-js
COPY drizzle/package.json drizzle/package-lock.json ./
RUN npm ci --ignore-scripts --no-audit --no-fund \
 # drizzle-kit takes node-postgres when it finds it.
 && rm -r node_modules/pg
COPY shared/steps.mjs drizzle/*.ts drizzle/app.mjs ./
COPY drizzle/drizzle ./drizzle
ENTRYPOINT ["node", "app.mjs"]
