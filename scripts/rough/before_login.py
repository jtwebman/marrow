"""Sends a server with passwords whatever can be sent before the password is checked: half messages, wrong lengths, noise,
settings with extreme values, and password exchanges that go wrong. Nothing of that may end it or keep others out.

Usage: before_login.py PROGRAM PORT SEED SECONDS"""
import base64
import collections
import hashlib
import hmac
import os
import random
import re
import struct
import sys
import threading
import time

from server import Client, Gone, Server, message, startup, u32

PROGRAM, PORT, SEED, SECONDS = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
SETTINGS = [
    "TimeZone", "DateStyle", "IntervalStyle", "search_path", "application_name", "client_encoding", "extra_float_digits", "statement_timeout", "transaction_timeout", "idle_session_timeout", "default_transaction_isolation",
    "default_transaction_read_only", "client_min_messages", "server_version", "is_superuser", "session_authorization", "role", " role", " speaker", "work_mem", "bytea_output", "a.b", "a.", ".", "", "nope", "_pq_.x", "_pq_." + "y" * 300, "x" * 3000,
]
VALUES = [
    "0.001", "-0.001", "5.504166", "167.99999", "1e-300", "interval '0:0:1'", "<é>3:00:60", "xyz-167:59:60abc-167:59:60,J365/167:59:60,365/-167:59:60", "Europe/Paris", "utc", "0", "-1", "1", "1e10", "2147483647", "2147483648", "2147483647d", "24d", "0x7f",
    "nan", "infinity", "on", "off", "", " ", ",", "a,,b", '"', '""', "iso, dmy, mdy, ymd", "é", "😀", "\u00a0", "serializable", "repeatable read", "none", "marrow", "bob", "\\", "\\\\", "x\\ y", "-c", "--", "a=b", "=", "x" * 9000, "é," * 3000, "9" * 400,
]
USERS = [b"bob", b"bob", b"marrow", b"nobody"]
ODD_USERS = USERS + [b"", b"x" * 63, b"x" * 64, b"x" * 5000, b"\xff\xfe", "é\"'".encode()]
VERSIONS = [196608] * 8 + [196610, 196609, 196708, 131072, 0x40000, 0xFFFFFFFF, 1]
SSL, GSS, CANCEL = 80877103, 80877104, 80877102


class Visit:
    """One connection of someone who may leave at any point."""

    def __init__(self, r):
        self.r, self.client = r, Client(PORT, 2)

    def send(self, data):
        r = self.r
        if r.random() < 0.15 and len(data) > 1:
            at = r.randrange(1, len(data))
            self.client.socket.sendall(data[:at])
            time.sleep(r.choice([0, 0.001]))
            data = data[at:]
        if data and r.random() < 0.04:
            self.client.socket.sendall(data[: r.randrange(len(data))])
            raise Gone("left with half a message sent")
        self.client.socket.sendall(data)
        if r.random() < 0.04:
            raise Gone("left")

    def go(self):
        r = self.r
        for _ in range(r.choice([0] * 12 + [1, 1, 2, 3])):
            self.send(u32(8) + u32(r.choice([SSL, GSS])))
            if self.client.socket.recv(1) != b"N":
                return "asked for encryption twice"
        k = r.random()
        if k < 0.05:
            self.send(u32(16) + u32(CANCEL) + r.randbytes(8))
            return "cancelled"
        if k < 0.10:
            self.send(u32(r.choice([0, 3, 4, 7, 8, 9, 10000, 10001, 0x7FFFFFFF, 0xFFFFFFFF])) + r.randbytes(r.choice([0, 1, 4, 50])))
            return "sent a wrong length"
        if k < 0.15:
            self.send(r.randbytes(r.randrange(1, 200)))
            return "sent noise"
        first = startup(self.settings()) if r.random() < 0.8 else startup(self.odd_settings(), r.choice(VERSIONS), r.choice([b"\0"] * 9 + [b"", b"\0\0", b"x"]))
        self.send(changed(r, first) if r.random() < 0.1 else first)
        if r.random() < 0.05:
            self.send(r.choice([message("Q", b"select 1\0"), message("X", b""), message("p", b"x\0"), message("P", b"\0select 1\0\0\0"), message("S", b""), r.randbytes(20)]))
        return self.log_in()

    def settings(self):
        r = self.r
        params = [(b"user", r.choice(USERS)), (b"database", b"db")]
        for _ in range(r.choice([0, 0, 1, 1, 2])):
            name, value = r.choice(SETTINGS[:20]), r.choice(VALUES)
            if r.random() < 0.3:
                value = value.replace("\\", "\\\\").replace(" ", "\\ ")
                params.append((b"options", f"-c {name}={value}".encode()))
            else:
                params.append((name.encode(), value.encode()))
        return params

    def odd_settings(self):
        r = self.r
        user = r.choice(ODD_USERS)
        params = [(b"user", user), (b"database", r.choice([b"db", b"db", b"", b"x", user]))]
        for _ in range(r.choice([0, 1, 2, 5, 60])):
            name, value = r.choice(SETTINGS + ["options", "options", "replication", "user", "database"]), r.choice(VALUES)
            if name == "options":
                forms = ["-c {}={}", "--{}={}", "-c{}={}", "-c {} = {}", "-{}{}", "{}{}", "-c {}\\ {}", "-c {}=\\{}"]
                value = " ".join(r.choice(forms).format(r.choice(SETTINGS), r.choice(VALUES)) for _ in range(r.choice([1, 2, 30])))
            params.append((name.encode(), value.encode()))
        if r.random() < 0.2:
            r.shuffle(params)
        return params

    def log_in(self, password=None):
        """SCRAM, with mistakes unless a password is given."""
        r, wrong = self.r, password is None
        while True:
            kind, body = self.client.next()
            if kind == "E":
                return "refused with " + re.search(rb"\0C(.....)\0", b"\0" + body)[1].decode()
            if kind == "Z":
                return "let in"
            if kind != "R":
                continue
            step = struct.unpack(">I", body[:4])[0]
            if step == 10:
                bare = r.choice([b"n=,r=", b"n=bob,r=", b"n==2C,r="]) + base64.b64encode(r.randbytes(18))
                first = (r.choice([b"n,,", b"n,,", b"n,,", b"y,,", b"p=tls-unique,,", b"n,a=x,"]) if wrong else b"n,,") + bare
                first = changed(r, first) if wrong and r.random() < 0.3 else first
                begin = b"SCRAM-SHA-256\0" + u32(len(first)) + first
                if wrong and r.random() < 0.1:
                    begin = r.choice([b"SCRAM-SHA-256\0" + u32(0xFFFFFFFF), b"SCRAM-SHA-256-PLUS\0" + u32(1) + b"x", b"", b"\0", b"SCRAM-SHA-256", changed(r, begin), b"SCRAM-SHA-256\0" + u32(5000) + b"x", b"password\0"])
                self.send(message("p", begin))
            elif step == 11 and len(body) == 4:
                self.send(message("p", first))
            elif step == 11:
                last = answer(password or r.choice([b"secret", b"secret", b"wrong"]), bare, body[4:])
                last = changed(r, last) if wrong and r.random() < 0.4 else last
                self.send(message("p", last))
                if wrong and r.random() < 0.1:
                    self.send(message("p", last))


def answer(password, bare, said):
    parts = dict(x.split(b"=", 1) for x in said.split(b","))
    salted = hashlib.pbkdf2_hmac("sha256", password, base64.b64decode(parts[b"s"]), int(parts[b"i"]))
    key = hmac.digest(salted, b"Client Key", "sha256")
    last = b"c=biws,r=" + parts[b"r"]
    signature = hmac.digest(hashlib.sha256(key).digest(), bare + b"," + said + b"," + last, "sha256")
    return last + b",p=" + base64.b64encode(bytes(x ^ y for x, y in zip(key, signature)))


def changed(r, data):
    out = bytearray(data)
    for _ in range(r.choice([1, 1, 2, 5])):
        k, at = r.random(), r.randrange(len(out) + 1)
        if k < 0.3 and out:
            out[at % len(out)] = r.choice([0, 0xFF, 0x80, *b",=n", r.randrange(256)])
        elif k < 0.5:
            out[at:at] = r.choice([b",", b"=", b"\0", b"n=", b",,", b"x", b"x" * 100, b"x" * 9000, b"\xff\xfe", "é".encode()])
        elif k < 0.7:
            del out[at : at + r.choice([1, 3, 20])]
        elif k < 0.8:
            del out[at:]
        else:
            out += out[at : at + 40]
    return bytes(out)


class Calm(random.Random):
    """Never leaves early."""

    def random(self):
        return 0.99


def right_password_works():
    visit = Visit(Calm(1))
    visit.send(startup([(b"user", b"bob"), (b"database", b"db")]))
    got = visit.log_in(b"secret")
    visit.client.close()
    if got != "let in":
        raise Gone(f"bob was {got}")


def main():
    server = Server(PROGRAM, PORT, 32, ["create user bob password 'secret'"])
    results, lock, over, last = collections.Counter(), threading.Lock(), threading.Event(), collections.deque(maxlen=8)

    def visitor(number):
        r = random.Random(number)
        while not over.is_set():
            seed = r.getrandbits(32)
            last.append(seed)
            try:
                visit = Visit(random.Random(seed))
                try:
                    got = visit.go()
                except (Gone, OSError) as e:
                    got = "no answer" if "time" in str(e) else str(e) if str(e).startswith("left") else "the server closed"
                visit.client.close()
            except OSError:
                got = "couldn't connect"
            with lock:
                results[got] += 1

    right_password_works()
    end, turn = time.time() + SECONDS, 0
    try:
        while time.time() < end:
            turn += 1
            over.clear()
            visitors = [threading.Thread(target=visitor, args=(SEED * 1_000_000 + turn * 100 + i,)) for i in range(8)]
            for v in visitors:
                v.start()
            until = min(time.time() + 15, end)
            while time.time() < until and server.is_alive():
                time.sleep(0.1)
            over.set()
            for v in visitors:
                v.join()
            try:
                right_password_works()
            except (Gone, OSError) as e:
                time.sleep(0.3)
                server.replace("the right password doesn't work" if server.is_alive() else "the server ended", f"  {e!r}; the last visits had the seeds {list(last)}")
    finally:
        server.end()
    print(f"{sum(results.values())} visits, {server.deaths} deaths")
    print("they were:", ", ".join(f"{what} {n}" for what, n in results.most_common()))
    sys.exit(server.deaths > 0 or results["let in"] == 0)


main()
