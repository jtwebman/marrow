"""For vanish.sh. vanish.py hold|answer HOST SETTINGS holds a lock, idle or with an answer that it doesn't read.
vanish.py watch HOST "LEAST MOST" waits for that lock and says when it was free."""
import socket
import sys
import time

import psycopg


def connect(host):
    return psycopg.connect(host=host, port=5433, user="app", password="a password for a test", dbname="app", autocommit=True)


def hold(does, host, settings):
    c = connect(host)
    for s in settings.split(";"):
        c.execute(s)
    c.execute("begin")
    c.execute("select a from t where a = 1 for update")
    if does == "answer":
        text = b"select repeat('x', 1000) from generate_series(1, 100000)\0"
        socket.socket(fileno=c.fileno()).sendall(b"Q" + (len(text) + 4).to_bytes(4, "big") + text)
        time.sleep(1)
    print("ready", flush=True)
    time.sleep(1000)


def watch(host, least, most):
    start = time.monotonic()
    c = connect(host)
    took = None
    while took is None and time.monotonic() - start < min(most, 200) and not (most == 1000 and time.monotonic() - start > least + 10):
        try:
            c.execute("select a from t where a = 1 for update nowait")
            took = time.monotonic() - start
        except psycopg.errors.LockNotAvailable:
            time.sleep(0.05)
    seconds = time.monotonic() - start
    right = seconds >= least and (took is not None or most == 1000)
    print("right," if right else "WRONG,", "still held after" if took is None else "free after", f"{seconds:.1f} s")
    sys.exit(not right)


if sys.argv[1] == "watch":
    watch(sys.argv[2], *map(float, sys.argv[3].split()))
else:
    hold(*sys.argv[1:])
