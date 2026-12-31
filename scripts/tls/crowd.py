"""What someone who is in notices while many others log in with TLS. Run by scripts/tls-check.sh.

crowd.py CERTS PORT LOGINS AT_ONCE. The logins are only begun as far as the server's signature, which is what costs it
most, by processes that do nothing else. Someone who is in runs "select 1" all the time: alone first, then with the crowd.
"""
import multiprocessing
import os
import socket
import ssl
import sys
import time

import psycopg

certs, port = sys.argv[1], int(sys.argv[2])
logins, at_once = int(sys.argv[3]), int(sys.argv[4])
os.environ["PGSSLCERTMODE"] = "disable"


def log_in(count, begun, failed):
    context = ssl.create_default_context(cafile=f"{certs}/ca.crt")
    begun.wait()
    for _ in range(count):
        try:
            with socket.create_connection(("db.test", port), timeout=60) as s:
                s.sendall(bytes([0, 0, 0, 8, 4, 210, 22, 47]))
                assert s.recv(1) == b"S"
                with context.wrap_socket(s, server_hostname="db.test"):
                    pass
        except (OSError, AssertionError):
            with failed.get_lock():
                failed.value += 1


def watch(c, until):
    took = []
    while until():
        t = time.perf_counter()
        c.execute("select 1").fetchone()
        took.append((time.perf_counter() - t) * 1000)
    took.sort()
    return f"{len(took)} statements, half within {took[len(took) // 2]:.2f} ms, 99% within {took[len(took) * 99 // 100]:.2f}, the slowest {took[-1]:.2f}"


if __name__ == "__main__":
    begun, failed = multiprocessing.Event(), multiprocessing.Value("i", 0)
    with psycopg.connect(f"host=db.test port={port} dbname=app user=ann password=secret sslmode=verify-full sslrootcert={certs}/ca.crt", autocommit=True) as c:
        crowd = [multiprocessing.Process(target=log_in, args=(logins // at_once, begun, failed)) for _ in range(at_once)]
        for p in crowd:
            p.start()
        time.sleep(1)
        end = time.perf_counter() + 3
        print("alone:         ", watch(c, lambda: time.perf_counter() < end))
        t = time.perf_counter()
        begun.set()
        print("with the crowd:", watch(c, lambda: any(p.is_alive() for p in crowd)))
        took = time.perf_counter() - t
    done = logins // at_once * at_once - failed.value
    print(f"{done} handshakes in {took:.1f} s, {done / took:.0f} a second, {failed.value} failed")
