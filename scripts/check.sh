#!/bin/bash
# Everything that must pass before a commit: types, tests, lint, and a real build of the program.
set -euo pipefail
cd "$(dirname "$0")/.."
command -v blood >/dev/null || export PATH="$PATH:$(cygpath "$LOCALAPPDATA")/Programs/Blood/bin"
exe=build/marrow; [ "${OS:-}" = Windows_NT ] && exe=build/marrow.exe
mkdir -p build
blood pkg fetch
blood check
blood test
blood lint
blood build marrow_app.main -o "$exe"
"./$exe" --version
