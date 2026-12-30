#!/bin/bash
# Inside the box of scripts/compat.sh: stock Postgres 19 on 5432 and Marrow on 5433, each behind a proxy that writes down
# the SQL, on 5442 and 5443.
#
# box.sh start          starts stock
# box.sh fresh          gives both an empty database `app`, and starts to write down anew in /tmp/{stock,marrow}.log. A second
#                       one, `second`, is on 5432 for stock and on 5434 for Marrow, where it's a server of its own
# box.sh rows SERVER    makes the app's tables if the library didn't, and puts the rows in them
# box.sh alive          fails if Marrow ended since `fresh`
set -euo pipefail
bin=/usr/lib/postgresql/19/bin
psql() { command psql -X -q -v ON_ERROR_STOP=1 -h 127.0.0.1 -U postgres "$@"; }
port() { [ "$1" = stock ] && echo 5432 || echo 5433; }
wait_for() { for _ in $(seq 200); do (echo > "/dev/tcp/127.0.0.1/$1") 2>/dev/null && return; sleep 0.05; done; echo "nothing answers on $1" >&2; exit 1; }

case $1 in
  start)
    mkdir -p /tmp/pg && chown postgres /tmp/pg && chmod 777 /step
    su postgres -c "$bin/initdb -D /tmp/pg -A trust -E UTF8 --locale-provider=icu --icu-locale=und --locale=C >/dev/null && $bin/pg_ctl -D /tmp/pg -w -l /tmp/pg/log -o '-c listen_addresses=127.0.0.1 -c port=5432 -c timezone=UTC -c fsync=off' start >/dev/null"
    ;;
  fresh)
    pkill -f proxy.py || true
    [ -f /tmp/keeper ] && kill "$(cat /tmp/keeper)" 2>/dev/null || true
    pkill -KILL -x marrow || true
    rm -rf /tmp/db /tmp/*.log /tmp/ended /step/now && mkdir /tmp/db
    psql -d postgres -c 'drop database if exists app with (force)' -c 'create database app' -c 'drop database if exists second with (force)' -c 'create database second'
    # A crash is written down, and the next step gets a new server, as it would from systemd or Docker.
    (while true; do
      /marrow/marrow serve /tmp/db/app.db --port 5433 2>> /tmp/serve.log && code=0 || code=$?
      echo "Marrow ended with $code in step $(cat /step/now 2>/dev/null)" | tee -a /tmp/serve.log >> /tmp/ended
    done) > /dev/null 2>&1 &
    echo $! > /tmp/keeper
    /marrow/marrow serve /tmp/db/second.db --port 5434 > /dev/null 2>&1 &
    for s in stock marrow; do
      python3 /scripts/proxy.py $(($(port $s) + 10)) "$(port $s)" /tmp/$s.log /step/now > /tmp/proxy.$s.log 2>&1 &
      touch /tmp/$s.log
    done
    for p in 5433 5434 5442 5443; do wait_for $p; done
    ;;
  rows)
    made=own
    # /tables.sql: the library's own if it has one, else shared/tables.sql.
    if ! psql -d app -p "$(port "$2")" -c 'select users.id, posts.id, tags.id, post_tags.tag_id, comments.id, samples.id from users, posts, tags, post_tags, comments, samples limit 0' > /dev/null 2>&1; then
      made=ours
      # A migration that stopped halfway may have left some of them, without what its later steps add.
      psql -q -d app -p "$(port "$2")" -c 'drop table if exists users, posts, tags, post_tags, comments, samples cascade' > /dev/null 2>&1
      psql -d app -p "$(port "$2")" -f - > /dev/null
    fi
    psql -d app -p "$(port "$2")" -f /shared/rows.sql > /dev/null
    echo $made
    ;;
  alive) [ ! -f /tmp/ended ] || { cat /tmp/ended /tmp/serve.log; exit 1; } ;;
esac
