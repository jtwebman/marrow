#!/bin/bash
# Compares how pkg/catalog and stock Postgres 19 show defaults, checks, generated columns, constraints and indexes, and
# reports every difference.
# Usage: scripts/spell-diff.sh [SEED [COUNT]]
#        scripts/spell-diff.sh SEED COUNT save    prints the scripts with stock's answers for the normal tests: apps/ddl_diff/spelled.txt (1 600)
# Move saved output into place afterwards: redirecting it straight over a file empties that file first.
set -euo pipefail
cd "$(dirname "$0")/.."
exec scripts/linux.sh bash -c '
  set -euo pipefail
  exec 3>&1 1>&2
  bin=/usr/lib/postgresql/19/bin; dir=/tmp/pg; mkdir $dir; chown postgres $dir
  su postgres -c "$bin/initdb -D $dir -A trust -E UTF8 --locale-provider=builtin --builtin-locale=C.UTF-8 --locale=C >/dev/null && $bin/pg_ctl -D $dir -w -l $dir/log start >/dev/null"
  python3 scripts/spell_diff.py make "$1" "$2" /tmp/cases
  python3 scripts/spell_diff.py ask /tmp/cases /tmp/stock
  mkdir -p build
  blood pkg fetch
  blood build ddl_diff.main -o build/ddl_diff
  python3 scripts/answering.py /tmp/cases /tmp/ours build/ddl_diff
  python3 scripts/spell_diff.py "${3:-compare}" /tmp/cases /tmp/stock /tmp/ours ${4:-} >&3
' _ "${1:-1}" "${2:-3000}" "${3:-}" "${4:-}"
