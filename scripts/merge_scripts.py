"""Scripts about MERGE, for scripts/sql_diff.py: what each WHEN does, what they may name, what RETURNING tells, and rows
that others change at the same time."""

LONG = "repeat('0123456789abcdef', 700)"
T = ["create table t (a int primary key, b int, c text not null default 'd')", "insert into t values (1, 10, 'x'), (2, 20, 'y'), (3, null, 'z'), (4, 40, 'w')"]
S = ["create table s (k int, v int)", "insert into s values (2, 200), (3, 300), (5, 500), (6, null)"]
TS = T + S
ALL = "select * from t order by a"
BOTH = "merge into t using s on a = k "
ACT = " returning merge_action(), old.a, new.a, t.*, s.*"


def each(statements, tables=TS):
    """Each of them on the same rows."""
    return list(tables) + [x for s in statements for x in ("begin", s, ALL, "rollback")]


def rows_of(statements, tables, query):
    return list(tables) + [x for s in statements for x in ("begin", s, query, "rollback")]


CHOSEN = [
    # every kind of WHEN, alone and together
    each([BOTH + x for x in (
        "when matched then update set b = v", "when matched then delete", "when matched then do nothing", "when not matched then insert values (k, v)", "when not matched then insert (b, a) values (v, k)", "when not matched then insert default values",
        "when not matched then do nothing", "when not matched by target then insert (a) values (k)", "when not matched by source then delete", "when not matched by source then update set b = 0, c = 'gone'", "when not matched by source then do nothing",
        "when matched then update set b = v when not matched then insert values (k, v, 'new')", "when matched then update set b = b + v when not matched by source then delete", "when not matched by source then delete when not matched then insert values (k, v, 'n')",
        "when matched then update set b = v, c = c || v when not matched by source then update set b = -1 when not matched by target then insert values (k, v, 'n')", "when matched and v = 200 then delete when matched then update set c = 'm' when not matched and v is null then do nothing when not matched then insert values (k, v, 'n') when not matched by source and a = 1 then delete when not matched by source and a > 100 then delete",
        "when matched and b is null then update set b = v when matched and b > 1 then do nothing when matched then delete", "when not matched and k > 5 then insert values (k + 100, v) when not matched and k = 5 then insert (a, c) values (k, 'five')")]),
    each([BOTH + x + ACT for x in (
        "when matched then update set b = v", "when matched then delete", "when matched then do nothing", "when not matched then insert values (k, v)", "when not matched by source then delete", "when not matched by source then update set b = 0",
        "when matched then update set b = v when not matched then insert values (k, v, 'new')", "when matched then delete when not matched by source then update set b = 1 when not matched then insert values (k, v, 'n')", "when matched and v = 200 then update set a = a + 100 when matched then delete when not matched by source then do nothing when not matched then insert (a) values (k)")]),
    # what RETURNING tells
    each([BOTH + "when matched then update set b = v when not matched by source then delete when not matched then insert values (k, v, 'n') returning " + x for x in (
        "*", "t.*", "s.*", "t", "s", "old.*", "new.*", "merge_action()", "merge_action() as did, a", "lower(merge_action()) || a", "(select merge_action())", "(select merge_action() || v)", "(select max(x.b) from t x) as before", "(select count(*) from s x where x.k > t.a)",
        "case merge_action() when 'INSERT' then k when 'UPDATE' then a else -a end", "s is null", "t is null", "k is null, s.k", "with (old as o, new as n) o.a, n.a, o.b, n.b", "with (old as s) s.a", "with (new as t) t.a", "nope", "count(*)", "merge_action(1)", "a, a, 1", "old.nope", "row(merge_action(), a, v)", "pg_typeof(merge_action())", "coalesce(old.b, 0) - coalesce(new.b, 0)")]),
    each([BOTH + "when matched then update set b = v when not matched by source then delete when not matched then insert values (k, v, 'n') returning old is null, new is null", BOTH + "when matched then delete returning old, new"]),
    # which names mean something where
    each([BOTH + x for x in (
        "when not matched then insert values (t.a, 1)", "when not matched then insert values (a, 1)", "when not matched and t.b = 1 then do nothing", "when not matched by source and s.k = 1 then delete", "when not matched by source and k = 1 then delete", "when not matched by source then update set b = v", "when matched then update set b = nope", "when matched then update set nope = 1", "when matched then update set t.b = 1",
        "when matched then update set b = 1, b = 2", "when matched and nope then delete", "when matched and b then delete", "when matched and 1 then delete", "when matched and null then delete", "when matched and count(*) > 1 then delete", "when matched and generate_series(1, 2) = 1 then delete", "when matched and row_number() over () = 1 then delete", "when matched and merge_action() = 'x' then delete",
        "when matched then update set c = merge_action()", "when not matched then insert values (k, count(*))", "when not matched then insert values (generate_series(1, 2), 1)", "when not matched then insert (nope) values (1)", "when not matched then insert (a, a) values (1, 2)", "when not matched then insert (a, b) values (1)", "when not matched then insert (a) values (1, 2)", "when not matched then insert values (1, 2, 'x', 4)", "when not matched then insert values ('x', 1)",
        "when matched then update set b = 'x'", "when matched then update set b = '7'", "when not matched then insert values (k, default, default)", "when matched then update set c = default, b = default", "when matched then update set c = null", "when not matched then insert values (k, v, null)", "when matched then update set (b, c) = (v, 'both')", "when matched then update set (b, c) = (select v + 1, 'sub')", "when matched then update set (b, c) = row(v, 'r')", "when matched then update set b = t.b + s.v, c = s.k::text",
        "when matched then delete when matched then delete", "when matched then delete when matched and b = 1 then delete", "when not matched then do nothing when not matched by target then insert default values", "when not matched by source then delete when not matched by source and a = 1 then delete", "when matched and true then delete when matched then do nothing")]),
    TS + ["merge into nope using s on true when matched then delete", "merge into t using nope on true when matched then delete", "merge into t using t on true when matched then delete", "merge into t using s as t on true when matched then delete", "merge into t as s using s on true when matched then delete", "merge into t x using t y on x.a = y.a when matched then update set b = y.b + 1", ALL,
          "merge into t x using s on t.a = k when matched then delete", "merge into t x using s on x.a = k when matched then update set b = t.b", "merge into t using s on nope when matched then delete", "merge into t using s on a when matched then delete", "merge into t using s on count(*) = 1 when matched then delete", "merge into t using (select * from s where k = a) q on true when matched then delete", "merge into t using lateral (select t.a) q on true when matched then delete",
          "merge into only t using s on a = k when matched then delete returning *", "merge into public.t using public.s on a = k when matched then delete returning t.a, s.k", "select merge_action()", "update t set b = 1 returning merge_action()", "insert into t values (70) returning merge_action()", "select * from t where merge_action() = 'x'",
          "merge into s using t on a = k when not matched then insert values (a, b) when matched then update set v = b when not matched by source then delete returning merge_action(), s.*, t.a", "select * from s order by k"],
    # every sort of source
    each(["merge into t using %s when matched then update set b = coalesce(v, 0) when not matched then insert values (k, v, 'n') returning merge_action(), *" % x for x in (
        "(values (1, 5), (9, 9)) q (k, v) on a = k", "(select k, v from s where k < 6) q on a = k", "(select k, max(v) v from s group by k) q on a = k", "(select k, v from s union all select 7, 7) q on a = k", "(select k, k * 2 as v from generate_series(3, 6) k) q on a = k",
        "(select * from s order by v limit 2) q on a = k", "(select x.k, y.v from s x join s y on x.k = y.k) q on a = k", "(s join (values (2, 'j'), (5, 'k')) j (m, w) on k = m) on a = k", "(s left join (values (2, 'j'), (5, 'k')) j (m, w) on k = m) on a = k", "(select 1 as z, *  from s) q on a = k and z = 1", "s on a = k and v > 200", "s on a = k and b is not null", "s on false", "s on a = k and a = 2", "s on k = a + 1", "s q (k, v) on a = q.k", "s q (x, y) on a = x", "(select distinct on (k) * from s) q on a = k", "(select null::int as k, 1 as v) q on a = k")]),
    each(["merge into t using generate_series(3, 6) g on a = g when matched then delete when not matched then insert (a) values (g) returning merge_action(), *", "merge into t using (values (1)) q on true when matched and a < 3 then delete returning q.*, a", "merge into t using s on true when matched and v is null then update set b = 5",
          "merge into t using s on a = k when matched then update set b = (select count(*) from t) when not matched then insert values (k, (select sum(b) from t), (select max(c) from t))", "merge into t using s on a = (select max(k) from s x where x.k <= s.k) when matched then update set b = v", "merge into t using s on a = k and exists (select from s x where x.v = s.v) when matched then delete when not matched then insert values (k)",
          "merge into t using s on a = k when matched and exists (select from t x where x.a = k + 1) then delete when matched then update set c = (select string_agg(x.c, '' order by x.a) from t x where x.a < t.a)", "merge into t using s on a = k when not matched and k in (select 5) then insert values (k, (select max(x.k) from s x where x.k < s.k))"]),
    # a row that two rows of the source match
    TS + ["insert into s values (2, 201), (5, 501)", BOTH + "when matched then update set b = v", BOTH + "when matched then delete", BOTH + "when matched and v = 200 then update set b = v returning *", BOTH + "when matched and v < 100 then update set b = v", BOTH + "when matched then do nothing", BOTH + "when matched and v = 201 then do nothing when matched then delete returning *", BOTH + "when not matched then insert values (k, v)",
          BOTH + "when not matched and v = 501 then insert values (k, v) returning *", "merge into t using s on true when matched then delete", "merge into t using s on true when not matched by source then delete", ALL],
    # with a WITH, and in one
    TS + ["with q as (select k, v from s where k < 6) merge into t using q on a = k when matched then update set b = q.v + (select count(*) from q) when not matched then insert values (k, (select sum(v) from q), 'w') returning *", ALL,
          "with m as (merge into t using s on a = k when matched then update set b = b + 1 when not matched then insert values (k, v, 'cte') returning merge_action() as did, t.*) select * from m order by a", "with m as (merge into t using s on a = k when matched then delete) select count(*) from t", ALL,
          "with gone as (delete from s where k = 6 returning *) merge into t using gone on a = k when matched then delete when not matched then insert values (k, v, 'moved') returning *", "select * from s order by k", "with x as (update t set b = 1 where a = 5 returning a) merge into t using (values (5)) v (n) on a = n when matched then update set b = 2", "with x as (merge into t using (values (1)) v (n) on a = n when matched then update set b = 1 returning a) update t set b = 2 where a in (select a from x)",
          "with recursive r as (select 1) merge into t using s on a = k when matched then delete", "with m as (merge into t using s on a = k when matched then update set b = 0 returning a) insert into s select a, -1 from m returning *", "select * from (merge into t using s on a = k when matched then delete returning *) q", "with a1 as (merge into t using (values (1)) v (n) on a = n when matched then delete returning *), a2 as (merge into t using (values (77)) v (n) on a = n when not matched then insert values (n) returning *) select a1.a, a2.a from a1, a2", ALL],
    # defaults, identity and generated columns
    rows_of(["merge into g using s on n = k when not matched then insert (n) values (k) returning id > 0, n, d, twice", "merge into g using s on n = k when matched then update set n = n + 1 returning n, twice, old.twice", "merge into g using s on n = k when not matched then insert values (5, k)", "merge into g using s on n = k when not matched then insert overriding system value values (5 + k, k) returning *", "merge into g using s on n = k when not matched then insert overriding user value values (5, k) returning id < 100, n",
             "merge into g using s on n = k when not matched then insert (id, n) values (default, k) returning n", "merge into g using s on n = k when not matched then insert (n, twice) values (k, 1)", "merge into g using s on n = k when not matched then insert (n, twice) values (k, default) returning n, twice", "merge into g using s on n = k when matched then update set twice = 1", "merge into g using s on n = k when matched then update set id = 1", "merge into g using s on n = k when matched then update set id = default, d = default returning n, d",
             "merge into g using s on n = k when not matched and k = 5 then insert default values returning n, d, twice"],
            S + ["create table g (id int generated always as identity primary key, n int, d int default 40 + 2, twice int generated always as (n * 2) stored)", "insert into g (n) values (2), (3), (8)"], "select n, d, twice from g order by n, d"),
    TS + ["create sequence q", "alter table t alter b set default nextval('q')", "delete from s where k = 6", BOTH + "when not matched then insert (a) values (k)", BOTH + "when matched then update set b = default", "select b from t where a in (2, 3, 5) order by b"],
    # checks, unique indexes and keys that change
    rows_of(["merge into t using s on a = k when matched then update set b = -1", "merge into t using s on a = k when not matched then insert values (k, -v, 1)", "merge into t using s on a = k when not matched then insert values (k, 1, 1)", "merge into t using s on a = k when not matched then insert values (k, 1, k)", "merge into t using s on a = k and k = 2 when matched then update set u = 3", "merge into t using s on a = k and k = 2 when matched then update set u = u", "merge into t using s on a = k when matched then update set a = a + 100, u = u + 100",
             "merge into t using s on a = k and k = 2 when matched then update set a = 1", "merge into t using s on a = k when matched then delete when not matched and k = 5 then insert values (2, 5, 2)", "merge into t using s on a = k when not matched and k = 5 then insert values (4, 0, 0)", "merge into t using s on a = k when not matched then insert values (null, 0, 0)"],
            S + ["create table t (a int primary key, b int check (b >= 0), u int unique)", "insert into t values (1, 1, 1), (2, 2, 2), (3, 3, 3), (4, 4, 4)"], ALL),
    # foreign keys
    rows_of(["merge into p using s on a = k when matched then delete", "merge into p using s on a = k when matched then update set a = a + 10", "merge into c using s on n = k when matched then update set a = 9", "merge into c using s on n = k when not matched then insert values (k, k)", "merge into c using s on n = k when not matched then insert values (k, 4)", "merge into p using s on a = k and k = 3 when matched then update set a = 30"],
            S + ["create table p (a int primary key)", "create table c (n int primary key, a int references p on delete cascade)", "create table d (n int, a int references p)", "insert into p values (1), (2), (3), (4)", "insert into c values (1, 1), (2, 2), (3, 3)", "insert into d values (1, 1), (2, 2)"], "select 'p', a, null from p union all select 'c', n, a from c union all select 'd', n, a from d order by 1, 2"),
    # rows without a key, dropped and added columns, and big values
    rows_of(["merge into h using s on x = k when matched then update set y = v when not matched then insert values (k, v) when not matched by source then delete returning merge_action(), h.*, s.*", "merge into h using s on x = k when matched then delete returning old.*, new.*, s", "merge into h using s on x = k when not matched by source then update set y = z returning old.*, new.*, s, h"],
            S + ["create table h (gone int, x int, y int)", "insert into h values (1, 1, 1), (2, 2, 2), (2, 2, 2), (4, 4, 4)", "alter table h drop column gone", "alter table h add column z int default 9"], "select * from h order by x, y"),
    ["create table t (a int primary key, b text, c text)", "create table s (k int, w text)", "insert into t values (1, %s, 'x'), (2, 'short', %s)" % (LONG, LONG), "insert into s values (1, %s || 'new'), (2, 'small'), (3, %s || 'three')" % (LONG, LONG),
     "merge into t using s on a = k when matched then update set b = w when not matched then insert values (k, w, w || w) returning merge_action(), a, length(old.b), length(b), length(c), length(w)", "select a, length(b), right(b, 5), length(c) from t order by a", "merge into t using s on a = k and length(w) = length(b) when matched and length(c) > 1 then update set c = c || b when matched then delete returning merge_action(), a, length(old.c), length(new.c)", "select a, length(b), length(c) from t order by a"],
    # indexes stay right
    ["create table t (a int primary key, b int)", "create index t_b on t (b)", "create index on t ((a + b)) where b > 5", "insert into t select i, i from generate_series(1, 300) i", "create table s as select i as k, i * 2 as v from generate_series(151, 450) i", "merge into t using s on a = k when matched and k % 3 = 0 then delete when matched then update set b = v when not matched then insert values (k, v) when not matched by source and a % 2 = 0 then update set b = -a when not matched by source and a < 20 then delete",
     "select count(*), sum(a), sum(b) from t", "select a from t where b = 302", "select count(*) from t where b < 0", "select count(*), sum(a) from t where a + b > 900 and b > 5", "merge into t using t as s on t.a = s.b when matched then update set a = t.a + 1000, b = s.a when not matched then insert values (s.a + 5000, s.b)", "select count(*), sum(a), sum(b) from t", "select count(*) from t where b between 100 and 200"],
    # prepared, in a transaction, and where nothing may change
    TS + ["prepare m (int, text) as merge into t using s on a = k + $1 when matched then update set c = $2 when not matched then insert values (k + $1, v, $2) returning merge_action(), a, c", "execute m (0, 'p')", "execute m (10, 'q')", "execute m (0)", "begin read only", BOTH + "when matched then delete", "rollback", "begin", BOTH + "when matched then update set b = 1", BOTH + "when matched then update set b = b + 1 returning b", BOTH + "when matched then delete", BOTH + "when not matched then insert values (k, 3)", "savepoint x", BOTH + "when matched then delete", "rollback to x", "commit", ALL,
          "declare c cursor for merge into t using s on a = k when matched then delete"],
    # partly without rows
    ["create table t (a int primary key, b int)", "create table s (k int, v int)", "merge into t using s on a = k when matched then delete when not matched then insert values (k, v) when not matched by source then delete returning *", "insert into s values (1, 1), (2, 2)", "merge into t using s on a = k when matched then delete when not matched then insert values (k, v) when not matched by source then delete returning merge_action(), *", "delete from s", "merge into t using s on a = k when matched then delete when not matched then insert values (k, v) when not matched by source then delete returning merge_action(), *", "select * from t"],
]


def waits(merge, *moves, end="commit", tables=TS, more=()):
    """Client 1 merges while client 2's changes aren't over yet."""
    return list(tables) + ["@2 begin"] + ["@2 " + m for m in moves] + [merge, *more, "@2 " + end, ALL]


EVERY = ("when matched and b > 50 then update set c = 'big' when matched and c = 'del' then delete when matched then update set b = coalesce(b, 0) + v, c = c || '+' when not matched by source and c = 'src' then update set c = 'found' when not matched by source and a > 1 then update set b = -1 "
         "when not matched and v = 300 then insert values (k + 100, v, 'late') when not matched then insert values (k, v, 'new')" + ACT)
SOME = "when matched and b > 50 then update set c = 'big' when matched then update set b = coalesce(b, 0) + v" + ACT
THEN = "when matched then update set b = v when not matched then insert values (k + 100, v, 'late')" + ACT
SRC = "when matched then update set b = v when not matched by source then update set c = 'alone'" + ACT
ONE = "merge into t using (select * from s where k = 2) s on a = k "

CROWDS = [
    waits(BOTH + w, *moves, end=end)
    for w in (EVERY, SOME, THEN, SRC, "when matched then delete" + ACT, "when matched then do nothing", "when not matched by source then delete" + ACT)
    for moves, end in ((["update t set b = 60 where a = 2"], "commit"), (["update t set b = 60 where a = 2"], "rollback"), (["delete from t where a = 3"], "commit"), (["update t set a = 33 where a = 3"], "commit"), (["update t set c = 'src' where a = 4"], "commit"), (["delete from t where a = 4"], "commit"), (["update t set a = 44 where a = 4"], "commit"))
] + [
    waits(ONE + THEN, "update t set a = 9 where a = 2", "update t set a = 2 where a = 9", "update t set b = b + 1 where a = 2"),
    waits(ONE + THEN, "delete from t where a = 2", "insert into t values (2, 0, 'again')"),
    waits(ONE + THEN, "update t set a = 9 where a = 2", "insert into t values (2, 0, 'again')"),
    waits(ONE + THEN, "savepoint x", "delete from t where a = 2", "rollback to x"),
    waits(ONE + EVERY, "update t set c = 'del' where a = 2"),
    waits(ONE + EVERY, "update t set a = 9, c = 'src' where a = 2"),
    waits("merge into t using s on a = k and b < 50 " + EVERY, "update t set b = 70 where a = 2"),
    waits("merge into t using s on a = k and b < 50 " + SOME, "update t set b = 70 where a = 2"),
    waits("merge into t using s on a = k and b < 50 " + SRC, "update t set b = 70 where a = 2"),
    waits("merge into t using s on a = k and b < 50 " + THEN, "update t set b = 70 where a = 2"),
    waits("merge into t using s on a = k and exists (select from s x where x.v > t.b) " + THEN, "update t set b = 700 where a = 2"),
    waits(ONE + "when matched and (select count(*) from s) > t.b then delete when matched then update set b = (select max(v) from s) returning *", "update t set b = 1 where a = 2"),
    # the source isn't read again
    waits(ONE + THEN, "update s set v = 7 where k = 2", "update t set b = 1 where a = 2"),
    # two that merge the same
    TS + ["begin", ONE + THEN, "@2 " + ONE + THEN, "@3 " + ONE + "when matched then delete" + ACT, "commit", ALL],
    TS + ["begin", BOTH + "when not matched then insert values (k, v)", "@2 " + BOTH + "when not matched then insert values (k, v)", "commit", ALL],
    TS + ["begin", BOTH + "when not matched then insert values (k, v)", "@2 " + BOTH + "when not matched then insert values (k, v)", "rollback", ALL],
    # whoever keeps to one snapshot is told
    TS + ["begin isolation level repeatable read", "select 1", "@2 update t set b = 0 where a = 2", BOTH + "when matched and a = 3 then delete", BOTH + "when matched then update set b = v", "rollback", ALL],
    TS + ["begin isolation level repeatable read", "select 1", "@2 delete from t where a = 2", BOTH + "when matched then update set b = v when not matched then do nothing", "rollback", ALL],
    TS + ["begin isolation level repeatable read", "select 1", "@2 insert into t values (5, 5)", BOTH + "when not matched then insert values (k, v)", "rollback", ALL],
    TS + ["begin isolation level repeatable read", "select 1", "@2 update t set b = 0 where a = 4", BOTH + "when not matched by source then delete", "rollback", ALL],
    # A transaction that keeps its snapshot waits, and goes on if the other one gives up.
    TS + ["@2 begin", "@2 update t set b = 0 where a = 2", "begin isolation level repeatable read", BOTH + "when matched then update set b = v when not matched by source then delete returning merge_action(), *", "@2 rollback", ALL, "rollback", ALL],
    TS + ["@2 begin", "@2 update t set b = 0 where a = 2", "begin isolation level repeatable read", BOTH + "when matched then update set b = v when not matched by source then delete returning merge_action(), *", "@2 commit", ALL, "rollback", ALL],
    TS + ["@2 begin", "@2 select from t where a = 2 for update", "begin isolation level repeatable read", BOTH + "when matched then update set b = v when not matched by source then delete returning merge_action(), *", "@2 rollback", ALL, "rollback", ALL],
    TS + ["@2 begin", "@2 select from t where a = 2 for update", "begin isolation level repeatable read", BOTH + "when matched then update set b = v when not matched by source then delete returning merge_action(), *", "@2 commit", ALL, "rollback", ALL],
    TS + ["@2 begin", "@2 delete from t where a = 4", "begin isolation level repeatable read", BOTH + "when matched then update set b = v when not matched by source then delete returning merge_action(), *", "@2 rollback", ALL, "rollback", ALL],
    TS + ["@2 begin", "@2 delete from t where a = 4", "begin isolation level repeatable read", BOTH + "when matched then update set b = v when not matched by source then delete returning merge_action(), *", "@2 commit", ALL, "rollback", ALL],
    # undone by whoever waited, and held by whoever changed nothing in the end
    TS + ["begin", "savepoint x", "@2 begin", "@2 update t set b = 9 where a = 2", ONE + SOME, "@2 commit", "rollback to x", ALL, "@2 update t set b = 8 where a = 2", "commit", ALL],
    # rows that refer to it
    TS + ["create table r (x int references t)", "@2 begin", "@2 insert into r values (2)", ONE + "when matched then update set b = v", ONE + "when matched then delete", "@2 commit", ALL, "select * from r"],
    # one that others locked
    TS + ["@2 begin", "@2 select * from t where a = 2 for update", ONE + THEN, "@2 commit", ALL],
    TS + ["@2 begin", "@2 select * from t where a = 2 for key share", ONE + "when matched then update set b = v", ONE + "when matched then update set a = 22", "@2 commit", ALL],
]


def value(r, side):
    """Of a number, from what that side has."""
    own = {"t": ["a", "b", "t.b + 1", "coalesce(b, 0)"], "s": ["k", "v", "s.v - 1", "coalesce(v, 7)"]}
    k = r.random()
    if k < 0.7:
        return r.choice(own[r.choice(side)])
    if k < 0.85:
        return str(r.randint(0, 9))
    if k < 0.93:
        return r.choice(["(select max(x.v) from s x)", "(select count(*) from t x where x.a < %s)" % r.choice(own[r.choice(side)]), "null"])
    return "%s + %s" % (value(r, side), value(r, side))


def condition(r, side):
    x = value(r, side)
    out = "%s %s %s" % (x, r.choice(["=", "<", ">", "<>", ">=", "<="]), r.choice([str(r.randint(0, 9)), value(r, side)]))
    k = r.random()
    if k < 0.15:
        out = "%s is %snull" % (x, r.choice(["", "not "]))
    elif k < 0.25:
        out = "(%s or %s)" % (out, condition(r, side))
    elif k < 0.3:
        out = "exists (select from s x where x.k = %s)" % x
    return out


def sets(r, side, keys):
    out = {}
    for _ in range(r.randint(1, 2)):
        out[r.choice(["b", "b", "c", "c"] + (["a"] if keys else []))] = None
    for c in out:
        out[c] = r.choice(["c || 'u'", "'n'", "default", "%s::text" % value(r, side)]) if c == "c" else "a + %d" % r.randint(0, 20) if c == "a" else r.choice([value(r, side)] * 6 + ["default"])
    return ", ".join("%s = %s" % x for x in out.items())


def when(r, kind, last, keys):
    side = {"matched": ["t", "s"], "not matched by source": ["t"], "not matched": ["s"], "not matched by target": ["s"]}[kind]
    out = "when " + kind + (" and " + condition(r, side) if not last or r.random() < 0.3 else "") + " then "
    k = r.random()
    if k < 0.15:
        return out + "do nothing"
    if "s" in side and len(side) == 1:
        return out + r.choice(["insert values (k, v, 'i')", "insert (a, b) values (k, %s)" % value(r, side), "insert (a) values (k + %d)" % r.randint(0, 3), "insert (c, a) values (%s::text || 'q', k)" % value(r, side), "insert values (k + 20, default, 'j')"])
    return out + ("delete" if k < 0.4 else "update set " + sets(r, side, keys))


def merge(r, keys=True):
    kinds = [r.choice(["matched", "matched", "not matched", "not matched by source", "not matched by target"]) for _ in range(r.randint(1, 4))]
    whens = [when(r, k, not any(x.replace(" by target", "") == k.replace(" by target", "") for x in kinds[i + 1:]), keys) for i, k in enumerate(kinds)]
    source = r.choice(["s"] * 5 + ["(select k, max(v) as v from s group by k) s", "(select * from s where k > %d) s" % r.randint(0, 5), "(values (1, 1), (%d, 5), (%d, null)) s (k, v)" % (r.randint(2, 5), r.randint(6, 9)), "(select x.k, y.v from s x left join s y on x.k = y.k and y.v > 4) s", "(select a as k, b as v from t where a > 3) s"])
    on = r.choice(["a = k"] * 6 + ["a = k and %s" % condition(r, ["t", "s"]), "t.a = s.k and b is not null", "a = v", "b = k"])
    out = "merge into t using %s on %s %s" % (source, on, " ".join(whens))
    if r.random() < 0.7:
        out += " returning " + r.choice(["merge_action(), *", "merge_action(), old.*, new.*", "*", "t.*, s.k", "merge_action() as m, old.b, new.b, v", "old.*, s", "merge_action(), a, (select count(*) from t x where x.b < t.b)", "s is null, t.a"])
    return out


def table(r):
    out = ["create table t (a int%s, b int%s, c text default 'd'%s)" % (r.choice([" primary key"] * 4 + [""]), r.choice(["", "", " unique", " default 5", " check (b < 900)"]), r.choice(["", "", " not null"])), "create table s (k int%s, v int)" % r.choice(["", " primary key", " unique"])]
    if r.random() < 0.3:
        out.append("create index on t (%s)" % r.choice(["b", "c", "b desc, a", "(a + b)"]))
    out.append("insert into t values " + ", ".join("(%d, %s, '%s')" % (a, r.choice([a * 10, a, "null"]), r.choice("xyz")) for a in r.sample(range(1, 10), r.randint(2, 7))))
    keys = [r.randint(1, 10) for _ in range(r.randint(1, 6))]
    if r.random() < 0.8 or "k int," not in out[1]:
        keys = sorted(set(keys))
    out.append("insert into s values " + ", ".join("(%d, %s)" % (k, r.choice([k, r.randint(1, 9), "null"])) for k in keys))
    return out


def others(r):
    """What someone else does to the same rows."""
    a = r.randint(1, 9)
    return r.choice(["update t set b = b + 1 where a = %d" % a, "update t set b = %d where a = %d" % (r.randint(0, 9), a), "delete from t where a = %d" % a, "update t set a = %d where a = %d" % (a + 20, a), "insert into t values (%d, 3, 'o')" % a, "update s set v = 1 where k = %d" % a, "delete from s where k = %d" % a, "select * from t where a = %d for update" % a, "update t set c = 'o' where a = %d" % a])


def script(r):
    out = table(r)
    if r.random() < 0.45:
        for _ in range(r.randint(2, 6)):
            k = r.random()
            out.append(merge(r) if k < 0.75 else "with m as (%s returning t.a as n) select n from m" % without_returning(merge(r)) if k < 0.85 else others(r))
            out.append("select * from t order by a, b, c")
        return out
    for _ in range(r.randint(6, 16)):
        k = r.random()
        s = merge(r, False) if k < 0.35 else others(r) if k < 0.7 else r.choice(["begin", "begin", "begin isolation level repeatable read"]) if k < 0.84 else r.choice(["commit", "commit", "rollback", "savepoint s", "rollback to s"])
        out.append("@%d %s" % (r.randint(1, 3), s))
    out += ["@%d rollback" % i for _ in range(3) for i in (1, 2, 3)]
    return out + ["select * from t order by a, b, c", "select * from s order by k, v"]


def without_returning(statement):
    return statement.split(" returning ")[0]
