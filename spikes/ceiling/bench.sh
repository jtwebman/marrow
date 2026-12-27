#!/bin/bash
# Runs inside marrow-dev: stock Postgres 19 against the canned-answer server, same script, same TCP path.
# Usage: bench.sh [seconds per run]
set -euo pipefail
SECS=${1:-3}; W=/tmp/w; mkdir -p $W/src; cp /src/*.blood $W/src/; cp /src/lookup.sql $W/
cd $W/src && blood build ceiling.main --release -o $W/ceiling 2>&1 | tail -3
D=$W/pg; mkdir -p $D; chown postgres $D; B=$(dirname "$(readlink -f "$(command -v postgres)" 2>/dev/null || ls /usr/lib/postgresql/19/bin/postgres)")
[ -x "$B/initdb" ] || B=/usr/lib/postgresql/19/bin
su postgres -c "$B/initdb -D $D -A trust >/dev/null && $B/pg_ctl -D $D -w -l $D/log -o '-p 5432 -c shared_buffers=1GB -c max_connections=100' start >/dev/null"
su postgres -c "pgbench -h 127.0.0.1 -i -s 10 -q postgres 2>&1 | tail -1; psql -h 127.0.0.1 -qc 'vacuum analyze; checkpoint'"
for t in 1 2 4; do THREADS=$t PORT=$((5440+t)) $W/ceiling & done; sleep 1
run() { # name port mode clients
  local j=$(( $4 < 4 ? $4 : 4 )) out
  out=$(pgbench -h 127.0.0.1 -p "$2" -U postgres -n -f $W/lookup.sql -M "$3" -c "$4" -j $j -T "$SECS" postgres 2>&1) || { echo "$1 $3 $4 FAILED: $(echo "$out" | tail -3)"; return; }
  printf '%-10s %-9s c=%-3s %9.0f tps\n' "$1" "$3" "$4" "$(echo "$out" | sed -n 's/^tps = \([0-9.]*\).*/\1/p')"
}
for mode in simple prepared; do for c in 1 8 32; do
  run postgres 5432 $mode $c; run blood-1t 5441 $mode $c; run blood-2t 5442 $mode $c; run blood-4t 5444 $mode $c
done; done
kill %1 %2 %3 2>/dev/null || true
