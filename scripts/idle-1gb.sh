#!/bin/bash
# How many logged-in clients Marrow holds in a container with 1 GB and no swap. The clients are in containers of their own.
# Usage: scripts/idle-1gb.sh [CLIENTS [MEMORY_MB]]
set -euo pipefail
cd "$(dirname "$0")/.."
clients=${1:-100000}; memory=${2:-640}; each=50000; name="marrow-idle-$$"
trap 'docker rm -f $(docker ps -aq --filter "name=$name") >/dev/null 2>&1; docker volume rm "$name" >/dev/null 2>&1; docker network rm "$name" >/dev/null 2>&1' EXIT
docker volume create "$name" >/dev/null; docker network create "$name" >/dev/null
# There are no passwords yet, so the program only listens on this computer. Here it has to let the other containers in.
MSYS_NO_PATHCONV=1 DOCKER_ARGS="-v $name:/out" scripts/linux.sh bash -c 'sed -i "s/from_bits(0x7F000001)/from_bits(0)/" pkg/front/serve.blood
  blood pkg fetch >/dev/null; blood build marrow_app.main -o /out/marrow | tail -1; cp scripts/idle_clients.py /out/
  /out/marrow /out/app.db "create table t (a int primary key, b text)"; seq 0 999 | sed "s/.*/&\trow &/" | /out/marrow /out/app.db "copy t from stdin"'
run() { MSYS_NO_PATHCONV=1 docker run -d --network "$name" --ulimit nofile=1000000:1000000 -v "$name:/out" "$@" >/dev/null; }
run --name "$name-server" --memory=1g --memory-swap=1g --entrypoint /out/marrow marrow-dev serve /out/app.db --port 5433 --memory "$memory" --connections "$clients"
sleep 2
held() { MSYS_NO_PATHCONV=1 docker exec "$name-server" bash -c 'awk "/^(anon|kernel|sock|file) /{printf \"%s %d MB  \", \$1, \$2/1048576} END{print \"\"}" /sys/fs/cgroup/memory.stat; echo "of 1024 MB, $(($(cat /sys/fs/cgroup/memory.current) / 1048576)) MB are used; $(grep VmRSS /proc/1/status)"'; }
echo "before: $(held)"
last=$(((clients + each - 1) / each))
for i in $(seq "$last"); do run --name "$name-$i" --sysctl net.ipv4.ip_local_port_range="1024 65500" --entrypoint python3 marrow-dev /out/idle_clients.py "$name-server" 5433 $((i < last ? each : clients - each * (last - 1))); done
for i in $(seq "$last"); do until docker logs "$name-$i" 2>&1 | grep -q '^ready\|Error\|FAILED'; do sleep 1; done; done
echo "idle: $(held)"
run --name "$name-extra" --entrypoint python3 marrow-dev /out/idle_clients.py "$name-server" 5433 1
sleep 3; echo "one more: $(docker logs "$name-extra" 2>&1)"
for i in $(seq "$last"); do MSYS_NO_PATHCONV=1 docker exec "$name-$i" touch /tmp/go; done
for i in $(seq "$last"); do docker wait "$name-$i" >/dev/null; docker logs "$name-$i" 2>&1; done
echo "after: $(held)"
docker inspect -f 'the server runs: {{.State.Running}}, was killed for memory: {{.State.OOMKilled}}' "$name-server"
