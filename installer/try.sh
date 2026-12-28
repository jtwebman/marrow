#!/bin/sh
# Uses an installed program the way a newcomer would. Usage: installer/try.sh PROGRAM
set -eu
program=$1
folder=$(mktemp -d); server=
trap '[ -z "$server" ] || kill -9 $server 2>/dev/null || true; rm -rf "$folder"' EXIT
cd "$folder"
"$program" --version
"$program" app.db "create table notes (id int primary key, body text not null, at timestamptz default now())" "insert into notes (id, body) values (1, 'milk'), (2, 'bread')" >/dev/null
"$program" app.db "select body from notes order by body" | grep -q bread
"$program" app.db "select timestamptz '2020-07-01 12:00 Europe/Paris' = '2020-07-01 10:00+00' as same" | grep -q t
"$program" serve app.db --port 54327 & server=$!
if command -v psql >/dev/null 2>&1; then
  n=0; until psql -X -qAt -h 127.0.0.1 -p 54327 -U me app -c "select 1" >/dev/null 2>&1; do n=$((n + 1)); [ $n -lt 100 ]; sleep 0.1; done
  [ "$(psql -X -qAt -h 127.0.0.1 -p 54327 -U me app -c "select count(*) from notes")" = 2 ]
  echo "psql: ok"
else
  sleep 2
fi
kill $server; wait $server || true; server=
"$program" app.db "select count(*) from notes" | grep -q 2
echo "tried: ok"
