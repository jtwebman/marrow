"""Sends stock Postgres and `marrow serve` the same random pipelines of prepared queries, message by message, and reports
every difference in what they say. Run it through scripts/serve-diff.sh.

pipeline_diff.py SEED COUNT STOCK_PORT OURS_PORT
"""
import random
import re
import socket
import struct
import sys
import time
from collections import Counter

INT2, INT4, INT8, FLOAT8, NUMERIC, TEXT, VARCHAR, BPCHAR, BOOL, TS, TSTZ, UUID = 21, 23, 20, 701, 1700, 25, 1043, 1042, 16, 1114, 1184, 2950


def message(kind, body=b""):
    return kind.encode() + struct.pack("!i", len(body) + 4) + body


def z(text):
    return text.encode() + b"\0"


def codes(all):
    return struct.pack("!h", len(all)) + b"".join(struct.pack("!h", x) for x in all)


def parse(name, text, types=()):
    return message("P", z(name) + z(text) + struct.pack("!h", len(types)) + b"".join(struct.pack("!I", t) for t in types))


def bind(portal, name, values=(), formats=(), wanted=()):
    body = z(portal) + z(name) + codes(formats) + struct.pack("!h", len(values))
    for v in values:
        body += struct.pack("!i", -1) if v is None else struct.pack("!i", len(v)) + v
    return message("B", body + codes(wanted))


def query(text):
    return message("Q", z(text))


SYNC = message("S")
CREATE = "create table t (a int primary key, b int8, c text, d numeric(8,2), e timestamptz, f bool, g uuid, h varchar(5), i float8, j int2, k timestamp, l char(6))"
FILL = "insert into t values " + ", ".join(
    "(%d, %s, %s, %s, '2026-01-0%d 03:04:05.6+00', %s, 'a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a%02d', 'v%d', %s, %d, '2025-12-0%d 01:02:03', 'l%d')"
    % (i, "null" if i == 3 else i * 10, "null" if i == 4 else "'text %d'" % i, i * 1.25, i, "true" if i % 2 else "false", i, i, i / 3, -i, i, i)
    for i in range(1, 8))

# A text, the types that its parameters turn out to have, and whether they can be given as others.
POOL = [
    ("select * from t order by a", []),
    ("select a, c from t where a = $1", [INT4]),
    ("select a, b from t where a > $1 order by a limit $2", [INT4, INT8]),
    ("select a from t where a > $1 and b < $2 or c = $3 order by a desc", [INT4, INT8, TEXT]),
    ("select $1::int4 + $2::int4 as x, $3::text", [INT4, INT4, TEXT]),
    ("select $1::numeric, $2::timestamptz, $3::uuid, $4::bool, $5::float8, $6::int2, $7::timestamp, $8::varchar, $9::int8, $10::bpchar", [NUMERIC, TSTZ, UUID, BOOL, FLOAT8, INT2, TS, VARCHAR, INT8, BPCHAR]),
    ("select count(*), sum(b), max(c) from t", []),
    ("select (a), a::int4, a::int8, c::text as q, h::varchar(5), h::varchar(4), h::varchar, h::text, l::char(6), l::bpchar, d::numeric, x.b, coalesce(c), -a from t x where a < 3 order by a", []),
    ("update t set b = b where a = $1 returning a, old.b, new.c, b + 1, t.*", [INT4]),
    ("insert into t (a) values ($1) returning *, a as again, old.a", [INT4]),
    ("select 100 / a from t where a >= $1 order by a", [INT4]),
    ("select 1 / (a - 5) from t order by a", []),
    ("select a, h || $1 from t where f = $2 order by a", [TEXT, BOOL]),
    ("insert into t (a, c) values ($1, $2)", [INT4, TEXT]),
    ("insert into t (a, b, d) values ($1, $2, $3) returning a, b, d, c", [INT4, INT8, NUMERIC]),
    ("select a, l, l || '|' from t where l = $1", [BPCHAR]),
    ("select a from t where l > $1 and l like $2 order by l", [BPCHAR, TEXT]),
    ("insert into t (a, l) values ($1, $2) returning l", [INT4, BPCHAR]),
    ("insert into t (a, h, e) values ($1, $2, $3)", [INT4, VARCHAR, TSTZ]),
    ("insert into t (a, b) select a + $1, b from t where a < $2 returning a", [INT4, INT4]),
    ("update t set b = b + $1 where a = $2", [INT8, INT4]),
    ("update t set c = $1, i = $2 where a >= $3 returning a, c, i, old.c", [TEXT, FLOAT8, INT4]),
    ("delete from t where a = $1 returning *", [INT4]),
    ("delete from t where a > $1", [INT4]),
    ("begin", []), ("begin", []), ("begin", []), ("commit", []), ("rollback", []), ("savepoint x", []), ("savepoint y", []), ("rollback to x", []), ("rollback to y", []), ("release x", []),
    ("deallocate s1", []), ("deallocate prepare s2", []), ("deallocate all", []), ("discard all", []),
    ("prepare s1 as select a, c from t where a = $1", []), ("prepare s2 (int) as update t set b = b + $1 where a < 4 returning a, b", []), ("prepare s3 as select * from t order by a", []), ("execute s1(2)", []), ("execute s1('4')", []), ("execute s1", []), ("execute s2(1)", []), ("execute s2(3, 4)", []), ("execute s3", []), ("execute s3; execute s1(1); select 5", []),
    ("select name, from_sql, parameter_types, result_types from pg_prepared_statements order by name", []),
    ("declare p1 cursor for select * from t order by a", []), ("declare p1 scroll cursor for select a, b, e from t where a > $1 order by a", [INT4]), ("declare p2 binary no scroll cursor with hold for select a, b, c, i from t order by a", []), ("declare p2 cursor for select 1 / (a - 3) from t order by a", []),
    ("fetch p1", []), ("fetch 2 p1", []), ("fetch all p2", []), ("fetch 3 p2", []), ("move 2 p1", []), ("fetch backward 2 p1", []), ("close p1", []), ("close p2", []), ("close all", []), ("select name, is_holdable, is_binary from pg_cursors order by name", []),
    ("begin isolation level repeatable read", []), ("begin read only", []), ("set transaction read only", []),
    ("", []), ("-- nothing", []), ("select 1; select 2", []), ("selec", []), ("select nope from t", []), ("select * from nope", []), ("select $2::int4", []), ("select $1", [TEXT]),
    ("vacuum t", []), ("vacuum analyze", []), ("analyze t (a)", []), ("truncate t", []), ("drop table t", []), (CREATE, []), ("create table u (a int primary key, b text)", []), ("insert into u values (1, 'one') on conflict do nothing", []), ("drop table if exists u", []), ("select * from u", []), ("create table if not exists t (a int)", []),
]
# Cursors and prepared statements whose names are used again for other columns, and what was prepared to read them.
LOOKALIKES = [(x, []) for x in [
    "declare p1 cursor for select 7", "declare p1 cursor for select a, b, c, d from t order by a", "declare p1 cursor for select c from t order by a", "declare p2 binary cursor for select a, a::int8 from t order by a", "declare p2 cursor for select i8 from (values (1::int8), (2)) v (i8)",
    "prepare s1 as select 7", "prepare s1 as select a, b, c, d from t order by a", "prepare s2 as select c from t order by a", "prepare s2 as select a::int8 from t order by a",
    "close p1", "close p1", "close p2", "close all", "deallocate s1", "deallocate s2", "fetch p1", "fetch 2 p1", "fetch all p1", "fetch 3 p2", "move 1 p1", "move p2", "fetch 0 p1", "execute s1", "execute s2", "begin", "rollback", "commit"]]
POOL += LOOKALIKES
NAMES = ["", "", "", "s1", "s2", "s3"]
PORTALS = ["", "", "", "p1", "p2"]


def value(r, of, binary):
    """The bytes of a value, now and then of a wrong one."""
    if r.random() < 0.06:
        return None
    if r.random() < 0.05:
        return r.choice([b"", b"abc", b"\0", b"\xff\xfe", b"\x01\x02\x03\x04\x05", b"99999999999999999999", b" 7 ", b"now"])
    n = r.choice([0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 20, r.randint(-40000, 40000)])
    if of in (INT2, INT4, INT8):
        if of == INT2:
            n = max(-32768, min(32767, n))
        return struct.pack({INT2: "!h", INT4: "!i", INT8: "!q"}[of], n) if binary else str(n).encode()
    if of == FLOAT8:
        x = r.choice([n / 7, float(n), float("inf"), float("nan"), -0.0])
        return struct.pack("!d", x) if binary else repr(x).encode()
    if of == BOOL:
        return bytes([n % 2]) if binary else r.choice([b"t", b"false", b"on", b"0"])
    if of in (TEXT, VARCHAR):
        return r.choice(["", "x", "text 2", "v%d" % n, "caf\u00e9"]).encode()
    if of == BPCHAR:
        return r.choice(["", "x ", "l%d" % n, "l%d    " % n, "l2", "caf\u00e9    ", "l1234567", "123456  "]).encode()
    if of in (TS, TSTZ):
        return struct.pack("!q", n * 1000003) if binary else ("2026-02-%02d 10:00:00" % (abs(n) % 28 + 1)).encode()
    if of == UUID:
        return bytes(abs(n) % 256 for _ in range(16)) if binary else ("%032x" % abs(n)).encode()
    if of == NUMERIC:
        # Digits in groups of four, which group is first, the sign, and how many digits to show.
        return struct.pack("!hhHhh", 1, 0, 0x4000 if n < 0 else 0, 0, abs(n) % 10000) if binary else ("%d.%d" % (n, abs(n) % 100)).encode()


def batch(r, known, pool):
    """Messages up to a Sync or a simple query. `known` holds what's prepared, as far as that can be told from here."""
    out, show = [], []
    for _ in range(r.randint(1, 9)):
        k = r.random()
        name, portal = r.choice(NAMES), r.choice(PORTALS)
        if k < 0.4 or not known:
            text, types = r.choice(pool)
            given = [r.choice([0, 0, t, 705]) for t in types][: r.randint(0, len(types))]
            if r.random() < 0.02:
                given = [r.choice([INT8, TEXT, 600, 99999])]
            out.append(parse(name, text, given))
            show.append("Parse %r %r %s" % (name, text, given))
            known[name] = types
            if r.random() < 0.5:
                out.append(message("D", b"S" + z(name)))
                show.append("Describe statement %r" % name)
            if r.random() < 0.15:
                continue
        elif k < 0.5:
            what = r.choice("SP")
            n = name if what == "S" else portal
            out.append(message("C", what.encode() + z(n)))
            show.append("Close %s %r" % (what, n))
            continue
        elif k < 0.58:
            what = r.choice("SP")
            n = name if what == "S" else portal
            out.append(message("D", what.encode() + z(n)))
            show.append("Describe %s %r" % (what, n))
            continue
        elif k < 0.75:
            most = r.choice([0, 1, 2, 3])
            out.append(message("E", z(portal) + struct.pack("!i", most)))
            show.append("Execute %r %d" % (portal, most))
            continue
        elif name not in known:
            name = r.choice(list(known))
        types = known.get(name, [])
        how = r.choice([[], [0], [1], [r.randint(0, 1) for _ in types]])
        if len(how) > 1 and len(how) != len(types):
            how = []
        binary = [bool(how and (how[0] if len(how) == 1 else how[i])) for i in range(len(types))]
        values = [value(r, t, b) for t, b in zip(types, binary)]
        if r.random() < 0.02:
            values.append(b"1")
        wanted = r.choice([[], [], [0], [1], [1], [0, 1], [7] if r.random() < 0.1 else []])
        out.append(bind(portal, name, values, how, wanted))
        show.append("Bind %r %r %s %s %s" % (portal, name, values, how, wanted))
        if r.random() < 0.3:
            out.append(message("D", b"P" + z(portal)))
            show.append("Describe portal %r" % portal)
        if r.random() < 0.85:
            most = r.choice([0, 0, 0, 1, 2, 3, 100])
            out.append(message("E", z(portal) + struct.pack("!i", most)))
            show.append("Execute %r %d" % (portal, most))
    if r.random() < 0.15:
        text = r.choice([x for x, types in POOL if not types])
        # After a mistake it would be skipped without the Sync, and nobody could tell how many answers there will be.
        out += [SYNC, query(text)]
        show.append("Sync, Query %r" % text)
    out.append(SYNC)
    show.append("Sync")
    return out, show


class Side:
    def __init__(self, port):
        self.sock = socket.create_connection(("127.0.0.1", port))
        self.sock.settimeout(20)
        self.file = self.sock.makefile("rb")
        body = struct.pack("!i", 196608) + z("user") + z("postgres") + z("database") + z("postgres") + z("timezone") + z("UTC") + b"\0"
        self.sock.sendall(struct.pack("!i", len(body) + 4) + body)
        while self.read()[0] != "Z":
            pass

    def read(self):
        kind = self.file.read(1).decode()
        if not kind:
            raise EOFError("it hung up")
        return kind, self.file.read(struct.unpack("!i", self.file.read(4))[0] - 4)

    def ask(self, all):
        self.sock.sendall(b"".join(all))
        left = sum(x[:1] in b"SQ" for x in all)
        out = []
        while left:
            kind, body = self.read()
            left -= kind == "Z"
            out.append(self.show(kind, body))
        return out

    def show(self, kind, body):
        if kind in "EN":
            # Not where in stock's own code it was. What failed is told by the message too.
            return kind + " " + " | ".join(x.decode() for x in body.split(b"\0") if x and x[:1] not in b"FLRSV")
        if kind == "T":
            out, at = [], 2
            while at < len(body):
                end = body.index(b"\0", at)
                table, *rest = struct.unpack("!IhIhih", body[end + 1 : end + 19])
                out.append("%s:%s%s" % (body[at:end].decode(), "t." if table else "", rest))
                at = end + 19
            return "T " + " ".join(out)
        return kind + " " + repr(body)


def main():
    seed, count = int(sys.argv[1]), int(sys.argv[2])
    stock, ours = (Side(int(p)) for p in sys.argv[3:5])
    r = random.Random(seed)
    wrong, sent, kinds, reasons = 0, 0, Counter(), Counter()
    for n in range(count):
        known, shown = {}, []
        for side in (stock, ours):
            side.ask([query("rollback"), query("close all"), query("drop table if exists t, u"), query(CREATE), query(FILL)] + [message("C", b"S" + z(x)) for x in set(NAMES)] + [SYNC])
        pool = r.choice([POOL, POOL, LOOKALIKES])
        for _ in range(r.randint(1, 8)):
            all, show = batch(r, known, pool)
            shown += show
            sent += len(all)
            try:
                a = stock.ask(all)
            except (EOFError, ConnectionResetError):
                print("stock hung up after:", *shown[-20:], "", sep="\n")
                time.sleep(3)
                stock, ours = (Side(int(p)) for p in sys.argv[3:5])
                reasons["stock hung up"] += 1
                break
            try:
                b = ours.ask(all)
            except (TimeoutError, EOFError, ConnectionError) as e:
                sys.exit("\n".join(shown[-80:] + ["ours: no answer (%r). Nothing after it was compared" % e]))
            if a == b:
                kinds.update(x[0] for x in a)
                continue
            why = reason(a, b, show)
            if why:
                reasons[why] += 1
                break
            wrong += 1
            if wrong <= 12:
                at = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
                print("\n".join(shown[-80:]), "\n  same:", *a[max(0, at - 3) : at], "\n  stock:", *(x[:400] for x in a[at : at + 4]), "\n  ours: ", *(x[:400] for x in b[at : at + 4]), "\n", sep="\n         ")
            break
    print("%d messages in %d scripts, %d scripts differ" % (sent, count, wrong), dict(reasons), "equal:", dict(kinds))
    sys.exit(1 if wrong else 0)


def reason(a, b, show):
    """Why a difference is all right, if it is (docs/server.md)."""
    at = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    x, y = a[at] if at < len(a) else "", b[at] if at < len(b) else ""
    if y.startswith("E C0A000 | Mnot supported yet"):
        return y[13:80]
    if x.startswith("N C01000 | Mskipping cleanup for portal"):
        return "a notice about stock's own cleaning up"
    if x.startswith("E C55006"):
        return "a table that's dropped while a query on it is half read"
    if y.startswith("E C34000") and (x[:2] in ("n ", "I ") or x[:8] in ("E C25P02", "E C55000")) or y.startswith("E C55000") and x.startswith("E C25P02"):
        return "a portal that a failure left behind"
    if x.startswith("E CXX000 | Munsupported portal strategy") and y.startswith("E C55000"):
        return "a FETCH from a portal that gives no rows"
    if x.startswith("E C22") and (y.startswith("E C22023 | Munsupported format code") or y.startswith("E C08P01 | Mbind message has")):
        return "which of two mistakes is told"
    if x.startswith("E C23505") and y.startswith("E C23505"):
        return "which of several rows meets another first"
    # Then stock's next statement doesn't see what this one changed, and leaves those rows alone.
    if any(m.startswith("s ") for m in a[:at]) and any("returning" in s for s in show):
        return "a change whose rows were only taken in part"
    # Stock works out what it can while it binds, and all rows before it sorts them. We do when they're read.
    if x.startswith("E ") and y[:2] in ("2 ", "D ", "T "):
        return "a mistake found sooner"
    if "must be called before any query" in x and y.startswith("C b'BEGIN"):
        return "a BEGIN that's given a parameter, which counts as a query"
    if y.startswith("E C0A000 | Mcached plan must not change result type") and x.startswith(("C b'FETCH", "C b'SELECT", "D ")):
        return "a cursor or statement that came or changed between Bind and Execute"
    # We say that there's no such type.
    missing = re.match(r"E CXX000 \| Mcache lookup failed for type (\d+)$", x)
    if missing and y == f"E C42704 | Mtype with OID {missing[1]} does not exist" or x.startswith(("1 ", "E ")) and re.match(r"E C42704 \| Mtype with OID \d+ does not exist$", y):
        return "a type that isn't there"
    # These end their transaction at once, though others of the pipeline follow.
    if any(m.startswith("C b'VACUUM") for m in a[:at]) and (x.startswith(("n ", "E C55000 | Mportal")) and y.startswith("E C34000 | Mportal") or y.startswith("E C34000 | Mcursor") or x.startswith("E C42P03")):
        return "a portal that VACUUM ended"
    if x.startswith(("D ", "C b'MOVE", "C b'FETCH")) and y.startswith("E C55000 | Mportal") and any("returning" in s for s in show) and any("fetch" in s or "move" in s for s in show):
        return "a FETCH from a portal that changes rows and has not run"
    if any(m.startswith("C b'DISCARD ALL") for m in a[:at]) and (x.startswith("C b'DISCARD ALL") and y.startswith("E C25001 | MDISCARD ALL") or x.startswith("C b'VACUUM") and y.startswith("E C25001 | MVACUUM")):
        return "DISCARD ALL or VACUUM after DISCARD ALL in a pipeline"
    if x.startswith("E C55000 | Mportal") and y.startswith("E C25P02"):
        return "a portal that a failure left behind"
    if x.startswith("E C34000 | Mcursor") and y.startswith("n ") and at and a[at - 1].startswith("t "):
        return "what a prepared FETCH gives whose cursor is gone"
    # Stock read the statement while the table was there, and looks for it by its number once it runs.
    if x.startswith("E CXX000 | Mcould not open relation with OID") and y.startswith("E C42P01 | Mrelation"):
        return "a table that was dropped before the statement ran"
    others = [[m for m in side if not m.startswith("D ")] for side in (a, b)]
    if x[:2] == y[:2] == "D " and others[0] == others[1] and any("returning" in s for s in show):
        return "the first rows of a change, in no order that was asked for"
    return ""


if __name__ == "__main__":
    main()
