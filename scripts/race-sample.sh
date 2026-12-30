#!/bin/bash
# A quick look at how Marrow does beside stock Postgres 19: a few queries, about four minutes. Not the race itself (S5-1).
# Usage: DOCKER_ARGS="-v /bench" scripts/linux.sh scripts/race-sample.sh [SECONDS [ROUNDS]]
# Both have 1 GB for their cache, all rows in memory, full durability, the same disk and the same script, and take turns.
set -euo pipefail
SECS=${1:-4}; ROUNDS=${2:-2}; W=/bench/w; mkdir -p $W/pg /tmp/q; chmod 755 /bench $W
blood pkg fetch >/dev/null 2>&1; mkdir -p build; blood build marrow_app.main --release -o build/marrow || exit 1
B=/usr/lib/postgresql/19/bin; chown postgres $W/pg
su postgres -c "$B/initdb -D $W/pg -A trust -E UTF8 --locale-provider=builtin --builtin-locale=C.UTF-8 --locale=C >/dev/null && $B/pg_ctl -D $W/pg -w -l $W/pg/log -o '-p 5432 -c shared_buffers=1GB' start >/dev/null"
build/marrow serve $W/app.db --port 5433 --memory 1024 > /tmp/marrow.log 2>&1 & ours=$!
sql() { psql -X -q -v ON_ERROR_STOP=1 -h 127.0.0.1 -p "$1" -U postgres postgres "${@:2}"; }
n=0; until sql 5433 -c 'select 1' >/dev/null 2>&1; do n=$((n + 1)); [ $n -lt 100 ] || { cat /tmp/marrow.log; exit 1; }; sleep 0.1; done

cat > /tmp/q/setup.sql <<'E'
create table people (id int primary key, city int not null, score int not null, name text collate "C" not null);
create table orders (id int primary key, person int not null, amount int not null);
insert into people select i, i % 100, (i * 7919::bigint % 100003)::int, 'person number ' || i from generate_series(1, 200000) i;
insert into orders select i, (i * 7919::bigint % 200000)::int + 1, i % 1000 from generate_series(1, 400000) i;
create index on orders (person);
E
for p in 5432 5433; do s=$(date +%s%N); sql $p -f /tmp/q/setup.sql; echo "loading 600,000 rows on $p: $((($(date +%s%N) - s) / 1000000)) ms"; done
sql 5432 -c 'vacuum analyze' -c checkpoint

q() { printf '\\set id random(1, 200000)\n%s\n' "$2" > "/tmp/q/$1.sql"; }
q lookup "select * from people where id = :id;"
q range "select id, name from people where id >= :id order by id limit 100;"
q orders_of "select o.id, o.amount, p.name from people p join orders o on o.person = p.id where p.id = :id;"
q update "update people set score = score + 1 where id = :id;"
q group "select city, count(*), sum(score) from people group by city;"
q join "select p.city, sum(o.amount) from orders o join people p on p.id = o.person group by p.city;"
q top "select id, score from people order by score desc, id limit 10;"
q search "select count(*) from people where name like '%99%';"

run() { # port query clients
  local out
  out=$(pgbench -h 127.0.0.1 -p "$1" -U postgres -n -M prepared -f "/tmp/q/$2.sql" -c "$3" -j $(($3 < 4 ? $3 : 4)) -T "$SECS" postgres 2>&1) || { echo "failed: $(echo "$out" | tail -2 | tr '\n' ' ' | cut -c1-160)"; return; }
  echo "$out" | awk '/^tps = /{printf "%.1f", $3}'
}
printf '%-22s %s\n' "a second" "postgres / marrow, for each round"
for what in "lookup 1" "lookup 16" "range 1" "range 16" "orders_of 1" "orders_of 16" "update 1" "update 16" "group 1" "join 1" "top 1" "search 1"; do
  set -- $what; line=""
  for r in $(seq "$ROUNDS"); do
    if [ $((r % 2)) = 1 ]; then a=$(run 5432 "$1" "$2"); b=$(run 5433 "$1" "$2"); else b=$(run 5433 "$1" "$2"); a=$(run 5432 "$1" "$2"); fi
    line="$line   $a / $b"
  done
  printf '%-22s%s\n' "$1, $2 clients" "$line"
done
same() { sql "$1" -At -c "select sum(score::bigint), count(*) from people where city < 0 or id > 0" -c "select city, count(*) from people group by city order by city limit 1"; }
same 5432 | tail -1; same 5433 | tail -1
grep -E 'VmHWM' /proc/$ours/status || true
# Shared memory counts once: each process has its part of it. In a container, only its own user may look at a process.
cat > /tmp/held.sh <<'E'
for p in "$@"; do cat "/proc/$p/smaps_rollup"; done | awk '/^Pss:/{n += $2} END {if (n) printf "%d MB", n / 1024; else printf "unknown"}'
E
chmod 755 /tmp/held.sh
echo "memory now, postgres / marrow: $(su postgres -c "bash /tmp/held.sh $(pgrep -x postgres | tr '\n' ' ')") / $(bash /tmp/held.sh $ours)"
echo "$(nproc) CPUs: $(sed -n 's/^model name.*: //p' /proc/cpuinfo | head -1)"
uptime
kill $ours; su postgres -c "$B/pg_ctl -D $W/pg -m fast stop >/dev/null"
