#!/bin/bash
# Checks that `marrow schema` tells the same of a file and of a server that has it open.
# Usage: scripts/schema-same.sh PROGRAM [PORT]
set -euo pipefail
program=$(realpath "$1"); port=${2:-5479}
work=$(mktemp -d); server=
trap '[ -z "$server" ] || { kill "$server" 2>/dev/null; wait "$server" 2>/dev/null || true; }; cd /; rm -rf "$work"' EXIT
cd "$work"
cat > all.sql <<'SQL'
create table people (id bigint primary key generated always as identity, email varchar(200) not null unique, prefs jsonb default '{"a": "\n"}');
create table notes (id uuid primary key, author bigint not null references people on delete cascade, body text not null check (body <> ''), tags text[], at timestamptz default now(), size int generated always as (length(body)) stored);
create index notes_at on notes (at desc) where tags is not null;
create schema "Odd ""one"; create table "Odd ""one"."t	1" ("a
b" text collate "C", "é" numeric(10, 2) default 1.5);
create sequence tickets start 7;
comment on table notes is 'Two
lines';
insert into people (email) values ('a@example.com'), (E'b\x1b@example.com');
SQL
"$program" load app.db all.sql
ask() { local out=$1; shift; local status=0; "$program" schema "$@" > "$out" 2>&1 || status=$?; echo "status $status" >> "$out"; }
questions=("" "people notes tickets" "--find a" "--json" "--json --find e" "people --json" "people --sample 5" "nope" "a.b.c.d")
for i in "${!questions[@]}"; do ask "file.$i" app.db ${questions[$i]}; done
"$program" serve app.db --port "$port" 2> log & server=$!
for _ in $(seq 100); do (echo > "/dev/tcp/127.0.0.1/$port") 2>/dev/null && break; sleep 0.1; done
for i in "${!questions[@]}"; do ask "server.$i" --port "$port" ${questions[$i]}; diff "file.$i" "server.$i"; done
grep -q 'status 0' file.0 && grep -q 'status 1' file.7 || { cat file.0 file.7; exit 1; }
echo "ok: ${#questions[@]} questions, the same answers"
