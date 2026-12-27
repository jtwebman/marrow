#!/bin/bash
# Runs inside marrow-dev: stock Postgres 19 against the canned-answer server, same script, same TCP path.
# Usage: [MODES='simple prepared'] [CLIENTS='1 8 32'] [SERVERS='postgres blood-1t blood-2t blood-4t'] bench.sh [seconds per run]
set -euo pipefail
SECS=${1:-3}; W=/tmp/w; mkdir -p $W/src; cp /src/*.blood $W/src/; cp /src/lookup.sql $W/
cd $W/src && blood build ceiling.main --release -o $W/ceiling 2>&1 | tail -3
D=$W/pg; mkdir -p $D; chown postgres $D; B=$(dirname "$(readlink -f "$(command -v postgres)" 2>/dev/null || ls /usr/lib/postgresql/19/bin/postgres)")
[ -x "$B/initdb" ] || B=/usr/lib/postgresql/19/bin
su postgres -c "$B/initdb -D $D -A trust >/dev/null && $B/pg_ctl -D $D -w -l $D/log -o '-p 5432 -c shared_buffers=1GB -c max_connections=100' start >/dev/null"
su postgres -c "pgbench -h 127.0.0.1 -i -s 10 -q postgres 2>&1 | tail -1; psql -h 127.0.0.1 -q -c 'vacuum analyze' -c checkpoint"
for t in 1 2 4; do THREADS=$t PORT=$((5440+t)) $W/ceiling & pid[$t]=$!; done; sleep 1
cpu() { # clock ticks used so far by a server, its children and the children it has reaped
  local pids; if [ "$1" = postgres ]; then pids=$(pgrep -d' ' -x postgres); else pids=$2; fi
  for p in $pids; do cat /proc/$p/stat 2>/dev/null || true; done | sed 's/.*) //' | awk '{t+=$12+$13+$14+$15} END {print t+0}'
}
run() { # name port mode clients pid
  local j=$(( $4 < 4 ? $4 : 4 )) out before after
  before=$(cpu "$1" "${5:-}")
  out=$(pgbench -h 127.0.0.1 -p "$2" -U postgres -n -f $W/lookup.sql -M "$3" -c "$4" -j $j -T "$SECS" postgres 2>&1) || { echo "$1 $3 $4 FAILED: $(echo "$out" | tail -3)"; return; }
  sleep 0.3; after=$(cpu "$1" "${5:-}")
  echo "$out" | awk -v n="$1" -v m="$3" -v c="$4" -v t=$((after-before)) -v hz="$(getconf CLK_TCK)" '
    /^tps = /{tps=$3} /actually processed:/{split($NF,a,"/"); x=a[1]}
    END {printf "%-10s %-9s c=%-3s %9.0f tps %6.1f us server CPU per query\n", n, m, c, tps, t/hz*1e6/x}'
}
for mode in ${MODES:-simple prepared}; do for c in ${CLIENTS:-1 8 32}; do for s in ${SERVERS:-postgres blood-1t blood-2t blood-4t}; do
  t=${s//[!0-9]/}
  if [ $s = postgres ]; then run $s 5432 $mode $c; else run $s $((5440+t)) $mode $c ${pid[$t]}; fi
done; done; done
kill %1 %2 %3 2>/dev/null || true
