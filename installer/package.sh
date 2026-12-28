#!/bin/bash
# Packs a built program with its licenses. Usage: installer/package.sh SYSTEM PROGRAM OUT
# Makes OUT/marrow-VERSION-SYSTEM.tar.gz, and leaves the folder it packed beside it.
set -euo pipefail
system=$1 program=$2 out=$3
here=$(cd "$(dirname "$0")/.." && pwd)
version=$(sed -n 's/^pub const VERSION: str = "\(.*\)"$/\1/p' "$here/pkg/marrow/version.blood")
folder=$out/marrow-$version-$system
mkdir -p "$folder/licenses"
cp "$program" "$folder/"
cp "$here/LICENSE" "$folder/"
cp "$here"/licenses/*.txt "$folder/licenses/"
blood=$(sed -n 's/^ *toolchain: "\(.*\)"$/\1/p' "$here/workspace.blood")
for f in LICENSE THIRD-PARTY-NOTICES.md; do
  curl -fsSL --retry 3 -o "$folder/licenses/blood-$f" "https://raw.githubusercontent.com/anomalyco/blood/v$blood/$f"
done
tar -czf "$out/marrow-$version-$system.tar.gz" -C "$out" "marrow-$version-$system"
