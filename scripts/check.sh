#!/bin/bash
# Everything that must pass before a commit: types, tests, lint, and a real build of the program.
set -euo pipefail
cd "$(dirname "$0")/.."
command -v blood >/dev/null || export PATH="$PATH:$(cygpath "$LOCALAPPDATA")/Programs/Blood/bin"
exe=build/marrow; [ "${OS:-}" = Windows_NT ] && exe=build/marrow.exe
mkdir -p build
blood pkg fetch
blood check
# The crash sweeps take up to 30 seconds each, and more on a busy machine.
blood test --timeout 180
blood lint
blood build marrow_app.main -o "$exe"
"./$exe" --version
# A real program on a real disk: the shell writes, and is read by another run of it.
folder=$(mktemp -d); trap 'rm -rf "$folder"' EXIT
"./$exe" "$folder/app.db" "create table t (a int primary key, b text); insert into t values (1, 'here'), (2, 'too')" > /dev/null
"./$exe" "$folder/app.db" "delete from t where a = 2; select b from t" | grep -q '(1 row)'
notes=$PWD/${exe/marrow/notes}
blood build notes.main -o "$notes"
(cd "$folder" && "$notes" add "buy milk" && "$notes" add "sleep" && "$notes" remove 1 && [ "$("$notes" | tr -d '\r')" = "2: sleep" ])
# Only Linux says how much memory a program really used.
if [ -r /proc/self/status ] && [ "${OS:-}" != Windows_NT ]; then
  blood build membench.main -o build/membench
  ./build/membench "$folder" 16
fi
