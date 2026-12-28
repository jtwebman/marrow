#!/bin/bash
# Asks pkg/types/jsonb and stock Postgres 19 the same random questions about JSON and reports every difference.
# Usage: scripts/json-diff.sh [SEED [COUNT]]
#        scripts/json-diff.sh SEED COUNT save > apps/json_diff/stock.txt    renews the answers the normal tests use
set -euo pipefail
cd "$(dirname "$0")/.."
exec scripts/linux.sh bash -c '
  set -euo pipefail
  exec 3>&1 1>&2
  bin=/usr/lib/postgresql/19/bin; dir=/tmp/pg; mkdir $dir; chown postgres $dir
  su postgres -c "$bin/initdb -D $dir -A trust -E UTF8 --locale-provider=builtin --builtin-locale=C.UTF-8 --locale=C >/dev/null && $bin/pg_ctl -D $dir -w -l $dir/log start >/dev/null"
  mkdir -p build
  blood pkg fetch
  blood build json_diff.main -o build/json_diff
  python3 scripts/json_diff.py make "$1" "$2" /tmp/cases
  python3 scripts/json_diff.py ask /tmp/cases /tmp/stock
  build/json_diff < /tmp/cases > /tmp/ours
  if [ "$3" = save ]; then
    python3 scripts/json_diff.py sample 100 /tmp/cases /tmp/stock /tmp/ours >&3
  else
    python3 scripts/json_diff.py compare /tmp/cases /tmp/stock /tmp/ours >&3
  fi
' _ "${1:-1}" "${2:-50000}" "${3:-}"
