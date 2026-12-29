#!/bin/bash
# Logs in with real clients: psql and psycopg, with right and wrong passwords, and says what each of them got.
# Usage: scripts/login-check.sh
set -euo pipefail
cd "$(dirname "$0")/.."
exec scripts/linux.sh bash -c '
  set -uo pipefail
  mkdir -p build /tmp/x
  blood pkg fetch
  blood build marrow_app.main -o build/marrow >/dev/null || exit 1
  build/marrow serve /tmp/x/app.db --listen 0.0.0.0 --port 5599 2>&1 | sed "s/^/public without a password: /"
  build/marrow serve /tmp/x/app.db --port 5599 2>/tmp/x/log & pid=$!
  sleep 1
  ask() { local url=$1; shift; PGCONNECT_TIMEOUT=5 psql -X -At -w "$url" "$@" 2>&1 | tr "\n" "~"; echo; }
  local=127.0.0.1:5599/app
  echo -n "open to all: ";             ask "postgresql://anyone@$local" -c "select current_user"
  echo -n "a role, no password: ";     ask "postgresql://anyone@$local" -c "create role ann superuser login"
  echo -n "a name that is unknown: ";  ask "postgresql://nobody@$local" -c "select 1"
  echo -n "a name that is known: ";    ask "postgresql://ann@$local" -c "select current_user"
  echo -n "the first password: ";      ask "postgresql://anyone@$local" -c "alter role ann password \$\$s3 cret,=%\$\$"
  echo -n "without one: ";             ask "postgresql://ann@$local" -c "select 1"
  echo -n "the right one: ";           ask "postgresql://ann:s3%20cret%2C%3D%25@$local" -c "select current_user"
  echo -n "a wrong one: ";             ask "postgresql://ann:nope@$local" -c "select 1"
  echo -n "no such role: ";            ask "postgresql://nobody:nope@$local" -c "select 1"
  echo -n "the owner has none: ";      ask "postgresql://anyone:nope@$local" -c "select 1"
  echo -n "how it is kept: ";          ask "postgresql://ann:s3%20cret%2C%3D%25@$local" -c "select rolname, left(rolpassword, 19) from pg_authid order by 1"
  echo -n "whose things are: ";        ask "postgresql://ann:s3%20cret%2C%3D%25@$local" -c "create table mine (a int)" -c "set role anyone" -c "select current_user, session_user, pg_get_userbyid(relowner) from pg_class where relname = \$\$mine\$\$" -c "drop table mine"
  echo -n "\\\\password: ";            printf "new\nnew\n" | PGPASSWORD="s3 cret,=%" setsid psql -X -At -h 127.0.0.1 -p 5599 -U ann app -c "\\password" 2>&1 | tr "\n" "~"; echo
  echo -n "\\\\du: ";                  ask "postgresql://ann:new@$local" -c "\\du"
  python3 - <<P
import psycopg
for pw in ("s3 cret,=%", "new", "wrong"):
    try:
        with psycopg.connect(host="127.0.0.1", port=5599, user="ann", dbname="app", password=pw) as c: print("psycopg with", repr(pw), c.execute("select current_user, 1").fetchone())
    except Exception as e: print("psycopg with", repr(pw), type(e).__name__, str(e).splitlines()[0][-60:])
P
  kill -INT $pid; wait $pid
  build/marrow serve /tmp/x/app.db --listen 0.0.0.0 --port 5599 2>/tmp/x/log2 & pid=$!
  sleep 1
  out=$(hostname -i | cut -d" " -f1):5599/app
  echo -n "from outside: ";            ask "postgresql://ann:new@$out" -c "select current_user"
  echo -n "outside, wrong: ";          ask "postgresql://ann:nope@$out" -c "select 1"
  kill -INT $pid; wait $pid
  echo -n "by the file: ";             build/marrow /tmp/x/app.db "select current_user, count(*) from pg_authid" 2>&1 | tr "\n" "~"; echo
  cat /tmp/x/log /tmp/x/log2
'
