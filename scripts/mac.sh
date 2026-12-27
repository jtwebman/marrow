#!/bin/bash
# Runs a command on a copy of this checkout on a Mac over SSH. Default: scripts/check.sh.
# Usage: scripts/mac.sh [command..]   MARROW_MAC names the SSH host, which defaults to "mac".
# From Git Bash it uses WSL's SSH setup. The Mac needs Blood in ~/.local/blood.
set -euo pipefail
cd "$(dirname "$0")/.."
[ $# -gt 0 ] || set -- scripts/check.sh
host=${MARROW_MAC:-mac}
to=.cache/marrow-check
run="rm -rf ~/$to && mkdir -p ~/$to && cd ~/$to && tar xf - && export PATH=\"\$HOME/.local/blood:\$PATH\" && $(printf '%q ' "$@")"
over=(ssh -o BatchMode=yes -o ConnectTimeout=10 "$host")
[ "${OS:-}" = Windows_NT ] && over=(wsl.exe -e "${over[@]}")
tar c --exclude=./.git --exclude=./.blood --exclude=./build --exclude=./.claude/worktrees . |
  MSYS_NO_PATHCONV=1 "${over[@]}" "$run"
