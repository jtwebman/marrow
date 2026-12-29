#!/bin/bash
# Lets a few clients ask for far more than there is, from a server in a container without swap that has little more memory
# than the server was told to use. It must stay up and answer everyone else.
# Usage: scripts/memory.sh [SEED [SECONDS [MEMORY_MB [CONTAINER_MB]]]]
set -euo pipefail
cd "$(dirname "$0")/.."
seed=${1:-1}; seconds=${2:-60}; memory=${3:-256}; most=${4:-$((memory + 32))}; name="marrow-memory-$$"
trap 'docker rm -f "$name-server" >/dev/null 2>&1; docker volume rm "$name" >/dev/null 2>&1' EXIT
docker volume create "$name" >/dev/null
MSYS_NO_PATHCONV=1 DOCKER_ARGS="-v $name:/out" scripts/linux.sh bash -c 'blood pkg fetch >/dev/null; blood build marrow_app.main -o /out/marrow | tail -1; cp scripts/memory.py /out/'
# Without these the C library keeps freed memory for each thread, and --memory doesn't hold (docs/server.md).
tuning=${TUNING--e MALLOC_MMAP_THRESHOLD_=131072 -e MALLOC_TRIM_THRESHOLD_=131072}
MSYS_NO_PATHCONV=1 docker run -d $tuning --name "$name-server" --memory="${most}m" --memory-swap="${most}m" -v "$name:/out" --entrypoint /out/marrow marrow-dev serve /out/app.db --port 5433 --memory "$memory" >/dev/null
sleep 1
failed=0
MSYS_NO_PATHCONV=1 docker run --rm --name "$name-clients" --network "container:$name-server" --pid "container:$name-server" -v "$name:/out" --entrypoint python3 marrow-dev -u /out/memory.py 5433 "$seed" "$seconds" "$memory" || failed=1
docker inspect -f 'the server runs: {{.State.Running}}, was killed for memory: {{.State.OOMKilled}}, of '"$most"' MB' "$name-server"
docker logs "$name-server" 2>&1 | tail -60
[ "$(docker inspect -f '{{.State.Running}}' "$name-server")" = true ] && [ $failed = 0 ]
