"""Asks stock Postgres and Marrow to write and read intervals in every IntervalStyle, and reports every difference.

span_diff.py SEED COUNT STOCK_PORT OUR_PORT
"""
import random
import sys

from copy_diff import Side, message, z

STYLES = ["postgres", "postgres_verbose", "sql_standard", "iso_8601"]
UNITS = ["years", "mons", "days", "hours", "mins", "secs", "weeks", "ms"]


def number(r):
    return r.choice(["", "", "-", "-", "+"]) + r.choice(["0", "1", "2", "11", "12", "13", "59", "60", "61", "100", "2147483647", "%d" % r.randint(0, 99999)]) + r.choice(["", "", "", ".5", ".000001", ".25"])


def clock(r):
    return r.choice(["", "", "-", "+"]) + "%d:%02d" % (r.choice([0, 1, 4, 23, 24, 100, 2562047788]), r.randint(0, 59)) + r.choice(["", ":%02d" % r.randint(0, 59), ":%02d.%d" % (r.randint(0, 59), r.randint(0, 999999))])


def text(r):
    x = r.random()
    if x < 0.05:
        return r.choice(["infinity", "-infinity", "0", "", "-", "nope", "-0", "1 day ago", "-1 day ago", "-1 day 2:03 ago"])
    if x < 0.30:
        parts = [r.choice(["", "-", "+"]) + "%d-%d" % (r.randint(0, 200), r.randint(0, 12)), number(r), clock(r)]
        return " ".join(p for p in parts if r.random() < 0.7)
    if x < 0.40:
        return "P" + "".join(number(r).lstrip("+") + u for u in "YMD" if r.random() < 0.6) + r.choice(["", "T" + "".join(number(r).lstrip("+") + u for u in "HMS" if r.random() < 0.7)])
    parts = [number(r) + " " + u for u in UNITS if r.random() < 0.35]
    if r.random() < 0.4:
        parts.append(clock(r))
    if r.random() < 0.1:
        r.shuffle(parts)
    return " ".join(parts) + r.choice(["", "", "", " ago"])


def ask(side, sql):
    side.sock.sendall(message("Q", z(sql)))
    said = []
    while True:
        kind, body = side.read()
        if kind == "Z":
            return said
        if kind == "E":
            said.append([x.decode("utf8", "replace") for x in body.split(b"\0") if x[:1] in (b"C", b"M")])
        elif kind == "D":
            said.append(body[6:].decode())


def main():
    seed, count, *ports = map(int, sys.argv[1:5])
    r, sides, wrong = random.Random(seed), [Side(p) for p in ports], 0
    for n in range(count):
        t, style = text(r), r.choice(STYLES)
        make = f"make_interval({r.randint(-9, 9)}, {r.randint(-20, 20)}, 0, {r.choice([0, 0, 1, -1, r.randint(-99, 99)])}, {r.choice([0, 0, r.randint(-30, 30)])}, {r.randint(-70, 70)}, {r.choice(['0', '-0.5', '7.000001', '59.999999'])})"
        cast = r.choice(["", " day", " year to month", " hour to minute", "(2)", " minute to second"])
        sql = r.choice([
            f"select '{t}'::interval::text", f"select interval '{t}'{cast}" if "(" not in cast else f"select interval{cast} '{t}'", f"select '{t}'::text::interval", f"select {make}", f"select array[{make}, null, '1 day']",
            f"select row({make}, 1)", f"select to_json({make})", f"select jsonb_build_object('a', {make})", f"select {make} || ''", f"select concat({make}, format('%s', {make}))", f"copy (select {make}) to stdout",
            f"select a from unnest('{{{t}}}'::interval[]) a", f"select extract(epoch from interval '{t}')",
        ])
        got = [ask(s, f"set intervalstyle to {style}") + ask(s, sql) for s in sides]
        if got[0] != got[1]:
            wrong += 1
            if wrong <= 12:
                print(style, sql, "\n  stock:", *got[0], "\n  ours: ", *got[1])
    print("%d questions about intervals, %d differ" % (count, wrong))
    sys.exit(1 if wrong else 0)


main()
