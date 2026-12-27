#!/bin/bash
# Asks `marrow serve` and stock Postgres 19 the same things over the network, and reports every difference.
# Usage: scripts/serve-diff.sh [SEED [COUNT]]
set -euo pipefail
cd "$(dirname "$0")/.."
exec scripts/linux.sh bash -c '
  set -euo pipefail
  bin=/usr/lib/postgresql/19/bin; dir=/tmp/pg; mkdir $dir; chown postgres $dir
  su postgres -c "$bin/initdb -D $dir -A trust -E UTF8 --locale=C >/dev/null && $bin/pg_ctl -D $dir -w -l $dir/log -o \"-c listen_addresses=127.0.0.1 -c port=5432\" start >/dev/null"
  mkdir -p build /tmp/db
  blood pkg fetch
  blood build marrow_app.main -o build/marrow
  build/marrow serve /tmp/db/app.db --port 5433 2> /tmp/serve.log &
  server=$!
  for _ in $(seq 100); do (echo > /dev/tcp/127.0.0.1/5433) 2>/dev/null && break; sleep 0.1; done
  python3 scripts/serve_diff.py "$1" "$2" "host=127.0.0.1 port=5432 user=postgres" "host=127.0.0.1 port=5433 user=postgres" || { cat /tmp/serve.log; exit 1; }
  kill -0 $server
' _ "${1:-1}" "${2:-1000}"
