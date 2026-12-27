#!/usr/bin/env bash
# Asks pkg/types and stock Postgres 19 the same random questions and reports every difference.
# Usage: scripts/types-diff.sh [SEED [COUNT]]
set -euo pipefail
cd "$(dirname "$0")/.."
exec scripts/linux.sh bash -c '
  set -e
  bin=/usr/lib/postgresql/19/bin; dir=/tmp/pg; mkdir $dir; chown postgres $dir
  su postgres -c "$bin/initdb -D $dir -A trust -E UTF8 --locale=C.UTF-8 >/dev/null && $bin/pg_ctl -D $dir -w -l $dir/log start >/dev/null"
  mkdir -p build
  blood pkg fetch && blood build types_diff.main -o build/types_diff
  python3 scripts/types_diff.py make "$1" "$2" /tmp/cases
  python3 scripts/types_diff.py ask /tmp/cases /tmp/stock
  build/types_diff < /tmp/cases > /tmp/ours
  python3 scripts/types_diff.py compare /tmp/cases /tmp/stock /tmp/ours
' _ "${1:-1}" "${2:-20000}"
