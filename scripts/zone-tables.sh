#!/bin/bash
# Renews pkg/types/zone_data.blood from the time zones and abbreviations in the Linux box. Rebuild the box first to get newer ones.
set -euo pipefail
cd "$(dirname "$0")/.."
new=$(mktemp)
scripts/linux.sh python3 scripts/zone_tables.py > "$new"
cp "$new" pkg/types/zone_data.blood
