#!/bin/bash
# How many idle connections stock Postgres holds. Run in a container capped at 1 GB with no swap:
# docker run --rm --memory=1g --memory-swap=1g -v .../spikes/idle:/src:ro --entrypoint bash marrow-dev /src/postgres.sh
set -euo pipefail
B=/usr/lib/postgresql/19/bin; D=/tmp/pg; mkdir -p $D; chown postgres $D
su postgres -c "$B/initdb -D $D -A trust >/dev/null && $B/pg_ctl -D $D -w -l $D/log -o '-p 5432 -c max_connections=5000' start >/dev/null"
su postgres -c "pgbench -h 127.0.0.1 -i -s 1 -q postgres >/dev/null 2>&1"
ulimit -n 20000
python3 - <<'P'
import socket, struct
def used(): return int(open('/sys/fs/cgroup/memory.current').read())
def anon():
    s = dict(l.split() for l in open('/sys/fs/cgroup/memory.stat'))
    return int(s['anon']) + int(s['kernel']) + int(s['shmem']) + int(s['sock'])
def wait(s):
    b = b''
    while b[-6:-1] != b'Z\0\0\0\5':
        d = s.recv(65536)
        if not d: raise EOFError('server closed the connection')
        b += d
        if b[:1] == b'E': raise RuntimeError(b.decode('utf8', 'replace'))
def connect():
    s = socket.create_connection(('127.0.0.1', 5432), timeout=20)
    m = struct.pack('!i', 196608) + b'user\0postgres\0database\0postgres\0\0'
    s.sendall(struct.pack('!i', len(m) + 4) + m); wait(s)
    q = b'SELECT abalance FROM pgbench_accounts WHERE aid = 1\0'
    s.sendall(b'Q' + struct.pack('!i', len(q) + 4) + q); wait(s)
    return s
conns, start = [], anon()
try:
    while len(conns) < 4900:
        conns.append(connect())
        if len(conns) in (10, 50, 100, 200, 400, 800, 1600, 3200):
            print(f'{len(conns):5} connections: {(anon()-start)/len(conns)/1024:7.0f} KB each, container at {used()/2**20:.0f} MB', flush=True)
except Exception as e:
    print('stopped by:', type(e).__name__, str(e)[:200].replace('\0', ' '))
print('most held:', len(conns))
P
