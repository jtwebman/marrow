#!/bin/bash
# Runs the same CREATE, ALTER, DROP, TRUNCATE and COMMENT statements with pkg/catalog and stock Postgres 19, and reports every difference.
# Usage: scripts/ddl-diff.sh [SEED [COUNT]]
#        scripts/ddl-diff.sh SEED COUNT save    prints the scripts with their answers for the normal tests, once compared: apps/ddl_diff/stock.txt (1 60)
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
  mkdir -p build
  blood pkg fetch
  blood build ddl_diff.main -o build/ddl_diff
  python3 scripts/answering.py /tmp/cases /tmp/ours build/ddl_diff
  if [ "$3" = save ]; then
    python3 scripts/ddl_diff.py compare /tmp/cases /tmp/stock /tmp/ours
    # Each statement, then what we say to it, which stock agrees with or has a reason not to. Where we cannot do it yet, what stock says.
    awk -F"\t" "FILENAME==ARGV[1] { ours[FNR]=\$0; todo[FNR]=(\$2==\"0A000\" && \$3 ~ /^not supported yet/); next } FILENAME==ARGV[2] { stock[FNR]=\$0; next } /^---\$/ { print; next } { n++; print; print (todo[n] ? stock[n] : ours[n]) }" /tmp/ours /tmp/stock /tmp/cases >&3
    exit
  fi
  python3 scripts/ddl_diff.py compare /tmp/cases /tmp/stock /tmp/ours >&3
' _ "${1:-1}" "${2:-3000}" "${3:-}"
