#!/bin/bash
# Builds the Linux box if it isn't there yet, or if what it's made of changed, and prints its name.
# It's also called marrow-dev, for uses that only need Postgres.
set -euo pipefail
cd "$(dirname "$0")/.."
name=marrow-dev:$(cat docker/Dockerfile scripts/blood.pin | sha256sum | cut -c1-12)
docker image inspect "$name" >/dev/null 2>&1 || docker build -t "$name" -t marrow-dev -f docker/Dockerfile scripts >&2
echo "$name"
