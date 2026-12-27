"""Records what stock Postgres 19 answers to good and bad messages. Run it through scripts/wire_stock.sh."""
import base64
import hashlib
import hmac
import re
import select
import socket
import struct
import sys
import time

SOCKET, LOG = sys.argv[1], sys.argv[2]
QUIET = 0.25

NOTICE = """# What stock Postgres 19 answers to good and bad messages, byte for byte. Written by scripts/wire_stock.sh; don't edit.
# `>` is one packet from the client, `<` one message from the server, `closed` the server hanging up and `gone` the
# client hanging up without a goodbye. `log` is what the server wrote only to its own log, and `error` an error it could
# no longer send. Process numbers, secret keys, salts and nonces are replaced: they vary.
# The error texts are Postgres's:
# Portions Copyright (c) 1996-2026, PostgreSQL Global Development Group
# Portions Copyright (c) 1994, The Regents of the University of California
# See licenses/postgresql.txt.
"""


def msg(kind, body=b""):
    return kind + struct.pack("!I", len(body) + 4) + body


def packet(code, body=b""):
    return struct.pack("!II", len(body) + 8, code) + body


def startup(minor=0, major=3, user="postgres", extra=(), raw=None):
    pairs = [("user", user), ("database", "postgres"), *extra]
    body = b"".join(k.encode() + b"\0" + v.encode() + b"\0" for k, v in pairs) + b"\0"
    return packet(major << 16 | minor, body if raw is None else raw)


Q = lambda sql: msg(b"Q", sql.encode() + b"\0")
P = lambda sql, name="", types=(): msg(b"P", name.encode() + b"\0" + sql.encode() + b"\0" + struct.pack(f"!H{len(types)}I", len(types), *types))


def B(values=(), portal="", name="", formats=(), results=(), count=None):
    out = portal.encode() + b"\0" + name.encode() + b"\0" + struct.pack(f"!H{len(formats)}h", len(formats), *formats)
    out += struct.pack("!H", len(values) if count is None else count)
    for v in values:
        out += struct.pack("!i", -1) if v is None else struct.pack("!i", len(v)) + v
    return msg(b"B", out + struct.pack(f"!H{len(results)}h", len(results), *results))


D = lambda kind, name="": msg(b"D", kind + name.encode() + b"\0")
C = lambda kind, name="": msg(b"C", kind + name.encode() + b"\0")
E = lambda portal="", rows=0: msg(b"E", portal.encode() + b"\0" + struct.pack("!i", rows))
S, H, X = msg(b"S"), msg(b"H"), msg(b"X")
SSL, GSS = packet(80877103), packet(80877104)
CANCEL = 80877102
GONE = None
HELLO = startup()
ONE, PARAM = "select 1 as n", "select $1::int4 as n"
COPY = "copy t from stdin"

# Each case is a list of packets. Those in COMMANDS are sent after logging in, which isn't recorded again.
CONNECT = {
    "protocol 3.0": [HELLO, X],
    "protocol 3.2 has a longer key": [startup(2), X],
    "protocol 3.1": [startup(1), X],
    "protocol 3.3 is negotiated down": [startup(3), X],
    "protocol 3.9999 is negotiated down": [startup(9999), X],
    "unknown protocol options are listed": [startup(0, extra=[("_pq_.one", "1"), ("application_name", "app"), ("_pq_.two", "")]), X],
    "a newer protocol with an unknown option": [startup(7, extra=[("_pq_.one", "1")]), X],
    "protocol 2.0": [startup(0, 2)],
    "protocol 1.0": [startup(0, 1)],
    "protocol 0.0": [startup(0, 0)],
    "protocol 4.0": [startup(0, 4)],
    "protocol 65535.65535": [startup(65535, 65535)],
    "SSL is refused": [SSL, HELLO, X],
    "GSS is refused": [GSS, HELLO, X],
    "SSL, then GSS": [SSL, GSS, HELLO, X],
    "GSS, then SSL": [GSS, SSL, HELLO, X],
    "SSL twice": [SSL, SSL],
    "GSS twice": [GSS, GSS],
    "SSL with more behind it": [SSL + HELLO],
    "GSS with more behind it": [GSS + HELLO],
    "SSL, then GSS with more behind it": [SSL, GSS + HELLO],
    "GSS, then SSL with more behind it": [GSS, SSL + HELLO],
    "SSL with a body": [packet(80877103, b"abc"), HELLO, X],
    "a TLS hello": [bytes.fromhex("1603010200010001fc0303")],
    "startup length 0": [struct.pack("!I", 0)],
    "startup length 7": [struct.pack("!I", 7)],
    "startup length 8, no user": [packet(3 << 16)],
    "startup length negative": [struct.pack("!i", -1)],
    "startup length the lowest number": [struct.pack("!i", -(2**31))],
    "startup length one too long": [struct.pack("!I", 10005)],
    "startup as long as allowed": [startup(raw=b"user\0postgres\0application_name\0" + b"x" * 9963 + b"\0\0"), X],
    "startup without its last zero": [startup(raw=b"user\0postgres\0")],
    "startup with more after its last zero": [startup(raw=b"user\0postgres\0\0x")],
    "startup with two last zeros": [startup(raw=b"user\0postgres\0\0\0")],
    "startup with a name but no value": [startup(raw=b"user\0postgres\0database\0")],
    "startup ending inside a value": [startup(raw=b"user\0postgres\0database\0postgres")],
    "startup ending inside a one-letter name": [startup(raw=b"user\0postgres\0x"), X],
    "startup with nothing but its last zero": [startup(raw=b"\0")],
    "startup with an empty user": [startup(raw=b"user\0\0\0")],
    "startup without a user, too new": [startup(9, raw=b"_pq_.a\0b\0\0")],
    "startup with two users": [startup(raw=b"user\0nobody\0user\0postgres\0\0"), X],
    "startup without a database": [startup(raw=b"user\0postgres\0\0"), X],
    "a database that isn't there": [startup(raw=b"user\0postgres\0database\0nowhere\0\0")],
    "a long database name is cut": [startup(raw=b"user\0postgres\0database\0" + b"d" * 70 + b"\0\0")],
    "a strange replication setting": [startup(extra=[("replication", "maybe")])],
    "replication switched off": [startup(extra=[("replication", "OF")]), X],
    "a query right behind the startup": [HELLO + Q(ONE) + X],
    "a cancel request": [packet(CANCEL, struct.pack("!I", 1) + b"\0" * 4)],
    "a cancel request with a long key": [packet(CANCEL, struct.pack("!I", 1) + b"\0" * 32)],
    "a cancel request with the longest key": [packet(CANCEL, struct.pack("!I", 1) + b"\0" * 256)],
    "a cancel request that's too short": [packet(CANCEL, b"\0\0\0")],
    "a cancel request without a key": [packet(CANCEL, b"\0\0\0\1")],
    "a cancel request with a key too long": [packet(CANCEL, struct.pack("!I", 1) + b"\0" * 257)],
    "a cancel request after SSL": [SSL, packet(CANCEL, struct.pack("!I", 1) + b"\0" * 4)],
    "a password": [startup(user="plain"), msg(b"p", b"secret\0"), X],
    "a wrong password": [startup(user="plain"), msg(b"p", b"guess\0")],
    "a query instead of a password": [startup(user="plain"), Q(ONE)],
    "an empty password": [startup(user="plain"), msg(b"p", b"\0")],
    "a password without its zero": [startup(user="plain"), msg(b"p", b"secret")],
    "a password with nothing in it": [startup(user="plain"), msg(b"p")],
    "a password with a zero inside": [startup(user="plain"), msg(b"p", b"sec\0ret\0")],
    "a password as long as allowed": [startup(user="plain"), msg(b"p", b"x" * 65530 + b"\0")],
    "a password too long": [startup(user="plain"), b"p" + struct.pack("!I", 65536)],
    "a password with a length of 3": [startup(user="plain"), b"p" + struct.pack("!I", 3)],
    "an MD5 password is asked for": [startup(user="md5"), S],
    "a query instead of SASL": [startup(user="scram"), Q(ONE)],
    "SASL without its fields": [startup(user="scram"), msg(b"p", b"SCRAM-SHA-256\0")],
    "SASL without a zero": [startup(user="scram"), msg(b"p", b"SCRAM-SHA-256")],
    "SASL with a length too long": [startup(user="scram"), msg(b"p", b"SCRAM-SHA-256\0" + struct.pack("!I", 9) + b"n,,")],
    "SASL with more behind it": [startup(user="scram"), msg(b"p", b"SCRAM-SHA-256\0" + struct.pack("!I", 3) + b"n,,x")],
    "SASL too long": [startup(user="scram"), b"p" + struct.pack("!I", 1025)],
    "gone at once": [GONE],
    "gone after one byte": [b"\0", GONE],
    "gone inside the startup's length": [HELLO[:3], GONE],
    "gone after the startup's length": [HELLO[:4], GONE],
    "gone inside the startup": [HELLO[:-1], GONE],
    "gone after SSL": [SSL, GONE],
    "gone after SSL, inside a length": [SSL, HELLO[:3], GONE],
    "gone after GSS, inside a length": [GSS, HELLO[:3], GONE],
    "gone after SSL, inside the startup": [SSL, HELLO[:-1], GONE],
    "gone when asked for a password": [startup(user="plain"), GONE],
    "gone inside a password": [startup(user="plain"), msg(b"p", b"secret\0")[:-1], GONE],
    "gone inside a password's length": [startup(user="plain"), b"p\0", GONE],
}

SMALL, LARGE = 10000, 0x3FFFFFFE
length = lambda kind, n: kind + struct.pack("!I", n & 0xFFFFFFFF)

COMMANDS = {
    "a query": [Q(ONE), X],
    "an empty query": [Q(""), Q(" ;"), X],
    "two statements": [Q("select 1 as n; select 1 as n"), X],
    "text and null": [Q("select 'x'::text as t, null::int4 as n"), X],
    "an error": [Q("select 1/0"), Q(ONE), X],
    "an error with a position": [Q("selec"), X],
    "an error stops the statements after it": [Q("select 1/0; select 1 as n"), X],
    "a notice": [Q("do $$ begin raise notice 'hi' using hint = 'wave', detail = 'more'; end $$"), X],
    "an error with every field": [Q(EVERY := "do $$ begin raise exception 'bad' using errcode = '23514', detail = 'd', hint = 'h', schema = 's', table = 't', column = 'c', datatype = 'ty', constraint = 'k'; end $$"), X],
    "transactions": [Q("begin"), Q("select 1/0"), Q(ONE), Q("rollback"), X],
    "a query that isn't UTF-8": [msg(b"Q", b"select '\xff'\0"), msg(b"Q", b"select '\xe2\x82'\0"), msg(b"Q", b"\xf0\x9f\0"), msg(b"Q", b"\xc0\x80\0"), Q(ONE), X],
    "a query without its zero": [msg(b"Q", b"select 1"), Q(ONE), X],
    "a query with nothing in it": [msg(b"Q"), Q(ONE), X],
    "a query with more behind it": [msg(b"Q", b"select 1\0x"), Q(ONE), X],
    "a message nobody knows": [msg(b"z"), ],
    "a message of type 0": [b"\0"],
    "a message of type 255": [b"\xff"],
    "a password when nobody asked": [msg(b"p", b"x\0")],
    "a startup when already in": [HELLO],
    "goodbye with more in it": [msg(b"X", b"abc")],
    **{f"{chr(k)} with a length of {n}": [length(bytes([k]), n)] for k in b"QPBEDCHSXdcf" for n in (3, 0, -1)},
    **{f"{chr(k)} one byte too long": [length(bytes([k]), SMALL + 1)] for k in b"EDCHSXcf"},
    **{f"{chr(k)} one byte too long": [length(bytes([k]), LARGE + 1)] for k in b"QPBd"},
    "D as long as allowed": [msg(b"D", b"S" + b"x" * (SMALL - 6) + b"\0"), S, X],
    "copy messages outside a COPY": [msg(b"d", b"abc") + msg(b"c") + msg(b"f", b"no\0") + msg(b"f") + msg(b"c", b"x") + Q(ONE), X],
    "a prepared query": [P(ONE) + B() + D(b"P") + E() + S, X],
    "a prepared lookup, again and again": [P(PARAM, "p", (23,)) + S, B([b"7"], name="p") + E() + S, B([b"8"], name="p") + E() + S, X],
    "a parameter in binary": [P(PARAM) + B([struct.pack("!i", 7)], formats=(1,), results=(1,)) + D(b"P") + E() + S, X],
    "a null parameter": [P(PARAM) + B([None]) + E() + S, X],
    "describing a statement": [P(PARAM, "p") + D(b"S", "p") + S, X],
    "describing one without rows": [P("begin") + D(b"S") + B() + D(b"P") + S, X],
    "rows a few at a time": [P("select 1 as n union all select 2") + B() + E(rows=1) + E(rows=1) + E(rows=1) + S, X],
    "a negative number of rows": [P(ONE) + B() + E(rows=-1) + S, X],
    "an empty prepared query": [P("") + B() + E() + D(b"S") + S, X],
    "closing": [P(ONE, "p") + B(portal="q", name="p") + C(b"P", "q") + C(b"S", "p") + C(b"S", "never") + C(b"P", "never") + C(b"S") + S, X],
    "flush": [P(ONE) + H, B() + H, E() + H, S, X],
    "sync alone": [S + S, X],
    "skipping to sync after an error": [P("selec") + B() + E() + Q(ONE) + msg(b"d", b"x") + H + S + Q(ONE), X],
    "goodbye while skipping": [P("selec") + X],
    "a bad length while skipping": [P("selec") + length(b"B", 3)],
    "an unknown message while skipping": [P("selec") + b"!"],
    "sync in two transactions": [P("begin") + B() + E() + S, P("select 1/0") + B() + E() + S, P(ONE) + S, Q("rollback"), X],
    "a statement that isn't there": [B() + S, B(name="gone") + S, D(b"S", "gone") + S, D(b"S") + S, X],
    "a portal that isn't there": [E() + S, E("gone") + S, D(b"P", "gone") + S, D(b"P") + S, X],
    "a statement that's already there": [P(ONE, "p") + P(ONE, "p") + S, X],
    "a portal that's already there": [P(ONE) + B(portal="q") + B(portal="q") + S, X],
    "sync with more in it": [msg(b"S", b"x"), S, X],
    "flush with more in it": [msg(b"H", b"x") + Q(ONE) + S, X],
    "describing something else": [D(b"x") + S, C(b"x") + S, D(b"\xff") + S, X],
    "describing nothing": [msg(b"D") + S, msg(b"C") + S, msg(b"D", b"S") + S, msg(b"D", b"S\0x") + S, msg(b"C", b"Px") + S, X],
    "a broken Parse": [msg(b"P", b) + S for b in (b"", b"a", b"a\0", b"a\0b", b"\0\0", b"\0\0\0", b"\0\0\0\1", b"\0\0\0\1\0\0\0", b"\0\0\0\0x", b"\xff\0\0\0\0", b"\0\xe9x\0\0\0")] + [X],
    "a broken Execute": [msg(b"E", b) + S for b in (b"", b"a", b"\0", b"\0\0\0\0", b"\0\0\0\0\0x", b"\x80\0\0\0\0\0")] + [X],
    "a broken Bind": [P(PARAM, "p") + S] + [msg(b"B", b) + S for b in (
        b"", b"\0", b"\0p", b"\0p\0", b"\0p\0\0", b"\0p\0\0\1\0", b"\0p\0\0\0", b"\0p\0\0\0\0\1", b"\0p\0\0\0\0\1\0\0\0",
        b"\0p\0\0\0\0\1\0\0\0\2" b"7", b"\0p\0\0\0\0\1\xff\xff\xff\xfe\0\0", b"\0p\0\0\0\0\1\0\0\0\1" b"7", b"\0p\0\0\0\0\1\0\0\0\1" b"7\0",
        b"\0p\0\0\0\0\1\0\0\0\1" b"7\0\1", b"\0p\0\0\0\0\1\0\0\0\1" b"7\0\0x", b"\xff\0\0", b"\0\xff\0")] + [X],
    "a Bind with the wrong numbers": [P(PARAM, "p") + S, B(name="p") + S, B([b"1", b"2"], name="p") + S, B([b"1"], name="p", formats=(0, 0)) + S,
                                      B([b"1", b"2", b"3"], name="p", formats=(0, 0)) + S, B([b"1"], name="p", results=(0, 0)) + S, B(count=65535, name="p") + S, X],
    "a Bind with a strange format": [P(PARAM, "p") + S, B([b"1"], name="p", formats=(2,)) + S, B([b"1"], name="p", formats=(-1,)) + S, B([b"1"], name="p", results=(2,)) + D(b"P") + E() + S, X],
    "a Bind to a named portal gone wrong": [P(PARAM, "p") + S, B([b"1"], portal="q", name="p", formats=(2,)) + S, X],
    "a parameter that isn't UTF-8": [P(PARAM, "p") + S, B([b"\xc3("], name="p") + S, B([b"1\x002"], name="p") + S, X],
    "copy in": [Q(COPY), msg(b"d", b"1\n") + msg(b"d", b"2\n3\n") + msg(b"d"), msg(b"c"), Q(ONE), X],
    "copy in, nothing sent": [Q(COPY), msg(b"c", b"ignored"), X],
    "copy in, with sync and flush between": [Q(COPY), msg(b"d", b"1\n") + S + H + msg(b"S", b"x"), msg(b"c"), X],
    "copy in, given up": [Q(COPY), msg(b"d", b"1\n") + msg(b"f", b"changed my mind\0"), Q(ONE), X],
    "copy in, given up without a reason": [Q(COPY), msg(b"f", b""), Q(ONE), X],
    "copy in, given up with more behind it": [Q(COPY), msg(b"f", b"no\0way"), Q(ONE), X],
    "copy in, given up in bad UTF-8": [Q(COPY), msg(b"f", b"\xff\0"), Q(ONE), X],
    "copy in, then a query": [Q(COPY), Q(ONE)],
    "copy in, then goodbye": [Q(COPY), X],
    "copy in, then nonsense": [Q(COPY), b"\xff"],
    "copy in, then a bad length": [Q(COPY), length(b"d", 3)],
    "copy in, then a length too long": [Q(COPY), length(b"c", SMALL + 1)],
    "copy in, bad data": [Q(COPY), msg(b"d", b"x\n") + msg(b"d", b"2\n") + msg(b"c"), Q(ONE), X],
    "copy in, prepared": [P(COPY) + B() + E(), msg(b"d", b"1\n") + msg(b"c") + S, X],
    "copy in, prepared, given up": [P(COPY) + B() + E(), msg(b"f", b"no\0") + Q(ONE) + S, X],
    "copy in, prepared, with sync too early": [P(COPY) + B() + E() + S, msg(b"d", b"1\n") + msg(b"c"), S, X],
    "copy in, then another statement": [Q("copy t from stdin; select 1 as n"), msg(b"c"), X],
    "copy in, binary": [Q("copy t from stdin (format binary)"), msg(b"f", b"no\0"), X],
    "copy out": [Q("copy (select 1 as n union all select 2) to stdout"), X],
    "copy out, binary": [Q("copy (select 1 as n) to stdout (format binary)"), X],
    "gone while idle": [GONE],
    "gone after a query": [Q(ONE), GONE],
    "gone in a transaction": [Q("begin"), GONE],
    "gone in a failed transaction": [Q("begin"), Q("selec"), GONE],
    "gone after a kind": [b"Q", GONE],
    "gone inside a length": [b"Q\0\0", GONE],
    "gone after a length": [Q(ONE)[:5], GONE],
    "gone inside a query": [Q(ONE)[:-1], GONE],
    "gone inside a query in a transaction": [Q("begin"), Q(ONE)[:-1], GONE],
    "gone while skipping": [P("selec") + B(), GONE],
    "gone in a copy": [Q(COPY), msg(b"d", b"1\n"), GONE],
    "gone inside copied data": [Q(COPY), msg(b"d", b"1\n")[:-1], GONE],
    "gone inside a length in a copy": [Q(COPY), b"d\0", GONE],
}


class Server:
    def __init__(self):
        self.sock = socket.socket(socket.AF_UNIX)
        self.sock.connect(SOCKET)
        self.lines, self.closed = [], False

    def send(self, data, record=True):
        """Sends one packet and waits for the whole answer: until the server is quiet or gone."""
        if self.closed:
            return
        if record:
            self.lines.append("> " + show(data))
        try:
            self.sock.sendall(data)
        except (BrokenPipeError, ConnectionResetError):
            pass

        got = b""
        while not self.closed:
            if not select.select([self.sock], [], [], QUIET)[0]:
                break
            try:
                chunk = self.sock.recv(1 << 20)
            except ConnectionResetError:
                chunk = b""
            self.closed = not chunk
            got += chunk
        messages = split(got)
        if record:
            self.lines += ["< " + show(mask(m)) for m in messages] + ["closed"] * self.closed


def split(got):
    out = []
    while got:
        if got[:1] == b"N" and (len(got) == 1 or got[1:2] in b"NER"):
            out.append(got[:1])
            got = got[1:]
            continue
        if got[:6] == b"EFATAL":
            out.append(got)
            break
        n = 1 + struct.unpack("!I", got[1:5])[0]
        assert len(got) >= n, got
        out.append(got[:n])
        got = got[n:]
    return out


def mask(m):
    if m[:1] == b"K":
        return m[:5] + b"\0" * (len(m) - 5)
    if m[:1] == b"R" and m[5:9] == b"\0\0\0\5":
        return m[:9] + b"salt"
    return m


def show(data):
    return "".join(chr(b) if 32 <= b < 127 and b != 92 else f"\\x{b:02x}" for b in data)


def exchange_scram():
    """A whole SCRAM login. Its random parts are replaced by as many of the letter x, on both sides."""
    sock = socket.socket(socket.AF_UNIX)
    sock.connect(SOCKET)
    file = sock.makefile("rb")

    def read():
        head = file.read(5)
        return head + file.read(struct.unpack("!I", head[1:])[0] - 4)

    lines = []
    hello = startup(user="scram")
    sock.sendall(hello)
    lines += ["> " + show(hello), "< " + show(read())]
    bare = "n=,r=client-nonce"
    start = msg(b"p", b"SCRAM-SHA-256\0" + struct.pack("!I", len(bare) + 3) + b"n,," + bare.encode())
    sock.sendall(start)
    challenge = read()
    text = challenge[9:].decode()
    fields = dict(f.split("=", 1) for f in text.split(","))
    salted = hashlib.pbkdf2_hmac("sha256", b"secret", base64.b64decode(fields["s"]), int(fields["i"]))
    sign = lambda key, what: hmac.new(key, what, hashlib.sha256).digest()
    client_key = sign(salted, b"Client Key")
    final = f"c=biws,r={fields['r']}"
    signature = sign(hashlib.sha256(client_key).digest(), f"{bare},{text},{final}".encode())
    proof = base64.b64encode(bytes(a ^ b for a, b in zip(client_key, signature))).decode()
    reply = msg(b"p", f"{final},p={proof}".encode())
    hide = lambda m: re.sub(rb"(r=client-nonce)[^,]*|((?:s|p|v)=).*?(?=,|$)", lambda f: (f[1] or f[2]) + b"x" * (len(f[0]) - len(f[1] or f[2])), m)
    lines += ["> " + show(start), "< " + show(challenge[:9] + hide(challenge[9:]))]
    sock.sendall(reply)
    lines.append("> " + show(reply[:5] + hide(reply[5:])))
    last = read()
    lines.append("< " + show(last[:9] + hide(last[9:])))
    while True:
        m = read()
        lines.append("< " + show(mask(m)))
        if m[:1] == b"Z":
            break
    sock.sendall(X)
    lines += ["> " + show(X), "closed"]
    return lines


def logged(before, everything):
    """What the server logged since then that isn't in an answer. What it says about failing to send that is left out."""
    time.sleep(0.4 if everything else 0.05)
    with open(LOG, encoding="utf-8", errors="replace") as f:
        f.seek(before)
        text = f.read()
    lines = re.findall(r"^(LOG|ERROR):  (\w{5}): (.*)$", text, re.M)
    return [f"{'log' if kind == 'LOG' else 'error'} {code} {message}" for kind, code, message in lines if code != "00000" and "could not send" not in message and (kind == "LOG" or everything)]


def log_size():
    with open(LOG, "rb") as f:
        return f.seek(0, 2)


def record(name, packets, logged_in):
    before = log_size()
    s = Server()
    if logged_in:
        s.send(HELLO, False)
    hangs_up = packets[-1] is GONE
    if hangs_up:
        # What it answered to what came before is in the log too.
        for p in packets[:-1]:
            s.send(p)
        before = log_size()
    else:
        for p in packets:
            s.send(p)
        assert s.closed, name
    s.sock.close()
    return [f"== {name}", *s.lines, *["gone"] * hangs_up, *logged(before, hangs_up)]


def main():
    out = []
    for name, packets in CONNECT.items():
        out += record(name, packets, False)
    out += ["== a SCRAM login", *exchange_scram()]
    out.append("## logged in")
    for name, packets in COMMANDS.items():
        out += record(name, packets, True)
    sys.stdout.write(NOTICE + "\n".join(out) + "\n")


main()
