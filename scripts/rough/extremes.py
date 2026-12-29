"""Calls every function, operator, cast and setting that Marrow knows with extreme values. Each must give an answer or an
error, and the server must go on.

Usage: extremes.py PROGRAM PORT SEED SECONDS
Once through the whole catalog takes about two minutes. After that it goes on with random ones."""
import collections
import os
import random
import re
import sys
import time

from server import Client, Gone, Server

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../..")
PROGRAM, PORT, SEED, SECONDS = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
R = random.Random(SEED)


def part_of(text, start, end):
    return text.split(start)[1].split(end)[0]


with open(f"{ROOT}/pkg/expr/catalog.blood", encoding="utf8") as f:
    CATALOG = f.read()
with open(f"{ROOT}/pkg/settings/known.blood", encoding="utf8") as f:
    KNOWN = re.findall(r'^        "([a-z_]+)" => ', f.read(), re.M)
TYPES = [x.replace('\\"', '"') for x in re.findall(r'TypeInfo \{ name: "((?:[^"\\]|\\.)*)"', part_of(CATALOG, "const KINDS", "\n]"))]
FUNCTIONS = [line.split() for line in part_of(CATALOG, 'const FUNCTIONS: str = """', '"""').strip().split("\n")]
NAMES = [(name, int(first)) for name, first in re.findall(r'Named \{ name: "([^"]*)", first: (\d+) \}', part_of(CATALOG, "const OPERATOR_NAMES", "\n]"))]
OPERATORS = [(int(a), int(b)) for a, b in re.findall(r"args: \[(\d+), (\d+)\]", part_of(CATALOG, "const OPERATORS:", "\n]"))]

WHOLE = [0, 1, -1, 2, 7, 31, 32, 33, 63, 64, 65, 255, 256, -32768, 32767, 55295, 55296, 65535, 65536, 1000000, 1114111, 1114112, 2147483646, 2147483647, -2147483648, 4294967295, 4294967296, 9223372036854775807, -9223372036854775808]
# Some of these make text that's worked out: `repeat(..)` keeps the statement short.
TEXTS = [
    "''", "'a'", "' '", "'é'", "'😀'", "'ß'", "'İ'", "'ΑΣ'", "chr(1)", "repeat('x', 100000)", "repeat('é', 30000)", "'%'", "'\\'", "'\"'", "'\"a\".\"b\"'", "'a\tb'",
    "'%s%I%L%%'", "'%1$s %99999999999$s'", "'%-2147483648s'", "'%*s'",
    "'[a-'", "'(((('", "'a{1,65535}'", "'(a*)*b'", "'\\1(a)'", "'(?=a)*'", "repeat('a', 30) || 'b'", "repeat('(', 3000)", "repeat('[', 100000)", "'g'", "'gi'", "'xn'",
    "'YYYY-MM-DD HH24:MI:SS.US TZH:TZM'", "'FM999999999999999999999999999999.99999999999999999999EEEE'", "'9V9999999999'", "'PRSGMIRNTH'", "'RN'", "repeat('9', 5000)", "repeat('9V', 200)",
    "'year'", "'century'", "'epoch'", "'julian'", "'timezone'", "'week'", "'infinity'", "'-infinity'", "'nan'", "'1e400'", "'1_0'", "'0x7fffffffffffffff'",
    "'UTC'", "'0.001'", "'-167:59:59'", "'EST5EDT,M3.2.0,M11.1.0'", "'xyz-167:59:60abc-167:59:60,J365/167:59:60,365/-167:59:60'",
    "'2020-02-30'", "'294276-12-31 23:59:59.999999+00'", "'4714-11-24 00:00:00+00 BC'", "'5874897-12-31'", "'24:00:00'", "'hex'", "'base64'", "'escape'", "'utf8'", "'sql_ascii'", "'latin1'",
    "'{1,2}'", "'{}'", "'[]'", "'{\"a\":[1,2,{\"b\":null}]}'", "'$.a[*] ? (@ > 1)'", "'{a,-2147483648,2147483647}'", "'t1'", "'public.t1'", "'t1_pkey'", "'s1'", "'app.x'", "'marrow'", "'select'",
]
TIMESTAMPS = ["'2020-01-01'", "'1970-01-01'", "'2020-03-29 02:30:00'", "'infinity'", "'-infinity'", "'294276-12-31 23:59:59.999999'", "'4714-11-24 00:00:00 BC'", "'0001-01-01 BC'"]
JSON = [
    "'null'", "'[]'", "'{}'", "'1e400'", "'\"\\u0000\"'", "'\"\\ud800\"'", "'[1,[2,{\"a\":null}]]'", "'{\"a\":1,\"a\":2,\"\":{}}'", "'[{\"a\":1,\"b\":[1,2]},{\"a\":\"x\"}]'",
    "(repeat('[', 500) || repeat(']', 500))", "repeat('[', 100000)", "('\"' || repeat('x', 100000) || '\"')",
]
VALUES = {
    "boolean": ["true", "false"],
    "smallint": [n for n in WHOLE if -32768 <= n <= 32767],
    "integer": [n for n in WHOLE if -(2**31) <= n < 2**31],
    "bigint": WHOLE,
    "double precision": ["'0'", "'-0'", "'1'", "'-1'", "'0.1'", "'0.5'", "'171'", "'710'", "'2147483648'", "'1e15'", "'1e20'", "'9223372036854775808'", "'1e308'", "'-1e308'", "'5e-324'", "'nan'", "'inf'", "'-inf'"],
    "real": ["'0'", "'-0'", "'1'", "'0.1'", "'1e10'", "'3.4e38'", "'1e-45'", "'nan'", "'inf'", "'-inf'"],
    "numeric": ["'0'", "'1'", "'-1'", "'9'", "'0.5'", "'100'", "'1000'", "'3999.5'", "'2147483648'", "'9223372036854775808'", "'99999999999999999999.9999999999'", "'0.00000000000000000001'", "'1e131071'", "'-1e131071'", "'1e-16383'", "repeat('9', 20000)", "'nan'", "'inf'", "'-inf'"],
    "text": TEXTS, "name": TEXTS, "character": TEXTS, "character varying": TEXTS, "unknown": TEXTS, "cstring": TEXTS, '"char"': ["'a'", "''", "'\\377'"],
    "timestamp without time zone": TIMESTAMPS, "timestamp with time zone": TIMESTAMPS,
    "date": ["'2020-02-29'", "'2024-12-31'", "'0001-01-01'", "'infinity'", "'-infinity'", "'5874897-12-31'", "'4714-11-24 BC'"],
    "time without time zone": ["'00:00'", "'24:00:00'", "'23:59:59.999999'"],
    "interval": ["'0'", "'1 day'", "'-1 day'", "'1 microsecond'", "'-1 microsecond'", "'1 mon -1 day 1 second'", "'infinity'", "'-infinity'", "'178956970 years'", "'-178956970 years'", "'2147483647 days'", "'-2147483648 days'", "'9223372036854 seconds'", "'-9223372036854 seconds'"],
    "uuid": ["'00000000-0000-0000-0000-000000000000'", "'ffffffff-ffff-ffff-ffff-ffffffffffff'", "'0190163d-8694-739b-aea5-966c26f8ad91'"],
    "bytea": ["''", "'\\x00'", "'\\xff'", "'\\xe28282'", "'abc'", "convert_to(repeat('é', 30000), 'utf8')", "'\\x80ffffff7f'"],
    "json": JSON, "jsonb": JSON,
    "inet": ["'0.0.0.0/0'", "'255.255.255.255'", "'10.1.2.3/8'", "'::/0'", "'ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff'", "'::ffff:1.2.3.4/96'"],
    "cidr": ["'0.0.0.0/0'", "'10.0.0.0/8'", "'255.255.255.255/32'", "'::/0'", "'ffff::/16'"],
    "macaddr": ["'00:00:00:00:00:00'", "'ff:ff:ff:ff:ff:ff'"], "macaddr8": ["'00:00:00:00:00:00:00:00'", "'ff:ff:ff:ff:ff:ff:ff:ff'"],
    "oid": ["0", "1", "1259", "16384", "4294967295", "'t1'::regclass", "'s1'::regclass", "'t1_pkey'::regclass", "'v1'::regclass", "'e1'::regtype", "'d1'::regtype"],
    "xid": ["'0'", "'3'", "'4294967295'"], "regclass": ["'t1'", "'s1'", "'v1'", "'t1_pkey'", "'pg_class'", "0", "4294967295"], "regtype": ["'e1'", "'d1'", "'int4'", "'_int4'", "'t1'", "0"],
    "regnamespace": ["'public'", "0"], "regproc": ["'lower'", "'now'", "0"], "int2vector": ["'1 2'", "''"], "oidvector": ["'1 2'", "''"], "pg_node_tree": ["null"],
}
ANY = {"any", "anyelement", "anynonarray", "anycompatible", "anycompatiblenonarray"}
OTHER_TYPES = ["numeric(1000, -1000)", "numeric(1, 0)", "numeric(3, 1000)", "varchar(1)", "char(1)", "char(10485760)", "interval second(0)", "interval year", "timestamp(0)", "timestamptz(6)", "time(0)", "integer[]", "text[]", "e1", "d1"]
SETTINGS = [x for x in KNOWN if not x.endswith("timeout")] + ["timezone"] * 4 + ["role", "session_authorization", "transaction_isolation", "transaction_read_only", "nope", "a.b", " role", " speaker", "", ".", "a.", "a..b"]
SETTING_VALUES = [
    "'0.001'", "'-0.001'", "'5.504166'", "'167.99999'", "'1e-300'", "'interval ''0:0:1'''", "'<é>3:00:60'", "interval '1' hour to minute", "interval '-08:00:01' hour to second", "0", "-1", "1", "0.5", "1e10", "2147483647", "2147483648",
    "'1ms'", "'24d'", "'2147483647d'", "'0x7f'", "'1e3'", "'-0'", "'nan'", "'infinity'", "'on'", "'off'", "default", "''", "' '", "','", "'a,,b'", "'\"'", "'\"\"'", "a, b, c", "'iso, dmy, mdy, ymd'", "'é'", "'😀'",
    "'serializable'", "'repeatable read'", "none", "'none'", "marrow", f"'{'x' * 5000}'", f"'{'é,' * 3000}'", f"'{'9' * 400}'",
]
ENDS = ["unbounded preceding", "current row", "unbounded following"]
FAR = ["0", "1", "3", "-1", "null", "9223372036854775807", "(2^62)::bigint", "'nan'"]


def value(of):
    if R.random() < 0.05:
        return f"null::{of}" if of in VALUES else "null"
    if of.endswith("[]"):
        return array(of, of[:-2])
    if of in ("text", "unknown") and R.random() < 0.05:
        return f"({R.choice(TEXTS)} || {R.choice(TEXTS)})"
    if of == "unknown":
        return R.choice(TEXTS)
    if of in VALUES:
        return f"({R.choice(VALUES[of])})::{of}"
    if of in ANY:
        return value(R.choice(list(VALUES)))
    if of in ("anyarray", "anycompatiblearray"):
        return value(R.choice(["integer", "text", "bigint", "numeric", "boolean", "jsonb", "date", "uuid", "bytea", "interval"]) + "[]")
    if of == "anyenum":
        return R.choice(["'x'::e1", "'z'::e1", "null::e1"])
    if of == "record":
        return f"row({value('integer')}, {value('text')})"
    return f"null::{of}"


def array(of, item):
    k = R.random()
    if k < 0.10:
        return f"'{{}}'::{of}"
    if k < 0.15:
        return f"'[-2147483648:-2147483647]={{null,null}}'::{of}"
    if k < 0.20:
        return f"'[2147483646:2147483647]={{null,null}}'::{of}"
    if item not in VALUES:
        return f"array[null]::{of}"
    if k < 0.30:
        return f"array[[{value(item)}, {value(item)}], [{value(item)}, null]]::{of}"
    if k < 0.35:
        return f"array_fill({value(item)}, array[{R.choice([0, 1, 3, 1000, 100000, 2147483647, -1])}, {R.choice([0, 1, 2, 1000, 2147483647])}])"
    return f"array[{', '.join(value(item) for _ in range(R.choice([1, 2, 3, 20])))}]::{of}"


def call(line):
    """A function's line has its name, its kind and whether it returns a set, its result, arguments, what's variadic, and how many
    have defaults."""
    name, flags, _, given, variadic, defaults = line[:6]
    args = [] if given == "-" else [TYPES[int(x)] for x in given.split(",")]
    if variadic != "-" and args:
        last = args.pop()
        args += [last.removesuffix("[]") if last.endswith("[]") else "any"] * R.choice([0, 1, 2, 3, 40])
    args = args[: len(args) - R.randint(0, int(defaults))]
    asked = f"{name}({', '.join(value(x) for x in args)})"
    if flags[0] == "a":
        return f"select {asked}{R.choice(['', ' over ()', ' filter (where false)'])} from generate_series(1, {R.choice([0, 1, 3, 300])})"
    if flags[0] == "w":
        return f"select {asked} over ({window()}) from (values (1, 2), (1, 3), (null, 3), (5, 2)) v(a, b)"
    if "r" in flags:
        return R.choice(["select {} limit 50", "select * from {} limit 50", "select * from {} with ordinality limit 50", "select count(*) from {}"]).format(asked)
    return f"select {asked}"


def operation(i):
    name = [name for name, first in NAMES if first <= i][-1]
    left, right = OPERATORS[i]
    return f"select {value(TYPES[left]) if left != 255 else ''} {name} {value(TYPES[right])}"


def cast():
    given, to = R.choice(list(VALUES)), R.choice(list(VALUES) + OTHER_TYPES)
    return f"select ({value(given)}{R.choice(['', '', '', '::text'])})::{to}"


def window():
    return R.choice(["order by a", "order by a desc nulls first", "partition by b order by a", "partition by b, a", ""])


def frame():
    ends = [R.choice(ENDS + [f"{R.choice(FAR)} {way}" for way in ("preceding", "following")] * 2) for _ in range(2)]
    return f"{R.choice(['rows', 'range', 'groups'])} between {ends[0]} and {ends[1]} {R.choice(['', 'exclude current row', 'exclude group', 'exclude ties'])}"


def windows():
    nth, lag, lead, parts = (R.choice(x) for x in (["1", "2147483647", "b", "0", "null"], ["1", "2147483647", "-2147483648", "a"], ["1", "2147483647", "-2147483648", "b"], ["1", "2147483647", "3", "a"]))
    return (
        f"select sum(a) over w, count(*) over w, nth_value(a, {nth}) over w, first_value(b) over w, last_value(b) over w, lag(a, {lag}) over w, lead(b, {lead}, 0) over w, ntile({parts}) over w"
        f" from (values (1, 2), (1, 3), (null, 3), (5, 2), (5, 5)) v(a, b) window w as ({window()} {frame()})"
    )


def syntax():
    a, b, s, t, many, when = (value(x) for x in ("integer", "integer", "text", "text", "integer[]", "timestamp with time zone"))
    whole = ", ".join(str(R.choice(VALUES["integer"] + [3, 12, 2020])) for _ in range(5))
    return "select " + R.choice([
        f"substring({s} from {a} for {b})", f"overlay({s} placing {t} from {a} for {b})", f"position({s} in {t})", f"trim(both {s} from {t})", f"collation for ({s})", f"{s} like {t} escape {R.choice(TEXTS)}", f"{s} similar to {t}",
        f"({many})[{a}]", f"({many})[{a}:{b}]", f"{a} = any({many})", f"greatest({a}, {b})", f"{when} at time zone {s}", f"{when} at time zone {value('interval')}", f"make_interval({whole})", f"make_timestamptz({whole}, 59.9, '0.001')",
        f"extract({R.choice(['epoch', 'julian', 'century', 'week', 'microseconds', 'timezone', 'isoyear', 'decade', 'nope'])} from {when})",
    ])


def setting():
    name, to, k = R.choice(SETTINGS), R.choice(SETTING_VALUES), R.random()
    quoted = name if re.fullmatch(r"[a-z_]+([.][a-z]+)?", name) else f'"{name}"'
    if k < 0.60:
        return f"set {R.choice(['', 'local ', 'session '])}{quoted} = {to}"
    if k < 0.70:
        return f"select set_config('{name}', {to if to[0] == chr(39) else chr(39) + '1' + chr(39)}, {R.choice(['true', 'false'])})"
    if k < 0.80:
        return f"alter role marrow set {quoted} = {to}"
    if k < 0.90:
        return R.choice([f"show {quoted}", f"reset {quoted}", "begin", "rollback", "commit"])
    if k < 0.95:
        return f"set time zone {R.choice(['local', 'default', '3', '-0.001', '1e2', SETTING_VALUES[8]])}"
    return f"select now(), '2020-01-01'::timestamptz, current_setting('timezone'), current_setting('{name}', true)"


SETUP = [
    "create type e1 as enum ('x', 'y', 'z')", "create domain d1 as integer check (value > 0)", "create table t1 (id serial primary key, a int, b text, e e1)",
    "insert into t1 (a, b, e) values (1, 'x', 'y'), (null, 'long', 'z')", "create view v1 as select * from t1", "create sequence s1",
]
UNKNOWN = {"42883", "0A000", "42725", "42P13", "42704", "42809"}


def main():
    calls = [x for x in FUNCTIONS if not x[0].startswith(("pg_sleep", "pg_terminate"))]
    # Everything twice, then whatever comes.
    todo = [("call", x) for x in calls * 2] + [("operator", i) for i in range(len(OPERATORS))] * 2 + [("other", f) for f in (cast, windows, syntax, setting) for _ in range(1500)]
    R.shuffle(todo)
    once = len(todo)
    asked, answered, codes, internal = 0, set(), collections.Counter(), collections.Counter()
    server = Server(PROGRAM, PORT, 256, SETUP)
    c, end = None, time.time() + SECONDS
    try:
        while time.time() < end:
            kind, x = todo.pop() if todo else R.choice([("call", R.choice(calls)), ("operator", R.randrange(len(OPERATORS))), ("other", R.choice([cast, windows, syntax, setting]))])
            if kind == "call" and not todo and (key := " ".join(x[:4])) not in answered:
                continue
            text = call(x) if kind == "call" else operation(x) if kind == "operator" else x()
            asked += 1
            try:
                if c is None or asked % 300 == 0:
                    if c:
                        c.close()
                    c = Client(PORT)
                    c.log_in()
                    c.query("set statement_timeout = 3000")
                errors = c.query(text)
                if any(code == "25P02" for code, _ in errors):
                    c.query("rollback")
                    errors = c.query(text)
            except (Gone, OSError) as e:
                time.sleep(0.3)
                if not server.is_alive() or "time" in repr(e):
                    server.replace("the server ended" if not server.is_alive() else "no answer", f"  {text[:1000]}")
                c = None
                continue
            for code, said in errors:
                codes[code] += 1
                if code.startswith("XX"):
                    internal[f"{code} {said[:100]} <- {text[:200]}"] += 1
            if kind == "call" and not any(code in UNKNOWN for code, _ in errors):
                answered.add(" ".join(x[:4]))
    finally:
        server.end()
    print(f"{asked} questions, {'all of the catalog' if not todo else f'{once - len(todo)} of {once} for the whole catalog'}; {len(answered)} of {len(calls)} functions are there; {server.deaths} deaths")
    print("errors:", ", ".join(f"{code} {n}" for code, n in codes.most_common()))
    for what, n in internal.most_common(10):
        print(f"  {n} x {what}")
    if internal:
        print(f"{sum(internal.values())} internal errors, which nobody should ever get")
    if todo:
        print("there was too little time for the whole catalog")
    sys.exit(server.deaths > 0 or bool(todo) or bool(internal))


main()
