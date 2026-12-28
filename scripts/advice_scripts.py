"""Scripts about advisory locks, for scripts/sql_diff.py. Several sessions take them, wait for each other and go in circles."""

CHOSEN = [
    # one session, which never keeps itself out
    ["select pg_advisory_lock(1), pg_advisory_lock(1), pg_advisory_lock_shared(1), pg_try_advisory_xact_lock(1)", "select pg_advisory_unlock(1), pg_advisory_unlock(1), pg_advisory_unlock(1), pg_advisory_unlock_shared(1), pg_advisory_unlock_shared(1)",
     "select pg_advisory_unlock(2), pg_advisory_unlock_shared(1, 2)", "select pg_advisory_lock(null), pg_try_advisory_lock(null, 1), pg_advisory_unlock(null)", "select pg_advisory_lock(1, 'x')", "select pg_advisory_unlock_all()", "select pg_advisory_lock('7'), pg_advisory_unlock(7::smallint)",
     "select pg_typeof(pg_advisory_lock(3)), pg_advisory_lock(3)::text = '', pg_advisory_lock(3) is null, coalesce(pg_advisory_lock(3)), count(pg_advisory_lock(3)) from generate_series(1, 2)", "select pg_try_advisory_lock(9223372036854775807), pg_try_advisory_lock(-9223372036854775808), pg_try_advisory_lock(-1, -2147483648)",
     "select pg_advisory_unlock(-9223372036854775808), pg_advisory_unlock(9223372036854775807), pg_advisory_unlock(-1, -2147483648), pg_advisory_unlock(-1, 0)", "discard all", "select pg_advisory_unlock(3)"],
    # one number isn't two, and the two have an order
    ["select pg_advisory_lock(1), pg_advisory_lock(1, 2)", "@2 select pg_try_advisory_lock(1), pg_try_advisory_lock(1, 2), pg_try_advisory_lock(0, 1), pg_try_advisory_lock(2, 1), pg_try_advisory_lock(4294967298)", "@2 select pg_advisory_unlock(1), pg_advisory_unlock(4294967298)", "select pg_advisory_unlock_all()", "@2 select pg_try_advisory_lock(1), pg_try_advisory_lock(1, 2)"],
    # shared and alone, and who comes first
    ["select pg_advisory_lock_shared(1)", "@2 select pg_try_advisory_lock_shared(1), pg_try_advisory_lock(1)", "@2 select pg_advisory_unlock_shared(1)", "@2 select pg_advisory_lock(1)", "@3 select pg_try_advisory_lock_shared(1)", "@3 select pg_advisory_lock_shared(1)", "select pg_try_advisory_lock_shared(1), pg_try_advisory_lock(1)", "select pg_advisory_unlock_all()", "@2 select pg_advisory_unlock(1)", "@3 select pg_advisory_unlock_shared(1)"],
    # what ends with the transaction, and what goes with a savepoint
    ["begin", "select pg_advisory_xact_lock(1), pg_advisory_lock(2)", "savepoint a", "select pg_advisory_xact_lock(3), pg_advisory_xact_lock(1), pg_advisory_lock(4)", "@2 select pg_try_advisory_lock(1), pg_try_advisory_lock(2), pg_try_advisory_lock(3), pg_try_advisory_lock(4)", "rollback to a", "@2 select pg_try_advisory_lock(1), pg_try_advisory_lock(2), pg_try_advisory_lock(3), pg_try_advisory_lock(4)",
     "@2 select pg_advisory_xact_lock(1)", "select pg_advisory_unlock(1), pg_advisory_unlock(2)", "rollback", "@3 select pg_try_advisory_lock(4), pg_try_advisory_lock(2)", "select pg_advisory_unlock(4)", "@3 select pg_try_advisory_lock(4)"],
    ["begin", "savepoint a", "select pg_advisory_xact_lock(1)", "@2 select pg_advisory_lock(1)", "rollback to a", "@2 select pg_advisory_unlock(1)", "savepoint b", "select pg_advisory_xact_lock(1)", "@2 select pg_advisory_lock(1)", "select 1 / 0", "@2 select pg_advisory_unlock(1)", "rollback", "select pg_try_advisory_lock(1)"],
    # circles: of two, of three, with a session that has no transaction, and with rows and tables
    ["select pg_advisory_lock(1)", "@2 select pg_advisory_lock(2)", "select pg_advisory_lock(2)", "@2 select pg_advisory_lock(1)", "@2 select pg_advisory_unlock_all()", "select pg_advisory_unlock_all()"],
    ["begin", "@2 begin", "@3 begin", "select pg_advisory_xact_lock(1)", "@2 select pg_advisory_xact_lock(2)", "@3 select pg_advisory_xact_lock_shared(3)", "select pg_advisory_xact_lock(2)", "@2 select pg_advisory_xact_lock(3)", "@3 select pg_advisory_xact_lock_shared(1)", "@3 rollback", "@2 commit", "commit"],
    ["create table t (a int primary key, b int)", "insert into t values (1, 1), (2, 2)", "select pg_advisory_lock(1)", "@2 begin", "@2 update t set b = 5 where a = 1", "@2 select pg_advisory_lock(1)", "update t set b = 6 where a = 1", "@2 rollback", "select * from t order by a"],
    ["create table t (a int primary key, b int)", "insert into t values (1, 1), (2, 2)", "select pg_advisory_lock(1)", "@2 begin", "@2 update t set b = 5 where a = 1", "update t set b = 6 where a = 1", "@2 select pg_advisory_lock(1)", "@2 rollback", "select pg_advisory_unlock(1)", "select * from t order by a"],
    # one at a time does what must be done once, and jobs that nobody else has
    ["create table t (a int primary key, b text)", "begin", "select pg_advisory_xact_lock(7)", "insert into t select 1, 'first' where not exists (select 1 from t)", "@2 begin", "@2 select pg_advisory_xact_lock(7)", "commit", "@2 insert into t select 2, 'second' where not exists (select 1 from t)", "@2 commit", "select * from t"],
    ["create table jobs (id int primary key, done bool)", "insert into jobs select i, false from generate_series(1, 5) i", "begin", "@2 begin", "select id from jobs where pg_try_advisory_xact_lock(id) order by id limit 2", "@2 select id from (select id from jobs order by id offset 0) j where pg_try_advisory_xact_lock(id) limit 2", "commit", "@2 commit"],
    ["begin read only", "select pg_advisory_lock(1), pg_advisory_xact_lock(2)", "@2 begin isolation level serializable read only", "@2 select pg_try_advisory_lock(1), pg_try_advisory_xact_lock(2)", "commit", "@2 select pg_try_advisory_xact_lock(2)", "@2 commit"],
    # doing nothing for a while
    ["select pg_sleep(0.001), pg_sleep(0), pg_sleep(-1), pg_sleep(null), pg_sleep('nan'), pg_sleep_for('1 millisecond'), pg_sleep_for('-1 day'), pg_sleep_until('2000-01-01'), pg_sleep_until('-infinity')", "select i, pg_sleep(0.001) from generate_series(1, 3) i", "select 'x' || pg_sleep(0), pg_sleep(0)::text, pg_sleep(0)::varchar(3)",
     "select distinct pg_sleep(0)", "select pg_sleep(0) order by 1", "select pg_sleep(0) = pg_sleep(0)", "select pg_sleep(0)::int", "select 'x'::void", "create table t (a void)", "select max(pg_sleep(0))", "select array[pg_sleep(0)]", "select pg_sleep(0) union all select pg_sleep(0)", "select null::void", "select x is null from pg_sleep(0) x"],
]

NUMBERS = ["1", "2", "3", "1, 2"]


def call(r):
    k = r.random()
    if k < 0.2:
        return "pg_advisory_unlock%s(%s)" % (r.choice(["", "", "_shared"]), r.choice(NUMBERS))
    if k < 0.25:
        return "pg_advisory_unlock_all()"
    return "pg_%sadvisory_%slock%s(%s)" % (r.choice(["", "try_"]), r.choice(["", "xact_"]), r.choice(["", "", "_shared"]), r.choice(NUMBERS))


def script(r):
    out = ["create table t (a int primary key, b int)", "insert into t values (1, 1), (2, 2), (3, 3)"]
    for _ in range(r.randint(8, 25)):
        k = r.random()
        if k < 0.55:
            s = "select " + ", ".join(call(r) for _ in range(r.choice([1, 1, 1, 2])))
        elif k < 0.65:
            s = "begin"
        elif k < 0.72:
            s = "savepoint s"
        elif k < 0.78:
            s = "rollback to s"
        elif k < 0.88:
            s = r.choice(["commit", "rollback"])
        else:
            s = "update t set b = b + 1 where a = %d" % r.randint(1, 3)
        out.append("@%d %s" % (r.randint(1, 3), s))
    # Whoever still waits is let go one by one.
    out += ["@%d %s" % (i, s) for _ in range(3) for s in ("rollback", "select pg_advisory_unlock_all()") for i in (1, 2, 3)]
    return out
