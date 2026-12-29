"""Asks two servers the same COPYs and reports every difference.

    copy_diff.py cases FILE PORT_A PORT_B
    copy_diff.py random SEED COUNT PORT_A PORT_B

A is stock Postgres 19. `docs/server.md` says why the differences that `allowed` lets through are there."""
import ast
import random
import re
import socket
import struct
import sys
from collections import Counter

SKIPPED = b"FLRSV"


def z(text):
    return text.encode() + b"\0"


def message(kind, body=b""):
    return kind.encode() + struct.pack("!i", len(body) + 4) + body


class Side:
    def __init__(self, port):
        self.sock = socket.create_connection(("127.0.0.1", port))
        self.sock.settimeout(30)
        self.file = self.sock.makefile("rb")
        settings = {"user": "postgres", "database": "postgres", "timezone": "UTC"}
        body = struct.pack("!i", 196608) + b"".join(z(k) + z(v) for k, v in settings.items()) + b"\0"
        self.sock.sendall(struct.pack("!i", len(body) + 4) + body)
        while self.read()[0] != "Z":
            pass

    def read(self):
        kind = self.file.read(1).decode()
        if not kind:
            raise EOFError("the server hung up")
        return kind, self.file.read(struct.unpack("!i", self.file.read(4))[0] - 4)

    def ask(self, sql, pieces, end, extended, eager, most=0):
        """Runs one query, and says all that was answered. `pieces` are sent once data is asked for, or at once."""
        if extended:
            sent = message("P", b"\0" + z(sql) + b"\0\0") + message("B", b"\0\0\0\0\0\0\0\0") + message("D", b"P\0") + message("E", struct.pack("!bi", 0, most))
        else:
            sent = message("Q", z(sql))
        data = b"".join(message("d", p) for p in pieces) + end
        if extended:
            data += message("S")
        self.sock.sendall(sent + (data if eager else message("H") if extended else b""))
        said = []
        has_sent = eager
        while True:
            kind, body = self.read()
            if kind == "Z":
                return said + ["Z " + body.decode()]
            if kind in "EN":
                fields = [x.decode("utf8", "replace") for x in body.split(b"\0") if x and x[:1] not in SKIPPED]
                said.append(kind + " " + " | ".join(fields))
            elif kind in "12nTtI":
                pass
            else:
                said.append(kind + " %r" % body)
            if not has_sent and (kind == "G" or extended and kind in "EC"):
                self.sock.sendall(data)
                has_sent = True


DONE = message("c")


def plain(line):
    """Without what differs by nature: the time in a row, and the order of rows."""
    return re.sub(r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d(\.\d+)?(\+00)?", "<time>", line)


def sorted_rows(said):
    """With the rows in one order: nobody asked for any, and ours come by primary key."""
    starts = [x for x in said if x.startswith("d ")]
    header = "d b'PGCOPY\\n\\xff\\r\\n" + "\\x00" * 9
    rows = sorted("d b'" + x[len(header):] if x.startswith(header) else x.replace("d b' {", "d b'{").replace("d b',{", "d b'{") for x in starts)
    return [x for x in said if not x.startswith("d ")] + rows


def allowed(sql, a, b):
    """Why it's all right that they differ, or None."""
    a, b = [plain(x) for x in a], [plain(x) for x in b]
    if a == b:
        return "equal"
    if sorted_rows(a) == sorted_rows(b):
        return "equal but for the order of rows"
    for x in b:
        if x.startswith("E") and "not supported yet" in x:
            return x.partition("not supported yet: ")[2].split(" | ")[0] or x[2:90]
        if x.startswith("E C0A000") and "can't be" in x and x.split(" yet")[0] != x and sql.lower().startswith(("set ", "begin")):
            return "a setting's value that's refused"
    ea, eb = ([x for x in side if x[0] == "E"] for side in (a, b))
    if not eb:
        return None
    if "C42501" in eb[0]:
        return "files and programs on the server"
    if not ea:
        return None
    # Stock adds up to 1000 rows at once, so it may read on to a mistake behind a key that's taken.
    if "C23505" in eb[0] and "C23505" not in ea[0]:
        return "a taken key is told before what's wrong further on"
    if "C53200" in eb[0] and ("unexpected EOF in COPY data" in ea[0] or "C54000" in ea[0]):
        return "a value that says it's bigger than any may be"
    # Stock often reads on before it looks at a line, and then tells of what's wrong there first.
    if "C57014" in ea[0] or "C22021" in ea[0] and "C22021" not in eb[0] and "C57014" not in eb[0]:
        return "the first of two mistakes is told"
    # We look at a row once it's all there. In binary a damaged length can claim that there's more.
    if "C57014" in eb[0] and "format binary" in sql:
        return "a damaged row isn't complete when the client gives up"
    # Its FREEZE is checked once a binary header is read.
    if "C55000" in eb[0] and "C22P04" in ea[0] and "COPY file" in ea[0]:
        return "the first of two mistakes is told"
    if "Mdivision by zero" in ea[0] and "Mdivision by zero" in eb[0]:
        return "a default that can't be worked out"
    return None


def compare(sides, sql, pieces, end=DONE, extended=False, eager=False, counts=None, most=0):
    got = []
    for name, s in zip(("stock", "ours"), sides):
        try:
            got.append(s.ask(sql, pieces, end, extended, eager, most))
        except (TimeoutError, EOFError, ConnectionError) as e:
            sys.exit("%s: no answer from %s (%r). Nothing after it was compared" % (sql, name, e))
    why = allowed(sql, *got)
    counts[why if why else "DIFFERENT"] += 1
    if not why:
        how = "extended" if extended else "simple"
        print("%s\n  %s, %s, ends %r" % (sql, how, [bytes(p) for p in pieces], end[:1]))
        for name, x in zip(("stock", "ours"), got):
            print("  %-6s%s" % (name, "\n        ".join(x)))
        print()
    return why and got[0][-1] == got[1][-1]


def cut(r, data):
    """In pieces of any size."""
    if not data or r.random() < 0.3:
        return [data]
    out, at, most = [], 0, r.choice([1, 5, 40, 5000])
    while at < len(data):
        n = r.randint(0 if r.random() < 0.05 else 1, most)
        out.append(data[at:at + n])
        at += n
    return out


def run_cases(path, sides, counts):
    for line in open(path, encoding="utf8"):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        sql, _, data = line.partition(" <<< ")
        data = ast.literal_eval(data) if data else b""
        compare(sides, sql, [data], counts=counts)


TYPES = {
    "int": ["1", "-5", "2147483647", "x", " 7 ", "", "99999999999"], "bigint": ["0", "-9223372036854775808", "1e3"], "smallint": ["3", "40000"],
    "text": ["a", "", "b c", "\\N", "\\.", "x,y", "say \"hi\"", "tab\there", "line\nbreak", "cr\rhere", "é😀", "back\\slash", "|", "NULL", "'"],
    "varchar(4)": ["ab", "abcd", "abcde", "ab     ", "é,é"], "char(4)": ["ab", "abcd", "abcde", "ab     ", "é,é", "", " x"], "bpchar": ["a", "a  ", "", " "], "char": ["x", "", "xy", "x  "],
    "numeric(6,2)": ["1.5", "1234.567", "99999", "NaN", "-0.005", "x"],
    "numeric": ["1e10", "Infinity", "0.000100"], "float8": ["1.5", "1e300", "-0", "NaN", "Infinity", "1e999"],
    "boolean": ["t", "f", "true", "no", "1", "maybe"], "timestamp": ["2026-01-02 03:04:05.678", "infinity", "0044-03-15 BC", "2026-13-01"],
    "timestamptz": ["2026-01-02 03:04:05+05", "epoch", "now-ish"], "uuid": ["a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11", "nope"],
    "int[]": ["{}", "{1,NULL}", "{{1,2},{3,4}}", "[0:1]={5,6}", "{1,x}", "{1", "7"], "text[]": ["{}", "{a,\"b,c\"}", "{NULL,\"NULL\",\"\"}", "{\"say \\\"hi\\\"\",\"\\\\\"}", "{é,\"tab\there\"}", "{a"],
}


def quoted(text):
    return "'" + text.replace("'", "''") + "'" if "\\" not in text else "E'" + text.replace("\\", "\\\\").replace("'", "''") + "'"


class Table:
    def __init__(self, r):
        self.columns = []
        for name in r.sample(["a", "b", "c d", "e", "F"], r.randint(1, 5)):
            kind = r.choice(list(TYPES))
            rule = r.choice(["", "", "", " not null", " default null"])
            if kind == "int" and r.random() < 0.5:
                rule = r.choice([" default 5", " check (\"%s\" > 0)" % name, " not null default 7", " unique", " primary key" if not any("primary" in x[2] for x in self.columns) else ""])
            self.columns.append((name, kind, rule))

    def make(self):
        return "create table r (%s)" % ", ".join('"%s" %s%s' % x for x in self.columns)


def some_options(r, table, into):
    """Options as they'd be written, and what the data should look like."""
    look = {"csv": False, "binary": False, "delimiter": "\t", "null": "\\N", "quote": '"', "escape": '"', "header": 0, "default": None}
    out = []
    kind = r.choice(["text", "text", "csv", "csv", "csv", "binary"] + ([] if into else ["json"]))
    if kind != "text" or r.random() < 0.2:
        out.append("format " + kind)
    if kind == "csv":
        look.update(csv=True, delimiter=",", null="")
    look["binary"] = kind == "binary"
    if kind in ("text", "csv") or r.random() < 0.05:
        if r.random() < 0.25:
            look["delimiter"] = r.choice(["|", ";", ",", "\x01", "x", " "])
            out.append("delimiter E'%s'" % look["delimiter"].replace("\x01", "\\x01"))
        if r.random() < 0.25:
            look["null"] = r.choice(["", "NULL", "x", "\\N", "n,l"])
            out.append("null " + quoted(look["null"]))
        if r.random() < 0.25:
            look["header"] = r.choice([1, 1, 2, "match"]) if into else 1
            out.append("header %s" % ("" if look["header"] == 1 else look["header"]))
        if into and r.random() < 0.15:
            look["default"] = r.choice(["D", "\\D"])
            out.append("default " + quoted(look["default"]))
    names = [x[0] for x in table.columns]
    some = lambda: r.choice(["*", "(%s)" % ", ".join('"%s"' % x for x in r.sample(names, r.randint(1, len(names))))])
    if kind == "csv":
        if r.random() < 0.2:
            look["quote"] = look["escape"] = r.choice(["'", '"', "q"])
            out.append("quote " + quoted(look["quote"]))
        if r.random() < 0.2:
            look["escape"] = r.choice(["\\", '"', "e"])
            out.append("escape " + quoted(look["escape"]))
        if into and r.random() < 0.2:
            out.append("force_not_null " + some())
        if into and r.random() < 0.2:
            out.append("force_null " + some())
        if not into and r.random() < 0.2:
            out.append("force_quote " + some())
    if kind == "json" and r.random() < 0.5:
        out.append("force_array")
    if into and r.random() < 0.3 and kind != "binary":
        how = r.choice(["ignore", "ignore", "set_null", "stop"])
        out.append("on_error " + how)
        if r.random() < 0.4:
            out.append("log_verbosity " + r.choice(["verbose", "silent", "default"]))
        if how == "ignore" and r.random() < 0.3:
            out.append("reject_limit %d" % r.randint(1, 3))
    if r.random() < 0.03:
        out.append(r.choice(["freeze", "nope", "encoding 'utf8'", "header", "on_error stop", "force_quote *"]))
    r.shuffle(out)
    return (" (%s)" % ", ".join(out) if out else ""), look


def written(r, value, look):
    if value is None:
        return look["null"]
    if value == "DEFAULT":
        return look["default"]
    if look["csv"]:
        q, e = look["quote"], look["escape"]
        if r.random() < 0.2 or any(c in value for c in (look["delimiter"], q, "\n", "\r")) or value == look["null"]:
            return q + "".join(e + c if c in (q, e) else c for c in value) + q
        return value
    for plain_text, letter in (("\\", "\\\\"), ("\n", "\\n"), ("\r", "\\r"), ("\t", "\\t"), (look["delimiter"], "\\" + look["delimiter"])):
        if not (plain_text == "\t" == look["delimiter"] and letter != "\\t"):
            value = value.replace(plain_text, letter)
    return value


def some_data(r, columns, look):
    if look["binary"]:
        return b"PGCOPY\n\xff\r\n\0" + struct.pack("!ii", 0, 0) + b"".join(some_binary(r, columns) for _ in range(r.randint(0, 4))) + b"\xff\xff"
    end = r.choice(["\n", "\n", "\n", "\r\n", "\r"])
    lines = []
    names = [x[0] for x in columns]
    if look["header"]:
        for _ in range(1 if look["header"] == "match" else look["header"]):
            lines.append(look["delimiter"].join(written(r, n, look) for n in names))
    for _ in range(r.choice([0, 1, 2, 3, 5, 12])):
        row = []
        for _, kind, rule in columns:
            x = r.random()
            values = TYPES[kind]
            if x < 0.1:
                row.append(None)
            elif x < 0.15 and look["default"]:
                row.append("DEFAULT")
            elif kind == "int" and ("key" in rule or "unique" in rule):
                row.append(str(r.randint(1, 30)))
            else:
                # Mostly those that are fine.
                row.append(values[0] if r.random() < 0.5 else r.choice(values))
        lines.append(look["delimiter"].join(written(r, v, look) for v in row))
    if r.random() < 0.05:
        lines.append(r.choice(["\\.", "", "\\.\n1"]))
    text = end.join(lines)
    return (text + (end if lines and r.random() < 0.85 else "")).encode()


def some_binary(r, columns):
    out = struct.pack("!h", len(columns))
    for _, kind, _ in columns:
        value = {
            "int": struct.pack("!i", r.randint(1, 50)), "bigint": struct.pack("!q", r.randint(-9, 9)), "smallint": struct.pack("!h", 3), "text": "aé\n".encode(),
            "varchar(4)": b"abcd" if r.random() < 0.8 else b"abcde", "char(4)": r.choice([b"ab", b"abcd", b"ab     ", b"abcde"]), "bpchar": b"a  ", "char": r.choice([b"x", b"", b"xy"]), "numeric": struct.pack("!hhhhh", 1, 0, 0, 1, 5), "numeric(6,2)": struct.pack("!hhhhhh", 2, 0, 0x4000, 3, 5, 1239),
            "float8": struct.pack("!d", 1.25), "boolean": b"\x01", "timestamp": struct.pack("!q", 5), "timestamptz": struct.pack("!q", -5), "uuid": bytes(range(16)),
            "int[]": struct.pack("!iiiiiii", 1, 0, 23, 1, 1, 4, 7), "text[]": struct.pack("!iiiiiii", 1, 1, 25, 2, 1, -1, 2) + b"ab",
        }[kind]
        out += b"\xff\xff\xff\xff" if r.random() < 0.1 else struct.pack("!i", len(value)) + value
    return out


def damaged(r, data):
    for _ in range(r.randint(1, 3)):
        at = r.randint(0, len(data))
        piece = r.choice([b"\n", b"\r", b"\r\n", b"\\.", b"\\", b'"', b"\xff", b"\0", b"\xc3", b",", b"\t", b"a", b"\\.\n", b"\xff\xff", b"\\x41", b"\\777", b"\\N"])
        data = data[:at] + piece + data[at + r.randint(0, 2):]
    return data


def run_random(seed, count, sides, counts):
    for n in range(count):
        r = random.Random(seed * 1_000_003 + n)
        t = Table(r)
        ok = compare(sides, "drop table if exists r", [], counts=counts) and compare(sides, t.make(), [], counts=counts)
        if not ok:
            continue
        in_block = r.random() < 0.3
        if in_block:
            compare(sides, "begin", [], counts=counts)
        for _ in range(r.randint(1, 5)):
            extended, eager = r.random() < 0.3, r.random() < 0.3
            columns = list(t.columns)
            listed = ""
            if r.random() < 0.4:
                columns = r.sample(columns, r.randint(1, len(columns)))
                listed = " (%s)" % ", ".join('"%s"' % x[0] for x in columns)
            if in_block and r.random() < 0.15:
                compare(sides, r.choice(["truncate r", "savepoint s", "rollback to s", "release s"]), [], counts=counts)
            if r.random() < 0.7:
                options, look = some_options(r, t, True)
                if in_block and r.random() < 0.2:
                    options = options[:-1] + ", freeze)" if options else " (freeze)"
                data = some_data(r, columns, look)
                if r.random() < 0.25:
                    data = damaged(r, data)
                filter_ = ""
                if r.random() < 0.2:
                    name, kind, _ = r.choice(t.columns)
                    filter_ = " where " + r.choice(['"%s" is not null', '"%s" is null', '"%s" = \'1\'', 'r."%s" > \'1\'', '"%s"']) % name
                end = message("f", b"changed my mind\0") if r.random() < 0.05 else DONE
                compare(sides, "copy r%s from stdin%s%s" % (listed, options, filter_), cut(r, data), end, extended, eager, counts, r.choice([0, 0, 1]))
            else:
                options, _ = some_options(r, t, False)
                what = "r" + listed
                if r.random() < 0.3:
                    what = r.choice(["(select * from r)", "(select 1 as x, null as y, 'q' as z)", "(values (1, 'a'), (2, null))", "(delete from r returning *)", "(select count(*) from r)", "(select 1 / 0)"])
                compare(sides, "copy %s to stdout%s" % (what, options), [], b"", extended, False, counts, r.choice([0, 0, 1, 2]))
        if in_block:
            compare(sides, r.choice(["commit", "commit", "rollback"]), [], counts=counts)
        compare(sides, "copy r to stdout", [], counts=counts)


def main():
    what, first, *rest = sys.argv[1:]
    sides = [Side(int(p)) for p in rest[-2:]]
    counts = Counter()
    if what == "cases":
        run_cases(first, sides, counts)
    else:
        run_random(int(first), int(rest[0]), sides, counts)
    print("%d statements, %d differ" % (sum(counts.values()), counts["DIFFERENT"]), dict(counts))
    sys.exit(1 if counts["DIFFERENT"] else 0)


if __name__ == "__main__":
    main()
