#!/bin/sh
# Installs Marrow for the current user on a Mac (Apple chip) or Linux:
#   curl -fsSL https://raw.githubusercontent.com/jtwebman/marrow/main/installer/install.sh | sh
# MARROW_VERSION picks a version and MARROW_INSTALL_DIR a folder. To remove Marrow, delete the one file it puts there.
set -eu

version=${MARROW_VERSION:-0.2.1}
folder=${MARROW_INSTALL_DIR:-$HOME/.local/bin}
from=${MARROW_DOWNLOAD_URL:-https://github.com/jtwebman/marrow/releases/download/v$version}

say() { printf '%s\n' "$*"; }
die() { printf 'marrow: %s\n' "$*" >&2; exit 1; }

sum_of() {
  if command -v sha256sum >/dev/null 2>&1; then sha256sum "$1" | cut -d' ' -f1
  elif command -v shasum >/dev/null 2>&1; then shasum -a 256 "$1" | cut -d' ' -f1
  else die "sha256sum or shasum is needed to check the download"
  fi
}

# All in a function, so that a download that's cut short does nothing.
main() {
  case "$version" in ''|*[!0-9A-Za-z.-]*) die "\"$version\" isn't a version" ;; esac
  case "$(uname -s) $(uname -m)" in
    "Darwin arm64") system=macos-arm64 ;;
    "Darwin x86_64")
      [ "$(sysctl -n hw.optional.arm64 2>/dev/null || true)" = 1 ] || die "there's no build for Macs with an Intel processor"
      system=macos-arm64 ;;
    "Linux x86_64")
      grep -qw avx2 /proc/cpuinfo || die "this processor is too old: Marrow needs AVX2 (Intel from 2013, AMD from 2015)"
      system=linux-x86_64 ;;
    "Linux aarch64" | "Linux arm64")
      grep -qw asimddp /proc/cpuinfo || die "this processor is too old: Marrow needs Armv8.2 with dot products, as in a Raspberry Pi 5 (a Pi 4 doesn't have them)"
      system=linux-arm64 ;;
    *) die "there's no build for $(uname -s) on $(uname -m); docs/building.md says how to make one" ;;
  esac
  if [ "$system" = macos-arm64 ]; then
    major=$(sw_vers -productVersion | cut -d. -f1)
    [ "$major" -ge 15 ] || die "Marrow needs macOS 15 or newer"
  fi

  work=$(mktemp -d)
  trap 'rm -rf "$work"' EXIT
  trap 'exit 1' HUP INT TERM
  file=marrow-$version-$system.tar.gz
  say "Downloading Marrow $version for $system"
  for name in "$file" SHA256SUMS; do
    curl -fsSL --proto '=https,file' --retry 3 -o "$work/$name" "$from/$name" || die "couldn't download $from/$name"
  done
  want=$(awk -v f="$file" '$2 == f { print $1 }' "$work/SHA256SUMS")
  [ -n "$want" ] || die "$file isn't in SHA256SUMS"
  [ "$(sum_of "$work/$file")" = "$want" ] || die "the download is damaged: its checksum is wrong"
  tar -xzf "$work/$file" -C "$work" "marrow-$version-$system/marrow"
  "$work/marrow-$version-$system/marrow" --version >/dev/null || die "the program doesn't start on this computer"

  mkdir -p "$folder"
  # Beside the old one first, because a program that's running can be replaced but not written to.
  cp "$work/marrow-$version-$system/marrow" "$folder/.marrow-new"
  chmod 755 "$folder/.marrow-new"
  mv -f "$folder/.marrow-new" "$folder/marrow"
  say "Installed $("$folder/marrow" --version) in $folder"
  case ":$PATH:" in
    *":$folder:"*) say "Start with: marrow app.db" ;;
    *) say "That folder isn't on your PATH yet. Add this line to your shell's profile (~/.zshrc or ~/.bashrc):"
       say "  export PATH=\"$folder:\$PATH\"" ;;
  esac
}

main
