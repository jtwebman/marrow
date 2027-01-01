# Building Marrow yourself

You need:

- **[Blood 0.0.30](https://github.com/anomalyco/blood/releases/tag/v0.0.30)**, exactly that version. Use it to build the compiler pinned in `scripts/blood.pin`. That compiler adds the fixes Marrow still needs on top of this release.
- **Git**, to fetch our fixes to it. When we find a bug in Blood we fix it and tell its makers, and build with the fix until the upstream fix passes our regression test. `scripts/blood.sh` builds that Blood beside the release, which takes 2 to 15 minutes the first time.
- **Clang 16 or newer.** On Linux ARM64 use Clang 18 or newer. On macOS ARM64 use Apple Clang 17 or newer, or upstream Clang 18 or newer. Windows also needs the Visual Studio C++ build tools and the Windows SDK.

```sh
git clone https://github.com/jtwebman/marrow
cd marrow
export PATH="$(scripts/blood.sh):$PATH"    # in Git Bash on Windows
blood pkg fetch
blood build marrow_app.main -o marrow      # marrow.exe on Windows
./marrow --version
```

Blood 0.0.30 requires `std.os.Libc` to take ownership of a raw socket descriptor. The server and its callers declare that capability in their manifests. The command line provides it when starting the listener. The embedded database has no new capability requirement.

- **One Linux program that runs everywhere,** as in the releases: install `musl-dev`, then add `--target x86_64-unknown-linux-musl` or `aarch64-unknown-linux-musl`. It needs no libraries, so it also runs in an empty container.
- **An older processor** without AVX2: set `BLOOD_CPU=generic` before building. We don't test that.
- **Windows:** the program needs `vcruntime140.dll`, which comes with the build tools and with many other programs. The release has a copy beside it.

## During development

Use a fresh database when switching between builds with incompatible layouts. Before 1.0.0 the same format number can cover different development layouts. If you need the data, dump it with the original build and load into a fresh database.

With the pinned compiler on your path, check the files you changed and run the test that covers them. Confirm that Blood ran the intended tests and they all passed.

```sh
blood check pkg/catalog/system_table.blood pkg/catalog/system_table_tests.blood
blood lint pkg/catalog/system_table.blood pkg/catalog/system_table_tests.blood
blood test pkg/catalog/system_table_tests.blood -k "readable column types"
```

An optional shortcut uses Python 3.10 or newer to find the changed sources, select the pinned compiler and check the test counts. Use `--workspace` to check and lint the whole workspace for cross-package changes. Deletions and manifest changes do that automatically. A missing selection, cancellation or incomplete result fails the command. A cold compiler or native build can take several minutes.

```sh
python scripts/dev.py pkg/catalog/system_table_tests.blood -k "readable column types"
```

For storage work, include a small test that interrupts the operation at the point being changed. Keep the full crash sweeps, platform matrix and driver suite for release checks.

### Checking the page map

Run the seeded storage, catalog, database and session tests with extra consistency checks. Python copies the working sources, including local edits, to a temporary directory. Only that copy checks which page owns each slot when the database opens, after a batch of page writes and at each checkpoint. It compares clean map pages with the file and checks that the checkpoint left no changed map pages.

```sh
python scripts/slot_check.py --list
python scripts/slot_check.py --seed 101 --package store -k "values come and go beside a tree"
python scripts/slot_check.py --seed 101
```

Omit `--package` and `-k` to cover all four packages. Repeat either option to select more tests. Every filter must match. The default seed is 1. The extra reads can change which operation encounters an injected fault, so also run the ordinary test when reproducing a failure. The temporary build allows 400 seconds per test by default. Set `BLOOD_TEST_TIMEOUT_MS` to change that limit.

## Continuous testing

The worker rotates through short batches. The Blood targets `value_forms` and `row_changes` check round trips through text, binary and stored values, and reading rows and arrays after attributes change. Each gets 15 seconds of fuzzing per rotation.

Once an hour between batches the local worker checks the latest Blood release and public issues filed upstream by the fork owner in `scripts/blood.pin`. `status` includes the installed version, the latest release, and issue numbers from the most recent change. The full state is in `.git/marrow-watch/upstream.json`. If GitHub is unreachable, the worker keeps the previous result, records the error and retries in five minutes. This check never installs a compiler or posts to GitHub.

The background worker uses Python 3.10 or newer and the standard library. Building Marrow and using it as a library, server or shell require no Python installation.

```sh
python scripts/watch.py start
python scripts/watch.py status
python scripts/watch.py stop
```

Run from the primary checkout. `once` runs one batch in the foreground. The worker takes a lock and checks out the newer of local and remote `main` in a detached worktree at `.claude/worktrees/fuzz`. It fetches between batches at most every five minutes. Diverged branches or edits in its checkout stop the next batch. A failed fetch is recorded and the last known checkout can still be tested. Install the pin with `scripts/blood.sh` when it changes.

The worker uses two Blood workers. On Windows its job is limited to two logical CPUs and 6 GiB total. On Unix it lowers scheduling priority and limits each process to 6 GiB of address space. The PostgreSQL comparison requires Docker and an existing image from `scripts/box.sh`. Each `sample` batch selects three fixed scripts and generates nine random ones. A timeout on PostgreSQL marks the comparison incomplete. The usual `scripts/sql-diff.sh SEED COUNT` still includes the full fixed corpus. Missing prerequisites are recorded. No tests run on user databases.

The shared Git directory holds `marrow-watch/status.json`, a rolling history, the current log and deduplicated failure reports under `marrow-watch/failures/`. Reproduce with the recorded command at the recorded commit and Blood revision in another clean worktree. Check the actual assertion before treating a retry as a confirmed bug. Add the smallest reproducer as a regression test. Keep reports local and inspect them before sharing.

## How a release is made

On our own machines, tests and builds alike: this PC for Windows, Docker for Linux, and a Mac over SSH for macOS and, in Docker there, for Linux on ARM. Nothing runs on GitHub, which only holds the files.

1. The version is right in `pkg/marrow/version.blood`, `pkg/catalog/prepare.blood` (`MADE_BY`), `installer/install.sh` and `installer/install.ps1`, and `docs/releases/VERSION.md` has the notes.
2. The full set passes: `scripts/check.sh`, `scripts/linux.sh`, `scripts/arm.sh` and `scripts/mac.sh`. So do the drivers and ORMs, which run only here: `scripts/drivers.sh`, and `scripts/compat.sh` for every folder in `compat`, and `scripts/first.sh`, a quick look at whether 25 more can start at all. A step that worked in the last release still works. So does `scripts/rough.sh`, which sends a server whatever can be sent before the login, then calls every function, operator, cast and setting with extreme values, for five minutes each.
3. `installer/build.sh` builds and packs every system into `out`, with checksums.
4. `installer/try-release.sh` installs those files and uses them on every system.
5. `git tag v0.2.0`, push the tag, then `gh release create v0.2.0 out/marrow-0.2.0-* out/SHA256SUMS -R jtwebman/marrow --verify-tag --prerelease --title "Marrow 0.2.0" --notes-file docs/releases/0.2.0.md`.
6. Install it once more the way the README says.
