#!/bin/bash
# Cuts the network of clients that hold a lock, and measures when the server lets go of it.
set -euo pipefail
cd "$(dirname "$0")/.."
name="marrow-vanish-$$"
trap 'docker rm -f "$name-server" "$name-client" >/dev/null 2>&1; docker volume rm "$name" >/dev/null 2>&1; docker network rm "$name" >/dev/null 2>&1' EXIT
docker volume create "$name" >/dev/null; docker network create "$name" >/dev/null
MSYS_NO_PATHCONV=1 DOCKER_ARGS="-v $name:/out" scripts/linux.sh bash -c 'blood pkg fetch >/dev/null; blood build marrow_app.main -o /out/marrow | tail -1; cp scripts/vanish.py /out/
  /out/marrow /out/app.db "create table t (a int primary key); insert into t values (1); create role app superuser login password '"'a password for a test'"'"'
run() { MSYS_NO_PATHCONV=1 docker run -d --network "$name" -v "$name:/out" "$@" >/dev/null; }
run --name "$name-server" --entrypoint /out/marrow marrow-dev serve /out/app.db --listen 0.0.0.0 --port 5433
sleep 2
failed=0
# What the client does, whether its network is cut, the least and the most seconds that it may keep its lock, its settings.
while read -r does cut least most settings; do
  run --name "$name-client" --entrypoint python3 marrow-dev /out/vanish.py "$does" "$name-server" "$settings"
  until docker logs "$name-client" 2>&1 | grep -q '^ready\|Error'; do sleep 0.2; done
  [ "$cut" = stays ] || docker network disconnect "$name" "$name-client"
  MSYS_NO_PATHCONV=1 docker exec "$name-server" python3 /out/vanish.py watch 127.0.0.1 "$least $most" | sed "s/^/$does, $cut, $settings: /" || failed=1
  docker rm -f "$name-client" >/dev/null
done <<'CASES'
hold cut 5 8 set tcp_keepalives_idle to 3; set tcp_keepalives_interval to 1; set tcp_keepalives_count to 3
hold cut 3 8 set tcp_user_timeout to 4000; set tcp_keepalives_idle to 3; set tcp_keepalives_interval to 1
hold cut 110 130 select 1
hold stays 20 1000 set tcp_keepalives_idle to 3; set tcp_keepalives_interval to 1; set tcp_keepalives_count to 3
answer cut 3 15 set tcp_user_timeout to 4000
answer stays 20 1000 set tcp_keepalives_idle to 3; set tcp_keepalives_interval to 1; set tcp_keepalives_count to 3
answer stays 3 1000 set tcp_user_timeout to 4000
CASES
exit $failed
