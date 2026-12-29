#!/bin/bash
# How long COPY takes to fill a table like pgbench's and to read it back, here and in stock Postgres 19.
# Usage: scripts/copy-bench.sh [ROWS [ROUNDS]]
set -euo pipefail
cd "$(dirname "$0")/.."
exec scripts/linux.sh bash -c '
  set -euo pipefail
  bin=/usr/lib/postgresql/19/bin; dir=/tmp/pg; mkdir $dir; chown postgres $dir
  su postgres -c "$bin/initdb -D $dir -A trust -E UTF8 --locale=C >/dev/null && $bin/pg_ctl -D $dir -w -l $dir/log -o \"-c listen_addresses=127.0.0.1 -c port=5432\" start >/dev/null"
  mkdir -p build /tmp/db
  blood pkg fetch
  blood build marrow_app.main -o build/marrow
  build/marrow serve /tmp/db/app.db --port 5433 --collation C 2> /tmp/serve.log &
  for _ in $(seq 100); do (echo > /dev/tcp/127.0.0.1/5433) 2>/dev/null && break; sleep 0.1; done
  awk -v n="$1" "BEGIN { pad = sprintf(\"%84s\", \"\"); for (i = 1; i <= n; i++) printf \"%d\t%d\t0\t%s\n\", i, i / 100000 + 1, pad }" > /tmp/rows
  ls -l /tmp/rows | awk "{ print \$5 / 1e6 \" MB\" }"
  for round in $(seq "$2"); do
    for who in stock:5432 marrow:5433; do
      for key in "" " primary key"; do
        sql="psql -h 127.0.0.1 -p ${who#*:} -U postgres -d postgres -qX"
        $sql -c "drop table if exists r" -c "create table r (aid int$key, bid int, abalance int, filler text)" 2>/dev/null
        start=$(date +%s%N); $sql -c "copy r from stdin" < /tmp/rows; middle=$(date +%s%N)
        $sql -c "copy r to stdout" | cmp - /tmp/rows; end=$(date +%s%N)
        echo "$round ${who%:*}$key: in $(( (middle - start) / 1000000 )) ms, out $(( (end - middle) / 1000000 )) ms"
      done
    done
  done
' _ "${1:-1000000}" "${2:-2}"
