# Building Marrow yourself

You need:

- **[Blood 0.0.25](https://github.com/anomalyco/blood/releases/tag/v0.0.25)**, exactly that version.
- **Clang 16 or newer.** On Windows also the Visual Studio C++ build tools and the Windows SDK.

```sh
git clone https://github.com/jtwebman/marrow
cd marrow
blood pkg fetch
blood build marrow_app.main -o marrow      # marrow.exe on Windows
./marrow --version
```

- **One Linux program that runs everywhere,** as in the releases: install `musl-dev`, then add `--target x86_64-unknown-linux-musl` or `aarch64-unknown-linux-musl`. It needs no libraries, so it also runs in an empty container.
- **An older processor** without AVX2: set `BLOOD_CPU=generic` before building. We don't test that.
- **Windows:** the program needs `vcruntime140.dll`, which comes with the build tools and with many other programs. The release has a copy beside it.
- **The checks:** `scripts/check.sh` runs all that must pass, which takes several minutes.

## How a release is made

`.github/workflows/release.yml` builds, checks, packs and tries every system on GitHub's machines, from the public source. A push to the branch `try-release` does all of that without publishing. A tag such as `v0.0.1` publishes it too, with checksums and GitHub's statement of where each file was built: `gh attestation verify FILE -R jtwebman/marrow`.

Before a tag:
1. The version is right in `pkg/marrow/version.blood`, `installer/install.sh` and `installer/install.ps1`. The workflow refuses a tag that isn't the same.
2. `docs/releases/VERSION.md` has the notes.
3. The full set passes on all three machines (`AGENTS.md`).
