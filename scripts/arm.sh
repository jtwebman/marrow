#!/bin/bash
# Runs a command on a copy of this checkout in an ARM Linux box, in Docker on the Mac. Default: scripts/check.sh.
# Usage: scripts/arm.sh [command..]   What it leaves in ./out comes back when ARM_OUT names a folder here.
# Otherwise as scripts/mac.sh. DOCKER_ARGS are for `docker run`, such as limits: "--cpus 4 --memory 8g".
set -euo pipefail
cd "$(dirname "$0")/.."
[ $# -gt 0 ] || { echo "arm.sh: no command given, so it runs scripts/check.sh" >&2; set -- scripts/check.sh; }
host=${MARROW_MAC:-mac}
to=.cache/marrow-${MARROW_MAC_COPY:-arm}
# Over SSH, Docker can't reach the logins in the Mac's keychain. Public images need none, so it gets settings without any.
box="DOCKER_HOST=\$(docker context inspect --format '{{.Endpoints.docker.Host}}') && export DOCKER_HOST && export DOCKER_CONFIG=\$PWD/docker-config && mkdir -p back docker-config && box=\$(scripts/box.sh) && docker run --rm ${DOCKER_ARGS:-} -v \"\$PWD:/src:ro\" -v \"\$PWD/back:/back\" -v marrow-blood-cache-${to##*/marrow-}-arm:/root/.cache/blood --entrypoint bash \"\$box\" -c \
'set -o pipefail; mkdir -p /work && cd /src && tar c --exclude=./back --exclude=./docker-config . | tar x -C /work && cd /work && \"\$@\" && if [ -d out ]; then cp -r out/. /back/; fi' _"
run="rm -rf ~/$to && mkdir -p ~/$to && cd ~/$to && tar xf - && export PATH=\"\$PATH:/usr/local/bin:/opt/homebrew/bin\" && $box $(printf '%q ' "$@")"
over=(ssh -o BatchMode=yes -o ConnectTimeout=10 -o ServerAliveInterval=15 -o ServerAliveCountMax=20 "$host")
[ "${OS:-}" = Windows_NT ] && over=(wsl.exe -e "${over[@]}")
tar c --exclude=./.git --exclude=./.blood --exclude=./build --exclude=./out --exclude=./.claude/worktrees . |
  MSYS_NO_PATHCONV=1 "${over[@]}" "$run"
[ -z "${ARM_OUT:-}" ] || MSYS_NO_PATHCONV=1 "${over[@]}" "[ -n \"\$(ls -A ~/$to/back)\" ] || { echo 'arm.sh: nothing was left in ./out' >&2; exit 1; }; tar c -C ~/$to/back ." | tar x -C "$ARM_OUT"
