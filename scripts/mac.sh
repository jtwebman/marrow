#!/bin/bash
# Runs a command on a copy of this checkout on a Mac over SSH. Default: scripts/check.sh.
# Usage: scripts/mac.sh [command..]   MARROW_MAC names the SSH host, which defaults to "mac".
# MARROW_MAC_COPY names the copy, so a long fuzz run and the checks don't share one.
# From Git Bash it uses WSL's SSH setup. The Mac needs the release of Blood in ~/.local/blood.
set -euo pipefail
cd "$(dirname "$0")/.."
[ $# -gt 0 ] || { echo "mac.sh: no command given, so it runs scripts/check.sh" >&2; set -- scripts/check.sh; }
host=${MARROW_MAC:-mac}
to=.cache/marrow-${MARROW_MAC_COPY:-check}
# Over SSH the PATH is short. Homebrew keeps psql in a folder of its own.
find_psql='for d in /opt/homebrew/opt/libpq/bin /usr/local/opt/libpq/bin /opt/homebrew/bin /usr/local/bin /Applications/Postgres.app/Contents/Versions/latest/bin; do if ! command -v psql >/dev/null && [ -x $d/psql ]; then export PATH="$PATH:$d"; fi; done'
run="rm -rf ~/$to && mkdir -p ~/$to && cd ~/$to && tar xf - && blood=\$(scripts/blood.sh) && export PATH=\"\$blood:\$PATH\" && { $find_psql; } && $(printf '%q ' "$@")"
over=(ssh -o BatchMode=yes -o ConnectTimeout=10 -o ServerAliveInterval=15 -o ServerAliveCountMax=20 "$host")
[ "${OS:-}" = Windows_NT ] && over=(wsl.exe -e "${over[@]}")
tar c --exclude=./.git --exclude=./.blood --exclude=./build --exclude=./.claude/worktrees . |
  MSYS_NO_PATHCONV=1 "${over[@]}" "$run"
