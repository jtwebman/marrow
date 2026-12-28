#!/bin/bash
# Runs the same CREATE, ALTER, DROP, TRUNCATE and COMMENT statements with pkg/catalog and stock Postgres 19, and reports every difference.
# Usage: scripts/ddl-diff.sh [SEED [COUNT]]
#        scripts/ddl-diff.sh SEED COUNT save    prints the scripts with stock's answers for the normal tests: apps/ddl_diff/stock.txt (1 60)
# Move saved output into place afterwards: redirecting it straight over a file empties that file first.
set -euo pipefail
cd "$(dirname "$0")/.."
exec scripts/linux.sh bash -c '
  set -euo pipefail
  exec 3>&1 1>&2
  bin=/usr/lib/postgresql/19/bin; dir=/tmp/pg; mkdir $dir; chown postgres $dir
  su postgres -c "$bin/initdb -D $dir -A trust -E UTF8 --locale-provider=builtin --builtin-locale=C.UTF-8 --locale=C >/dev/null && $bin/pg_ctl -D $dir -w -l $dir/log start >/dev/null"
  python3 scripts/ddl_diff.py make "$1" "$2" /tmp/cases
  python3 scripts/ddl_diff.py ask /tmp/cases /tmp/stock
  if [ "$3" = save ]; then
    # Each statement, then what stock says to it.
    awk "NR==FNR { stock[NR]=\$0; next } /^---\$/ { print; next } { print; print stock[++n] }" /tmp/stock /tmp/cases >&3
    exit
  fi
  mkdir -p build
  blood pkg fetch
  blood build ddl_diff.main -o build/ddl_diff
  build/ddl_diff < /tmp/cases > /tmp/ours
  python3 scripts/ddl_diff.py compare /tmp/cases /tmp/stock /tmp/ours >&3
' _ "${1:-1}" "${2:-3000}" "${3:-}"
