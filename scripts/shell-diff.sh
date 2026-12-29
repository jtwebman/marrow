#!/bin/bash
# Runs the same scripts through `marrow app.db` and psql with stock Postgres 19. Both must print the same, but for the
# exit status and what comes after an error.
set -euo pipefail
cd "$(dirname "$0")/.."
exec scripts/linux.sh bash -c '
  set -euo pipefail
  bin=/usr/lib/postgresql/19/bin; dir=/tmp/pg; mkdir $dir; chown postgres $dir
  su postgres -c "$bin/initdb -D $dir -A trust -E UTF8 --locale-provider=builtin --builtin-locale=C.UTF-8 --locale=C >/dev/null && $bin/pg_ctl -D $dir -w -l $dir/log start >/dev/null"
  mkdir -p build /tmp/db
  blood pkg fetch
  blood build marrow_app.main -o build/marrow
  wrong=0; n=0
  while IFS= read -r -d "" script; do
    n=$((n + 1))
    psql -qX -U postgres -c "drop schema public cascade; create schema public" >/dev/null 2>&1
    rm -f /tmp/db/*
    printf "%s" "$script" | psql -X -v ON_ERROR_STOP=1 -U postgres 2>&1 | sed "s/^psql:<stdin>:[0-9]*: //" > /tmp/stock || true
    printf "%s" "$script" | build/marrow --collation C /tmp/db/app.db > /tmp/ours 2>&1 || true
    if ! diff /tmp/stock /tmp/ours > /tmp/diff; then
      wrong=$((wrong + 1)); printf "%s\n" "---" "$script"; cat -A /tmp/diff
    fi
  done < <(sed "s/^====\$/\x0/" scripts/shell_cases.sql | tr -d "\r"; printf "\0")
  echo "$n scripts, $wrong differ"
  [ $wrong = 0 ] && [ $n -gt 10 ]
'
