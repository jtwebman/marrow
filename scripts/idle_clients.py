"""Many clients that log in, ask one query and then sit there: idle_clients.py HOST PORT COUNT. Used by idle-1gb.sh.
Says "ready", waits for a file named /tmp/go, and then all of them ask again."""
import os, socket, struct, sys, time

host, port, count = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])

def until_ready(s):
    got = b""
    while not got.endswith(b"Z\0\0\0\5I"):
        more = s.recv(65536)
        if not more: raise EOFError(got.decode("utf8", "replace").replace("\0", " "))
        got += more
    return got

def ask(s, i):
    text = b"select a, b from t where a = %d\0" % (i % 1000)
    s.sendall(b"Q" + struct.pack("!i", len(text) + 4) + text)
    if b"row %d" % (i % 1000) not in until_ready(s): raise SystemExit("FAILED: a wrong answer")

def connect():
    s = socket.create_connection((host, port), timeout=60)
    m = struct.pack("!i", 196608) + b"user\0postgres\0database\0app\0\0"
    s.sendall(struct.pack("!i", len(m) + 4) + m)
    until_ready(s)
    return s

all_, start = [], time.time()
try:
    while len(all_) < count:
        all_.append(connect())
        ask(all_[-1], len(all_))
except (OSError, EOFError) as e:
    print("stopped by:", type(e).__name__, str(e)[:200], flush=True)
print(f"ready: {len(all_):,} clients in {time.time() - start:.1f} s", flush=True)
while not os.path.exists("/tmp/go"): time.sleep(0.2)
start = time.time()
for i, s in enumerate(all_): ask(s, i)
print(f"all {len(all_):,} asked again in {time.time() - start:.1f} s", flush=True)
