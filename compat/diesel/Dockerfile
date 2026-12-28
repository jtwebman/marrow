FROM rust:1.100.1-slim-bookworm@sha256:47145dcd375f5f2a29b245a79009b5a341c6001cf42e9bff5f5e5ab9f4abf16a
RUN apt-get update && apt-get install -y --no-install-recommends libpq-dev && rm -rf /var/lib/apt/lists/*
RUN cargo install --locked diesel_cli@2.4.1 --no-default-features --features postgres
WORKDIR /app/diesel
COPY diesel/Cargo.toml diesel/Cargo.lock ./
RUN mkdir src && echo 'fn main() {}' > src/main.rs && cargo build --locked && rm -r src
COPY shared /app/shared
COPY diesel/diesel.toml ./
COPY diesel/migrations migrations
RUN mkdir first && cp -r migrations/*_first first/
COPY diesel/src src
RUN touch src/main.rs && cargo build --locked
ENTRYPOINT ["target/debug/compat-diesel"]
