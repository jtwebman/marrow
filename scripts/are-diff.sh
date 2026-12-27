#!/bin/bash
# Asks pkg/are and stock Postgres 19 the same random questions about regular expressions and reports every difference.
# Usage: scripts/are-diff.sh [SEED [COUNT]]
#        scripts/are-diff.sh SEED COUNT save    prints answers for the normal tests: apps/are_diff/stock.txt (own FOLDER save, then 5 60000 save)
#        scripts/are-diff.sh own FOLDER         the patterns of Postgres's own tests: FOLDER is its source tree
#        scripts/are-diff.sh chars              every character there is, with every class and any case
#        scripts/are-diff.sh tables             prints pkg/are/unicode.blood, from what stock says of each character
# Move saved output into place afterwards: redirecting it straight over a file empties that file first.
set -euo pipefail
cd "$(dirname "$0")/.."
if [ "${1:-}" = own ]; then
  folder="$(cd "$2" && (pwd -W 2>/dev/null || pwd))"
  export DOCKER_ARGS="${DOCKER_ARGS:-} -v $folder:/postgres:ro"
fi
exec scripts/linux.sh bash -c '
  set -euo pipefail
  exec 3>&1 1>&2
  bin=/usr/lib/postgresql/19/bin; dir=/tmp/pg; mkdir $dir; chown postgres $dir
  su postgres -c "$bin/initdb -D $dir -A trust -E UTF8 --locale-provider=builtin --builtin-locale=C.UTF-8 --locale=C >/dev/null && $bin/pg_ctl -D $dir -w -l $dir/log start >/dev/null"
  if [ "$1" = tables ]; then exec python3 scripts/are_diff.py tables >&3; fi
  mkdir -p build
  blood pkg fetch
  blood build are_diff.main -o build/are_diff
  if [ "$1" = own ]; then python3 scripts/are_diff.py own /postgres /tmp/cases
  elif [ "$1" = chars ]; then python3 scripts/are_diff.py chars /tmp/cases; else python3 scripts/are_diff.py make "$1" "$2" /tmp/cases; fi
  python3 scripts/are_diff.py ask /tmp/cases /tmp/stock
  build/are_diff < /tmp/cases > /tmp/ours
  if [ "$3" = save ]; then
    python3 scripts/are_diff.py sample /tmp/cases /tmp/stock /tmp/ours >&3
  else
    python3 scripts/are_diff.py compare /tmp/cases /tmp/stock /tmp/ours >&3
  fi
' _ "${1:-1}" "${2:-20000}" "${3:-}"
