"""What an ordinary program does with psycopg. Run by scripts/drivers.sh against stock and Marrow, which must print the same.

app.py CONNECTION_STRING
"""
import asyncio
import datetime as dt
import enum
import sys
import threading
import time
import uuid
from decimal import Decimal

import psycopg
from psycopg.types.json import Json, Jsonb
from psycopg import sql
from psycopg.rows import class_row, dict_row, namedtuple_row
from psycopg.types.enum import EnumInfo, register_enum

UTC = dt.timezone.utc
where = sys.argv[1]


def step(name):
    print("==", name)


def failing(f, *args, **more):
    try:
        f(*args, **more)
        print("no error")
    except psycopg.Error as e:
        d = e.diag
        print(type(e).__name__, d.sqlstate, d.message_primary, d.message_detail, d.message_hint, d.statement_position, d.context if "COPY" in (d.context or "") else None)


class Mood(enum.Enum):
    SAD = "sad"
    OK = "so so"
    HAPPY = "it's \u00fcber, {good}"


VALUES = {
    "bool": [True, False],
    "smallint": [0, -32768, 32767],
    "int": [0, 7, -2147483648, 2147483647],
    "bigint": [0, -(2**63), 2**63 - 1],
    "float8": [0.0, 1.5, -1e300, 5e-324, float("inf"), 0.1 + 0.2],
    "numeric": [Decimal("0"), Decimal("1.50"), Decimal("-12345678901234567890.123456789"), Decimal("1e-20"), Decimal("NaN")],
    "numeric(8,2)": [Decimal("1.005"), Decimal("-999999.99")],
    "text": ["", "it's", "caf\u00e9 \U0001f600", "a\tb\n\\", "x" * 70000],
    "varchar(5)": ["abcde", ""],
    "char(5)": ["abcde", "", "a ", "\u00e9"],
    "bpchar": ["b  ", "b", ""],
    "timestamp": [dt.datetime(2000, 1, 1), dt.datetime(1969, 12, 31, 23, 59, 59, 999999), dt.datetime(9999, 12, 31)],
    "timestamptz": [dt.datetime(2026, 12, 27, 9, 30, tzinfo=UTC), dt.datetime(1, 1, 2, tzinfo=dt.timezone(dt.timedelta(hours=5, minutes=30)))],
    "date": [dt.date(2026, 12, 27), dt.date(1, 1, 1), dt.date(9999, 12, 31)],
    "time": [dt.time(0, 0), dt.time(23, 59, 59, 999999)],
    "interval": [dt.timedelta(0), dt.timedelta(days=-3, seconds=7200, microseconds=5), dt.timedelta(days=400)],
    "bytea": [b"", b"\x00\xff\\'", bytes(range(256)) * 300],
    "uuid": [uuid.UUID(int=0), uuid.UUID("a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11")],
    "real": [0.0, 1.5, 0.1, -3.4e38, float("inf")],
    "oid": [0, 4294967295, 16777217],
    "name": ["pg_class", "", "n" * 80],
    '"char"': ["r", "\\101", ""],
    "int[]": [[], [1, None, 3], [[1, 2], [3, 4]]],
    "text[]": [["a", 'say "hi"', None, "NULL", "", "x,y", "{}"], ["caf\u00e9"]],
    "uuid[]": [[uuid.UUID(int=0)], []],
    "numeric(8,2)[]": [[Decimal("1.005"), Decimal("7")]],
    "timestamptz[]": [[dt.datetime(2026, 12, 27, 9, 30, tzinfo=UTC), None]],
    "bool[]": [[True, None, False]],
    "float8[]": [[0.5, -1e300]],
    "date[]": [[dt.date(2026, 12, 27), None]],
    "interval[]": [[dt.timedelta(days=1), dt.timedelta(hours=-1)]],
    "bytea[]": [[b"a\x00", None, b""]],
    "json": [Json({"a": [1, 2.5, None, True], "caf\u00e9": {"b": "\U0001f600"}}), Json([]), Json("x")],
    "jsonb": [Jsonb({"bb": 1, "a": [1, 2.5, None], "c": {}}), Jsonb(None), Jsonb([{"x": "y" * 70000}])],
    "jsonb[]": [[Jsonb({"a": 1}), None]],
}

with psycopg.connect(where, autocommit=True) as conn:
    conn.execute("drop table if exists people, every, pairs")

    step("every type, there and back")
    names = ["c%d" % i for i in range(len(VALUES))]
    conn.execute("create table every (id int primary key, %s)" % ", ".join("%s %s" % x for x in zip(names, VALUES)))
    for binary in (False, True):
        mark = "%b" if binary else "%s"
        for i in range(max(map(len, VALUES.values())) + 1):
            row = [v[i] if i < len(v) else None for v in VALUES.values()]
            got = conn.execute("insert into every values (%s) returning *" % ", ".join([mark] * (len(row) + 1)), [i + 100 * binary] + row, binary=binary).fetchone()
            print([x if not isinstance(x, (str, bytes)) or len(x) < 100 else len(x) for x in got])
        cur = conn.execute("select * from every order by id", binary=binary)
        print([(c.name, c.type_code, c.internal_size, c.precision, c.scale) for c in cur.description])
        for row in cur:
            print([type(x).__name__ if x != x or isinstance(x, (str, bytes)) and len(x) > 99 else x for x in row])
    for kind, name in zip(VALUES, names):
        for v in VALUES[kind] if kind != "json" else []:
            # A list of small numbers goes as `int2[]`, which has no `=` with `int4[]`.
            mark = sql.SQL("%s::" + kind if kind.endswith("[]") else "%s")
            print(kind, conn.execute(sql.SQL("select count(*), min(id) from every where {} = {}").format(sql.Identifier(name), mark), [v]).fetchone())

    step("dates")
    conn.execute("create table visits (id int primary key, day date not null default current_date, at timestamptz not null default now(), took interval)")
    for i in range(1, 8):
        conn.execute("insert into visits values (%s, %s, %s, %s)", [i, dt.date(2026, 1, 28) + dt.timedelta(days=i), dt.datetime(2026, 1, 28, 22, tzinfo=UTC) + dt.timedelta(hours=25 * i), dt.timedelta(minutes=17 * i)])
    show = lambda q, *a: print(conn.execute(q, a).fetchall())
    show("select id from visits where day >= %s and day < %s order by id", dt.date(2026, 1, 30), dt.date(2026, 2, 2))
    show("select id from visits where at > %s - interval '2 days' order by id", dt.datetime(2026, 2, 4, tzinfo=UTC))
    show("select id from visits where at > %s + %s order by id", dt.datetime(2026, 2, 1, tzinfo=UTC), dt.timedelta(days=1))
    show("select count(*), sum(took), avg(took), max(day) - min(day), max(at) from visits where date_trunc('month', at) = '2026-02-01Z'")
    show("select extract(dow from day), day + 1, day - %s, took * 2 from visits where id = 3", dt.date(2026, 1, 1))
    show("insert into visits (id) values (9) returning day = current_date, at = now(), took")
    show("select id from visits where day = any (%s) order by id", [dt.date(2026, 1, 30), dt.date(2026, 2, 1)])
    conn.execute("drop table visits")

    step("lists")
    conn.execute("create table posts (id int primary key, tags text[] not null default '{}', scores int[])")
    conn.cursor().executemany("insert into posts values (%s, %s, %s)", [(1, ["a", "b"], [1, 2]), (2, [], None), (3, ["b"], [5])])
    for binary in (False, True):
        ask = lambda q, *a: print(q, conn.execute(q, a, binary=binary).fetchall())
        ask("select id from posts where id = any (%s) order by id", [1, 3, 9])
        ask("select id from posts where id <> all (%s) order by id", [1, 3, 9])
        ask("select id from posts where id = any (%s)", [])
        ask("select id from posts where %s = any (tags) order by id", "b")
        ask("select id, tags from posts where tags @> %s order by id", ["b"])
        ask("select id from posts where tags && %s::text[] order by id", ["a", "z"])
        ask("select tags || %s::text, cardinality(tags), tags[1], scores[1:1] from posts order by id", "new")
        ask("update posts set tags = array_append(tags, %s) where id = %s returning old.tags, new.tags", "c", 2)
        ask("update posts set scores[2] = %s where id = 3 returning scores", 6)
    failing(conn.execute, "select id from posts where id = any (%s)", ["x"])
    failing(conn.execute, "insert into posts values (4, null)")
    conn.execute("drop table posts")

    step("an enum")
    conn.execute("drop table if exists days")
    conn.execute("drop type if exists mood")
    conn.execute(sql.SQL("create type mood as enum ({})").format(sql.SQL(", ").join(sql.Literal(m.value) for m in Mood)))
    conn.execute("create table days (id int primary key, felt mood not null default 'so so', all_day mood[], check (felt <> 'sad' or id < 100))")
    print(conn.execute("insert into days values (1, %s, %s), (2, default, null) returning felt, all_day", ["sad", ["sad", None, "it's \u00fcber, {good}"]]).fetchall())
    info = EnumInfo.fetch(conn, "mood")
    print(info.name, info.labels, info.oid > 0, info.array_oid > 0, info.regtype)
    register_enum(info, conn, Mood, mapping={m: m.value for m in Mood})
    for binary in (False, True):
        mark = "%b" if binary else "%s"
        ask = lambda q, *a: print(q, conn.execute(q, a, binary=binary).fetchall())
        for m in Mood:
            ask("insert into days values ((select max(id) + 1 from days), " + mark + ", " + mark + ") returning felt, all_day", m, [Mood.HAPPY, m])
        ask("select id, felt from days where felt > %s order by felt desc, id", Mood.SAD)
        ask("select id from days where felt = any (%s) order by id", [Mood.SAD, Mood.OK])
        ask("select id from days where %s = any (all_day) order by id", Mood.OK)
        ask("select felt, count(*), max(all_day) from days group by felt order by felt")
        ask("select enum_range(null::mood), max(felt), felt::text from days group by felt order by felt limit 1")
        ask("update days set felt = %s, all_day = all_day || %s where id = 2 returning old.felt, new.felt, all_day", Mood.HAPPY, Mood.SAD)
        ask("select %s::mood < %s::mood", Mood.HAPPY, Mood.OK)
    for i in range(8):
        print(conn.execute("select felt from days where id = %s", [i], prepare=True).fetchall(), end=" ")
    print()
    failing(conn.execute, "insert into days values (50, %s)", ["glad"])
    failing(conn.execute, "insert into days values (200, %s)", [Mood.SAD])
    failing(conn.execute, "select id from days where felt = %s::text", ["sad"])
    for binary in ("", " (format binary)"):
        with conn.cursor() as cur:
            with cur.copy("copy days (id, felt) from stdin" + binary) as copy:
                copy.set_types(["int4", "mood"])
                for i, m in enumerate(Mood):
                    copy.write_row((20 + i, m))
            with cur.copy("copy (select id, felt, all_day from days order by id desc limit 5) to stdout" + binary) as copy:
                copy.set_types(["int4", "mood", "mood[]"])
                print(list(copy.rows()))
        conn.execute("delete from days where id >= 20")
    conn.execute("alter type mood add value 'glad' before 'so so'")
    conn.execute("alter type mood rename value 'sad' to 'blue'")
    print(EnumInfo.fetch(conn, "mood").labels, conn.execute("insert into days values (60, 'glad'), (61, 'blue') returning felt::text").fetchall())
    failing(conn.execute, "drop type mood")
    conn.execute("drop type mood cascade")
    print(conn.execute("select * from days order by id limit 2").fetchall(), EnumInfo.fetch(conn, "mood"))
    conn.execute("drop table days")

    step("xid only takes its own")
    conn.execute("create table marks (x xid)")
    failing(conn.execute, "insert into marks values (%s)", [7])
    failing(conn.execute, "insert into marks values (%s)", ["7"], binary=True)
    conn.execute("insert into marks values (%s), (%s::xid)", ["7", "4294967295"])
    for binary in (False, True):
        print(conn.execute("select x, x = %s from marks where x <> %s", [7, 0], binary=binary).fetchall())
    conn.execute("drop table marks")

    step("rows as objects")
    conn.execute("create table people (id int primary key, name text not null unique, born timestamp, score numeric(6,2) default 0 check (score >= 0))")
    with conn.cursor(row_factory=dict_row) as cur:
        cur.executemany("insert into people (id, name, score) values (%s, %s, %s)", [(i, "p%d" % i, Decimal(i) / 4) for i in range(1, 51)])
        print(cur.rowcount)
        cur.executemany("insert into people (id, name) values (%(id)s, %(name)s) returning id, name, score", [{"id": i, "name": "q%d" % i} for i in (60, 61)], returning=True)
        while True:
            print(cur.fetchall())
            if not cur.nextset():
                break
        print(cur.execute("select id, name from people where name like %s" if False else "select id, name from people where id < %s order by id", [4]).fetchall())
    with conn.cursor(row_factory=namedtuple_row) as cur:
        print(cur.execute("select count(*) as n, sum(score) as total, max(name) as last from people").fetchone())

    step("the same query often, which gets prepared")
    for i in range(1, 30):
        print(conn.execute("select name, score from people where id = %s", [i], binary=i % 2 == 0).fetchall(), end=" ")
    print()
    for i in range(8):
        print(conn.execute("update people set score = score + %s where id = %s returning score", [Decimal("0.25"), i], prepare=True).fetchall(), end=" ")
    print()

    step("mistakes")
    failing(conn.execute, "selec 1")
    failing(conn.execute, "select nope from people")
    failing(conn.execute, "select * from nope")
    failing(conn.execute, "insert into people values (%s, %s)", [1, "again"])
    failing(conn.execute, "insert into people values (%s, %s)", [900, "p1"])
    failing(conn.execute, "insert into people (id) values (%s)", [901])
    failing(conn.execute, "update people set score = %s where id = 1", [Decimal(-1)])
    failing(conn.execute, "update people set score = %s where id = 1", [Decimal(100000)])
    failing(conn.execute, "select 1 / %s::int", [0])
    failing(conn.execute, "select * from people where id = %s", ["x"])
    failing(conn.execute, "select %s::int2", [70000])
    print(conn.execute("select count(*) from people").fetchone(), conn.info.transaction_status.name)

    step("tables change under a prepared query")
    for i in range(7):
        conn.execute("select * from pairs" if i else "create table pairs (a int primary key)", prepare=bool(i))
    conn.execute("drop table pairs")
    conn.execute("create table pairs (a int primary key, b text)")
    failing(conn.execute, "select * from pairs", prepare=True)

with psycopg.connect(where) as conn:
    step("transactions")
    conn.execute("insert into people (id, name) values (200, 'gone')")
    print(conn.info.transaction_status.name)
    conn.rollback()
    print(conn.info.transaction_status.name, conn.execute("select count(*) from people where id = 200").fetchone())
    conn.commit()
    with conn.transaction():
        conn.execute("insert into people (id, name) values (201, 'stays')")
        try:
            with conn.transaction():
                conn.execute("insert into people (id, name) values (202, 'inner')")
                conn.execute("insert into people (id, name) values (203, 'inner')")
        except psycopg.errors.UniqueViolation as e:
            print("undone:", e.diag.message_detail)
        with conn.transaction(force_rollback=True):
            print(conn.execute("delete from people").rowcount)
    print(conn.execute("select count(*), max(id) from people").fetchone())
    conn.commit()
    failing(conn.execute, "select 1/0")
    failing(conn.execute, "select 1")
    print(conn.info.transaction_status.name)
    conn.rollback()
    # After a rollback, psycopg may tell the server to forget what it prepared.
    for i in range(12):
        print(conn.execute("select id from people where id = %s", [i]).fetchone(), end=" ")
    print()
    conn.commit()
    conn.isolation_level = psycopg.IsolationLevel.REPEATABLE_READ
    conn.read_only = True
    print(conn.execute("select count(*) from people").fetchone())
    failing(conn.execute, "delete from people")
    conn.rollback()

with psycopg.connect(where) as conn:
    step("named cursors")
    for binary in (False, True):
        with conn.cursor("some", binary=binary) as cur:
            cur.itersize = 7
            cur.execute("select id, name, score from people where id < %s order by id", [30])
            print([(c.name, c.type_code) for c in cur.description], cur.rowcount)
            print(cur.fetchone(), cur.fetchmany(3), cur.rownumber)
            conn.execute("update people set name = name || '!' where id < 10")
            print([r[0] for r in cur], cur.fetchone())
    with conn.cursor("back", scrollable=True, row_factory=dict_row) as cur:
        cur.execute("select id, name from people order by id")
        print(cur.fetchmany(2))
        cur.scroll(10)
        print(cur.fetchone())
        cur.scroll(-5)
        print(cur.fetchone())
        cur.scroll(0, mode="absolute")
        print(cur.fetchmany(2), len(cur.fetchall()))
    with conn.cursor("onward", scrollable=False) as cur:
        cur.execute("select id from people order by id")
        failing(cur.scroll, -1)
    conn.rollback()
    held = conn.cursor("held", withhold=True)
    held.execute("select id from people order by id")
    print(held.fetchmany(3))
    conn.commit()
    conn.execute("delete from people where id > 100")
    print(held.fetchmany(3), len(held.fetchall()))
    print(conn.execute("select name, is_holdable, is_scrollable from pg_cursors order by name").fetchall())
    held.close()
    print(conn.execute("select count(*) from pg_cursors").fetchone())
    conn.rollback()
    failing(conn.cursor("wrong").execute, "select nope from people")
    conn.rollback()
    gone = conn.cursor("gone")
    gone.execute("select id from people")
    conn.commit()
    failing(gone.fetchone)
    conn.rollback()
    with conn.transaction():
        with conn.cursor("odd name; \"quoted\"") as cur:
            cur.execute("select 1")
            print(cur.fetchall())

with psycopg.connect(where, autocommit=True) as conn:
    step("COPY")
    conn.execute("drop table if exists loads")
    conn.execute("create table loads (id int primary key, name text, at timestamptz, score numeric, ok bool default true)")
    some = [(i, None if i % 7 == 0 else "name\t%d\\\n" % i, dt.datetime(2026, 1, 1, tzinfo=UTC) + dt.timedelta(hours=i), Decimal(i) / 8) for i in range(1, 2001)]
    for binary in ("", " (format binary)"):
        with conn.cursor() as cur:
            with cur.copy("copy loads (id, name, at, score) from stdin" + binary) as copy:
                copy.set_types(["int4", "text", "timestamptz", "numeric"])
                for row in some:
                    copy.write_row(row)
            print(cur.rowcount, cur.statusmessage)
            print(cur.execute("select count(*), count(name), sum(score), min(at), max(at) from loads").fetchone())
            with cur.copy("copy (select id, name, at, score, ok from loads order by id desc limit 5) to stdout" + binary) as copy:
                copy.set_types(["int4", "text", "timestamptz", "numeric", "bool"])
                for row in copy.rows():
                    print(row)
            with cur.copy("copy loads to stdout" + binary) as copy:
                print(sum(len(x) for x in copy))
        conn.execute("truncate loads")

    def load(text, data):
        with conn.cursor() as cur, cur.copy(text) as copy:
            copy.write(data)

    failing(load, "copy loads (id) from stdin", "1\n2\nx\n")
    failing(load, "copy loads (id) from stdin", "1\n2\n1\n")
    failing(load, "copy loads (id, nope) from stdin", "1\n")
    try:
        with conn.cursor() as cur, cur.copy("copy loads (id) from stdin") as copy:
            copy.write("5\n")
            raise ValueError("changed my mind")
    except ValueError as e:
        print(e, conn.info.transaction_status.name, conn.execute("select count(*) from loads").fetchone())

    step("pipelines")
    with conn.pipeline() as p:
        all = [conn.execute("select %s::int + id from people where id = %s", [i, i]) for i in range(1, 6)]
        p.sync()
        late = conn.execute("insert into people (id, name) values (300, 'piped') returning name")
        print([c.fetchall() for c in all], late.fetchall())
    try:
        with conn.pipeline():
            conn.execute("insert into people (id, name) values (301, 'undone')")
            conn.execute("select 1/0")
            conn.execute("select 5")
    except psycopg.Error as e:
        print(type(e).__name__, e.diag.message_primary)
    print(conn.execute("select count(*) from people where id >= 300").fetchone())

    step("rows as they come")
    with conn.cursor() as cur:
        n = 0
        for row in cur.stream("select a.id, a.name from people a where a.id > %s order by a.id", [10]):
            n += row[0]
        print(n)

    step("several at once")
    conn.execute("update people set score = 0")

    def add(k):
        with psycopg.connect(where) as c:
            for i in range(25):
                with c.transaction():
                    old = c.execute("update people set score = score + 1 where id = %s returning score", [1 + (i + k) % 3]).fetchone()
                    c.execute("update people set score = score + 1 where id = 10")

    threads = [threading.Thread(target=add, args=[k]) for k in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    print(conn.execute("select id, score from people where score > 0 order by id").fetchall())

    step("waiting and cancelling")
    with psycopg.connect(where) as other:
        other.execute("update people set score = 5 where id = 1")
        timer = threading.Timer(0.3, conn.cancel_safe)
        timer.start()
        failing(conn.execute, "update people set score = 6 where id = 1")
        timer.join()
        other.rollback()
    print(conn.execute("select 'still fine'").fetchone())
    step("notifications")
    conn.execute("listen mychan")
    with psycopg.connect(where, autocommit=True) as other:
        other.execute("notify mychan, 'hey'")
        for payload in ("one", "two", "two"):
            other.execute("select pg_notify(%s, %s)", ["mychan", payload])
        with other.transaction():
            other.execute("notify mychan, 'twice'")
            other.execute("notify mychan, 'twice'")
            other.execute("notify mychan, 'stop'")
        failing(lambda: other.execute("select pg_notify('', 'x')"))
        for n in (gen := conn.notifies()):
            print(n.channel, n.payload, n.pid == other.info.backend_pid)
            if n.payload == "stop":
                gen.close()
        print(list(conn.notifies(timeout=0.05)))
        # One that's told by a callback, while it does something else.
        conn.add_notify_handler(lambda n: print("handler:", n.payload))
        other.execute("notify mychan, 'while busy'")
        conn.execute("select pg_sleep(0.2)")
        conn.execute("begin")
        conn.execute("notify mychan, 'its own'")
        conn.execute("commit")
        conn.execute("select 1")
    conn.execute("unlisten *")

    async def worker():
        async with await psycopg.AsyncConnection.connect(where, autocommit=True) as a:
            await a.execute("listen jobs")
            conn.execute("select pg_notify('jobs', n::text) from generate_series(1, 300) n")
            got = [n.payload async for n in a.notifies(timeout=5, stop_after=300)]
            print(len(got), got[:3], got[-1])

    asyncio.run(worker())
    step("who is connected")
    everyone = """select state, wait_event_type, wait_event, usename, datid = (select oid from pg_database where datname = current_database()), usesysid::regrole, application_name, client_addr, client_hostname,
        client_port > 0, backend_start < query_start, xact_start is not null, xact_start <= query_start, query_start <= state_change, backend_xid is not null, leader_pid, query, backend_type
        from pg_stat_activity where application_name like 'who %' order by application_name"""
    with psycopg.connect(where, application_name="who a") as a, psycopg.connect(where, application_name="who b", autocommit=True) as b:
        def look(what):
            time.sleep(0.2)
            print(what, conn.execute(everyone).fetchall())

        def runs(sql):
            t = threading.Thread(target=lambda: failing(b.execute, sql))
            t.start()
            time.sleep(0.2)
            return t

        look("just came")
        a.execute("select %s::int", [1])
        look("in a transaction")
        a.execute("update people set score = 1 where id = 1")
        look("changed something")
        t = runs("update people set score = 2 where id = 1")
        look("waits for a row")
        failing(a.execute, "select 1 / 0")
        t.join()
        look("failed")
        a.rollback()
        look("rolled back")
        a.execute("select pg_advisory_xact_lock(5)")
        a.execute("lock table people")
        for sql in ("select pg_advisory_lock(5)", "select count(*) from people", "select pg_sleep(5)"):
            t = runs(sql)
            look(sql)
            b.cancel()
            t.join()
        a.rollback()
        with b.cursor().copy("copy people from stdin"):
            look("copies")
        a.execute("set application_name to 'who c'")
        a.commit()
        look("another name")
        print(conn.execute("select count(*) = 2, bool_or(g.gss_authenticated), bool_or(g.encrypted), bool_or(s.ssl), min(s.version) from pg_stat_activity a join pg_stat_gssapi g using (pid) join pg_stat_ssl s using (pid) where application_name like 'who %'").fetchall())
    look("gone")
    conn.execute("drop table people, every, pairs")
print("done")
