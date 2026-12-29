#!/bin/bash
# Like scripts/sql-diff.sh for many kinds of scripts: builds once, then runs them side by side, each beside a stock
# Postgres of its own. Says one line for each kind, and ends with 1 if one of them couldn't be compared.
# Usage: scripts/kinds.sh SEED COUNT [KIND..]      default: every kind there is
# AT_ONCE=3 runs three at a time (2). More than the machine can do makes stock run out of time, and what it doesn't
# answer in time isn't compared: each line says how many statements that were. If we don't answer, that's a difference.
# The differences are in build/kinds/SEED/KIND.txt.
set -euo pipefail
cd "$(dirname "$0")/.."
seed=${1:?} count=${2:?}; shift 2
[ $# -gt 0 ] || set -- $(sed -n '/^KINDS = {/,/^}/p' scripts/sql_diff.py | sed -n 's/^ *"\([a-z_]*\)":.*/\1/p')
out=build/kinds/$seed; mkdir -p "$out"
here=$(pwd -W 2>/dev/null || pwd)
DOCKER_ARGS="${DOCKER_ARGS:-} -v $here/$out:/out" scripts/linux.sh bash -c '
  set -euo pipefail
  mkdir -p build; blood pkg fetch > /dev/null; blood build sql_diff.main -o build/sql_diff > /tmp/build.log 2>&1 || { tail -20 /tmp/build.log; exit 1; }
  export SEED=$1 COUNT=$2 AT_ONCE=$3; shift 3
  one() {
    kind=$1; export PGPORT=$2; dir=/tmp/pg-$kind; f=/tmp/$kind; bin=/usr/lib/postgresql/19/bin
    install -d -o postgres "$dir"
    su postgres -c "$bin/initdb -D $dir -A trust -E UTF8 --locale-provider=builtin --builtin-locale=C.UTF-8 --locale=C >/dev/null && $bin/pg_ctl -D $dir -o \"-p $PGPORT\" -w -l $dir/log start >/dev/null" || return 1
    python3 scripts/sql_diff.py make "$SEED" "$COUNT" $f.cases "$kind" && python3 scripts/sql_diff.py ask $f.cases $f.stock 2> $f.late \
      && python3 scripts/answering.py $f.cases $f.ours build/sql_diff 2> $f.told && python3 scripts/sql_diff.py compare $f.cases $f.stock $f.ours > /out/$kind.txt 2>&1
    code=$?
    su postgres -c "$bin/pg_ctl -D $dir -m immediate stop >/dev/null" || true
    [ $code = 0 ] || tail -3 $f.late $f.told
    echo "$kind: exit $code, $(tail -1 $f.late), $(tail -1 $f.told), $(tail -1 /out/$kind.txt | cut -c1-200)"
    rm -rf "$dir"; return $code
  }
  export -f one
  port=6000; for k in "$@"; do port=$((port + 1)); echo "$k $port"; done | xargs -P "$AT_ONCE" -L 1 bash -c "one \$0 \$1"
' _ "$seed" "$count" "${AT_ONCE:-2}" "$@"
