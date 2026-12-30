#!/bin/bash
# Everything that must pass before a commit: types, tests, lint, and a real build of the program.
# It ends with what this system had to leave out.
set -euo pipefail
cd "$(dirname "$0")/.."
blood=$(scripts/blood.sh); export PATH="$blood:$PATH"
exe=build/marrow; [ "${OS:-}" = Windows_NT ] && exe=build/marrow.exe
mkdir -p build

left_out=()
leave_out() { echo "LEFT OUT: $1"; left_out+=("$1"); }
give_up() { echo "check.sh: $1" >&2; exit 1; }

# Runs tests and goes by the counts: a run that another one cancelled, or that found no tests, can end with 0.
# The counts are in $picked, $passed and $refused. Refused tests are for the caller to judge.
run_tests() {
  local log=$1 status=0 failed skipped; shift
  blood test "$@" 2>&1 | tee "$log" | { grep -v '^refused .*: tape, search and trace require VM execution' || true; } || status=$?
  read -r picked passed failed skipped refused < <(sed -nE 's/.*listed=[0-9]+ picked=([0-9]+) executed=[0-9]+ passed=([0-9]+) failed=([0-9]+) skipped=([0-9]+) refused=([0-9]+).*/\1 \2 \3 \4 \5/p' "$log" | tail -1) ||
    give_up "blood test $* ended with $status and without counts"
  [ "$failed" = 0 ] && [ "$skipped" = 0 ] && [ "$picked" -gt 0 ] && [ $((passed + refused)) = "$picked" ] ||
    give_up "blood test $*: of $picked tests $passed passed, $failed failed, $skipped were skipped and $refused refused"
  [ "$status" = 0 ] || [ "$refused" -gt 0 ] || give_up "blood test $* ended with $status"
}
in_source=$(cat $(find pkg apps examples -name '*.blood') | grep -c '^test "')
all_there() { [ "$picked" = "$in_source" ] || give_up "blood test ran $picked tests, but the source has $in_source"; }

blood pkg fetch
blood check
# The crash sweeps take up to three minutes each on a busy machine.
# Only on Linux, because of the time: 13 minutes on the Mac, against 4 as a release is built.
if [ "$(uname)" = Linux ]; then
  run_tests build/unoptimised.log --timeout 400
  all_there
  [ "$refused" = 0 ] || give_up "$refused tests were refused"
else
  leave_out "the unoptimised tests, which run on Linux"
fi
# Built as a release is. Blood leaves out the tests that need its interpreter, so those run after it.
log=build/tests.log
run_tests "$log" --release --timeout 400
all_there
rest=(); while IFS= read -r name; do rest+=("$name"); done < <(sed -nE 's/^refused (.*): tape, search and trace require VM execution\r?$/\1/p' "$log")
[ "$refused" = "${#rest[@]}" ] || give_up "$refused tests were refused, but only ${#rest[@]} because they need the interpreter"
if [ "${#rest[@]}" -gt 0 ] && [ "$(uname)" != Linux ]; then
  want=${#rest[@]}
  run_tests "$log.rest" "${rest[@]}" --engine vm --timeout 400
  [ "$passed" = "$want" ] || give_up "$passed of $want tests ran in the interpreter"
fi
blood lint
rm -f "$exe"
blood build marrow_app.main -o "$exe"
"./$exe" --version
# A real program on a real disk: the shell writes, and is read by another run of it.
folder=$(mktemp -d); trap 'rm -rf "$folder"' EXIT
"./$exe" "$folder/app.db" "create table t (a int primary key, b text); insert into t values (1, 'here'), (2, 'too')" > /dev/null
"./$exe" "$folder/app.db" "delete from t where a = 2; select b from t" | grep -q '(1 row)'
# Starts it as $server and waits until it says that it serves: if the port is taken, whoever has it would answer.
serve() {
  "./$exe" serve "$folder/$1.db" --port "$2" 2> "$folder/$1.log" & server=$!
  trap 'kill -9 $server 2>/dev/null || true; rm -rf "$folder"' EXIT
  for _ in $(seq 100); do grep -q 'marrow: serving' "$folder/$1.log" && return; sleep 0.1; done
  cat "$folder/$1.log" >&2; give_up "the server didn't start on port $2"
}
# A real client, where there is one. The server is killed, and what it said was committed must be there.
if [ "${OS:-}" = Windows_NT ]; then
  leave_out "psql with a server that's killed, which runs on Linux and macOS"
elif ! command -v psql >/dev/null; then
  leave_out "psql with a server that's killed, because psql isn't in the PATH"
else
  serve served 54329
  ask() { psql -X -qAt -v ON_ERROR_STOP=1 -h 127.0.0.1 -p 54329 -U me served "$@"; }
  ask -c "create table t (a int primary key, b text)" -c "insert into t values (1, 'one'), (2, 'two')"
  [ "$(ask -c "select b from t order by a desc")" = $'two\none' ]
  kill -9 $server; wait $server 2>/dev/null || true
  "./$exe" "$folder/served.db" "select b from t" | grep -q '(2 rows)'
  echo "psql with a server that's killed: ok"
fi
# Asked to stop, the server does so in good order, though someone is connected.
if [ "${OS:-}" = Windows_NT ]; then
  leave_out "stopping the server in good order, which runs on Linux and macOS"
else
  serve stopped 54328
  exec 3<>/dev/tcp/127.0.0.1/54328
  kill -TERM $server; wait $server
  exec 3>&-
  grep -q 'marrow: stopped' "$folder/stopped.log"
  echo "stopping in good order: ok"
fi
notes=$PWD/${exe/marrow/notes}
rm -f "$notes"
blood build notes.main -o "$notes"
(cd "$folder" && "$notes" add "buy milk" && "$notes" add "sleep" && "$notes" remove 1 && [ "$("$notes" | tr -d '\r')" = "2: sleep" ])
# Only Linux says how much memory a program really used.
if [ -r /proc/self/status ] && [ "${OS:-}" != Windows_NT ]; then
  rm -f build/membench
  blood build membench.main -o build/membench
  ./build/membench "$folder" 16
  rm -f build/deep
  blood build --release sql_diff.main -o build/deep
  python3 scripts/stack.py build/deep
else
  leave_out "the memory and stack measurements, which run on Linux"
fi
echo "check.sh: all that ran has passed"
for what in ${left_out[@]+"${left_out[@]}"}; do echo "  left out: $what"; done
