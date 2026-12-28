"""Scripts about DECLARE, FETCH, MOVE and CLOSE, for scripts/sql_diff.py. Rows of BINARY cursors are compared by
pipeline_diff.py, because text is all that this one reads."""

import group_scripts
import join_scripts
import sub_scripts
import with_scripts

T = ["create table t (a int primary key, b text, c numeric(6, 2))", "insert into t select i, 'row ' || i, i * 1.25 from generate_series(1, 12) i"]
LIST = "select name, is_holdable, is_binary from pg_cursors order by name"
Q = "select a, b from t order by a"

CHOSEN = [
    # where it goes, and what it counts
    T + ["begin", "declare c scroll cursor for " + Q, "fetch c", "fetch next c", "fetch next from c", "fetch in c", "fetch 2 c", "fetch forward c", "fetch forward 3 c", "fetch forward 0 c", "fetch 0 c", "fetch prior c", "fetch backward c", "fetch backward 2 c", "fetch -1 c", "fetch first c", "fetch prior c", "fetch prior c", "fetch relative 0 c", "fetch relative 1 c", "fetch last c", "fetch next c", "fetch next c", "fetch relative 0 c", "fetch prior c", "fetch absolute 3 c", "fetch absolute -3 c", "fetch absolute 0 c", "fetch 1 c", "fetch absolute 100 c", "fetch prior c", "fetch absolute -100 c", "fetch c",
         "fetch relative 4 c", "fetch relative -2 c", "fetch relative 100 c", "fetch relative -1 c", "fetch relative -100 c", "fetch all c", "fetch all c", "fetch backward all c", "fetch backward all c", "fetch forward all c", "fetch backward -2 c", "fetch -3 c", "fetch forward -2 c", "commit", "fetch c"],
    T + ["begin", "declare c scroll cursor for " + Q, "move c", "move 3 c", "move 0 c", "move all c", "move 0 c", "move all c", "move backward 2 c", "move backward all c", "move backward all c", "move absolute 4 c", "move absolute 0 c", "move absolute 100 c", "move absolute -1 c", "move relative 0 c", "move relative -3 c", "move relative 1 c", "move first c", "move last c", "move prior c", "move next c", "move next c", "move next c", "move -2 c", "move forward 0 c", "move in c", "fetch c", "rollback"],
    # words for names, and mistakes
    T + ["begin", "savepoint s", "fetch nobody", "rollback to s", "move nobody", "rollback to s", "close nobody", "rollback to s", 'declare "" cursor for select 1', "rollback to s", "declare c cursor for select nothing from t", "rollback to s", "declare c cursor for select 1", "declare c cursor for select 2", "rollback to s", "declare c cursor for insert into t values (100) returning a", "rollback to s", "declare next cursor for select 1", "fetch next", "rollback to s", 'declare "Next" cursor for select 5', 'fetch "Next"', "fetch next from \"Next\"", "declare forward cursor for " + Q, "fetch forward", "fetch forward forward", "rollback to s", "fetch absolute c", "rollback to s", "fetch relative x c", "rollback to s", "fetch 99999999999 c", "rollback to s", "fetch c c", "rollback to s",
         "declare c scroll no scroll cursor for select 1", "rollback to s", "declare c no scroll scroll cursor for select 1", "rollback to s", "declare c insensitive asensitive cursor for select 1", "rollback to s", "declare c insensitive cursor for select 1", "close c", "declare c asensitive cursor for select 1", "close all", "close c", "rollback to s", "declare c cursor with hold without hold for select 1", "rollback to s", "declare c cursor without hold for select 1", "close c", "declare c cursor for values (1, 'x'), (2, 'y')", "fetch all c", "close c", "declare c cursor for table t", "fetch c", "close c", "declare c cursor for (select 1 union select 2 order by 1)", "fetch all c", "commit"],
    ["declare c cursor for select 1", "declare c cursor for select nothing", 'declare "" cursor for select 1', "declare c cursor with hold for select 1", "fetch c", "fetch c", "close c", "close all", "fetch c", "move c", "begin", "commit", "declare c cursor with hold for select 1 / 0", "fetch c", LIST],
    # what isn't allowed with locks
    T + ["begin", "savepoint s", "declare c cursor for select * from t for update", "fetch c", "fetch 2 c", "fetch prior c", "rollback to s", "declare c scroll cursor for select * from t for update", "rollback to s", "declare c insensitive cursor for select * from t for share", "rollback to s", "declare c cursor with hold for select * from t for key share", "rollback to s", "declare c no scroll cursor for select a from t order by a for update", "fetch 2 c", "@2 set lock_timeout = '100ms'", "@2 begin", "@2 select a from t where a = 1 for update skip locked", "@2 select a from t where a = 5 for update skip locked", "@2 rollback", "rollback",
         "begin", "savepoint s", "declare c cursor for with w as (insert into t values (50) returning a) select * from w", "rollback to s", "declare c cursor for with w as (select 1 as a) select * from w", "fetch c", "commit"],
    # changes don't show
    T + ["begin", "declare c cursor for " + Q, "fetch 2 c", "update t set b = 'new'", "delete from t where a = 4", "insert into t values (100, 'x')", "fetch 3 c", "declare d cursor for " + Q, "fetch 5 d", "fetch all c", "select count(*) from t", "rollback"],
    T + ["begin", "declare c cursor for " + Q, "delete from t", "fetch 2 c", "rollback"],
    T + ["begin", "declare c scroll cursor for " + Q, "fetch c", "@2 insert into t values (0, 'zero')", "@2 delete from t where a = 3", "fetch all c", "fetch backward 3 c", "select count(*) from t", "commit"],
    # savepoints and failures
    T + ["begin", "declare a scroll cursor for " + Q, "savepoint s", "fetch 2 a", "declare b cursor for " + Q, "fetch b", "rollback to s", "fetch a", "fetch b", "rollback to s", "fetch a", "savepoint s2", "declare b cursor for " + Q, "release s2", "fetch b", LIST, "select 1 / 0", "fetch a", "rollback to s", LIST, "fetch a", "fetch b", "rollback"],
    T + ["begin", "declare a cursor for select 1 / (a - 3) from t order by a", "savepoint s", "fetch 2 a", "fetch a", "rollback to s", "fetch a", "rollback to s", "close a", "fetch a", "rollback"],
    T + ["begin", "declare c cursor with hold for " + Q, "savepoint s", "declare d cursor with hold for " + Q, "rollback to s", "declare e cursor with hold for " + Q, "release s", "commit", LIST, "fetch c", "fetch d", "fetch e"],
    # WITH HOLD
    T + ["begin", "declare c cursor with hold for " + Q, "fetch 2 c", "commit", "fetch 2 c", "update t set b = 'new'", "fetch 2 c", "drop table t", "fetch all c", "fetch c", LIST, "close c", "close c", LIST],
    T + ["declare c scroll cursor with hold for " + Q, "fetch 2 c", "fetch prior c", "fetch last c", "fetch absolute 3 c", "begin", "fetch c", "select 1 / 0", "fetch c", "rollback", "fetch c", "move backward all c", "fetch 2 c", "begin", "close c", "rollback", "fetch c"],
    T + ["begin", "declare c no scroll cursor with hold for " + Q, "fetch 3 c", "commit", "fetch 3 c", "fetch prior c", "fetch c", "close c", "begin", "declare c cursor with hold for " + Q, "rollback", "fetch c", "begin", "declare c cursor with hold for select 1 / (a - 5) from t order by a", "fetch 2 c", "insert into t values (50)", "commit", "fetch c", "select count(*) from t"],
    T + ["begin", "declare c scroll cursor with hold for " + Q, "fetch 5 c", "commit", "fetch prior c", "fetch backward all c", "fetch all c", "@2 select count(*) from pg_cursors", "@2 fetch c", "discard all", "fetch c"],
    T + ["create table u (a int unique deferrable initially deferred)", "begin", "declare c cursor with hold for " + Q, "insert into u values (1), (1)", "commit", "fetch c", "begin", "declare c cursor with hold for select count(*) from t", "commit and chain", "fetch c", "commit", "fetch c"],
    # it sees the session as it was
    T + ["begin", "declare c cursor for select a, '2020-01-01 00:00+00'::timestamptz from t order by a", "fetch c", "set timezone = 'Asia/Tokyo'", "fetch c", "commit", "reset timezone"],
    ["create type mood as enum ('sad', 'ok')", "create table m (a mood)", "insert into m values ('ok'), ('sad')", "begin", "declare c cursor for select a from m order by a", "fetch c", "select 1", "fetch c", "close c", "commit"],
    # functions, sequences and other queries
    ["create sequence q", "begin", "declare c no scroll cursor for select nextval('q') from generate_series(1, 5)", "fetch 2 c", "select currval('q')", "fetch c", "select currval('q')", "move 1 c", "select currval('q')", "commit", "select nextval('q')"],
    T + ["prepare p as select name, statement, is_holdable from pg_cursors", "prepare f as fetch c", "begin", "declare c cursor for select $1", "rollback", "begin", "declare p cursor for select 1", "execute p", "rollback", "explain declare c cursor for select 1"],
    T + ["begin", "declare c scroll cursor for select * from t x join t y on x.a = y.a + 1 order by x.a", "fetch 3 c", "fetch backward 2 c", "declare d scroll cursor for select a % 3, count(*) from t group by 1 order by 1", "fetch all d", "fetch prior d", "declare e scroll cursor for select a from t where a > 100", "fetch e", "fetch prior e", "fetch last e", "fetch first e", "move all e", LIST, "close all", LIST, "commit"],
    T + ["begin", "declare c cursor for " + Q, "truncate t", "commit", "begin", "declare c cursor for " + Q, "alter table t add d int", "commit", "begin", "declare c cursor for " + Q, "fetch c", "alter table t add e int", "rollback", "begin", "declare c cursor for " + Q, "update t set b = 'x' where current of c", "rollback"],
    T + ["select name, statement, is_holdable, is_binary, is_scrollable, creation_time = now() from pg_cursors", "begin", "declare c binary scroll cursor for select 1", "declare d no scroll cursor with hold for select 2", "select name, statement, is_holdable, is_binary, is_scrollable, creation_time >= now() from pg_cursors order by name", "commit", "select name, statement, is_holdable, is_binary, is_scrollable from pg_cursors order by name", "select attname, atttypid::regtype from pg_attribute where attrelid = 'pg_cursors'::regclass and attnum > 0 order by attnum"],
]

QUERIES = [Q, Q, "select a from t where a % 2 = 0 order by a", "select a, c from t where a > 100", "select x.a, y.b from t x join t y on x.a = y.a order by x.a desc", "select a % 4 as k, count(*), sum(c) from t group by 1 order by 1", "select a from t where a < 7 union all select 0 order by 1", "values (1, 'x'), (2, 'y'), (3, null)", "select generate_series(1, 20)", "select a, (select max(b) from t y where y.a < x.a) from t x order by a", "with w as (select a from t where a > 3) select a, count(*) over_all from w group by a order by a", "select 12 / (a - 6) from t order by a", "select a from t order by a limit 5 offset 2", "select distinct a % 3 from t order by 1"]
OTHERS = [m.script for m in (join_scripts, group_scripts, sub_scripts, with_scripts)]


def move(r, back):
    n = r.choice(["1", "2", "3", "5", "0", "20"])
    ways = ["", "next", "forward", n, "forward " + n, "all", "forward all", "relative " + n]
    if back:
        ways += ["prior", "backward", "backward " + n, "-" + n, "first", "last", "absolute " + n, "absolute -" + n, "relative -" + n, "backward all", "forward -" + n, "backward -" + n]
    return r.choice(ways)


def others(r):
    """What other scripts ask, through cursors that give it in pieces."""
    out = []
    for i, s in enumerate(r.choice(OTHERS)(r)):
        if s.split(None, 1)[0].lower() in ("select", "values", "with", "(select"):
            scroll = r.random() < 0.5
            out += ["begin", "declare c%d %s cursor for %s" % (i, "scroll" if scroll else "no scroll", s)] + ["fetch %s c%d" % (move(r, scroll), i) for _ in range(r.randint(0, 4))]
            # Pieces needn't have the same rows, but all together must.
            if scroll:
                out += ["fetch absolute 0 c%d" % i, "fetch all c%d" % i]
            out.append("commit")
        else:
            out.append(s)
    return out


def script(r):
    if r.random() < 0.3:
        return others(r)
    out = list(T)
    scrolls = {}
    if r.random() < 0.8:
        out.append("begin")
    for _ in range(r.randint(8, 35)):
        name = r.choice("cde")
        kind = r.random()
        if kind < 0.2:
            scroll = r.choice(["scroll", "scroll", "no scroll"])
            scrolls[name] = scroll == "scroll"
            out.append("declare %s %s cursor%s for %s" % (name, scroll, r.choice(["", "", " with hold", " without hold"]), r.choice(QUERIES)))
        elif kind < 0.72:
            out.append("%s %s %s" % (r.choice(["fetch", "fetch", "fetch", "move"]), move(r, scrolls.get(name) or r.random() < 0.05), name))
        elif kind < 0.77:
            out.append("close %s" % r.choice([name, name, name, "all"]))
        else:
            out.append(r.choice(["begin", "begin", "commit", "commit", "rollback", "savepoint s", "savepoint s", "rollback to s", "release s", "delete from t where a = %d" % r.randint(1, 12), "update t set b = 'new', c = c + 1 where a > %d" % r.randint(1, 12), "insert into t select max(a) + 1 from t", "select * from t order by a", LIST, "@2 delete from t where a = %d" % r.randint(1, 12), "@2 insert into t select max(a) + 1 from t", "select 1 / 0", "discard all"]))
    return out
