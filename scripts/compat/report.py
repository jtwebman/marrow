"""Compares what a program printed with stock and with Marrow, step by step.

report.py NAME FOLDER    FOLDER has {stock,marrow}.{txt,log}, and {stock,marrow}.tables.{txt,log} of the tools that look at
                         tables. Writes {stock,marrow}.sql there and prints a line per step.
The steps that are the same go to `same` there, the rest to `others`. A step can be the same though the library was told
something else, so it also prints which queries gave another number of rows.
"""
import json
import re
import sys

name, folder = sys.argv[1], sys.argv[2]
HEAD = re.compile(r"step (.+?): (.*)")


PARTS = {"": "", ".tables": "tables: "}


def steps(server):
    found = {}
    for part, title in PARTS.items():
        now = None
        with open(f"{folder}/{server}{part}.txt", encoding="utf-8", errors="replace") as f:
            for line in f.read().splitlines():
                head = HEAD.fullmatch(line)
                if head:
                    now = found[title + head[1]] = [head[2]]
                elif now is not None:
                    now.append(line)
    return found


def statements(server):
    found = []
    for part, title in PARTS.items():
        with open(f"{folder}/{server}{part}.log", encoding="utf-8") as f:
            for line in f:
                one = json.loads(line)
                found.append({**one, "step": title + one["step"]})
    with open(f"{folder}/{server}.sql", "w", encoding="utf-8", newline="\n") as out:
        last = None
        for one in found:
            if one["step"] != last:
                last = one["step"]
                out.write(f"\n======== step {last}\n")
            out.write(f"\n-- connection {one['conn']}, {one['how']}\n{one.get('sql', '')}\n")
            if one.get("params"):
                out.write(f"--   with {json.dumps(one['params'], ensure_ascii=False)}\n")
            for r in one.get("results", []):
                out.write(f"--   {r['tag']}: {r['count']} rows {json.dumps(r['rows'][:5], ensure_ascii=False)[:600]}\n")
            if "error" in one:
                out.write(f"--   {one['error'].get('C')} {one['error'].get('M')}\n")
    return found


def counts(all):
    """How many rows each query of a step gave first."""
    found = {}
    for one in all:
        if "error" not in one:
            found.setdefault((one["step"], one.get("sql"), json.dumps(one.get("params"))), [r["count"] for r in one.get("results", [])])
    return found


stock, marrow = steps("stock"), steps("marrow")
wanted = counts(statements("stock"))
said = statements("marrow")
same = []
for step, want in stock.items():
    got = marrow.get(step)
    if want[0] != "ok":
        print(f"{name} | {step} | THE PROGRAM IS WRONG, stock says {want[0]}")
        continue
    if got == want:
        same.append(step)
        print(f"{name} | {step} | same")
        continue
    if got is None:
        print(f"{name} | {step} | NOT REACHED")
    elif got[0] != want[0]:
        print(f"{name} | {step} | FAILS {got[0]}")
    else:
        print(f"{name} | {step} | DIFFERENT")
        for a, b in zip(want + [None] * len(got), got + [None] * len(want)):
            if a != b:
                print(f"    stock:  {a}\n    marrow: {b}")
    seen = set()
    for one in said:
        if one["step"] == step and "error" in one:
            line = f"    {one['error'].get('C')} {one['error'].get('M')}\n      {' '.join(one.get('sql', '').split())[:400]}"
            if line not in seen:
                seen.add(line)
                print(line)
for key, n in counts(said).items():
    if wanted.get(key, n) != n:
        print(f"{name} | {key[0]} | ROWS stock {wanted[key]}, marrow {n}\n      {' '.join((key[1] or '').split())[:400]}")
print(f"{name}: {len(same)} of {len(stock)} steps the same")
with open(f"{folder}/same", "w", encoding="utf-8", newline="\n") as f:
    f.writelines(f"{name} | {step}\n" for step in same)
with open(f"{folder}/others", "w", encoding="utf-8", newline="\n") as f:
    f.writelines(f"{name} | {step}\n" for step in stock if step not in same)
