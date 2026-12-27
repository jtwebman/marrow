#!/bin/bash
# Runs ordinary programs that use psycopg and node-postgres against stock Postgres 19 and `marrow serve`, and compares
# what they print.
# Usage: scripts/drivers.sh [python|node]
set -euo pipefail
cd "$(dirname "$0")/.."
exec scripts/linux.sh bash -c '
  set -euo pipefail
  bin=/usr/lib/postgresql/19/bin; dir=/tmp/pg; mkdir $dir; chown postgres $dir
  su postgres -c "$bin/initdb -D $dir -A trust -E UTF8 --locale-provider=builtin --builtin-locale=C.UTF-8 --locale=C >/dev/null && $bin/pg_ctl -D $dir -w -l $dir/log -o \"-c listen_addresses=127.0.0.1 -c port=5432 -c timezone=UTC\" start >/dev/null"
  mkdir -p build /tmp/db
  blood pkg fetch
  blood build marrow_app.main -o build/marrow
  build/marrow serve /tmp/db/app.db --port 5433 2> /tmp/serve.log &
  server=$!
  for _ in $(seq 100); do (echo > /dev/tcp/127.0.0.1/5433) 2>/dev/null && break; sleep 0.1; done
  export PYTHONUTF8=1 TZ=UTC
  failed=0
  for lang in $1; do
    for port in 5432 5433; do
      case $lang in
        python) timeout 60 python3 scripts/drivers/app.py "host=127.0.0.1 port=$port user=postgres" ;;
        node) timeout 60 node scripts/drivers/app.js $port ;;
      esac > /tmp/$lang.$port 2>&1 || echo "$lang on $port: exit $?"
    done
    if diff /tmp/$lang.5432 /tmp/$lang.5433 && [ "$(tail -1 /tmp/$lang.5432)" = done ]; then
      echo "$lang: the same $(wc -l < /tmp/$lang.5432) lines"
    else
      failed=1; tail -3 /tmp/$lang.5432
    fi
  done
  kill -0 $server && [ $failed = 0 ] || { cat /tmp/serve.log; exit 1; }
' _ "${1:-python node}"
