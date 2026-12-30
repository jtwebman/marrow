FROM node:26-bookworm-slim@sha256:91800df00693b328158b9ed5ed77eb28d63afdba500fed37789eed57dc17e214
WORKDIR /app
COPY node/package.json node/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY node/app.mjs ./
ENTRYPOINT ["node", "app.mjs"]
