"""Compares pkg/types/jsonb with stock Postgres. Run it through scripts/json-diff.sh.

json_diff.py make SEED COUNT CASES    write random and edge-case questions
json_diff.py ask CASES ANSWERS        answer the questions in CASES with stock
json_diff.py compare CASES STOCK OURS report every difference
json_diff.py sample COUNT CASES STOCK OURS
                                      print at most COUNT questions of each sort with stock's answers, for the repo
"""
import random
import sys
from collections import Counter


def esc(s):
    if s is None:
        return "\\N"
    return s.replace("\\", "\\\\").replace("\t", "\\t").replace("\n", "\\n").replace("\r", "\\r")


def unesc(s):
    if s == "\\N":
        return None
    out, i = [], 0
    while i < len(s):
        if s[i] == "\\" and i + 1 < len(s):
            out.append({"t": "\t", "n": "\n", "r": "\r"}.get(s[i + 1], "\\"))
            i += 2
        else:
            out.append(s[i])
            i += 1
    return "".join(out)


# ---- questions ----

KEYS = ["a", "b", "c", "aa", "ab", "b", "z", "", "0", "1", "-1", "é", "日本", "a b", "key", "longer key", "a key of more than twenty-three bytes", "A", "\u007f", "😀"]
NUMBERS = """0 -0 1 -1 1.0 1.10 -1.50 0.0 0.00 -0.0 10 100 1e2 1E2 1e+2 1.0e2 1e-2 1.5e-3 123456789012 9223372036854775807 9223372036854775808 -9223372036854775807
-9223372036854775808 -9223372036854775809 576460752303423487 576460752303423488 -576460752303423488 -576460752303423489 922337203685477580.7 922337203685477580.8
0.9223372036854775807 0.9223372036854775808 1000000000000000000000 1e18 1e19 1e30 1e-30 12345678901234567890.123456789 0.1 0.10 0.01 1e-255 1e-256 1.0e-255 0e5 0e-5 0e1001
0.00000000000000000000000000001e30 127 128 -128 -129 32767 32768 255 256 65535 65536 1e300 1e131071 1e-16383 0.1e-16382 1000000000000000000000e-5 99999999999999999999e-1 1e0 1e00001""".split()
STRINGS = ["", "a", "b", "abc", "é", "日本語", "😀", "a\nb", "tab\t", "\"", "\\", "/", "\b\f\r", "\x01\x1f", "\x7f", "null", "1", "a string that is longer than others in here", "x" * 60, "é" * 30]


def string_text(r, s, wild=False):
    """The JSON text of a string, with each character escaped or not."""
    out = ['"']
    for c in s:
        n = ord(c)
        short = {'"': '\\"', "\\": "\\\\", "/": "\\/", "\b": "\\b", "\f": "\\f", "\n": "\\n", "\r": "\\r", "\t": "\\t"}.get(c)
        if n < 32 or c in '"\\':
            out.append(short if short and r.random() < 0.8 else "\\u%04x" % n)
        elif r.random() < 0.05:
            h = "%04X" if r.random() < 0.5 else "%04x"
            if n >= 0x10000:
                out.append("\\u" + h % (0xD800 + ((n - 0x10000) >> 10)) + "\\u" + h % (0xDC00 + ((n - 0x10000) & 0x3FF)))
            else:
                out.append(short or "\\u" + h % n)
        else:
            out.append(c)
    if wild and r.random() < 0.3:
        out.insert(r.randint(1, len(out)), r.choice(["\\u0000", "\\ud800", "\\udc00", "\\ud83d\\ude00", "\\ud83d\\ud83d", "\\ud83dx", "\\ud83d\\n", "\\ud83d\\u0041", "\\x", "\\é", "\\u12", "\\u12g4", "\\u12é",
                                                      "\\U0041", "\x01", "\n", "\t", "\\", "\\u", "\\ude00\\ud83d", "\\ud83d\x02", "\\ud83d\"", "\\ud83d\\"]))
    out.append('"')
    return "".join(out)


def blanks(r):
    return r.choice(["", "", "", "", "", " ", "\n", "\t", "\r", "  ", " \n "])


def number_text(r):
    k = r.random()
    if k < 0.5:
        return r.choice(NUMBERS)
    if k < 0.75:
        return str(r.randint(-300, 300))
    s = r.choice(["", "-"]) + r.choice(["0", str(r.randint(1, 10 ** r.randint(1, 25)))])
    if r.random() < 0.6:
        s += "." + "".join(r.choice("0011259") for _ in range(r.randint(1, r.choice([3, 25]))))
    if r.random() < 0.3:
        s += r.choice("eE") + r.choice(["", "-", "+"]) + str(r.randint(0, r.choice([5, 40, 300])))
    return s


def document(r, depth=3, wild=False):
    k = r.random()
    if depth == 0 or k < 0.35:
        k = r.random()
        if k < 0.25:
            return r.choice(["null", "true", "false", "null"])
        if k < 0.65:
            return number_text(r)
        return string_text(r, r.choice(STRINGS if r.random() < 0.8 else KEYS), wild)
    count = r.choice([0, 1, 1, 2, 2, 3, 3, 4, 5, r.randint(0, 20)])
    if depth == 3 and r.random() < 0.01:
        count = r.randint(100, 700)
    gap = lambda: blanks(r) if r.random() < 0.3 else ""
    if k < 0.65:
        return "[" + gap() + ",".join(gap() + document(r, depth - 1, wild) + gap() for _ in range(count)) + "]"
    names = KEYS if count < 50 else ["k%d" % r.randint(0, 900) for _ in range(count)]
    return "{" + gap() + ",".join(gap() + string_text(r, r.choice(names), wild) + gap() + ":" + gap() + document(r, depth - 1, wild) + gap() for _ in range(count)) + "}"


def spoiled(r, s):
    """The text with a few characters changed."""
    for _ in range(r.randint(1, 2)):
        i = r.randint(0, len(s))
        c = r.choice(list('[]{},:"\\ \n\t0123456789-+.eEtrufalsn_éx/\x01\x0b\x7f') + ["true", "nul", "1x", "é9", "--1", "01", "1.", ".5", "1e", "1e+", "'a'", "NaN", "/**/", "\u00a0", "😀"])
        s = r.choice([s[:i] + c + s[i:], s[:i] + s[i + 1:], s[:i] + c + s[i + 1:], s[:i]])
    return s


def outer(r, wild=False):
    return blanks(r) + document(r, wild=wild) + blanks(r)


def places(r, text):
    """Keys and numbers that often lead somewhere."""
    import json
    try:
        v = json.loads(text)
    except Exception:
        v = None
    out = []
    for _ in range(r.choice([0, 1, 1, 1, 2, 2, 3, 4])):
        if r.random() < 0.04:
            out.append(None)
            v = None
            continue
        if isinstance(v, dict) and v and r.random() < 0.9:
            k = r.choice(list(v))
            v = v[k]
            out.append(k)
        elif isinstance(v, list) and r.random() < 0.95:
            i = r.randint(-len(v) - 2, len(v) + 1) if r.random() < 0.4 or not v else r.randint(-len(v), len(v) - 1)
            v = v[i] if -len(v) <= i < len(v) else None
            out.append(str(i) if r.random() < 0.95 else r.choice([" %d", "%+d", "%d ", "0%d", "\t%d", "%d.0"]) % i)
        else:
            v = None
            out.append(r.choice(KEYS + ["2147483647", "2147483648", "-2147483648", "-2147483649", "99999999999999999999", "+", "-", " ", "1x", "x1"]))
    return out


def kin(r, text):
    """A document that is often a part of, equal to or close to another."""
    import json
    k = r.random()
    if k < 0.15:
        return outer(r)
    if k < 0.25:
        return document(r, 1)

    def part(v):
        if isinstance(v, dict):
            items = [(a, part(b)) for a, b in v.items() if r.random() < 0.7]
            r.shuffle(items)
            return "{" + ",".join(json.dumps(a, ensure_ascii=False) + ":" + b for a, b in items) + "}"
        if isinstance(v, list):
            if v and r.random() < 0.05:
                return part(r.choice(v))
            items = [part(b) for b in v if r.random() < 0.7]
            if k > 0.6:
                r.shuffle(items)
            if items and r.random() < 0.1:
                items.append(r.choice(items))
            return "[" + ", ".join(items) + "]"
        if isinstance(v, Raw):
            s = v.text
            if r.random() < 0.3 and len(s) < 30 and "e" not in s.lower():
                s += "0" if "." in s else ".0"
            return s
        if r.random() < 0.05:
            return document(r, 0)
        return json.dumps(v, ensure_ascii=False)
    class Raw:
        def __init__(self, text):
            self.text = text
    try:
        v = json.loads(text, parse_float=Raw, parse_int=Raw)
    except Exception:
        return text
    if k < 0.35:
        return text
    if k < 0.45 and isinstance(v, list) and v:
        v = r.choice(v)
    return part(v)


BAD = ["", " ", "\n", "[", "]", "{", "}", ",", ":", "[1,2", "[1,,2]", "[1 2]", "[,1]", "[1,]", "{,}", "{1:2}", "{\"a\"}", "{\"a\":}", "{\"a\":1,}", "{\"a\":1 \"b\":2}", "{\"a\" 1}", "{\"a\":1", "{\"a\"", "{\"a\":",
       "{\"a\":1,", "{\"a\":1,2}", "{a:1}", "1 2", "[] []", "{} x", "tru", "truex", "true1", "nulll", "falsefalse", "True", "NULL", "-", "-x", "+1", ".5", "5.", "5.x", "01", "-01", "00", "1e", "1e+", "1ex", "1.5.5", "0x10",
       "1_000", "NaN", "Infinity", "-Infinity", "'a'", "\"", "\"a", "\"\\", "\"\\u", "\"\\u1", "\"\\u12", "\"\\u123", "\"\\u1234", "\"\\ud83d", "\"\\ud83d\\", "\"\\ud83d\\u", "\"a\nb\"", "\"\t\"", "\"\x01", "\"\\a\"", "\"\\",
       "\"\\é\"", "é", "[é]", "[\"\\u00é0\"]", "\x01", "[1,\x02]", "//", "/", "#", "1/2", "\ufeff1", "\u00a01", "\x0b1", "\x0c1", "1\x0b", "[1e131072 x", "[1e131072 1", "[1e131072]", "{\"a\":1e131072}", "{\"a\":1e131072 b}",
       "1e-16384", "1e1073741824", "1e99999999999999999999", "0e1073741824", "0e200000", "0e-16384", "-1e131072", "[1,2]\n\n  x", "{\"a\":1,\n\"b\":2,\n\"c\" 3}", "[\n\"a\",\n\"b\"\n\"c\"]", "[1,2,3]]", "\"a\" \"b\"",
       "[" + "1," * 60 + "x]", "[" + "\"é\"," * 30 + "x]", "[\"" + "a" * 49 + "\\x\"]", "[\"" + "a" * 44 + "\\x\"]", "[\"" + "a" * 45 + "\\x\"]", "[\"" + "a" * 46 + "\\x\"]", "[\"" + "a" * 47 + "\\x\"]", "[\"" + "a" * 48 + "\\x\"]",
       "[\"" + "日" * 16 + "\\x\"]", "[\"" + "日" * 17 + "\\x\"]", "[\"aa" + "日" * 16 + "\\x\"]", "x\n1", "1\nx", "x\r1", "[1,\r2,\nx\n]", "x" * 200, "[" + " " * 100 + "x" + " " * 5 + "]", "[\"a\":1]", "{\"a\",1}", "{[]:1}",
       "{\"a\":1}}", "{\"a\":[}", "[{]", "[}", "{]", "[\"\\ud83d\\ude0\"]", "[\"\\ud83dabc\"]", "[\"\\ud83d\"]", "[\"\\ude00\"]", "[\"\\ud83d\\u0000\"]", "[\"\\u0000\", x]", "{\"\\u0000\":1}", "{\"a\":\"\\u0000\"}"]
GOOD = ["1", "\"a\"", "null", "true", "false", "[]", "{}", "[[]]", "[{}]", "{\"a\":{}}", "{\"a\":[]}", " [ ] ", " { } ", "[null]", "[1]", "[\"a\"]", "[[1]]", "[[[]]]", "{\"a\":null}", "{\"a\":1}", "{\"b\":1,\"a\":2}", "{\"aa\":1,\"b\":2}", "{\"a\":1,\"a\":2}",
        "{\"a\":1,\"b\":2,\"a\":{\"c\":3}}", "{\"b\":1,\"a\":[1,2],\"b\":[3],\"a\":4}", "[true,false]", "\"\"", "{\"\":1}", "[0]", "[1,2,3]", "[\"a\",\"b\"]"]
FUNCTIONS = ["each", "each_text", "object_keys", "array_elements", "array_elements_text"]


def make(seed, count):
    r = random.Random(seed)
    out = []

    def ask(*a):
        q = "\t".join([a[0]] + [esc(None if x is None else str(x)) for x in a[1:]])
        # Python lets zero characters and half a surrogate pair through where it takes documents apart.
        if not any(c == "\0" or "\ud800" <= c < "\ue000" for c in q):
            out.append(q)

    def about(d, clean):
        for f in FUNCTIONS:
            ask("rows", f, d)
            ask("json rows", f, d)
        for q in ("type", "length", "pretty", "json type", "json length"):
            ask(q, d)
        for q in ("strip", "json strip"):
            ask(q, d, "t")
            ask(q, d, "f")

    for d in BAD + GOOD + NUMBERS:
        ask("in", d)
        ask("json in", d)
    for d in ["", "01", "00", "02" + "31", "0131", "01ff", "0131" + "00", "0122" + "5c753030303022", "ff31", "015b", "0120"]:
        ask("bin", d)
    for d in ["", "31", "ff", "3100", "225c753030303022", "5b", "20"]:
        ask("json bin", d)
    for d in GOOD:
        about(d, True)
        for e in GOOD:
            for q in ("cmp", "contains", "concat"):
                ask(q, d, e)
        for p in ["a", "b", "", "0", "-1", "1"]:
            for q in ("without", "exists"):
                ask(q, d, p)
            for as_ in ("json", "text"):
                for prefix in ("", "json "):
                    ask(prefix + "get", "field", as_, d, p)
                    ask(prefix + "get", "either", as_, d, p)
                    if p and p not in "ab":
                        ask(prefix + "get", "element", as_, d, p)
        for path in ([], ["a"], ["0"], [None], ["a", "b"], ["a", "0"], ["a", None], ["5"], ["-5"], ["0", "x"], ["x", "y"]):
            for flag in "tf":
                ask("set", d, "[9]", flag, *path)
                ask("insert", d, "[9]", flag, *path)
            ask("without_path", d, *path)
            for as_ in ("json", "text"):
                ask("get", "either", as_, d, *path)
                ask("json get", "either", as_, d, *path)
        for i in ("0", "1", "-1", "-2", "5", "-5", "2147483647", "-2147483648"):
            ask("without_element", d, i)
    for _ in range(count):
        wild = r.random() < 0.05
        d = outer(r, wild)
        k = r.random()
        json = "json " if r.random() < 0.4 else ""
        if k < 0.12:
            ask(json + "in", d)
        elif k < 0.25:
            ask(json + "in", spoiled(r, d))
        elif k < 0.27:
            b = (d if r.random() < 0.7 else spoiled(r, d)).encode()
            if r.random() < 0.3:
                i = r.randint(0, len(b))
                b = b[:i] + bytes([r.choice([0, 0x80, 0xC3, 0xE2, 0xED, 0xF0, 0xFF])]) + b[i:]
            ask(json + "bin", ("" if json else "01" if r.random() < 0.95 else "02") + b.hex())
        elif k < 0.29:
            ask("pretty", d)
        elif k < 0.30:
            ask(json + r.choice(["type", "length"]), d)
        elif k < 0.45:
            as_ = r.choice(["json", "text"])
            kind = r.choice(["either", "either", "field", "element"])
            path = places(r, d)
            if kind == "element":
                path = [p for p in path if p is None or p.lstrip("-").isdigit() and p.isascii() and abs(int(p)) < 2 ** 31]
            if kind != "either":
                path = path[:1] if json else path
                if not path:
                    path = ["0"]
            ask(json + "get", kind, as_, d, *path)
        elif k < 0.53:
            ask("cmp", d, kin(r, d))
        elif k < 0.63:
            ask("contains", d, kin(r, d))
        elif k < 0.67:
            names = [p for p in (places(r, d) + [r.choice(KEYS)])]
            q = r.choice(["exists", "any", "all"])
            ask(q, d, *(names if q != "exists" else [names[-1]]))
        elif k < 0.71:
            ask("concat", d, kin(r, d))
        elif k < 0.75:
            names = places(r, d) + [r.choice(KEYS)]
            if r.random() < 0.5:
                ask("without", d, r.choice([n for n in names if n is not None]))
            else:
                ask("without_all", d, *names)
        elif k < 0.77:
            ask("without_element", d, r.randint(-6, 6))
        elif k < 0.81:
            ask("without_path", d, *places(r, d))
        elif k < 0.90:
            ask(r.choice(["set", "set", "insert"]), d, document(r, 1), r.choice("tf"), *places(r, d))
        elif k < 0.93:
            ask(json + "strip", d, r.choice("tf"))
        else:
            ask(json + "rows", r.choice(FUNCTIONS), d)
    return out


# ---- stock's answers ----

class Stock:
    def __init__(self):
        import psycopg
        self.pq = psycopg.pq
        self.conn = self.pq.PGconn.connect(b"host=127.0.0.1 user=postgres dbname=postgres client_encoding=UTF8")
        assert self.conn.status == self.pq.ConnStatus.OK, self.conn.error_message
        self.conn.notice_handler = None

    def run(self, sql, *params, oids=None, binary=False):
        given = [p if isinstance(p, bytes) or p is None else p.encode() for p in params]
        r = self.conn.exec_params(sql.encode(), given, oids or [25] * len(params), [1 if binary else 0] * len(params))
        if r.status == self.pq.ExecStatus.TUPLES_OK:
            cells = [r.get_value(y, x) for y in range(r.ntuples) for x in range(r.nfields)]
            return "\t".join(["ok"] + [esc(None if c is None else c.decode()) for c in cells])
        D = self.pq.DiagnosticField
        get = lambda f: (r.error_field(f) or b"").decode("utf8", "replace")
        if get(D.SQLSTATE) in ("42P01", "42601", "42883", "42725"):
            raise SystemExit("bad query %r: %s" % (sql, get(D.MESSAGE_PRIMARY)))
        context = get(D.CONTEXT)
        if binary:
            # A client's binary value is named in lines of its own.
            context = "\n".join(x for x in context.split("\n") if not x.startswith("unnamed portal parameter"))
        return "err\t" + "\t".join(esc(x) for x in (get(D.SQLSTATE), get(D.MESSAGE_PRIMARY), get(D.MESSAGE_DETAIL), get(D.MESSAGE_HINT), context))

    def answer(self, q):
        f = [unesc(x) for x in q.split("\t")]
        k, t = f[0], "jsonb"
        if k.startswith("json "):
            k, t = k[5:], "json"
        a = "$1::" + t
        array = lambda xs: "{" + ",".join("NULL" if x is None else '"' + x.replace("\\", "\\\\").replace('"', '\\"') + '"' for x in xs) + "}"
        if k == "in":
            return self.run("select (%s)::text" % a, f[1])
        if k == "bin":
            return self.run("select ($1)::text", bytes.fromhex(f[1]), oids=[3802 if t == "jsonb" else 114], binary=True)
        if k == "pretty":
            return self.run("select jsonb_pretty(%s)" % a, f[1])
        if k == "type":
            return self.run("select %s_typeof(%s)" % (t, a), f[1])
        if k == "length":
            return self.run("select %s_array_length(%s)" % (t, a), f[1])
        if k == "get":
            text = f[2] == "text"
            if f[1] == "either":
                return self.run("select (%s %s $2::text[])::text" % (a, "#>>" if text else "#>"), f[3], array(f[4:]))
            e, cast = a, "text" if f[1] == "field" else "int"
            for i in range(len(f) - 4):
                e = "(%s %s $%d::text::%s)" % (e, "->>" if text and i == len(f) - 5 else "->", i + 2, cast)
            return self.run("select %s::text" % e, *f[3:])
        if k == "cmp":
            return self.run("select case when a < b then -1 when a = b then 0 when a > b then 1 end from (select $1::jsonb, $2::jsonb) s(a, b)", f[1], f[2])
        yes = lambda sql, *p: self.run("select case when %s then 'true' else 'false' end" % sql, *p)
        if k == "contains":
            return yes("$1::jsonb @> $2::jsonb", f[1], f[2])
        if k == "exists":
            return yes("$1::jsonb ? $2::text", f[1], f[2])
        if k in ("any", "all"):
            return yes("$1::jsonb ?%s $2::text[]" % ("|" if k == "any" else "&"), f[1], array(f[2:]))
        if k == "concat":
            return self.run("select ($1::jsonb || $2::jsonb)::text", f[1], f[2])
        if k == "without":
            return self.run("select ($1::jsonb - $2::text)::text", f[1], f[2])
        if k == "without_all":
            return self.run("select ($1::jsonb - $2::text[])::text", f[1], array(f[2:]))
        if k == "without_element":
            return self.run("select ($1::jsonb - $2::text::int)::text", f[1], f[2])
        if k == "without_path":
            return self.run("select ($1::jsonb #- $2::text[])::text", f[1], array(f[2:]))
        if k in ("set", "insert"):
            return self.run("select jsonb_%s($1::jsonb, $4::text[], $2::jsonb, $3::text::bool)::text" % k, f[1], f[2], f[3], array(f[4:]))
        if k == "strip":
            return self.run("select %s_strip_nulls(%s, $2::text::bool)::text" % (t, a), f[1], f[2])
        if k == "rows":
            return self.run("select * from %s_%s(%s)" % (t, f[1], a), f[2])
        raise SystemExit("bad question " + q)


def read(path):
    with open(path, encoding="utf8", newline="\n") as f:
        return f.read().split("\n")[:-1]


def write(path, lines):
    with open(path, "w", encoding="utf8", newline="\n") as f:
        f.writelines(line + "\n" for line in lines)


def compare(cases, stock, ours):
    assert len(cases) == len(stock) == len(ours), (len(cases), len(stock), len(ours))
    asked, failed, bad = Counter(), Counter(), []
    for q, s, o in zip(cases, stock, ours):
        name = q.split("\t")[0]
        asked[name] += 1
        if s.startswith("err"):
            failed[s.split("\t")[1]] += 1
        if s != o:
            bad.append("%s\n  stock %s\n  ours  %s" % (q[:500], s[:400], o[:400]))
    for b in bad[:40]:
        print(b)
    print("compared %d: %s" % (len(cases), ", ".join("%s %d" % x for x in sorted(asked.items()))))
    print("errors among them: %s" % ", ".join("%s %d" % x for x in sorted(failed.items())))
    print("differences: %d" % len(bad))
    return len(bad)


def sample(count, cases, stock, ours):
    taken, seen = Counter(), set()
    sys.stdout.reconfigure(encoding="utf8", newline="\n")
    # In random order: the edge cases of one sort all begin with the same document.
    order = list(zip(cases, stock, ours))
    random.Random(1).shuffle(order)
    for q, s, o in order:
        a = s.split("\t")
        sort = (q.split("\t")[0], a[1] if a[0] == "err" else "")
        if s != o or len(q) + len(s) > 300 or taken[sort] >= count or q in seen:
            continue
        seen.add(q)
        taken[sort] += 1
        sys.stdout.write(q + "\n" + s + "\n")


def main():
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "make":
        write(args[2], make(int(args[0]), int(args[1])))
    elif cmd == "ask":
        stock = Stock()
        write(args[1], [stock.answer(c) for c in read(args[0])])
    elif cmd == "compare":
        sys.exit(1 if compare(*map(read, args)) else 0)
    elif cmd == "sample":
        sample(int(args[0]), *map(read, args[1:]))


if __name__ == "__main__":
    main()
