#!/bin/bash
# Prints the folder of the Blood that Marrow is built with, after building it there the first time (a few minutes).
# It's the release plus our fixes that the release doesn't have yet, `blood.pin` says which, and goes beside the release,
# which builds it. To use it: export PATH="$(scripts/blood.sh):$PATH". MARROW_BLOOD names another place for it.
set -euo pipefail
pin=$(dirname "$0")/blood.pin
from=$(sed -n 's/^from //p' "$pin"); commit=$(sed -n 's/^commit //p' "$pin")
exe=blood; home=${MARROW_BLOOD:-$HOME/.local/marrow-blood}; releases="$HOME/.local/blood:$HOME/.blood/bin:/opt/blood"
if [ "${OS:-}" = Windows_NT ]; then
  exe=blood.exe; programs=$(cygpath "$LOCALAPPDATA")/Programs
  home=${MARROW_BLOOD:-$programs/marrow-blood}; releases=$programs/Blood/bin
fi
to=$home/${commit:0:12}
if [ ! -x "$to/$exe" ]; then
  export PATH="$releases:$PATH"
  mkdir -p "$home"
  work=$(mktemp -d "$home/build.XXXXXX")
  trap 'chmod -R u+w "$work"; rm -rf "$work"' EXIT
  (
    mkdir "$work/src" "$work/db" "$work/out"; cd "$work/src"
    git init -q; git config core.autocrlf false; git config core.symlinks false
    git fetch -q --depth 1 "$from" "$commit"; git checkout -q FETCH_HEAD
    blood --db "$work/db" load --stage-only .
    blood --db "$work/db" build blood.drive.main -o "$work/out/$exe"
    "$work/out/$exe" --db "$work/db" build --std-store "$work/out/std-store"
  ) >&2
  [ -e "$to" ] || mv "$work/out" "$to"
fi
echo "$to"
