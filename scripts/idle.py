"""Opens many idle connections and says what they cost: idle.py PORT COUNT SERVER_PID [postgres]
The server is one that echoes, or with `postgres` one that speaks its protocol, and then each logs in and asks a query.
It must listen on every 127.0.0.x: there are about 28,000 ports for each, and choosing one's own address is slow."""
import socket, struct, sys, time

port, count, pid, speaks = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3], sys.argv[4:] == ["postgres"]

def whole_kb():
    """What the whole machine uses. Anything else that runs meanwhile changes it."""
    m = {l.split(":")[0]: int(l.split()[1]) for l in open("/proc/meminfo")}
    return m["MemTotal"] - m["MemAvailable"]

def ours_kb():
    """What the kernel holds for this container. It may miss sockets that were made before anyone accepted them."""
    m = {l.split()[0]: int(l.split()[1]) for l in open("/sys/fs/cgroup/memory.stat")}
    return (m["kernel"] + m["sock"]) // 1024

def rss(p):
    return next(int(l.split()[1]) for l in open(f"/proc/{p}/status") if l.startswith("VmRSS"))

def look():
    time.sleep(2)
    return whole_kb(), ours_kb(), rss(pid), rss("self")

def show(what, before, n):
    now = look()
    whole, ours, server, client = (a - b for a, b in zip(now, before))
    kernel = whole - server - client
    # Both ends of every connection live in this kernel, and a server only pays for its own.
    print(f"{what}: server {server * 1024 / n:.0f} bytes each, kernel {kernel * 1024 / n / 2:.0f} for each end ({ours * 1024 / n / 2:.0f} counted for this container); "
          f"{n:,} would take {(server + kernel / 2) / 1024:.0f} MB", flush=True)

def until_ready(s):
    got = b""
    while not got.endswith(b"Z\0\0\0\5I"):
        more = s.recv(65536)
        if not more: raise SystemExit(f"FAILED: a connection was closed: {got[-200:]}")
        got += more
    return got

def log_in(s):
    body = struct.pack("!i", 196608) + b"user\0postgres\0database\0app\0\0"
    s.sendall(struct.pack("!i", len(body) + 4) + body)
    until_ready(s)

def ask(s, b):
    if speaks:
        text = b"select a from t where a = %d\0" % (len(b) % 7)
        s.sendall(b"Q" + struct.pack("!i", len(text) + 4) + text)
        if b"SELECT 1\0" not in until_ready(s): raise SystemExit("FAILED: a wrong answer")
        return
    s.sendall(b)
    got = b""
    while len(got) < len(b):
        more = s.recv(len(b) - len(got))
        if not more: raise SystemExit("FAILED: a connection was closed")
        got += more
    if got != b: raise SystemExit("FAILED: a wrong answer")

before = look()
start, all_ = time.time(), []
for i in range(count):
    # There are about 28,000 ports for each address of the server, and finding a free one gets slow when few are left.
    s = socket.socket()
    s.connect((f"127.0.0.{1 + i // 5000}", port))
    if speaks: log_in(s)
    all_.append(s)
print(f"opened {count:,} in {time.time() - start:.1f} s", flush=True)
show("never used", before, count)
start = time.time()
for i, s in enumerate(all_): ask(s, b"hello %d" % i)
print(f"asked each one something in {time.time() - start:.1f} s", flush=True)
show("used once", before, count)
times = []
for i in range(5000):
    t = time.perf_counter(); ask(all_[i * 7919 % count], b"x" * 100); times.append(time.perf_counter() - t)
times.sort()
print(f"one busy client among them: {times[2500] * 1e6:.0f} us in the middle, {times[4950] * 1e6:.0f} us at the 99th")
