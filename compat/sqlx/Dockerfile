FROM rust:1.100.1-slim-bookworm@sha256:47145dcd375f5f2a29b245a79009b5a341c6001cf42e9bff5f5e5ab9f4abf16a
RUN cargo install --locked sqlx-cli@0.9.1 --no-default-features --features postgres
WORKDIR /app/sqlx
COPY sqlx/Cargo.toml sqlx/Cargo.lock ./
RUN mkdir src && echo 'fn main() {}' | tee src/main.rs > src/checked.rs && cargo fetch --locked && cargo build --locked --features checked && rm -r src
COPY shared /app/shared
COPY sqlx/migrations migrations
COPY sqlx/src src
RUN touch src/*.rs && cargo build --locked
ENV CARGO_NET_OFFLINE=true
ENTRYPOINT ["target/debug/app"]
