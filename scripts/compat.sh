#!/bin/bash
# Runs small apps, each made with a library that people use, against stock Postgres 19 and Marrow and compares what they
# print. docs/compat.md says what they do and how to add one.
# Usage: scripts/compat.sh [NAME..]       default: every folder of compat/ that has a Dockerfile
#        scripts/compat.sh --schema NAME..  writes down what the library's tools ask stock about its tables
# What they printed and the SQL they sent is in build/compat/NAME/{stock,marrow}.{txt,sql,err}.
set -euo pipefail
cd "$(dirname "$0")/.."
export MSYS_NO_PATHCONV=1
here=$(pwd -W 2>/dev/null || pwd)
me=$(basename "$PWD")
box=marrow-compat-$me-$$
only_schema=
[ "${1:-}" != --schema ] || { only_schema=1; shift; }
names=("$@")
[ $# -gt 0 ] || for f in compat/*/Dockerfile; do names+=("$(basename "$(dirname "$f")")"); done

trap 'docker rm -f "$box" "$box-app" >/dev/null 2>&1 || true; docker volume rm "$box" >/dev/null 2>&1 || true' EXIT
trap 'exit 143' TERM INT

# Marrow is built once, and again only when its sources change.
bin=marrow-compat-bin-$me
sources=$(git ls-files -s -- apps/marrow pkg package.lock workspace.blood docker | cat - <(git diff HEAD -- apps/marrow pkg package.lock workspace.blood docker) | git hash-object --stdin)
if [ "$(docker run --rm -v "$bin:/marrow" --entrypoint cat marrow-dev /marrow/sources 2>/dev/null)" != "$sources" ]; then
  echo "building Marrow"
  DOCKER_ARGS="-v $bin:/marrow" scripts/linux.sh bash -c "mkdir -p build && blood pkg fetch && blood build marrow_app.main -o build/marrow && cp build/marrow /marrow/marrow && echo $sources > /marrow/sources"
fi

# No network: what the apps and the servers may reach is each other.
docker run -d --rm --name "$box" --network none -v "$bin:/marrow:ro" -v "$box:/step" -v "$here/scripts/compat:/scripts:ro" \
  -v "$here/compat/shared:/shared:ro" --entrypoint sleep marrow-dev infinity >/dev/null
docker exec "$box" bash /scripts/box.sh start

run() { # NAME SERVER COMMAND
  local port=5442
  [ "$2" = stock ] || port=5443
  timeout "${COMPAT_TIMEOUT:-300}" docker run --rm --name "$box-app" --network "container:$box" -v "$box:/step" \
    -e PGHOST=127.0.0.1 -e PGPORT=$port -e PGUSER=postgres -e PGPASSWORD=postgres -e PGDATABASE=app \
    -e DATABASE_URL="postgres://postgres:postgres@127.0.0.1:$port/app" -e STEP_FILE=/step/now -e TZ=UTC \
    "marrow-compat-$1" "$3" >> "build/compat/$1/$2.txt" 2>> "build/compat/$1/$2.err" ||
    { echo "$1 with $2, $3: exit $?"; docker rm -f "$box-app" >/dev/null 2>&1 || true; }
}

failed=0
for name in "${names[@]}"; do
  echo "== $name"
  out=build/compat/$name
  rm -rf "$out" && mkdir -p "$out"
  docker build -q -t "marrow-compat-$name" -f "compat/$name/Dockerfile" compat > "$out/build.txt" 2>&1 || { tail -30 "$out/build.txt"; failed=1; continue; }
  docker exec "$box" bash /scripts/box.sh fresh
  if [ -n "$only_schema" ]; then
    run "$name" stock schema
    docker exec "$box" cat /tmp/stock.log > "$out/stock.log"
    docker exec -i "$box" python3 /scripts/schema.py "$name" < "$out/stock.log" > "compat/$name/schema-queries.sql"
    grep -E '^step ' "$out/stock.txt" || true
    continue
  fi
  tables=compat/shared/tables.sql
  [ ! -f "compat/$name/tables.sql" ] || tables=compat/$name/tables.sql
  for server in stock marrow; do
    run "$name" $server migrate
    made=$(docker exec -i "$box" bash /scripts/box.sh rows $server < "$tables") || { echo "$name: no tables in $server"; failed=1; continue; }
    [ "$made" = own ] || echo "$name | tables of $server | made by $tables, because the migration didn't"
    run "$name" $server app
    docker exec "$box" cat /tmp/$server.log > "$out/$server.log"
  done
  docker exec "$box" bash /scripts/box.sh alive || failed=1
  docker cp -q "$PWD/$out" "$box:/tmp/out" 2>/dev/null || docker cp "$here/$out" "$box:/tmp/out" >/dev/null
  docker exec "$box" python3 /scripts/report.py "$name" /tmp/out | tee "$out/report.txt" || failed=1
  for server in stock marrow; do docker exec "$box" cat /tmp/out/$server.sql > "$out/$server.sql"; done
  docker exec "$box" rm -rf /tmp/out
done
exit $failed
