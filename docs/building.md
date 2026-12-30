# Building Marrow yourself

You need:

- **[Blood 0.0.28](https://github.com/anomalyco/blood/releases/tag/v0.0.28)**, exactly that version. It only builds the Blood that builds Marrow: a state of Blood's `dev` branch with our fixes on top, which `scripts/blood.pin` names.
- **Git**, to fetch our fixes to it. When we find a bug in Blood we fix it and tell its makers, and build with the fix until their `dev` has it. `scripts/blood.sh` builds that Blood beside the release, which takes 2 to 15 minutes the first time.
- **Clang 16 or newer.** On Windows also the Visual Studio C++ build tools and the Windows SDK.

```sh
git clone https://github.com/jtwebman/marrow
cd marrow
export PATH="$(scripts/blood.sh):$PATH"    # in Git Bash on Windows
blood pkg fetch
blood build marrow_app.main -o marrow      # marrow.exe on Windows
./marrow --version
```

- **One Linux program that runs everywhere,** as in the releases: install `musl-dev`, then add `--target x86_64-unknown-linux-musl` or `aarch64-unknown-linux-musl`. It needs no libraries, so it also runs in an empty container.
- **An older processor** without AVX2: set `BLOOD_CPU=generic` before building. We don't test that.
- **Windows:** the program needs `vcruntime140.dll`, which comes with the build tools and with many other programs. The release has a copy beside it.
- **The checks:** `scripts/check.sh` runs all that must pass, which takes several minutes.

## How a release is made

On our own machines, tests and builds alike: this PC for Windows, Docker for Linux, and a Mac over SSH for macOS and, in Docker there, for Linux on ARM. Nothing runs on GitHub, which only holds the files.

1. The version is right in `pkg/marrow/version.blood`, `pkg/catalog/prepare.blood` (`MADE_BY`), `installer/install.sh` and `installer/install.ps1`, and `docs/releases/VERSION.md` has the notes.
2. The full set passes: `scripts/check.sh`, `scripts/linux.sh`, `scripts/arm.sh` and `scripts/mac.sh`. So do the drivers and ORMs, which run only here: `scripts/drivers.sh`, and `scripts/compat.sh` for every folder in `compat`, and `scripts/first.sh`, a quick look at whether 25 more can start at all. A step that worked in the last release still works. So does `scripts/rough.sh`, which sends a server whatever can be sent before the login, then calls every function, operator, cast and setting with extreme values, for five minutes each.
3. `installer/build.sh` builds and packs every system into `out`, with checksums.
4. `installer/try-release.sh` installs those files and uses them on every system.
5. `git tag v0.2.0`, push the tag, then `gh release create v0.2.0 out/marrow-0.2.0-* out/SHA256SUMS -R jtwebman/marrow --verify-tag --prerelease --title "Marrow 0.2.0" --notes-file docs/releases/0.2.0.md`.
6. Install it once more the way the README says.
