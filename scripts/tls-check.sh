#!/bin/bash
# Connects psql, psycopg, node-postgres and Npgsql with TLS, from the server's computer and from another one, with an ECDSA and
# an RSA key, and through stunnel. Then measures what someone who is in notices while many log in.
# Usage: scripts/tls-check.sh [clients|proxy|crowd]      default: all
set -euo pipefail
cd "$(dirname "$0")/.."
export MSYS_NO_PATHCONV=1
here=$(pwd -W 2>/dev/null || pwd)
me=marrow-tls-$(basename "$PWD")-$$
bin=marrow-tls-bin-$(basename "$PWD")
trap 'docker rm -f "$me" "$me-far" "$me-proxy" "$me-net" >/dev/null 2>&1 || true; docker network rm "$me" >/dev/null 2>&1 || true; docker volume rm "$me" >/dev/null 2>&1 || true' EXIT
trap 'exit 143' TERM INT

DOCKER_ARGS="-v $bin:/marrow" scripts/linux.sh bash -c 'mkdir -p build && blood pkg fetch && blood build marrow_app.main -o build/marrow && cp build/marrow /marrow/marrow'

# Two computers, with a network that leads nowhere else.
docker network create --internal "$me" >/dev/null
docker run -d --name "$me" --network "$me" --network-alias db.test --network-alias wrong.test -v "$bin:/marrow:ro" -v "$me:/certs" \
  -v "$here/scripts/tls:/t:ro" --entrypoint sleep marrow-dev infinity >/dev/null
docker run -d --name "$me-far" --network "$me" -v "$me:/certs:ro" -v "$here/scripts/tls:/t:ro" --entrypoint sleep marrow-dev infinity >/dev/null
docker exec "$me" bash /t/certs.sh /certs
docker exec "$me" /marrow/marrow /tmp/app.db "create user ann superuser password 'secret'"

port=5600 failed=0
serve() { # KEY [OPTION..]
  local key=$1; shift
  port=$((port + 1))
  docker exec -d "$me" bash -c "exec /marrow/marrow serve /tmp/app.db --listen '*' --port $port --tls-cert /certs/$key.crt --tls-key /certs/$key.key $* 2> /tmp/log.$port"
  docker exec "$me" bash -c "for _ in \$(seq 100); do (echo > /dev/tcp/127.0.0.1/$port) 2>/dev/null && exit 0; sleep 0.1; done; cat /tmp/log.$port; exit 1"
}
clients() { # CONTAINER near|far
  echo "== $key, $2"
  docker exec "$1" python3 /t/client.py "$2" /certs $port || failed=1
  docker exec "$1" node /t/client.js "$2" /certs $port || failed=1
}
npgsql() { # [strict]
  docker run --rm --name "$me-net" --network "$me" -v "$me:/certs:ro" marrow-tls-npgsql /certs $port "$@" || failed=1
}
stop() {
  docker exec "$me" bash -c "pkill -INT -x marrow; while pgrep -x marrow > /dev/null; do sleep 0.1; done; sed 's/^/  log: /' /tmp/log.$port"
}

if [ "${1:-clients}" = clients ]; then
  docker build -q -t marrow-tls-npgsql scripts/tls/npgsql > /dev/null
  for key in p256 rsa; do
    serve $key
    clients "$me" near
    clients "$me-far" far
    npgsql strict
    stop
  done
  echo "== with --allow-plain, from the other computer"
  serve p256 --allow-plain
  docker exec "$me-far" psql -X -At "host=db.test port=$port dbname=app user=ann password=secret sslmode=disable" -c "select 'in without TLS'" || failed=1
  stop
fi

if [ "${1:-proxy}" = proxy ]; then
  echo "== behind stunnel"
  docker build -q -t marrow-stunnel - > /dev/null <<< $'FROM marrow-dev\nRUN apt-get update && apt-get install -y --no-install-recommends stunnel4'
  docker run -d --name "$me-proxy" --network "$me" --network-alias proxy.test -v "$bin:/marrow:ro" -v "$me:/certs:ro" \
    -v "$here/scripts/tls:/t:ro" --entrypoint sleep marrow-stunnel infinity >/dev/null
  docker exec "$me-proxy" /marrow/marrow /tmp/app.db "create user ann superuser password 'secret'"
  docker exec -d "$me-proxy" /marrow/marrow serve /tmp/app.db --port 5433
  docker exec -d "$me-proxy" stunnel /t/stunnel.conf
  docker exec "$me-proxy" bash -c 'for p in 5432 5433; do for _ in $(seq 100); do (echo > /dev/tcp/127.0.0.1/$p) 2>/dev/null && continue 2; sleep 0.1; done; exit 1; done'
  # The certificate is for db.test, which leads to the server without a proxy.
  proxy=$(docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' "$me-proxy")
  docker exec "$me-far" bash -c "cp /etc/hosts /tmp/hosts; echo '$proxy db.test' >> /etc/hosts"
  docker exec "$me-far" python3 /t/proxy.py /certs 5432 || failed=1
  docker exec "$me-far" bash -c 'cat /tmp/hosts > /etc/hosts'
fi

if [ "${1:-crowd}" = crowd ]; then
  for key in p256 rsa; do
    serve $key
    echo "== $key, 1,000 logins, 50 at once"
    docker exec "$me-far" python3 /t/crowd.py /certs $port 1000 50
    stop > /dev/null
  done
fi
exit $failed
