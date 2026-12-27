#!/bin/bash
# Compares our SQL parser with stock Postgres 19: what each accepts, error messages and positions, and trees.
# Usage: scripts/sql_stock.sh                       compare on our own test data
#        scripts/sql_stock.sh compare FILE..        compare on the queries in FILE, one a line or after `-- next` lines
#        scripts/sql_stock.sh write FILE..          print test data for the queries in FILE, with stock's answers
#        scripts/sql_stock.sh keywords              print pkg/sql/keywords.blood
# SHOW=n shows n of each kind of difference. Nothing is run on the server: it only parses.
set -euo pipefail
cd "$(dirname "$0")/.."
docker image inspect marrow-dev >/dev/null 2>&1 || docker build -t marrow-dev docker >&2
here=$(pwd -W 2>/dev/null || pwd)
command=${1:-compare}; [ $# -eq 0 ] || shift
[ $# -gt 0 ] || [ "$command" = keywords ] || set -- pkg/sql/testdata/*.tsv
files=(); [ $# -eq 0 ] || files=("$@")
{ [ $# -eq 0 ] || tar cf - "${files[@]}"; } | MSYS_NO_PATHCONV=1 docker run -i --rm -e SHOW -v "$here:/src:ro" -v "marrow-blood-cache-$(basename "$PWD"):/root/.cache/blood" \
  --entrypoint bash marrow-dev -c '
  set -euo pipefail
  mkdir -p /work/queries && cd /work/queries && { tar xf - 2>/dev/null || true; }
  cd /src && tar c --exclude=./.git --exclude=./.blood --exclude=./build --exclude=./.claude . | tar x -C /work
  bin=/usr/lib/postgresql/19/bin; mkdir /pg && chown postgres /pg
  su postgres -c "$bin/initdb -D /pg -A trust >/dev/null && $bin/pg_ctl -D /pg -w -l /pg/log -o -clisten_addresses=127.0.0.1 start >/dev/null"
  cd /work; command=$1; shift
  if [ "$command" = keywords ]; then exec python3 scripts/sql_stock.py keywords; fi
  { blood pkg fetch && blood build sqlcheck.main -o /work/sqlcheck; } >&2
  cd queries && exec python3 ../scripts/sql_stock.py "$command" /work/sqlcheck "$@"' _ "$command" ${files[@]+"${files[@]}"}
