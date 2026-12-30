FROM elixir:1.19-slim@sha256:b05114d0b8b9673190b449417186497c5b9d61e2fe0caa5829338f547dab2b2a
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates && rm -rf /var/lib/apt/lists/*
ENV MIX_ENV=prod
WORKDIR /app
RUN mix local.hex --force && mix local.rebar --force
COPY elixir/mix.exs elixir/mix.lock ./
RUN mix deps.get && mix deps.compile
COPY elixir/app.exs ./
ENTRYPOINT ["mix", "run", "--no-deps-check", "app.exs"]
