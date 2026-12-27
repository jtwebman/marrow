#!/bin/bash
# Everything that must pass before a commit: types, tests, lint, and a real build of the program.
set -euo pipefail
cd "$(dirname "$0")/.."
command -v blood >/dev/null || export PATH="$PATH:$(cygpath "$LOCALAPPDATA")/Programs/Blood/bin"
exe=build/marrow; [ "${OS:-}" = Windows_NT ] && exe=build/marrow.exe
mkdir -p build
blood pkg fetch
blood check
# The crash sweeps take up to 30 seconds each, and more on a busy machine.
blood test --timeout 180
blood lint
blood build marrow_app.main -o "$exe"
"./$exe" --version
# Only Linux says how much memory a program really used.
if [ -r /proc/self/status ] && [ "${OS:-}" != Windows_NT ]; then
  blood build membench.main -o build/membench
  folder=$(mktemp -d); trap 'rm -rf "$folder"' EXIT
  ./build/membench "$folder" 16
fi
