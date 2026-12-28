FROM node:26-bookworm-slim@sha256:91800df00693b328158b9ed5ed77eb28d63afdba500fed37789eed57dc17e214
RUN apt-get update && apt-get install -y --no-install-recommends openssl ca-certificates && rm -rf /var/lib/apt/lists/*
WORKDIR /app
ENV PRISMA_HIDE_UPDATE_MESSAGE=1 CHECKPOINT_DISABLE=1 NO_COLOR=1
COPY prisma/package.json prisma/package-lock.json ./
RUN npm ci --ignore-scripts --no-audit --no-fund
COPY prisma/prisma.config.ts prisma/*.prisma ./
# Fetches the program that migrates, which its install script would do.
RUN npx prisma version && npx prisma generate
COPY shared/steps.mjs prisma/app.mjs ./
COPY prisma/migrations ./migrations
ENTRYPOINT ["node", "app.mjs"]
