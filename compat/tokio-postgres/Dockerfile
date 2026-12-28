FROM rust:1.100.1-slim-bookworm@sha256:47145dcd375f5f2a29b245a79009b5a341c6001cf42e9bff5f5e5ab9f4abf16a
WORKDIR /app/tokio-postgres
COPY tokio-postgres/Cargo.toml tokio-postgres/Cargo.lock ./
RUN mkdir src && echo 'fn main() {}' > src/main.rs && cargo build --locked && rm -r src
COPY shared /app/shared
COPY tokio-postgres/src src
RUN touch src/main.rs && cargo build --locked
ENTRYPOINT ["target/debug/compat-tokio-postgres"]
