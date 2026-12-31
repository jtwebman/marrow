"""What psycopg and psql get from a server with TLS. Run by scripts/tls-check.sh.

client.py far|near CERTS PORT, where db.test and wrong.test lead to the server. Prints a line for each case, exits 1 if one isn't as it should be.
"""
import os
import select
import socket
import ssl
import subprocess
import sys
import threading

import psycopg

where, certs, port = sys.argv[1:4]
bad = 0
BASE = f"host=db.test port={port} dbname=app user=ann password=secret connect_timeout=10"
PLAIN = "connections from other computers must use TLS"
FULL = f"sslmode=verify-full sslrootcert={certs}/ca.crt"
os.environ["PGSSLCERTMODE"] = "disable"


def told(name, got, want):
    global bad
    fine = want in got
    bad += not fine
    print("ok  " if fine else "BAD ", name, "->", got.replace("\n", " ")[:230], "" if fine else f"(wanted {want!r})")


def with_psycopg(more):
    try:
        with psycopg.connect(f"{BASE} {more}") as c:
            return f"in, tls {c.pgconn.ssl_in_use}, {c.execute('select current_user').fetchone()[0]}"
    except psycopg.Error as e:
        return f"{type(e).__name__}: {e}"


def with_psql(more, sql="select current_user"):
    r = subprocess.run(["psql", "-X", "-At", f"{BASE} {more}", "-c", sql, "-c", "\\conninfo"], capture_output=True, text=True, timeout=60)
    return f"exit {r.returncode}: {r.stdout}{r.stderr}"


for direct in ("", " sslnegotiation=direct"):
    told("psycopg, verify-full" + direct, with_psycopg(FULL + direct), "in, tls True, ann")
    told("psql, verify-full" + direct, with_psql(FULL + direct), "TLSv1.3")
    told("psql, require" + direct, with_psql("sslmode=require" + direct), "TLSv1.3")
told("psycopg, prefer", with_psycopg("sslmode=prefer"), "in, tls True")
told("psycopg, another authority", with_psycopg(f"sslmode=verify-full sslrootcert={certs}/other.crt"), "certificate verify failed")
told("psycopg, another name", with_psycopg(f"{FULL} host=wrong.test"), 'does not match host name "wrong.test"')
told("psql, a wrong password", with_psql(FULL + " password=nope"), "password authentication failed")
told("psycopg, only TLS 1.2", with_psycopg(FULL + " ssl_max_protocol_version=TLSv1.2"), "protocol version")

def in_between():
    """Someone who has a certificate of their own, and passes one login on. Answers with the port to come to."""
    ears = socket.create_server(("127.0.0.1", 0))
    ask = bytes([0, 0, 0, 8, 4, 210, 22, 47])

    def pass_on():
        near, _ = ears.accept()
        far = socket.create_connection(("db.test", int(port)))
        far.sendall(ask)
        assert near.recv(8) == ask and far.recv(1) == b"S"
        near.sendall(b"S")
        mine = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        mine.load_cert_chain(f"{certs}/fake.crt", f"{certs}/fake.key")
        blind = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        blind.check_hostname, blind.verify_mode = False, ssl.CERT_NONE
        ends = [mine.wrap_socket(near, server_side=True), blind.wrap_socket(far)]
        while True:
            ready = [e for e in ends if e.pending()] or select.select(ends, [], [])[0]
            for e in ready:
                data = e.recv(65536)
                if not data:
                    return [x.close() for x in ends]
                ends[e is ends[0]].sendall(data)

    threading.Thread(target=pass_on, daemon=True).start()
    return ears.getsockname()[1]


told("psycopg, login bound to the connection", with_psycopg(FULL + " channel_binding=require"), "in, tls True")
told("psql, login bound to the connection", with_psql(FULL + " channel_binding=require"), "TLSv1.3")
told("psycopg, bound but without TLS", with_psycopg("sslmode=disable channel_binding=require"), "hannel binding" if where == "near" else PLAIN)
told("psycopg, not bound, someone in between", with_psycopg(f"sslmode=require host=127.0.0.1 port={in_between()} channel_binding=disable"), "in, tls True, ann")
told("psycopg, bound, someone in between", with_psycopg(f"sslmode=require host=127.0.0.1 port={in_between()}"), "SCRAM channel binding check failed")

plain = "in, tls False, ann" if where == "near" else PLAIN
told("psycopg, no TLS", with_psycopg("sslmode=disable"), plain)
told("psql, no TLS", with_psql("sslmode=disable"), "ann" if where == "near" else PLAIN)
told("psycopg, prefers TLS but knows only 1.2", with_psycopg("sslmode=prefer ssl_max_protocol_version=TLSv1.2"), plain)

with psycopg.connect(f"{BASE} {FULL}", autocommit=True) as c:
    big = "abcdefghij" * 500_000
    told("psycopg, 5 MB there and back", str(c.execute("select %s::text", [big]).fetchone()[0] == big), "True")
    c.execute("drop table if exists t")
    c.execute("create table t (a int primary key, b text)")
    with c.cursor().copy("copy t from stdin") as copy:
        for i in range(50_000):
            copy.write_row((i, "x" * (i % 100)))
    with c.cursor().copy("copy t to stdout") as copy:
        size = sum(len(part) for part in copy)
    want = sum(len(str(i)) + i % 100 + 2 for i in range(50_000))
    told("psycopg, COPY both ways", str(size), str(want))
    with c.pipeline():
        cursors = [c.execute("select %s::int", [i]) for i in range(500)]
    told("psycopg, a pipeline of 500", str([x.fetchone()[0] for x in cursors] == list(range(500))), "True")
    threading.Timer(0.5, c.cancel_safe).start()
    try:
        c.execute("select pg_sleep(20)")
        got = "it wasn't cancelled"
    except psycopg.Error as e:
        got = e.sqlstate
    told("psycopg, a request to cancel through TLS", got, "57014")
sys.exit(bad > 0)
