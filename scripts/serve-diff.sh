#!/bin/bash
# Asks `marrow serve` and stock Postgres 19 the same things over the network, and reports every difference.
# First whole scripts through libpq, then pipelines of prepared queries, message by message, then COPY, then settings, then time limits, then LISTEN and NOTIFY, then
# the ways to write an interval.
# Usage: scripts/serve-diff.sh [SEED [COUNT [scripts|pipelines|copies|settings|times|notices|spans|routines|activity]]]
set -euo pipefail
cd "$(dirname "$0")/.."
exec scripts/linux.sh bash -c '
  set -euo pipefail
  bin=/usr/lib/postgresql/19/bin; dir=/tmp/pg; mkdir $dir; chown postgres $dir
  su postgres -c "$bin/initdb -D $dir -A trust -E UTF8 --locale-provider=builtin --builtin-locale=C.UTF-8 --locale=C >/dev/null && $bin/pg_ctl -D $dir -w -l $dir/log -o \"-c listen_addresses=127.0.0.1 -c port=5432\" start >/dev/null"
  mkdir -p build /tmp/db
  blood pkg fetch
  blood build marrow_app.main -o build/marrow
  build/marrow serve /tmp/db/app.db --port 5433 --collation C 2> /tmp/serve.log &
  server=$!
  for _ in $(seq 100); do (echo > /dev/tcp/127.0.0.1/5433) 2>/dev/null && break; sleep 0.1; done
  failed=0
  if [ "$3" = all ] || [ "$3" = scripts ]; then
    python3 scripts/serve_diff.py "$1" "$2" "host=127.0.0.1 port=5432 user=postgres" "host=127.0.0.1 port=5433 user=postgres" || failed=1
  fi
  if [ "$3" = all ] || [ "$3" = pipelines ]; then
    python3 scripts/pipeline_diff.py "$1" "$2" 5432 5433 || failed=1
  fi
  if [ "$3" = all ] || [ "$3" = copies ]; then
    python3 scripts/copy_diff.py cases scripts/wire_cases.txt 5432 5433 || failed=1
    python3 scripts/copy_diff.py random "$1" "$2" 5432 5433 || failed=1
  fi
  if [ "$3" = all ] || [ "$3" = settings ]; then
    python3 scripts/setting_diff.py "$1" "$2" 5432 5433 || failed=1
  fi
  if [ "$3" = all ] || [ "$3" = times ]; then
    python3 scripts/time_diff.py 5432 5433 || failed=1
  fi
  if [ "$3" = all ] || [ "$3" = notices ]; then
    python3 scripts/notify_diff.py "$1" "$2" 5432 5433 || failed=1
  fi
  if [ "$3" = all ] || [ "$3" = spans ]; then
    python3 scripts/span_diff.py "$1" "$2" 5432 5433 || failed=1
  fi
  if [ "$3" = all ] || [ "$3" = activity ]; then
    python3 scripts/activity_diff.py 5432 5433 || failed=1
  fi
  if [ "$3" = all ] || [ "$3" = routines ]; then
    python3 scripts/routine_diff.py "$1" "$2" "host=127.0.0.1 port=5432 user=postgres" "host=127.0.0.1 port=5433 user=postgres" || failed=1
  fi
  kill -0 $server && [ $failed = 0 ] || { cat /tmp/serve.log; exit 1; }
' _ "${1:-1}" "${2:-1000}" "${3:-all}"
