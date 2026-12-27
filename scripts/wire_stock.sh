#!/bin/bash
# Records what stock Postgres 19 answers to good and bad messages, which the tests of our own answers are held against.
# Usage: scripts/wire_stock.sh > /tmp/stock.txt && mv /tmp/stock.txt pkg/wire/testdata/stock.txt
set -euo pipefail
cd "$(dirname "$0")/.."
docker image inspect marrow-dev >/dev/null 2>&1 || docker build -t marrow-dev docker >&2
here=$(pwd -W 2>/dev/null || pwd)
# Only a Unix socket: over TCP this build of Postgres offers GSS encryption, which we don't have.
MSYS_NO_PATHCONV=1 docker run --rm -v "$here/scripts:/scripts:ro" --entrypoint bash marrow-dev -c '
  set -euo pipefail
  bin=/usr/lib/postgresql/19/bin; mkdir /pg && chown postgres /pg
  su postgres -c "$bin/initdb -D /pg -A trust -E UTF8 --locale=C.UTF-8 >/dev/null"
  printf "local all plain password\nlocal all md5 md5\nlocal all scram scram-sha-256\nlocal all all trust\n" > /pg/pg_hba.conf
  su postgres -c "$bin/pg_ctl -D /pg -w -l /pg/log -o \"-c listen_addresses= -c timezone=UTC -c log_error_verbosity=verbose -c log_line_prefix= -c unix_socket_directories=/tmp\" start >/dev/null"
  psql -q -h /tmp -U postgres -v ON_ERROR_STOP=1 >&2 <<SQL
    set client_min_messages = error;
    create table t (n int4);
    create role plain login password \$\$secret\$\$;
    create role scram login password \$\$secret\$\$;
    set password_encryption = md5;
    create role md5 login password \$\$secret\$\$;
SQL
  exec python3 /scripts/wire_stock.py /tmp/.s.PGSQL.5432 /pg/log'
