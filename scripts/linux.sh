#!/bin/bash
# Runs a command on a copy of this checkout inside the Linux box. Default: scripts/check.sh.
# Usage: scripts/linux.sh [command..]
# `blood test --tsan` needs DOCKER_ARGS="--security-opt seccomp=unconfined", because it turns address randomisation off.
set -euo pipefail
cd "$(dirname "$0")/.."
[ $# -gt 0 ] || set -- scripts/check.sh
docker image inspect marrow-dev >/dev/null 2>&1 || docker build -t marrow-dev docker
here=$(pwd -W 2>/dev/null || pwd)
# The mount is slow, so copy the sources off it first. Only the build cache outlives the container.
# When this script is stopped, by a time limit for example, the container must stop too.
name="marrow-$(basename "$PWD")-$$"
trap 'docker kill "$name" >/dev/null 2>&1; exit 143' TERM INT
MSYS_NO_PATHCONV=1 docker run --rm --name "$name" ${DOCKER_ARGS:-} -v "$here:/src:ro" -v "marrow-blood-cache-$(basename "$PWD"):/root/.cache/blood" \
  --entrypoint bash marrow-dev -c \
  'mkdir -p /work && cd /src && tar c --exclude=./.git --exclude=./.blood --exclude=./build --exclude=./.claude/worktrees . | tar x -C /work && cd /work && exec "$@"' _ "$@" &
wait $!
