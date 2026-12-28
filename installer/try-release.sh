#!/bin/bash
# Tries the packages in ./out, with their SHA256SUMS, on every system: Windows here, Linux in Docker, and the Mac over SSH.
# Usage: installer/try-release.sh [windows|linux|arm|mac]..
set -euo pipefail
cd "$(dirname "$0")/.."
[ -f out/SHA256SUMS ] || { echo "out/SHA256SUMS is missing" >&2; exit 1; }
[ $# -gt 0 ] || set -- windows linux arm mac
here=$(pwd -W 2>/dev/null || pwd)

box() { MSYS_NO_PATHCONV=1 docker run --rm --platform "$1" -v "$here/out:/out:ro" -v "$here/installer:/installer:ro" --entrypoint sh "$2" -c "$3"; }
unpacked='mkdir /here && tar -xzf /out/marrow-*-$SYSTEM.tar.gz -C /here --strip-components=1 && sh /installer/try.sh /here/marrow'
installed='MARROW_DOWNLOAD_URL="file:///out" MARROW_INSTALL_DIR=/here sh /installer/install.sh && sh /installer/try.sh /here/marrow'

try_linux() {
  box linux/amd64 marrow-dev "$installed"
  for image in alpine:3.20 debian:12 ubuntu:20.04 almalinux:8; do echo "== $image"; box linux/amd64 "$image" "SYSTEM=linux-x86_64; $unpacked"; done
}

try_arm() {
  box linux/arm64 alpine:3.20 "apk add -q curl postgresql-client && $installed"
  for image in debian:12 almalinux:8; do echo "== $image"; box linux/arm64 "$image" "SYSTEM=linux-arm64; $unpacked"; done
}

try_mac() { MARROW_MAC_COPY=try scripts/mac.sh bash -c 'MARROW_DOWNLOAD_URL="file://$PWD/out" MARROW_INSTALL_DIR="$PWD/here" sh installer/install.sh && sh installer/try.sh "$PWD/here/marrow"'; }

path_now() { powershell -NoProfile -Command "(Get-Item HKCU:/Environment).GetValue('Path', '', 'DoNotExpandEnvironmentNames')"; }

try_windows() {
  local to; to="$(cygpath "$LOCALAPPDATA")/Programs/Marrow"
  [ ! -e "$to" ] || { echo "Marrow is installed here already, and this would remove it" >&2; return 1; }
  export MARROW_DOWNLOAD_URL="file:///$here/out"
  for shell in powershell pwsh; do
    command -v $shell >/dev/null || { echo "no $shell here: not tried"; continue; }
    echo "== $shell"
    local before after; before=$(path_now)
    # Twice, because the second time is an update.
    for _ in 1 2; do $shell -NoProfile -ExecutionPolicy Bypass -Command "Get-Content -Raw installer/install.ps1 | Invoke-Expression"; done
    powershell -NoProfile -Command "if (@((Get-Item HKCU:/Environment).GetValue('Path') -split ';' -eq \"\$env:LOCALAPPDATA\Programs\Marrow\").Count -ne 1) { throw 'not on the PATH once' }"
    sh installer/try.sh "$to/marrow.exe"
    MARROW_REMOVE=1 $shell -NoProfile -ExecutionPolicy Bypass -Command "Get-Content -Raw installer/install.ps1 | Invoke-Expression"
    [ ! -e "$to" ]
    after=$(path_now)
    [ "${after%;}" = "${before%;}" ]
  done
}

for system in "$@"; do echo "=== $system"; "try_$system"; done
echo "all tried: $*"
