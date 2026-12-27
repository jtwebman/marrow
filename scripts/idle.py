"""Opens many idle connections to a server that echoes, and says what they cost: idle.py PORT COUNT SERVER_PID"""
import selectors, socket, sys, time

port, count, pid = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]

def meminfo():
    m = {l.split(":")[0]: int(l.split()[1]) for l in open("/proc/meminfo")}
    return m["MemTotal"] - m["MemAvailable"]

def rss(p):
    return next(int(l.split()[1]) for l in open(f"/proc/{p}/status") if l.startswith("VmRSS"))

def look():
    time.sleep(2)
    return meminfo(), rss(pid), rss("self")

def show(what, before, n):
    now = look()
    whole, server, client = (a - b for a, b in zip(now, before))
    kernel = max(0, whole - server - client)
    # Both ends of every connection live in this kernel, and a server only pays for its own.
    print(f"{what}: server {server * 1024 / n:.0f} bytes each, kernel {kernel * 1024 / n / 2:.0f} for each end; "
          f"{n:,} would take {(server + kernel / 2) / 1024:.0f} MB", flush=True)

def ask(s, b):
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
    # There are about 28,000 ports for each address of the server. Binding to several of our own takes 20 ms each here.
    s = socket.socket()
    s.connect((f"127.0.0.{1 + i // 25000}", port))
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
