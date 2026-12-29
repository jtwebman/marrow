#!/bin/bash
# Is rough with a server, which must survive: whatever can be sent before the login, then every function, operator, cast and
# setting with extreme values.
# Usage: scripts/rough.sh [SECONDS for each, 300 without] [SEED]
set -euo pipefail
cd "$(dirname "$0")/.."
exec scripts/linux.sh bash -c '
  set -euo pipefail
  mkdir -p build
  blood pkg fetch
  blood build marrow_app.main --release --symbols -o build/marrow
  export PYTHONUTF8=1
  echo "seed $2"
  python3 scripts/rough/before_login.py build/marrow 5433 "$2" "$1"
  python3 scripts/rough/extremes.py build/marrow 5433 "$2" "$1"
' _ "${1:-300}" "${2:-$RANDOM}"
