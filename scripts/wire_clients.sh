#!/bin/bash
# Checks that real psql and psycopg get along with our side of the protocol, against the pretend database in apps/wirecheck.
# Usage: scripts/linux.sh scripts/wire_clients.sh
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p build
blood pkg fetch
blood build wirecheck.main -o build/wirecheck
./build/wirecheck > build/wirecheck.port &
server=$!; trap 'kill $server' EXIT
until [ -s build/wirecheck.port ]; do kill -0 $server; sleep 0.1; done
python3 scripts/wire_clients.py "$(cat build/wirecheck.port)"
kill -0 $server
