"""Run the checks for a change, with an explicit test selection."""
import argparse
import os
from pathlib import Path
import re
import subprocess
import sys
import time


ROOT = Path(__file__).resolve().parents[1]
COUNTS = re.compile(r"\bpicked=(\d+) executed=(\d+) passed=(\d+) failed=(\d+) skipped=(\d+) refused=(\d+)")


def passed(status, output):
    # A superseded process can exit successfully. Cached passes count, skipped tests do not.
    counts = COUNTS.findall(output)
    if status or len(counts) != 1 or "superseded" in output.lower():
        return False
    picked, executed, good, failed, skipped, refused = map(int, counts[0])
    return picked > 0 and picked == good and not (failed or skipped or refused)


def bash():
    if os.name == "nt":
        for root in ("ProgramFiles", "LocalAppData"):
            base = Path(os.environ.get(root, ""))
            exe = base / ("Programs" if root == "LocalAppData" else "") / "Git/bin/bash.exe"
            if exe.is_file():
                return str(exe)
        raise RuntimeError("Install Git for Windows with Git Bash")
    return "bash"


def pin(root):
    text = (root / "scripts/blood.pin").read_text()
    return re.search(r"^commit ([0-9a-f]{40})$", text, re.M)[1]


def compiler(root, bootstrap=True):
    if os.name == "nt":
        home = Path(os.environ["LOCALAPPDATA"]) / "Programs/marrow-blood"
    else:
        home = Path.home() / ".local/marrow-blood"
    exe = Path(os.environ.get("MARROW_BLOOD", home)) / pin(root)[:12] / ("blood.exe" if os.name == "nt" else "blood")
    if not exe.is_file() and bootstrap:
        subprocess.run([bash(), "scripts/blood.sh"], cwd=root, check=True)
    if not exe.is_file():
        raise RuntimeError(f"Missing pinned compiler {exe}. Run scripts/blood.sh first.")
    return str(exe)


def scope(test_file, root=ROOT):
    def paths(*args):
        raw = subprocess.check_output(["git", *args, "-z"], cwd=root)
        return {os.fsdecode(p) for p in raw.split(b"\0") if p}

    changed = paths("diff", "--name-only", "--no-renames", "HEAD")
    changed |= paths("ls-files", "--others", "--exclude-standard")
    files = {test_file}
    for path in changed:
        if path in {"package.lock", "workspace.blood", "scripts/blood.pin"} or path.endswith("/package.blood"):
            return []
        if path.endswith(".blood") and path.startswith(("apps/", "pkg/", "examples/")):
            if not (root / path).is_file():
                return []
            files.add(path)
    return sorted(files)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", help="one *_tests.blood file")
    parser.add_argument("-k", required=True, help="specific test name or substring")
    parser.add_argument("--workspace", action="store_true", help="check and lint all packages")
    args = parser.parse_args()
    path = Path(args.file).resolve()
    if not path.is_relative_to(ROOT) or not path.is_file() or not path.name.endswith("_tests.blood") or not args.k.strip():
        parser.error("specify a test file in this checkout and a nonempty name")
    exe = compiler(ROOT)
    name = path.relative_to(ROOT).as_posix()
    files = [] if args.workspace else scope(name)
    started = time.monotonic()
    for action in ("check", "lint"):
        print("blood", action, *files, flush=True)
        subprocess.run([exe, action, *files], cwd=ROOT, check=True)
    test = [exe, "--no-color", "test", name, "-k", args.k]
    print("blood test", name, "-k", args.k, flush=True)
    result = subprocess.run(test, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            encoding="utf-8", errors="replace")
    print(result.stdout, end="")
    if not passed(result.returncode, result.stdout):
        sys.exit("Focused tests failed or did not complete. Check the counts above.")
    print(f"Checks completed in {time.monotonic() - started:.1f}s")


if __name__ == "__main__":
    main()
