"""Check what a monitoring client sees while other clients wait on a lock."""
import concurrent.futures
from contextlib import ExitStack
import sys
import time

import psycopg

OBSERVE = """
select a.application_name, a.pid, a.state, a.wait_event_type, a.wait_event, a.query,
       a.xact_start is not null, s.ssl, g.gss_authenticated, g.encrypted
from pg_stat_activity a
join pg_stat_ssl s using (pid)
join pg_stat_gssapi g using (pid)
where a.application_name like 'marrow-observed-%'
order by a.application_name
"""


def check(port, clients):
    dsn = f"host=127.0.0.1 port={port} dbname=postgres user=postgres sslmode=disable"
    with ExitStack() as stack:
        observer = stack.enter_context(psycopg.connect(dsn, autocommit=True))
        sessions = {}
        for i in range(clients):
            name = f"marrow-observed-{i:03d}"
            conn = stack.enter_context(psycopg.connect(dsn, application_name=name, autocommit=True))
            pid, = conn.execute("select pg_backend_pid()").fetchone()
            sessions[name] = (conn, pid, f"select pg_advisory_xact_lock_shared(57481), {i}")
        assert len({pid for _, pid, _ in sessions.values()}) == clients

        def expect(state, wait, event, query, pending=()):
            # A client may have finished reading before its server has started waiting for input.
            deadline = time.monotonic() + 15
            want = [(name, pid, state, wait, event, query or text, state != "idle", False, False, False)
                    for name, (_, pid, text) in sessions.items()]
            while True:
                rows = observer.execute(OBSERVE).fetchall()
                if rows == want:
                    break
                for future in pending:
                    if future.done():
                        raise AssertionError(f"unexpected early result {future.result()}")
                if time.monotonic() >= deadline:
                    mismatch = next(((a, b) for a, b in zip(want, rows) if a != b), None)
                    raise AssertionError((port, len(rows), len(want), mismatch, rows[:1]))
            print(f"{port} {clients} connections: {state} {wait}/{event}", flush=True)

        expect("idle", "Client", "ClientRead", "select pg_backend_pid()")
        for conn, _, _ in sessions.values():
            conn.execute("begin")
        expect("idle in transaction", "Client", "ClientRead", "begin")
        with concurrent.futures.ThreadPoolExecutor(max_workers=clients) as pool:
            observer.execute("select pg_advisory_lock(57481)")
            try:
                pending = [pool.submit(c.execute, sql) for c, _, sql in sessions.values()]
                expect("active", "Lock", "advisory", None, pending)
            finally:
                observer.execute("select pg_advisory_unlock(57481)")
            for i, future in enumerate(pending):
                assert future.result().fetchone()[1] == i
        expect("idle in transaction", "Client", "ClientRead", None)
        for conn, _, _ in sessions.values():
            conn.execute("rollback")
        expect("idle", "Client", "ClientRead", "rollback")


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        check(int(arg), 24)
