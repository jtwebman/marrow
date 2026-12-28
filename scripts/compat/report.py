"""Compares what a program printed with stock and with Marrow, step by step.

report.py NAME FOLDER    FOLDER has {stock,marrow}.{txt,log}. Writes {stock,marrow}.sql there and prints a line per step.
The steps that are the same go to `same` there, the rest to `others`.
"""
import json
import re
import sys

name, folder = sys.argv[1], sys.argv[2]
HEAD = re.compile(r"step (.+?): (.*)")


def steps(server):
    found, now = {}, None
    with open(f"{folder}/{server}.txt", encoding="utf-8", errors="replace") as f:
        for line in f.read().splitlines():
            head = HEAD.fullmatch(line)
            if head:
                now = found.setdefault(head[1], [head[2]])
            elif now is not None:
                now.append(line)
    return found


def statements(server):
    with open(f"{folder}/{server}.log", encoding="utf-8") as f:
        found = [json.loads(line) for line in f]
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


stock, marrow = steps("stock"), steps("marrow")
statements("stock")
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
print(f"{name}: {len(same)} of {len(stock)} steps the same")
with open(f"{folder}/same", "w", encoding="utf-8", newline="\n") as f:
    f.writelines(f"{name} | {step}\n" for step in same)
with open(f"{folder}/others", "w", encoding="utf-8", newline="\n") as f:
    f.writelines(f"{name} | {step}\n" for step in stock if step not in same)
