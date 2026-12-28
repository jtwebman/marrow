#!/bin/bash
# Dumps random databases with `marrow dump` and loads them into a new Marrow database and into stock Postgres 19.
# Usage: scripts/dump-diff.sh [SEED [COUNT]]
set -euo pipefail
cd "$(dirname "$0")/.."
exec scripts/linux.sh bash -c '
  set -euo pipefail
  bin=/usr/lib/postgresql/19/bin; dir=/tmp/pg; mkdir $dir; chown postgres $dir
  su postgres -c "$bin/initdb -D $dir -A trust -E UTF8 --locale-provider=builtin --builtin-locale=C.UTF-8 --locale=C >/dev/null && $bin/pg_ctl -D $dir -o \"-c fsync=off\" -w -l $dir/log start >/dev/null"
  createdb -U postgres first; createdb -U postgres second
  mkdir -p build
  blood pkg fetch
  blood build marrow_app.main -o build/marrow
  python3 scripts/dump_diff.py "$1" "$2" build/marrow
' _ "${1:-1}" "${2:-150}"
