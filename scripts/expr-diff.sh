#!/bin/bash
# Runs the same random queries over a few rows with pkg/expr and stock Postgres 19, and reports every difference.
# Usage: scripts/expr-diff.sh [SEED [COUNT]]
#        scripts/expr-diff.sh SEED COUNT save    prints answers for the normal tests: apps/expr_diff/stock.txt (9 60000)
#        scripts/expr-diff.sh SEED COUNT functions    calls every function and operator we have instead
#        scripts/expr-diff.sh SEED COUNT arrays    asks about arrays instead; with `save` behind it: apps/expr_diff/arrays.txt (1 20000)
#        scripts/expr-diff.sh SEED COUNT json    asks about json and jsonb instead; with `save` behind it: apps/expr_diff/json.txt (1 20000)
#        scripts/expr-diff.sh SEED COUNT patterns    asks about to_char, to_number, to_timestamp and to_date instead; with `save` behind it: apps/expr_diff/patterns.txt (1 20000)
#        scripts/expr-diff.sh catalog            prints pkg/expr/catalog.blood, from stock's own tables
# One known difference, about one query in 200,000: stock fails on a constant it only works out to guess how many rows
# match, such as 'a'::text::timestamp, though no row gets that far. pkg/expr fails only when a row does.
# Move saved output into place afterwards: redirecting it straight over a file empties that file first.
set -euo pipefail
cd "$(dirname "$0")/.."
exec scripts/linux.sh bash -c '
  set -euo pipefail
  exec 3>&1 1>&2
  bin=/usr/lib/postgresql/19/bin; dir=/tmp/pg; mkdir $dir; chown postgres $dir
  su postgres -c "$bin/initdb -D $dir -A trust -E UTF8 --locale-provider=builtin --builtin-locale=C.UTF-8 --locale=C >/dev/null && $bin/pg_ctl -D $dir -w -l $dir/log start >/dev/null"
  if [ "$1" = catalog ]; then exec python3 scripts/expr_catalog.py >&3; fi
  mkdir -p build
  blood pkg fetch
  blood build expr_diff.main -o build/expr_diff
  what=make; if [ "$3" = functions ] || [ "$3" = arrays ] || [ "$3" = json ] || [ "$3" = patterns ]; then what=$3; fi
  python3 scripts/expr_diff.py $what "$1" "$2" /tmp/cases
  python3 scripts/expr_diff.py ask /tmp/cases /tmp/stock
  build/expr_diff < /tmp/cases > /tmp/ours
  if [ "$3" = save ] || [ "$4" = save ]; then
    python3 scripts/expr_diff.py sample 1 /tmp/cases /tmp/stock /tmp/ours >&3
  else
    python3 scripts/expr_diff.py compare /tmp/cases /tmp/stock /tmp/ours >&3
  fi
' _ "${1:-1}" "${2:-20000}" "${3:-}" "${4:-}"
