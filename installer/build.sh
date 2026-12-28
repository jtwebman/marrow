#!/bin/bash
# Builds and packs a release into ./out, with SHA256SUMS: Windows here, Linux in Docker, ARM Linux and the Mac over SSH.
# Usage: installer/build.sh [windows|linux|arm|mac]..   Run installer/try-release.sh after it.
set -euo pipefail
cd "$(dirname "$0")/.."
all=(windows linux arm mac)
[ $# -gt 0 ] || set -- "${all[@]}"
version=$(sed -n 's/^pub const VERSION: str = "\(.*\)"$/\1/p' pkg/marrow/version.blood)
grep -qF "MARROW_VERSION:-$version}" installer/install.sh && grep -qF "else { '$version' }" installer/install.ps1 || { echo "the installers name another version than $version" >&2; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "there are changes that aren't committed" >&2; exit 1; }
mkdir -p out
here=$(pwd -W 2>/dev/null || pwd)

# In a copy, whose `out` may hold packages of an older build.
make_one() { echo "rm -rf out && mkdir -p out bin && blood pkg fetch && blood build marrow_app.main --target $2 -o bin/marrow && installer/package.sh $1 bin/marrow out && rm -r out/marrow-$version-$1"; }

build_linux() { DOCKER_ARGS="-v $here/out:/back" scripts/linux.sh bash -c "$(make_one linux-x86_64 x86_64-unknown-linux-musl) && cp out/* /back/"; }
build_arm() { MARROW_MAC_COPY=release-arm ARM_OUT=out scripts/arm.sh bash -c "$(make_one linux-arm64 aarch64-unknown-linux-musl)"; }
build_mac() {
  MARROW_MAC_COPY=release scripts/mac.sh bash -c "$(make_one macos-arm64 macos-arm64)"
  local over=(ssh -o BatchMode=yes "${MARROW_MAC:-mac}"); [ "${OS:-}" = Windows_NT ] && over=(wsl.exe -e "${over[@]}")
  MSYS_NO_PATHCONV=1 "${over[@]}" 'tar c -C ~/.cache/marrow-release/out .' | tar x -C out
}
build_windows() {
  mkdir -p bin
  local blood; blood=$(scripts/blood.sh); PATH="$blood:$PATH"
  blood pkg fetch
  blood build marrow_app.main --target windows-x64 -o bin/marrow.exe
  installer/package.sh windows-x86_64 bin/marrow.exe out
  # The program needs this one file of Microsoft's C runtime, which a new Windows doesn't have.
  powershell -NoProfile -Command '
    $ErrorActionPreference = "Stop"
    $folder = Get-Item out/marrow-*-windows-x86_64
    $vs = & "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe" -latest -products * -property installationPath
    Copy-Item (Get-Item "$vs\VC\Redist\MSVC\*\x64\Microsoft.VC*.CRT\vcruntime140.dll" | Select-Object -Last 1) $folder
    Compress-Archive -Force $folder "out/$($folder.Name).zip"'
  rm -r "out/marrow-$version-windows-x86_64" "out/marrow-$version-windows-x86_64.tar.gz"
}

for system in "$@"; do echo "=== $system"; "build_$system"; done
old=$(find out -name 'marrow-*' ! -newermt "$(git log -1 --format=%cI)")
[ -z "$old" ] || { printf 'older than the last commit, so build them again:\n%s\n' "$old" >&2; exit 1; }
# Git Bash marks files as binary with a star, which the Linux installer doesn't expect.
(cd out && sha256sum "marrow-$version-"*.tar.gz "marrow-$version-"*.zip | sed 's/ \*/  /' > SHA256SUMS && cat SHA256SUMS)
