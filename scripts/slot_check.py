"""Run seeded Marrow tests with page-map checks in a private build of the current sources."""
import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from dev import ROOT, COUNTS, compiler, passed

PACKAGES = ("store", "catalog", "marrow", "desk")
SEEDED = re.compile(r'^test "([^"\n]*)" *\(seed: u64(?:, mut \w+: std\.Tape)?\)', re.M)
STORE = Path("pkg/store")
CHECKS = STORE / "slot_checks_tests.blood"


def insert(path, before, text, count=1):
    source = path.read_text(encoding="utf-8")
    if source.count(before) != count:
        raise RuntimeError(f"Update the slot checks for {path.name}, expected {count} occurrences of {before!r}")
    path.write_bytes(source.replace(before, text + before).encode())


def prepare(root):
    """Only test builds in the temporary directory get the checks. Include local edits and new files."""
    files = subprocess.check_output(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--",
         "workspace.blood", "package.lock", "blood-lint.json", "apps", "examples", "pkg"], cwd=ROOT)
    for name in files.split(b"\0"):
        if not name:
            continue
        rel = Path(os.fsdecode(name))
        source = ROOT / rel
        if source.is_file():
            (root / rel).parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(source, root / rel)
    (root / CHECKS).rename(root / STORE / "slot_checks.blood")
    store = root / STORE / "store.blood"
    # A dirty map frame cannot be evicted by another thread. A clean one may move.
    insert(store, "        if w.write_out(s.pager, frame, std.u64.MAX)?",
           "        assert !w.map_changes.contains(s.pager.cache.page_in(frame))\n")
    insert(store, "    s.reuse_freed(mut w)\n    written\n",
           "    check_slots(s.pager, w, false)?\n")
    # Verify the flushed map before publishing the header so even an injected read error can abort safely.
    insert(store, "    w.finish_checkpoint(s.pager, header)?\n",
           "    check_slots(s.pager, w, true)?\n")
    insert(store, "    s.check_checkpoint_files()?\n    s.wal.release(from)\n",
           "    assert w.map_changes.len() == 0 && notes_hold(s.pager, w)\n")
    insert(root / STORE / "recover.blood", "    OpenStore { store: move s, writer }\n",
           "    check_slots(s.pager, writer, false)?\n", count=2)


def selections(root, packages, filters):
    for package in packages:
        chosen = []
        for file in sorted((root / "pkg" / package).rglob("*_tests.blood")):
            source = file.read_text(encoding="utf-8")
            names = SEEDED.findall(source)
            if len(names) != len(re.findall(r'^test .*"\s*\(seed:', source, re.M)):
                raise RuntimeError(f"Unrecognized seeded test declaration in {file}")
            if not names:
                continue
            namespace = re.findall(r"^namespace ([\w.]+)\s*$", source, re.M)
            if len(namespace) != 1 or namespace[0].split(".")[0] != package:
                raise RuntimeError(f"Expected one namespace in package {package} in {file}")
            for name in names:
                full = f"{namespace[0]}.{name}"
                if not filters or any(word in full for word in filters):
                    chosen.append((file.relative_to(root).as_posix(), full))
        if chosen:
            yield package, chosen
        elif not filters:
            raise RuntimeError(f"No seeded tests found for {package}")


def run(exe, root, chosen, seed):
    targets = sorted({path for path, _ in chosen})
    check = ["pkg/store/store.blood", "pkg/store/recover.blood", "pkg/store/slot_checks.blood", *targets]
    for action in ("check", "lint"):
        print(f"blood {action}", flush=True)
        result = subprocess.run([exe, "--no-color", "--frozen", action, *check], cwd=root,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
        if result.returncode or "superseded" in result.stdout.lower():
            sys.exit(result.stdout or f"blood {action} failed")
        print(result.stdout, end="", flush=True)
    # Tests that try every crash position take much longer with the extra I/O.
    args = [exe, "--no-color", "--frozen", "test", *targets, "--exact", "--seed", str(seed)]
    for _, name in chosen:
        args.extend(["-k", name])
    env = os.environ.copy()
    env.setdefault("BLOOD_TEST_TIMEOUT_MS", "400000")
    result = subprocess.run(args, cwd=root, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, encoding="utf-8", errors="replace")
    print(result.stdout, end="", flush=True)
    if not passed(result.returncode, result.stdout) or int(COUNTS.search(result.stdout)[1]) != len(chosen):
        sys.exit(f"Expected {len(chosen)} passing seeded tests, with no tests skipped or refused.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--package", action="append", choices=PACKAGES, help="limit to one or more packages")
    parser.add_argument("-k", action="append", help="limit to tests matching any given substring")
    parser.add_argument("--list", action="store_true", help="list the selected tests without compiling")
    args = parser.parse_args()
    groups = list(selections(ROOT, dict.fromkeys(args.package or PACKAGES), args.k))
    for word in args.k or ():
        if not word.strip() or not any(word in name for _, chosen in groups for _, name in chosen):
            parser.error(f"no matching seeded tests for {word!r}")
    if args.list:
        for _, chosen in groups:
            for path, name in chosen:
                print(f"{path}\t{name}")
        return
    exe = compiler(ROOT)
    with tempfile.TemporaryDirectory(prefix="marrow-slots-") as temp:
        root = Path(temp)
        prepare(root)
        for package, chosen in groups:
            print(f"Checking slots in {package} with seed {args.seed} (selected {len(chosen)})", flush=True)
            run(exe, root, chosen, args.seed)


if __name__ == "__main__":
    main()
