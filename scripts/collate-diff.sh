#!/bin/bash
# Sorts random texts in every language with pkg/collate and stock Postgres 19, and reports every difference.
# Stock's ICU has an older Unicode, so some orders differ for good reasons. With `same` only this is left, where signs don't
# count (`ka-shifted`, and always in Thai): when two texts start the same, ICU forgets that a sign it left out came before a mark,
# and counts the mark. Its answers contradict each other there, so we don't do the same.
# Usage: scripts/collate-diff.sh [SEED [COUNT]]
#        scripts/collate-diff.sh SEED COUNT same       with tables of the version that stock has, so nothing excuses a difference
#        scripts/collate-diff.sh SEED COUNT save > apps/collate_diff/stock.txt
#        scripts/collate-diff.sh conformance FOLDER    Unicode's whole tests, once collation_tables.py FOLDER --tests has unpacked them
set -euo pipefail
cd "$(dirname "$0")/.."
if [ "${1:-}" = conformance ]; then
  command -v blood >/dev/null || export PATH="$PATH:$(cygpath "$LOCALAPPDATA")/Programs/Blood/bin"
  exe=build/collate_diff; [ "${OS:-}" = Windows_NT ] && exe=build/collate_diff.exe
  mkdir -p build
  blood build collate_diff.main -o "$exe"
  exec python scripts/collate_diff.py conformance "$2" "$exe"
fi
exec scripts/linux.sh bash -c '
  set -euo pipefail
  exec 3>&1 1>&2
  bin=/usr/lib/postgresql/19/bin; dir=/tmp/pg; mkdir $dir; chown postgres $dir
  su postgres -c "$bin/initdb -D $dir -A trust -E UTF8 --locale-provider=icu --icu-locale=und >/dev/null && $bin/pg_ctl -D $dir -w -o \"-k /tmp -c fsync=off\" -l $dir/log start >/dev/null"
  mkdir -p build
  python3 scripts/collation_tables.py /root/.cache/blood/unicode --rules /tmp/rules $([ "$3" != same ] || echo --like-stock)
  blood pkg fetch
  blood build collate_diff.main -o build/collate_diff
  python3 scripts/collate_diff.py $([ "$3" = save ] && echo save || echo stock) "$1" "$2" build/collate_diff /tmp/rules >&3
' _ "${1:-1}" "${2:-400}" "${3:-}"
