"""One background worker per repository. All test execution is in a detached worktree."""
import argparse
from contextlib import contextmanager
import datetime as dt
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import signal
import subprocess as sp
import sys
import time
import traceback
import urllib.request

from dev import ROOT, bash, compiler, passed, pin


def git(*args, cwd=ROOT):
    return sp.check_output(["git", *args], cwd=cwd, stderr=sp.STDOUT, timeout=60,
                           encoding="utf-8", errors="replace").strip()


COMMON = Path(git("rev-parse", "--path-format=absolute", "--git-common-dir"))
STATE = COMMON / "marrow-watch"
TREE = COMMON.parent / ".claude/worktrees/fuzz"
STOP = STATE / "stop"
# Each filter selects a single test. Rotate on every batch, even on a busy branch.
TARGETS = [
    ("parser", "pkg/sql/fuzz_tests.blood", "queries with a few bytes changed"),
    ("wire", "pkg/wire/random_tests.blood", "fuzzed streams"),
    ("recovery", "pkg/marrow/crowd_tests.blood", "a crash or disk fault leaves an embedded"),
    ("isolation", "pkg/store/isolation_tests.blood", "on several threads, every read"),
    ("backup", "pkg/store/backup_tests.blood", "a backup made while transactions"),
    ("memory", "pkg/desk/desk_tests.blood", "sessions that share workers and have little memory"),
    ("expression", "pkg/expr/fuzz_tests.blood", "any expression gets an answer"),
    ("schema", "pkg/marrow/held_tests.blood", "a crash between a table"),
    ("disk", "pkg/store/full_tests.blood", "on a full disk all rows can be deleted"),
    ("postgres", "", ""),
    ("plpgsql", "pkg/plpgsql/reader_tests.blood", "blocks with a few tokens changed"),
    ("plpgsql_bytes", "pkg/plpgsql/reader_tests.blood", "blocks with a few bytes changed"),
    ("value_forms", "pkg/types/random_tests.blood", "fuzz: every form of a value reads back"),
    ("row_changes", "pkg/types/rows_tests.blood", "fuzz: a row from before its type changed"),
]


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def write(path, record):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def blood_api(path):
    with urllib.request.urlopen("https://api.github.com/repos/anomalyco/blood/" + path, timeout=10) as response:
        return json.load(response)


def check_upstream():
    """Record public Blood releases and issue activity. A failed request must not stop testing."""
    path = STATE / "upstream.json"
    previous = {}
    try:
        if path.exists():
            previous = json.loads(path.read_text())
        version = sp.check_output([compiler(TREE, bootstrap=False), "--version"], timeout=10, text=True)
        installed = "v" + version.split()[1]
        source = (TREE / "scripts/blood.pin").read_text(encoding="utf-8")
        fork = re.search(r"^from https://github\.com/([\w-]+)/blood(?:\.git)?$", source, re.M)
        if not fork:
            raise ValueError("Cannot identify the Blood fork owner from scripts/blood.pin")
        release = blood_api("releases/latest")["tag_name"]
        issues = {}
        for page in range(1, 6):
            items = blood_api(f"issues?creator={fork[1]}&state=all&per_page=100&page={page}")
            for item in items:
                if "pull_request" not in item:
                    issues[str(item["number"])] = [item["state"], item["comments"], item["updated_at"]]
            if len(items) < 100:
                break
        else:
            raise RuntimeError("Incomplete upstream issue list after five pages")
        before = previous.get("issues", issues)
        changed = sorted(int(n) for n in issues.keys() | before.keys() if issues.get(n) != before.get(n))
        record = dict(checked=now(), pin=pin(TREE), installed=installed, latest=release,
                      version_differs=installed != release, issues=issues)
        if changed or "last_change" in previous:
            record["last_change"] = dict(at=now(), issues=changed) if changed else previous["last_change"]
    except (OSError, ValueError, KeyError, TypeError, IndexError, sp.SubprocessError, http.client.HTTPException, RuntimeError) as exc:
        record = {**previous, "error": str(exc), "failed": now()}
    write(path, record)
    return 300 if "error" in record else 3600


@contextmanager
def exclusive():
    with (STATE / "lock").open("a+b") as lock:
        lock.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def limits():
    os.environ.update(BLOOD_JOBS="2", BLOOD_NO_VERDICT_CACHE="1", GIT_TERMINAL_PROMPT="0",
                      GIT_ASKPASS="", DOCKER_ARGS="--cpus=2 --memory=6g")
    if os.name != "nt":
        import resource
        os.nice(10)
        resource.setrlimit(resource.RLIMIT_AS, (6 << 30, 6 << 30))
        return
    import ctypes as c
    from ctypes import wintypes as w
    # JOBOBJECT_EXTENDED_LIMIT_INFORMATION includes the basic limits and IO_COUNTERS.
    class Limits(c.Structure):
        _fields_ = [("times", c.c_int64 * 2), ("flags", w.DWORD), ("working", c.c_size_t * 2),
                    ("active", w.DWORD), ("affinity", c.c_size_t), ("priority", w.DWORD),
                    ("scheduling", w.DWORD), ("io", c.c_uint64 * 6), ("process", c.c_size_t),
                    ("job", c.c_size_t), ("peak", c.c_size_t * 2)]
    k = c.WinDLL("kernel32", use_last_error=True)
    k.CreateJobObjectW.restype = w.HANDLE
    job = w.HANDLE(k.CreateJobObjectW(None, None))
    mask, system = c.c_size_t(), c.c_size_t()
    current = w.HANDLE(-1)
    if not job or not k.GetProcessAffinityMask(current, c.byref(mask), c.byref(system)):
        raise c.WinError(c.get_last_error())
    allowed = [1 << i for i in range(64) if mask.value & (1 << i)]
    # Job memory, CPU affinity, below normal priority and terminate children on exit.
    params = Limits(flags=0x200 | 0x10 | 0x20 | 0x2000, affinity=sum(allowed[-2:]),
                    priority=0x4000, job=6 << 30)
    if not k.SetInformationJobObject(job, 9, c.byref(params), c.sizeof(params)) or not k.AssignProcessToJobObject(job, current):
        raise c.WinError(c.get_last_error())


def checkout():
    local = git("rev-parse", "refs/heads/main")
    remote = git("rev-parse", "refs/remotes/origin/main")
    base = git("merge-base", local, remote)
    if base not in (local, remote):
        raise RuntimeError("Local main and origin/main diverged. Resolve them before resuming.")
    commit = remote if base == local else local
    if not TREE.exists():
        git("worktree", "add", "--detach", str(TREE), commit)
    if (Path(git("rev-parse", "--path-format=absolute", "--git-common-dir", cwd=TREE)) != COMMON
            or Path(git("rev-parse", "--show-toplevel", cwd=TREE)) != TREE
            or git("rev-parse", "--abbrev-ref", "HEAD", cwd=TREE) != "HEAD"
            or git("status", "--porcelain", cwd=TREE)):
        raise RuntimeError("Fuzz checkout is not clean and detached")
    if git("rev-parse", "HEAD", cwd=TREE) != commit:
        git("checkout", "--detach", "--no-overwrite-ignore", commit, cwd=TREE)
    return commit


def execute(cmd, seconds):
    with (STATE / "current.log").open("w+b") as out:
        with sp.Popen(cmd, cwd=TREE, stdin=sp.DEVNULL, stdout=out, stderr=sp.STDOUT,
                      start_new_session=os.name != "nt") as p:
            deadline = time.monotonic() + seconds
            while p.poll() is None:
                if STOP.exists() or time.monotonic() > deadline:
                    if os.name == "nt":
                        sp.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True)
                    else:
                        os.killpg(p.pid, signal.SIGKILL)
                    p.wait()
                    if STOP.exists():
                        raise SystemExit(0)
                    raise TimeoutError("batch exceeded its wall clock limit")
                time.sleep(1)
        out.seek(max(0, out.tell() - 65536))
        return p.returncode, out.read().decode("utf-8", errors="replace")


def failure_key(name, output):
    lines = [line for line in output.splitlines() if re.search(
        r"(?i)assert|trap|panic|\.blood:\d+|mismatch|^difference|^error|^  (stock|ours):|^  \w+:\w+\.", line)]
    signature = "\n".join(lines[:3]) or output.split("seed=")[0][-500:]
    stable = re.sub(r"bt1_\S+|0x[\da-fA-F]+|\d+", "#", signature)
    return name + "-" + hashlib.sha256(stable.encode()).hexdigest()[:16]


def complete(name, status, output):
    if name == "postgres":
        return (not status and not re.search(r"\b[1-9]\d* (statements took too long|without an answer)", output)
                and bool(re.search(r"\b[1-9]\d* statements in [1-9]\d* scripts, 0 scripts differ\b", output)))
    return passed(status, output) and "picked=1 executed=1 passed=1" in output


def report(record, output, replay, reproduced):
    folder = STATE / "failures"
    folder.mkdir(exist_ok=True)
    file = folder / (failure_key(record["target"], output) + ".json")
    if file.exists():
        first = json.loads(file.read_text())
        if first["reproduced"] or not reproduced:
            return file.name
    write(file, {**record, "output": output, "replay": replay, "reproduced": reproduced})
    return file.name


def batch(slot, commit):
    name, file, query = TARGETS[slot % len(TARGETS)]
    seed = secrets.randbelow(2**31 - 1) + 1
    revision = pin(TREE)
    record = dict(commit=commit, blood=revision, target=name, started=now(), seed=seed)
    if name == "postgres":
        # Never build Docker images in a background loop. Use the same image as scripts/box.sh.
        digest = hashlib.sha256((TREE / "docker/Dockerfile").read_bytes() +
                                (TREE / "scripts/blood.pin").read_bytes()).hexdigest()[:12]
        if not shutil.which("docker") or sp.run(["docker", "image", "inspect", "marrow-dev:" + digest],
                                               capture_output=True, timeout=20).returncode:
            return {**record, "result": "unavailable", "reason": f"requires marrow-dev:{digest}"}
        cmd = [bash(), "scripts/sql-diff.sh", str(seed), "12", "sample"]
    else:
        test = ["test", file, "-k", query]
        if query.startswith("fuzz: ") or name in ("parser", "wire", "expression", "plpgsql", "plpgsql_bytes"):
            test += ["--fuzz", "15s"]
            record["seed"] = None  # A failing tape supplies a replay token.
        else:
            test += ["--seed", str(seed)]
        cmd = [compiler(TREE, bootstrap=False), "--no-color", *test]
    record["command"] = cmd
    write(STATE / "running.json", record)
    try:
        status, output = execute(cmd, 600)
    except TimeoutError as exc:
        # Keep the seed and invocation after the worker removes running.json.
        return {**record, "result": "error", "error": str(exc)}
    if complete(name, status, output):
        return {**record, "result": "pass", "output": output[-500:]}
    if name == "postgres" and not status and re.search(r"\b[1-9]\d* statements took too long", output):
        return {**record, "result": "incomplete", "reason": "PostgreSQL skipped timed-out statements"}
    # Blood embeds the full test name in the tape. Keep it as one argument and
    # prefer the minimized case. Never execute a command copied from a log.
    token = (re.search(r"(?m)^ *reduced: (bt1_[^\r\n]+)", output)
             or re.search(r"(?m)^ *original: (bt1_[^\r\n]+)", output)) if record["seed"] is None else None
    replay = cmd
    if token:
        replay = [cmd[0], "--no-color", "test", "--replay", token[1].strip()]
        engine = re.search(r"(?m)^ *rerun: .* --engine (vm|native)\b", output)
        if engine:
            replay.extend(["--engine", engine[1]])
    # Only call it reproduced when the same case fails again with the same diagnostic.
    confirmed = False
    if status and (token or record["seed"] is not None):
        try:
            code, again = execute(replay, 600)
        except TimeoutError as exc:
            # The first failure still needs a report even if its replay timed out.
            record["replay_error"] = str(exc)
        else:
            confirmed = bool(code and failure_key(name, again) == failure_key(name, output))
    incident = report(record, output, replay, confirmed)
    return {**record, "result": "failed", "incident": incident, "reproduced": confirmed}


def work(once):
    limits()
    prior = STATE / "status.json"
    slot = json.loads(prior.read_text()).get("next", 0) if prior.exists() else 0
    fetch_at, fetch_error = 0, None
    upstream_at = 0
    while not STOP.exists():
        try:
            if time.monotonic() >= fetch_at:
                fetch_at = time.monotonic() + 300
                try:
                    git("fetch", "--quiet", "--no-tags", "origin", "main")
                    fetch_error = None
                except (sp.CalledProcessError, sp.TimeoutExpired) as exc:
                    fetch_error = str(exc)
            if shutil.disk_usage(STATE).free < (5 << 30):
                raise RuntimeError("Less than 5 GiB free")
            commit = checkout()
            if time.monotonic() >= upstream_at:
                upstream_at = time.monotonic() + check_upstream()
            current = slot
            slot += 1
            result = batch(current, commit)
        except Exception:
            result = {"result": "error", "error": traceback.format_exc()[-2000:]}
        result.update(finished=now(), next=slot, fetch_error=fetch_error)
        write(prior, result)
        (STATE / "running.json").unlink(missing_ok=True)
        history = STATE / "history.jsonl"
        if history.exists() and history.stat().st_size > 2_000_000:
            history.replace(STATE / "previous.jsonl")
        with history.open("a", encoding="utf-8") as log:
            print(json.dumps(result), file=log)
        if once:
            print(json.dumps(result, indent=2))
            return int(result["result"] != "pass")
        delay = 120 if result["result"] in ("error", "failed") else 15
        for _ in range(delay):
            if STOP.exists():
                break
            time.sleep(1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["start", "run", "once", "stop", "status"])
    action = parser.parse_args().action
    STATE.mkdir(exist_ok=True)
    if action == "stop":
        STOP.touch()
        return
    if action == "status":
        print("State:", STATE)
        try:
            with exclusive():
                print("Stopped" if STOP.exists() else "Not running")
        except OSError:
            print("Stopping" if STOP.exists() else "Running")
        for path in ("worker.json", "status.json", "running.json"):
            if (STATE / path).exists():
                print((STATE / path).read_text())
        if (STATE / "upstream.json").exists():
            report = json.loads((STATE / "upstream.json").read_text())
            report["issues"] = len(report.get("issues", {}))
            print("Blood upstream:", json.dumps(report))
        for issue in sorted((STATE / "failures").glob("*.json")):
            print(issue)
        return
    if action == "start":
        try:
            with exclusive():
                pass
        except OSError:
            sys.exit("The worker is already running")
        STOP.unlink(missing_ok=True)
        with (STATE / "worker.log").open("ab") as log:
            p = sp.Popen([sys.executable, str(Path(__file__).resolve()), "run"], cwd=ROOT,
                         stdin=sp.DEVNULL, stdout=log, stderr=sp.STDOUT,
                         creationflags=sp.CREATE_NO_WINDOW if os.name == "nt" else 0,
                         start_new_session=os.name != "nt")
            time.sleep(1)
            if p.poll() is not None:
                sys.exit(f"Worker did not start. See {log.name}")
            print("Started", p.pid, STATE)
        return
    with exclusive():
        STOP.unlink(missing_ok=True)
        write(STATE / "worker.json", {"pid": os.getpid(), "started": now()})
        try:
            return work(action == "once")
        finally:
            (STATE / "running.json").unlink(missing_ok=True)
            (STATE / "worker.json").unlink(missing_ok=True)


if __name__ == "__main__":
    sys.exit(main())
