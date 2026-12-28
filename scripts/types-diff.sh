#!/bin/bash
# Asks pkg/types and stock Postgres 19 the same random questions and reports every difference.
# Usage: scripts/types-diff.sh [SEED [COUNT]]
#        scripts/types-diff.sh SEED COUNT zones [save]   asks about COUNT times in every time zone instead (zones.txt)
#        scripts/types-diff.sh SEED COUNT save > apps/types_diff/stock.txt    renews the answers the normal tests use
set -euo pipefail
cd "$(dirname "$0")/.."
exec scripts/linux.sh bash -c '
  set -euo pipefail
  exec 3>&1 1>&2
  bin=/usr/lib/postgresql/19/bin; dir=/tmp/pg; mkdir $dir; chown postgres $dir
  su postgres -c "$bin/initdb -D $dir -A trust -E UTF8 --locale-provider=builtin --builtin-locale=C.UTF-8 --locale=C >/dev/null && $bin/pg_ctl -D $dir -w -l $dir/log start >/dev/null"
  mkdir -p build
  blood pkg fetch
  blood build types_diff.main -o build/types_diff
  python3 scripts/types_diff.py "$([ "$3" = zones ] && echo zones || echo make)" "$1" "$2" /tmp/cases
  python3 scripts/types_diff.py ask /tmp/cases /tmp/stock
  build/types_diff < /tmp/cases > /tmp/ours
  if [ "$3" = save ] || [ "$4" = save ]; then
    python3 scripts/types_diff.py sample "$([ "$3" = zones ] && echo 1000000 || echo 6)" /tmp/cases /tmp/stock /tmp/ours >&3
  else
    python3 scripts/types_diff.py compare /tmp/cases /tmp/stock /tmp/ours >&3
  fi
' _ "${1:-1}" "${2:-20000}" "${3:-}" "${4:-}"
