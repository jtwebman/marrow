"""Lets the same few sessions LISTEN and NOTIFY on two servers, and reports every difference in what each hears.
Usage: notify_diff.py SEED SCRIPTS PORT_A PORT_B"""
import random
import select
import sys

import psycopg

PEOPLE = 3
CHANNELS = ["a", "b", '"C d"', "ünï", "b"]
TEXTS = ["x", "y", "", "it''s", "ünï €", "z" * 500]
# Every session listens to it, but for this script nobody hears of it. Once it came, so did all that was said before.
FENCE = "fence"


def name(channel):
    return channel.strip('"')


def said(r):
    channel, text = r.choice(CHANNELS), r.choice(TEXTS)
    return r.choice([
        f"notify {channel}, '{text}'", f"notify {channel}", f"notify {channel}, '{text}'",
        f"select pg_notify('{name(channel)}', '{text}')",
        f"select pg_notify('{name(channel)}', n || '{text[:9]}') from generate_series(1, {r.randint(0, 4)}) n",
        f"select pg_notify(c, n::text) from (values ('a', 1), ('b', 2), ('a', 1), ('nobody', 3)) x (c, n) where n < {r.randint(1, 4)}",
        f"with x as (insert into t select n from generate_series(1, 3) n returning n) select pg_notify('{name(channel)}', n::text) from x",
        f"notify {channel}, '1'; notify {channel}, '{text}'; notify {channel}, '1'",
    ])


ODD = [
    "notify", "notify a b", "notify a,", "notify a, b", "notify a, 5", "notify a, null", "notify a.b", "listen", "listen *", "listen a, b", "listen 'a'", 'listen ""',
    "unlisten", "unlisten a, b", "unlisten nobody", "select pg_notify('', 'x')", "select pg_notify(null, 'x')", "select pg_notify('a', null)",
    "select pg_notify(repeat('a', 63), 'x')", "select pg_notify(repeat('a', 64), 'x')", "select pg_notify('a', repeat('x', 7999))", "select pg_notify('a', repeat('x', 8000))",
    "select pg_notify('a')", "select pg_notify(1, 2)", "prepare p as notify a", "explain listen a", "notify a, U&'\\0061'", "notify a, E'\\n'", "notify a, $$x$$",
    "select pg_notify('a', 'x') where false", "select count(pg_notify('a', n::text)) from generate_series(1, 3) n", "select 1 where pg_notify('a', 'w') is not null",
    "begin read only; notify a, 'ro'; listen b; commit", "select pg_notification_queue_usage() between 0 and 0.1", "select pg_typeof(pg_notification_queue_usage()), pg_typeof(pg_listening_channels())",
    "select x || '!' from pg_listening_channels() x order by 1", "select count(*) from pg_listening_channels()", "select pg_listening_channels(), 1 limit 0", "discard all", f"listen {'long' * 20}",
    f"notify {'long' * 20}", f"select pg_notify('{('long' * 20)[:63]}', 'cut')",
]


def statement(r):
    kind = r.random()
    if kind < 0.40:
        return said(r)
    if kind < 0.55:
        return f"listen {r.choice(CHANNELS)}"
    if kind < 0.60:
        return f"unlisten {r.choice(CHANNELS)}"
    if kind < 0.62:
        return "unlisten *"
    if kind < 0.72:
        return "begin"
    if kind < 0.80:
        return r.choice(["commit", "commit", "rollback", "commit and chain"])
    if kind < 0.90:
        return r.choice(["savepoint s", "rollback to s", "release s", "savepoint s2", "rollback to s2"])
    if kind < 0.92:
        return "select 1/0"
    if kind < 0.95:
        return "select x from pg_listening_channels() x order by x"
    return r.choice(ODD)


class Side:
    def __init__(self, port):
        self.where = f"host=127.0.0.1 port={port} user=postgres"
        with psycopg.connect(self.where, autocommit=True) as c:
            c.execute("drop table if exists t")
            c.execute("create table t (a int)")
        self.fences = 0

    def begin(self):
        self.all = [psycopg.connect(self.where, autocommit=True).pgconn for _ in range(PEOPLE)]
        self.who = {c.backend_pid: i for i, c in enumerate(self.all)}
        self.fencer = psycopg.connect(self.where, autocommit=True)
        for c in self.all:
            c.exec_(f"listen {FENCE}".encode())

    def end(self):
        for c in self.all:
            c.finish()
        self.fencer.close()

    def heard(self, c):
        """What came, and whether the last fence did."""
        out, last = [], False
        while (n := c.notifies()) is not None:
            if n.relname.decode() == FENCE:
                last = n.extra.decode() == str(self.fences)
            else:
                out.append((self.who.get(n.be_pid, "?"), n.relname.decode(), n.extra.decode()))
        return out, last

    def say(self, i, text):
        """The answer, what the session heard with it, and then what everyone heard by the next fence."""
        c = self.all[i]
        c.send_query(text.encode())
        results = []
        while (x := c.get_result()) is not None:
            code = x.error_field(psycopg.pq.DiagnosticField.SQLSTATE)
            rows = [[(x.get_value(a, b) or b"\\N").decode() for b in range(x.nfields)] for a in range(x.ntuples)]
            results.append((code.decode() if code else x.command_status.decode(), [x.ftype(b) for b in range(x.nfields)], rows))
        # libpq has read up to ReadyForQuery by now, so its own are among them.
        own, _ = self.heard(c)
        own = [n for n in own if n[0] == i]
        # Discarding everything, it also stopped listening to the fence.
        if c.transaction_status == psycopg.pq.TransactionStatus.IDLE:
            c.exec_(f"listen {FENCE}".encode())
        return results, own

    def fence(self):
        self.fences += 1
        self.fencer.execute(f"notify {FENCE}, '{self.fences}'")
        out = []
        for c in self.all:
            got = []
            if c.transaction_status == psycopg.pq.TransactionStatus.IDLE:
                is_last = False
                while not is_last:
                    if not select.select([c.socket], [], [], 10)[0]:
                        got.append("nothing came for 10 seconds")
                        break
                    c.consume_input()
                    more, is_last = self.heard(c)
                    got += more
            out.append(got)
        return out


def visible_channels(answer):
    """Without the fence, which is only ours."""
    results, own = answer
    return [(tag if not tag.startswith("SELECT") else "SELECT", types, [row for row in rows if row != [FENCE] and row != [FENCE + "!"]]) for tag, types, rows in results], own


def main():
    r = random.Random(int(sys.argv[1]))
    sides = [Side(p) for p in sys.argv[3:5]]
    asked, heard, wrong = 0, 0, 0
    for _ in range(int(sys.argv[2])):
        for s in sides:
            s.begin()
        done = [f"@{i} listen {r.choice(CHANNELS)}" for i in range(PEOPLE) for _ in range(r.randint(0, 3))]
        for line in done:
            for s in sides:
                s.say(int(line[1]), line[3:])
        for _ in range(r.randint(5, 25)):
            i, text = r.randrange(PEOPLE), statement(r)
            done.append(f"@{i} {text}")
            asked += 1
            answers = [visible_channels(s.say(i, text)) for s in sides]
            # Now and then several statements come before anyone looks.
            news = [s.fence() for s in sides] if r.random() < 0.7 else [None, None]
            heard += sum(len(x) for x in news[0] or []) + len(answers[0][1])
            if answers[0] != answers[1] or news[0] != news[1]:
                wrong += 1
                print("\n".join(done))
                print(f"  stock: {answers[0]} {news[0]}\n  ours:  {answers[1]} {news[1]}\n")
                break
        for s in sides:
            s.end()
        if wrong >= 10:
            break
    print(f"{asked} statements of sessions that listen, {heard} notifications, {wrong} differ")
    sys.exit(1 if wrong or heard < asked / 10 else 0)


main()
