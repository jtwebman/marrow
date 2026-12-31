#!/bin/bash
# Turns what EXPLAIN says about random queries back into queries, and reports every one that gives other rows.
# Usage: scripts/explain-diff.sh [SEED [COUNT [KIND]]]    KIND is one of those of sql_diff.py
set -euo pipefail
cd "$(dirname "$0")/.."
exec scripts/linux.sh bash -c '
  set -euo pipefail
  mkdir -p build
  blood pkg fetch >&2
  blood build sql_diff.main -o build/sql_diff >&2
  python3 scripts/explain_diff.py "$1" "$2" "$3" build/sql_diff
' _ "${1:-1}" "${2:-1000}" "${3:-}"
