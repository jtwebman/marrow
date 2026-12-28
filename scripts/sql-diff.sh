#!/bin/bash
# Runs the same SQL scripts with pkg/run and stock Postgres 19, and reports every difference.
# Usage: scripts/sql-diff.sh [SEED [COUNT]]
#        scripts/sql-diff.sh SEED COUNT save    prints the scripts with their answers for the normal tests, once compared: apps/sql_diff/answers.txt (2 80)
# KIND=sequences, KIND=aggregates, KIND=system, KIND=regex, KIND=foreign, KIND=advice (advisory locks), KIND=chance (random numbers, UUIDs and the clock) or KIND=rows (functions that give rows) runs only the scripts about those.
# LANGUAGE=und (or de, sv ..) sorts text in the order of a language on both sides, and not by bytes.
# Move saved output into place afterwards: redirecting it straight over a file empties that file first.
set -euo pipefail
cd "$(dirname "$0")/.."
exec scripts/linux.sh bash -c '
  set -euo pipefail
  exec 3>&1 1>&2
  bin=/usr/lib/postgresql/19/bin; dir=/tmp/pg; mkdir $dir; chown postgres $dir
  if [ -n "$4" ]; then locale="--locale-provider=icu --icu-locale=$4"; else locale="--locale-provider=builtin --builtin-locale=C.UTF-8"; fi
  su postgres -c "$bin/initdb -D $dir -A trust -E UTF8 $locale --locale=C >/dev/null && $bin/pg_ctl -D $dir -w -l $dir/log start >/dev/null"
  python3 scripts/sql_diff.py make "$1" "$2" /tmp/cases $5
  python3 scripts/sql_diff.py ask /tmp/cases /tmp/stock
  mkdir -p build
  blood pkg fetch
  blood build sql_diff.main -o build/sql_diff
  build/sql_diff $4 < /tmp/cases > /tmp/ours
  if [ "$3" = save ]; then
    python3 scripts/sql_diff.py compare /tmp/cases /tmp/stock /tmp/ours
    # Each statement, then what we say to it, which stock agrees with or has a reason not to.
    awk "NR==FNR { ours[NR]=\$0; next } /^---\$/ { print; next } { print; print ours[++n] }" /tmp/ours /tmp/cases >&3
    exit
  fi
  python3 scripts/sql_diff.py compare /tmp/cases /tmp/stock /tmp/ours >&3
' _ "${1:-1}" "${2:-3000}" "${3:-}" "${LANGUAGE:-}" "${KIND:-}"
