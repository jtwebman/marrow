#!/usr/bin/env python3
"""Has our program answer scripts of statements, and notices if it never comes back.
Usage: scripts/answering.py CASES OURS PROGRAM [ARGUMENT..]
The program gives one line for each statement, script by script. If it's silent for LIMIT seconds or ends too soon, the
statement that did it is found by asking less and less of its script. It gets HANGS or ENDS for an answer, the rest of the
script "busy", and the next script goes on. The comparisons take these for differences, whatever came before."""
import os
import queue
import subprocess
import sys
import threading
import time

HANGS, ENDS, STUCK = "never answers", "ends the server", "\tnobody else is left, and it still waits"
LIMIT = float(os.environ.get("ANSWER_LIMIT", 180))


def is_lost(answer):
    return answer in (HANGS, ENDS) or answer.endswith(STUCK)


def run(program, scripts, limit, quiet=False):
    """The answers to each script that was finished, why it stopped ("" if it didn't), and the longest that one took."""
    p = subprocess.Popen(program, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL if quiet else None)
    said = queue.Queue()

    def feed():
        try:
            p.stdin.write("".join("---\n" + "".join(x + "\n" for x in s) for s in scripts).encode("utf8"))
            p.stdin.close()
        except OSError:
            pass

    def listen():
        for line in p.stdout:
            said.put(line.decode("utf8").rstrip("\n"))
        said.put(None)

    for f in (feed, listen):
        threading.Thread(target=f, daemon=True).start()
    done, why, longest = [], "", 0
    for script in scripts:
        began, got = time.monotonic(), []
        while len(got) < len(script):
            try:
                line = said.get(timeout=max(0.01, began + limit - time.monotonic()))
            except queue.Empty:
                why = HANGS
                break
            if line is None:
                why = ENDS
                break
            got.append(line)
        if why:
            break
        longest = max(longest, time.monotonic() - began)
        done.append(got)
    if why:
        p.kill()
    if p.wait() != 0 and not why:
        sys.exit("%s ended with %s after its last answer" % (program[0], p.returncode))
    return done, why, longest


def culprit(program, script):
    """How many statements have an answer before the one that doesn't, these answers, and what happens to it."""
    low, high, before, why = 0, len(script), [], ""
    while high - low > 1:
        middle = (low + high) // 2
        done, how, _ = run(program, [script[:middle]], max(20, LIMIT / 4), quiet=True)
        if how:
            high, why = middle, how
        else:
            low, before = middle, done[0]
    return low, before, why


def answers(program, scripts):
    out, longest = [], 0
    while len(out) < len(scripts):
        done, why, took = run(program, scripts[len(out):], LIMIT)
        out += done
        longest = max(longest, took)
        if why:
            script = scripts[len(out)]
            n, before, how = culprit(program, script)
            print("%s: %s" % (how or why, script[n]), file=sys.stderr)
            out.append(before + [how or why] + ["busy"] * (len(script) - n - 1))
    return out, longest


def main():
    scripts = []
    with open(sys.argv[1], encoding="utf8", newline="\n") as f:
        for line in f.read().split("\n")[:-1]:
            if line == "---":
                scripts.append([])
            else:
                scripts[-1].append(line)
    out, longest = answers(sys.argv[3:], scripts)
    with open(sys.argv[2], "w", encoding="utf8", newline="\n") as f:
        f.writelines(x + "\n" for s in out for x in s)
    lost = sum(map(is_lost, (x for s in out for x in s)))
    print("ours: %d without an answer, the longest script took %.1f s" % (lost, longest), file=sys.stderr)


if __name__ == "__main__":
    main()
