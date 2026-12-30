#!/bin/bash
# The quick look before a release: which libraries and tools can start at all? Each connects the way it does by itself, makes
# a table, puts a row in, reads it and lists the tables, on stock Postgres 19 and on Marrow. docs/compat.md has the answers.
# Usage: scripts/first.sh [NAME..]      default: every folder of compat/first
# Ends with the steps that differ, and with 1 if there are any that compat/first/known.txt doesn't have.
# It builds one image at a time and deletes each when it's done, since together they take 4 GB. KEEP=1 keeps them.
# What they said and the SQL they sent is in build/first/NAME/{stock,marrow}.{txt,sql}.
set -euo pipefail
cd "$(dirname "$0")/.."
export MSYS_NO_PATHCONV=1
here=$(pwd -W 2>/dev/null || pwd)
me=$(basename "$PWD")
box=marrow-first-$me-$$
names=("$@")
[ $# -gt 0 ] || for f in compat/first/*/Dockerfile; do names+=("$(basename "$(dirname "$f")")"); done
trap 'docker rm -f "$box" "$box-app" >/dev/null 2>&1 || true; docker volume rm "$box" >/dev/null 2>&1 || true' EXIT
trap 'exit 143' TERM INT

. scripts/compat/marrow.sh
docker run -d --rm --name "$box" --network none -v "$bin:/marrow:ro" -v "$box:/step" -v "$here/scripts/compat:/scripts:ro" --entrypoint sleep marrow-dev infinity >/dev/null
docker exec "$box" bash /scripts/box.sh start

failed=0
mkdir -p build/first
: > build/first/differ.txt
for name in "${names[@]}"; do
  out=build/first/$name
  rm -rf "$out" && mkdir -p "$out"
  docker build -q -t "marrow-first-$name" -f "compat/first/$name/Dockerfile" compat/first > "$out/build.txt" 2>&1 || { tail -30 "$out/build.txt"; failed=1; continue; }
  docker exec "$box" bash /scripts/box.sh fresh 2> /dev/null
  for server in stock marrow; do
    [ "$server" = stock ] && port=5442 || port=5443
    timeout 200 docker run --rm --name "$box-app" --network "container:$box" -e PGHOST=127.0.0.1 -e PGPORT=$port -e PGUSER=postgres -e PGPASSWORD=postgres \
      -e PGDATABASE=app -e TZ=UTC "marrow-first-$name" > "$out/$server.txt" 2> "$out/$server.err" || { echo "$name with $server: exit $?"; failed=1; docker rm -f "$box-app" >/dev/null 2>&1 || true; }
    docker exec "$box" cat /tmp/$server.log > "$out/$server.sql"
  done
  docker exec "$box" bash /scripts/box.sh alive || failed=1
  [ -s "$out/stock.txt" ] || { echo "$name said nothing"; failed=1; }
  # What a step that fails on Marrow says beside what stock gave.
  diff <(cat "$out/stock.txt") <(cat "$out/marrow.txt") | grep '^[<>]' | sed 's/^</stock  | /; s/^>/marrow | /' | tee -a build/first/differ.txt || true
  [ -n "${KEEP:-}" ] || docker rmi "marrow-first-$name" > /dev/null || true
  printf '%-10s %s steps, %s the same\n' "$name" "$(grep -c ' | ' "$out/stock.txt")" "$(comm -12 <(sort "$out/stock.txt") <(sort "$out/marrow.txt") | grep -c ' | ')"
done
new=$(grep '^marrow' build/first/differ.txt | cut -d'|' -f2,3 | sed 's/^ *//; s/ *$//' | grep -vxFf compat/first/known.txt || true)
[ -z "$new" ] || { printf 'new:\n%s\n' "$new"; failed=1; }
exit $failed
