"""What a library's tools ask about the tables in a database, whole, with stock's answers.

schema.py NAME < LOG    LOG comes from proxy.py. Prints SQL with comments.
"""
import json
import re
import sys

MOST = 25
asks = re.compile(
    r"\bpg_catalog\b|information_schema|\bpg_[a-z_]+|\bregclass\b|\bregtype\b|\bversion\(\)|\bcurrent_(schema|database)|\bto_reg|\bexplain\b|^\s*show\b|\b(col|obj)_description\b",
    re.I,
)
print(f"-- What the tools of {sys.argv[1]} ask about the tables, with the answers of stock Postgres 19 for the blog app.")
print(f"-- Written by: scripts/compat.sh --schema {sys.argv[1]}")
seen, shapes, step, again = {}, {}, None, []


def repeated():
    if again:
        print(f"-- again: {', '.join(map(str, again))}")
        again.clear()


for line in sys.stdin:
    one = json.loads(line)
    sql = one.get("sql", "")
    if one["how"] in ("bind", "describe") or not asks.search(sql) or re.match(r"\s*(create|alter|drop) (table|index|type)", sql, re.I):
        continue
    if one["how"] == "parse" and "error" not in one:
        continue
    if one["step"] != step:
        repeated()
        step = one["step"]
        print(f"\n-- ======== {step}")
    key = (sql, json.dumps(one.get("params")))
    if key in seen:
        again.append(seen[key])
        continue
    repeated()
    seen[key] = len(seen) + 1
    literals = re.findall(r"'[^']*'", sql)
    shape = re.sub(r"'[^']*'", "''", sql)
    like, before = shapes.setdefault(shape, (seen[key], literals))
    if like == seen[key]:
        print(f"\n-- ---- query {like}, {one['how']}\n{sql.strip().rstrip(';')};")
    else:
        others = [f"{b} for {a}" for a, b in dict(zip(before, literals)).items() if a != b]
        print(f"\n-- ---- query {seen[key]}: query {like}" + (f" with {', '.join(others)}" if others else ""))
    if one.get("params"):
        print(f"-- with {json.dumps(one['params'], ensure_ascii=False)}")
    if "error" in one:
        print(f"-- error {one['error'].get('C')}: {one['error'].get('M')}")
    for r in one.get("results", []):
        print(f"-- {r['tag']}: {' | '.join(r['columns'])}")
        for row in r["rows"][:MOST]:
            print("--   " + " | ".join("null" if v is None else " ".join(v.split()) for v in row))
        if r["count"] > MOST:
            print(f"--   and {r['count'] - MOST} more")
repeated()
