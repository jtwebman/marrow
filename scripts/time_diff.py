"""Lets the time limits run out on stock Postgres and on Marrow, and compares what clients hear and when.

time_diff.py STOCK_PORT OUR_PORT
"""
import sys
import time
from concurrent.futures import ThreadPoolExecutor

from copy_diff import SKIPPED, Side, message, z

LOCKED = "update held set b = 6 where a = 1"


# Stock also says what it waited for (`W`).
def silent(c):
    """Says nothing, and hears what comes."""
    return c.until("Z", 1.2)


def copy(c):
    c.sock.sendall(message("Q", z("copy held from stdin")))
    return c.until("Z", 1.2)


def slow_copy(c):
    """Sends its data when the time is up already."""
    c.sock.sendall(message("Q", z("copy held from stdin")))
    time.sleep(0.6)
    c.sock.sendall(message("d", b"7\t7\n") + message("c"))
    return c.until("Z", 1.2)


def half(c):
    """A pipeline that isn't ended."""
    c.sock.sendall(message("P", b"\0select 1\0\0\0") + message("B", b"\0" * 8) + message("E", b"\0" * 5) + message("H"))
    return c.until("Z", 1.2)


def pipe(sql):
    def run(c):
        c.sock.sendall(message("P", b"\0" + z(sql) + b"\0\0") + message("B", b"\0" * 8) + message("E", b"\0" * 5) + message("S"))
        return c.until("Z", 1.2)
    return run


STORIES = {
    "statement": ["set statement_timeout to 300", LOCKED, "select 1", "begin", LOCKED, "select 1", "rollback"],
    "statement set in the same message": ["set statement_timeout to 200; " + LOCKED],
    "statement in a pipeline": ["set statement_timeout to 300", pipe(LOCKED), "select 1"],
    "statement, turned off": ["set statement_timeout to 300", "set statement_timeout to 0", "select 1", 0.5, "select 1"],
    "statement, only while it runs": ["set statement_timeout to 200", "select 1", 0.5, "select 1", "begin", 0.5, "select 1", "commit"],
    "transaction, busy": ["set transaction_timeout to 400", LOCKED],
    "transaction, busy in a block": ["set transaction_timeout to 400", "begin", 0.2, LOCKED],
    "transaction, idle": ["set transaction_timeout to 400", "begin", "insert into held values (9, 9)", silent],
    "transaction, client speaks after it": ["set transaction_timeout to 300", "begin", 0.7, "select 1"],
    "transaction, set within": ["begin", "set local transaction_timeout to 300", silent],
    "transaction, longer within": ["set transaction_timeout to 300", "begin", "set transaction_timeout to 5000", silent],
    "transaction, set within, twice": ["begin", "set local transaction_timeout to 300", "set local transaction_timeout to 5000", silent],
    "transaction, set in the message that begins it": ["set transaction_timeout to 300", "set transaction_timeout to 5000; begin", silent],
    "transaction, begun and set in one message": ["set transaction_timeout to 300", "begin; set transaction_timeout to 5000", silent],
    "transaction, off within": ["set transaction_timeout to 300", "begin", "set transaction_timeout to 0", 0.6, "select 1", "commit"],
    "transaction, failed": ["set transaction_timeout to 300", "begin", "select nope", silent],
    "transaction, chained": ["set transaction_timeout to 500", "begin", 0.3, "commit and chain", 0.3, "select 1", silent],
    "transaction, over in time": ["set transaction_timeout to 300", "begin", "commit", 0.5, "select 1", silent],
    "idle in transaction": ["set idle_in_transaction_session_timeout to 300", "begin", silent],
    "idle in failed transaction": ["set idle_in_transaction_session_timeout to 300", "begin", "select nope", silent],
    "idle in transaction, but not for long": ["set idle_in_transaction_session_timeout to 500", "begin", 0.3, "select 1", 0.3, "select 1", "commit", silent],
    "idle session": ["set idle_session_timeout to 300", silent],
    "idle session, not in a transaction": ["set idle_session_timeout to 300", "begin", silent, "commit", silent],
    "lock": ["set lock_timeout to 300", LOCKED, "begin", LOCKED, "select 1", "rollback"],
    "lock and statement, lock first": ["set lock_timeout to 200", "set statement_timeout to 600", LOCKED],
    "lock and statement, statement first": ["set lock_timeout to 600", "set statement_timeout to 200", LOCKED],
    "transaction and statement at once": ["set transaction_timeout to 300", "set statement_timeout to 300", LOCKED],
    "copy, data comes late": ["set transaction_timeout to 300", slow_copy],
    "copy, data comes late, statement": ["set statement_timeout to 300", "begin", slow_copy, "rollback"],
    "copy waits for its client, idle": ["set idle_in_transaction_session_timeout to 300", "begin", copy],
    "idle session, but not for long": ["set idle_session_timeout to 500", 0.3, "select 1", 0.3, "select 1", 0.3, "select 1", silent],
    "open pipeline, idle session": ["set idle_session_timeout to 300", half],
    "open pipeline, transaction": ["set transaction_timeout to 300", half],
    "open pipeline, idle in transaction": ["set idle_in_transaction_session_timeout to 300", half],
    "open pipeline, statement": ["set statement_timeout to 300", half],
}


OVER = ["E SFATAL | C25P04 | Mterminating connection due to transaction timeout", "(closed)"]

# After any error, stock forgets the limit until the transaction is over, though it still holds a snapshot, and while a
# COPY waits for data, stock doesn't look. A client could hold on to old rows for ever that way, so we end it in time.
KEPT = {
    "failed after a savepoint": (["set transaction_timeout to 300", "begin", "savepoint a", "select nope", silent], OVER),
    "back to a savepoint": (["set transaction_timeout to 600", "begin", "savepoint a", 0.4, "select nope", "rollback to a", silent], OVER),
    "copy waits for its client": (["set transaction_timeout to 300", copy], OVER),
    "copy waits for its client, statement": (["set statement_timeout to 300", copy], ["E SERROR | C57014 | Mcanceling statement due to statement timeout", "Z b'I'"]),
}


class Client(Side):
    def until(self, end, wait=5.0):
        self.sock.settimeout(wait)
        out = []
        while True:
            try:
                kind, body = self.read()
            except EOFError:
                return out + ["(closed)"]
            except TimeoutError:
                # What's read after a timeout must come from a new reader.
                self.file = self.sock.makefile("rb")
                return out + ["(silence)"]
            except OSError:
                return out + ["(gone)"]
            if kind in "EN":
                out.append(kind + " " + " | ".join(x.decode() for x in body.split(b"\0") if x and (x[:1] == b"S" or x[:1] not in SKIPPED + b"W")))
            elif kind in "CZDG":
                out.append(kind + " %r" % body)
            if kind == end:
                return out

    def say(self, sql):
        try:
            self.sock.sendall(message("Q", z(sql)))
        except OSError:
            return ["(gone)"]
        return self.until("Z")


def tell(port, steps):
    c, out = Client(port), []
    for x in steps:
        start = time.time()
        if isinstance(x, float):
            time.sleep(x)
            continue
        heard = x(c) if callable(x) else c.say(x)
        out.append((x if isinstance(x, str) else x.__name__, heard, time.time() - start))
        if heard[-1] in ("(closed)", "(gone)"):
            break
    c.sock.close()
    return out


def deaf(port):
    """What a client holds is let go when its time is up, though it doesn't read. Only on our side: stock waits for it."""
    c, other = Client(port), Client(port)
    c.say("drop table if exists big")
    c.say("create table big (a int primary key, b text)")
    for i in range(20):
        c.say("insert into big values " + ", ".join("(%d, '%s')" % (i * 100 + k, "x" * 7000) for k in range(100)))
    c.say("set transaction_timeout to 400")
    c.say("begin; update big set b = '' where a = 1")
    c.sock.sendall(message("Q", z("select * from big")) * 5)
    time.sleep(0.2)
    other.say("set lock_timeout to 100")
    early = other.say("update big set b = '' where a = 1")
    time.sleep(0.5)
    late = other.say("update big set b = '' where a = 1")
    # The rows that were on their way, and no word about why there are no more.
    rest = c.until("nothing")
    fine = "55P03" in early[0] and late[0] == "C b'UPDATE 1\\x00'" and rest[-1] in ("(closed)", "(gone)") and not any(x[0] == "E" for x in rest)
    if not fine:
        print("a client that doesn't read:", early, late, rest[-3:])
    other.say("drop table big")
    return fine


def main():
    wrong = 0
    ports = [int(p) for p in sys.argv[1:3]]
    holders = [Client(p) for p in ports]
    for h in holders:
        h.say("drop table if exists held")
        h.say("create table held (a int primary key, b int)")
        h.say("insert into held values (1, 1), (2, 2)")
        assert h.say("begin; update held set b = 5 where a = 1")[-1] == "Z b'T'"
    with ThreadPoolExecutor(8) as pool:
        both = {name: [pool.submit(tell, p, steps) for p in ports] for name, steps in STORIES.items()}
        for name, asked in both.items():
            a, b = (x.result() for x in asked)
            same = [x[:2] for x in a] == [x[:2] for x in b]
            late = max((abs(x[2] - y[2]) for x, y in zip(a, b)), default=0)
            if not same or late > 0.35:
                wrong += 1
                print(name, "\n  stock:", *a, "\n  ours: ", *b, "\n", sep="\n         ")
        for name, (steps, end) in KEPT.items():
            a, b = (x.result() for x in [pool.submit(tell, p, steps) for p in ports])
            if a[-1][1][-1] != "(silence)" or b[-1][1][-2:] != end:
                wrong += 1
                print(name, a, b, sep="\n   ")
    wrong += not deaf(ports[1])
    for h in holders:
        # Whoever ran out of time left nothing behind.
        print(h.say("rollback"), h.say("update held set b = 7 where a = 1"), h.say("select * from held order by a"), h.say("drop table held"))
    print("%d stories, %d differ" % (len(STORIES) + len(KEPT) + 1, wrong))
    sys.exit(1 if wrong else 0)


main()
