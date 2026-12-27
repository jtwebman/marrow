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
# A real client, where there is one. The server is killed, and what it said was committed must be there.
if command -v psql >/dev/null && [ "${OS:-}" != Windows_NT ]; then
  "./$exe" serve "$folder/served.db" --port 54329 & server=$!
  trap 'kill -9 $server 2>/dev/null || true; rm -rf "$folder"' EXIT
  for _ in $(seq 100); do (echo > /dev/tcp/127.0.0.1/54329) 2>/dev/null && break; sleep 0.1; done
  ask() { psql -X -qAt -v ON_ERROR_STOP=1 -h 127.0.0.1 -p 54329 -U me served "$@"; }
  ask -c "create table t (a int primary key, b text)" -c "insert into t values (1, 'one'), (2, 'two')"
  [ "$(ask -c "select b from t order by a desc")" = $'two\none' ]
  kill -9 $server; wait $server 2>/dev/null || true
  "./$exe" "$folder/served.db" "select b from t" | grep -q '(2 rows)'
fi
# Asked to stop, the server does so in good order, though someone is connected.
if [ "${OS:-}" != Windows_NT ]; then
  "./$exe" serve "$folder/stopped.db" --port 54328 2> "$folder/stopped.log" & server=$!
  trap 'kill -9 $server 2>/dev/null || true; rm -rf "$folder"' EXIT
  for _ in $(seq 100); do (exec 3<>/dev/tcp/127.0.0.1/54328) 2>/dev/null && break; sleep 0.1; done
  exec 3<>/dev/tcp/127.0.0.1/54328
  kill -TERM $server; wait $server
  exec 3>&-
  grep -q 'marrow: stopped' "$folder/stopped.log"
fi
notes=$PWD/${exe/marrow/notes}
blood build notes.main -o "$notes"
(cd "$folder" && "$notes" add "buy milk" && "$notes" add "sleep" && "$notes" remove 1 && [ "$("$notes" | tr -d '\r')" = "2: sleep" ])
# Only Linux says how much memory a program really used.
if [ -r /proc/self/status ] && [ "${OS:-}" != Windows_NT ]; then
  blood build membench.main -o build/membench
  ./build/membench "$folder" 16
fi
