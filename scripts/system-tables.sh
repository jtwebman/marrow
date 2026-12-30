#!/bin/bash
# Prints pkg/catalog/stock_tables.blood, stock_views.blood with `views`, or pkg/settings/about.blood with `settings`: what Postgres 19's system tables are like, and the rows that are the same in
# every database, from stock's own tables. Move it into place afterwards: a redirect straight there empties it first.
set -euo pipefail
cd "$(dirname "$0")/.."
exec scripts/linux.sh bash -c '
  set -euo pipefail
  exec 3>&1 1>&2
  bin=/usr/lib/postgresql/19/bin; dir=/tmp/pg; mkdir $dir; chown postgres $dir
  su postgres -c "$bin/initdb -D $dir -A trust -E UTF8 --locale-provider=builtin --builtin-locale=C.UTF-8 --locale=C >/dev/null && $bin/pg_ctl -D $dir -w -l $dir/log start >/dev/null"
  exec python3 scripts/system_$1.py >&3
' _ "${1:-tables}"
