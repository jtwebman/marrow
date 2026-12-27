#!/bin/bash
# Compares a backup with `cp` and `sync` of the same database file. Runs inside the Linux box, on a real disk:
#   DOCKER_ARGS="-v /bench" scripts/linux.sh scripts/backup-bench.sh [ROWS] [MEMORY_MB] [ROUNDS] [warm|forget|busy ..]
set -euo pipefail
cd "$(dirname "$0")/.."
rows=${1:-2000000} memory=${2:-64} rounds=${3:-3} parts=${4:-warm forget busy}
dir=/bench db=/bench/app.db
blood pkg fetch
blood build apps/backupbench --release -o /tmp/backupbench
bench=/tmp/backupbench

# Drops one file from the system's cache, and nobody else's.
forget() { sync "$1"; dd if="$1" iflag=nocache count=0 status=none; }
warm() { cat "$1" >/dev/null; }
clean() { rm -f $db.backup* $db.copy; sync -f $dir; }
copy() {
  local from=$EPOCHREALTIME
  cp --reflink=never --sparse=never $db $db.copy
  sync $db.copy $dir
  local to=$EPOCHREALTIME size
  size=$(stat -c %s $db)
  awk -v a="$from" -v b="$to" -v s="$size" 'BEGIN { printf "cp     %d MB in %.3f s, %d MB/s\n", s / 1048576, b - a, s / 1048576 / (b - a) }'
}

$bench make $db "$memory" "$rows"
ls -l --block-size=M $dir
for cache in $parts; do
  [ "$cache" != busy ] || continue
  echo "== the database file: $cache =="
  # Take turns at going first.
  for round in $(seq "$rounds"); do
    [ $((round % 2)) = 0 ] || { $cache $db; copy; clean; }
    $cache $db; $bench copy $db "$memory" "$rows"; clean
    [ $((round % 2)) = 1 ] || { $cache $db; copy; clean; }
  done
done
[[ " $parts " == *" busy "* ]] || exit 0
echo "== while another thread changes rows =="
for _ in $(seq "$rounds"); do clean; warm $db; $bench busy $db "$memory" "$rows"; done
$bench open $db.backup "$memory" "$rows"
