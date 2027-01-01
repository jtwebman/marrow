"""Scripts for sql_diff.py whose statements change rows and have queries in them: some chosen ones, and random ones, also
with clients that wait for each other."""

import re

T = "create table t (a int primary key, b int, c text, d int default 7)"
U = "create table u (a int primary key, b int, c text)"
ROWS = "insert into t values (1, 10, 'x'), (2, 20, 'y'), (3, null, 'z'), (4, 40, null)"
MORE = "insert into u values (1, 100, 'one'), (2, 200, 'two'), (3, 200, 'three'), (5, null, 'five')"
ALL = ["select * from t order by a", "select * from u order by a"]
RR = "begin isolation level repeatable read"


def on(*statements):
    return [T, U, ROWS, MORE, *statements, *ALL]


# Each in a block that's taken back, so that the next one finds the same rows.
def each(*statements, first=()):
    out = []
    for x in statements:
        out += ["begin", *first, x, "select * from t order by a", "rollback"]
    return on(*out)


UPDATES = [
    each("update t set b = (select max(b) from u)", "update t set b = (select u.b from u where u.a = t.a)", "update t set b = (select u.b from u where u.b = 200)", "update t set b = (select u.b from u where u.b = 200 limit 1)",
         "update t set b = (select u.a from u where false)", "update t set b = (select count(*) from t)", "update t set b = (select sum(x.b) from t x where x.a <= t.a)", "update t as x set b = (select max(t.b) from t where t.a <> x.a) returning *",
         "update t set b = (select a, b from u limit 1)", "update t set b = (select c from u limit 1)", "update t set b = (select '5')", "update t set b = (select u.b from u where u.a = t.a) + d, d = (select count(*) from u where u.a < t.a) where a < 4 returning *"),
    each("update t set (b, c) = (select u.b, u.c from u where u.a = t.a)", "update t set (b, c) = (select u.b, u.c from u where u.a = t.a) where a in (select a from u) returning old.*, new.*", "update t set (b, c) = (select 1, 'q')",
         "update t set (b, c) = (select 1)", "update t set (b, c) = (select 1, 'q', 2)", "update t set (b, c) = (select b, c from u)", "update t set (b, c) = (select b, c from u where false)", "update t set (b, c) = (select c, b from u where a = 1)",
         "update t set (b) = (select 5)", "update t set (c, a) = (select x.c, x.a + 10 from u x where x.a = t.a) where a < 4", "update t set (b, b) = (select 1, 2)", "update t set (b, c) = (select 1, 'q'), (d, c) = (select 2, 'r')", "update t set (b, z) = (select 1, 2)",
         "update t set (b, c) = (values (1, 'v'))", "update t set (b, c) = (select 1, 'q' union all select 2, 'r')", "update t set (d, c) = (select b, d from t x where x.a = t.a), b = default", "update t set (b, c) = (select '1', 'q')",
         "update t set (b, d) = (select sum(x.b), count(*) from u x where x.a <> t.a), c = (select min(c) from u) where b is not null returning *"),
    each("update t set b = 0 where a in (select a from u)", "update t set b = 0 where a not in (select a from u)", "update t set b = 0 where a not in (select b from u)", "update t set b = 0 where exists (select 1 from u where u.a = t.a and u.b > 100)",
         "update t set b = 0 where not exists (select from u where u.a = t.a)", "update t set b = 0 where b > (select avg(b) from t)", "update t set b = 0 where a = (select max(a) from t)", "update t set b = 0 where b < all (select b from u where b is not null)",
         "update t set b = 0 where a = any (select a + 1 from u) returning a", "update t set a = a + 1 where a in (select a from t where b is not null)", "update t set a = a + 10 where a in (select a from t) returning (select count(*) from t x where x.a < 10)",
         "update t set b = 0 where (select count(*) from u where u.a > t.a) = 2", "update t set b = 0 where a = (select a from u)", "update t set b = 0 where nosuch in (select a from u)", "update t set b = 0 where a in (select nosuch from u)"),
    each("update t set b = q.n from (select b, count(*) n from u group by b) q where q.b = 200", "update t set b = q.b from (select a, b from u where a in (select a from t)) q where q.a = t.a", "update t set b = u.b from u where u.a = t.a and u.b = (select max(b) from u x where x.a <= t.a)",
         "update t set b = u.b + (select max(d) from t) from u where u.a = t.a and t.a in (select a from u) returning t.a, u.a, (select count(*) from t x where x.b = old.b), (select max(x.b) from t x)", "update t set (b, c) = (select x.b + u.a, x.c from u x where x.a = u.a) from u where u.a = t.a",
         "update t set b = 1 from u where u.a = t.a and exists (select 1 from u x where x.b = u.b and x.a <> u.a)", "update t set b = l.b from u, lateral (select max(x.b) b from u x where x.a <= u.a) l where u.a = t.a"),
]
DELETES = [
    each("delete from t where a in (select a from u)", "delete from t where a not in (select a from u) returning *, (select count(*) from t)", "delete from t where b = (select max(b) from t)", "delete from t where exists (select 1 from t x where x.a > t.a)",
         "delete from t where a = (select min(a) from t) returning (select min(a) from t), old.a, new.a", "delete from t using u where u.a = t.a and u.b in (select b from u group by b having count(*) > 1) returning t.a, u.b, (select c from u x where x.a = t.a)",
         "delete from t using (select a from u where b > (select min(b) from u)) q where q.a = t.a", "delete from t where a = (select a from u)", "delete from t returning (select a from u where u.a = t.a), (select max(a) from t)"),
]
ENDS = [
    each("insert into t values (5, 1, 'n'), (6, 2, 'm') returning a, (select count(*) from t), (select max(x.a) from t x where x.a < t.a)", "insert into t default values returning (select 1)", "insert into t (a) values (5) returning (select c from u where u.a = t.a), exists (select 1 from t x where x.a = 5)",
         "insert into t select a + 10, b, c from t where a in (select a from u) returning a, (select count(*) from t)", "insert into t select a + 10, (select count(*) from t), c from u returning *, (select b from u where u.a + 10 = t.a)", "insert into t values (5) returning (select a from u)",
         "insert into t values (5, 1), (6, 2) returning array(select x.a from t x order by x.a), a in (select a from t)", "with q as (select count(*) n from t) insert into t (a, b) select n + 1, n from q returning (select n from q), (select sum(n) from q x where x.n < t.a)",
         "with q as (select count(*) n from t) insert into t (a) values (8), (9) returning (select n from q), (select n + t.a from q)", "with q as (select 1 as n) insert into t (a) values (unnest(array[8, 9])) returning (select n + t.a from q), (select count(*) from t)"),
    each("insert into t values (1, 1, 'n'), (5, 5, 'n') on conflict (a) do update set b = (select max(b) from t) returning *", "insert into t values (1, 1, 'n') on conflict (a) do update set b = (select u.b + excluded.b from u where u.a = t.a)",
         "insert into t values (1, 1, 'n'), (2, 2, 'm') on conflict (a) do update set (b, c) = (select u.b + excluded.b, t.c || u.c from u where u.a = excluded.a) returning old.b, new.b, (select count(*) from t x where x.b < 100)",
         "insert into t values (1, 1, 'n'), (2, 2, 'm'), (3, 3, 'k') on conflict (a) do update set c = excluded.c where t.a in (select a from u where b = 200) returning a", "insert into t values (1, 1, 'n') on conflict (a) do update set b = (select a from u)",
         "insert into t select a, b, c from u on conflict (a) do update set b = excluded.b, d = (select count(*) from t x where x.b >= 100) returning *", "with q as (select max(b) n from t) insert into t values (1), (2) on conflict (a) do update set b = (select n from q) + t.a returning (select n from q), b",
         "insert into t values (1), (1) on conflict (a) do update set b = (select max(b) + 1 from t)", "insert into t values (1), (7) on conflict do nothing returning (select count(*) from t)"),
    # A mistake in a later row, when RETURNING has told about the ones before.
    each("insert into t values (11, 21), (12, (select b from u)) returning b", "insert into t values (11, 21), (12, (select 1 / (a - a) from u where a = 1)) returning a, (select count(*) from t)",
         "insert into t (a, b) select a + 10, case when a > 1 then (select b from u) end from u on conflict do nothing returning b"),
]
# What the transaction did before does show, and what the statement does itself doesn't.
OWN = [
    each("update t set b = (select sum(b) from t)", "update t set b = (select sum(x.b) from t x where x.a <= t.a) returning b, (select sum(b) from t)", "delete from t where b = (select max(b) from t) returning (select count(*) from t)", "insert into t select a + 20, b from t returning (select count(*) from t)",
         "insert into t values (1, 5), (9, 9) on conflict (a) do update set b = (select count(*) from t) returning b", "update t set a = a + 1 where a >= (select min(a) from t where b > 10) returning a, (select min(a) from t)", "update t set (b, d) = (select min(x.a), count(*) from t x)",
         first=["update t set b = coalesce(b, 0) + 1", "delete from t where a = 2", "insert into t values (7, 70)", "update t set a = 8 where a = 4"]),
    on("begin", "update t set b = 1", "savepoint x", "update t set b = (select sum(b) from t)", "select sum(b) from t", "rollback to x", "update t set b = (select sum(b) from t) + a", "delete from t where a = (select max(a) from t)", "insert into t values (4, 4)", "update t set b = (select sum(b) from t)", "commit"),
    on("begin", "delete from t", "insert into t values (1, 1)", "delete from t where a = (select count(*) from t) returning (select b from t)", "insert into t values (1, (select count(*) from t)) returning (select count(*) from t)", "delete from t where exists (select 1 from t x)", "insert into t select a, (select count(*) from t) from u returning (select count(*) from t)", "commit"),
    on("begin", "update t set a = a + 1 where a >= 3", "update t set a = a + 1 where a in (select a from t where a > 1) returning *", "update t set a = a - 1 where a - 1 not in (select a from t) returning *", "commit"),
]
# Queries that count on something are asked once for each row, or once in all.
COUNTED = [
    ["create sequence s", *on("update t set b = (select nextval('s'))", "select * from t order by a", "update t set b = (select nextval('s') where t.a > 0)", "select count(distinct b), max(b) from t", "update t set (b, d) = (select nextval('s'), nextval('s') where t.a > 0)", "select count(distinct b), max(b), min(d - b), max(d - b) from t",
                             "update t set (b, d) = (select nextval('s'), nextval('s'))", "select count(distinct b), max(b) from t", "insert into t values (11), (12) returning (select nextval('s')), (select nextval('s') + t.a * 0)", "delete from t where a > 10 returning (select nextval('s') where t.a > 0)")],
    on("update t set c = (select gen_random_uuid()::text)", "select count(distinct c) from t", "update t set c = (select gen_random_uuid()::text where t.a > 0)", "select count(distinct c) from t", "with q as (select random() r) update t set d = (select r * 1000 from q)", "select count(distinct d) from t", "update t set (b, d) = (select x, x from (select (random() * 1000000)::int x) y where t.a > 0)", "select count(*) from t where b <> d", "update t set b = a, c = '', d = 0"),
]
# With foreign keys, checks, defaults, generated columns and indexes.
RULES = [
    ["create table p (a int primary key, b int check (b < 50))", "create table k (i int primary key, a int references p on update cascade on delete cascade, g int generated always as (i * 2) stored)", "insert into p values (1, 1), (2, 2), (3, 3)", "insert into k values (1, 1), (2, 2), (3, 2)",
     "update k set a = (select max(a) from p)", "update k set a = (select max(a) + 1 from p)", "update k set i = i + (select max(i) from k) returning *", "update p set a = a + (select max(a) from p) returning *", "select * from k order by i", "delete from p where a in (select a from k) returning *", "select * from k order by i",
     "update p set b = (select 60)", "update p set (a, b) = (select max(a) + p.a, count(*) from p x) returning *", "insert into k select a, (select min(a) from p), default from p returning *", "update k set g = (select 1)", "update k set (i, g) = (select 1, 2)", "select * from p order by a", "select * from k order by i"],
    ["create table t (a int primary key, b int unique, c int)", "create index on t (c)", "create index on t ((b + c)) where c > 1", "insert into t values (1, 1, 1), (2, 2, 2), (3, 3, 3)", "update t set b = (select max(b) from t) + a, c = (select count(*) from t x where x.c <= t.c)", "select * from t where c = 2", "select * from t where b + c = 7 and c > 1",
     "update t set b = (select min(b) from t)", "update t set c = 5 where b = (select min(b) from t)", "select a from t where c = 5", "delete from t where c in (select c from t where c = 5)", "select * from t order by a"],
]

QUEUE = ["create table jobs (id int primary key, state text, who int)", "insert into jobs values (1, 'new'), (2, 'new'), (3, 'new')"]
SEEN = ["select * from jobs order by id"]
CLAIM = "update jobs set state = 'taken', who = %d where id = (select id from jobs where state = 'new' order by id limit 1) and state = 'new' returning id"
CROWDS = [
    QUEUE + ["begin", CLAIM % 1, "@2 " + CLAIM % 2, "@3 " + CLAIM % 3, "commit", "@2 " + CLAIM % 2, "@3 " + CLAIM % 3] + SEEN,
    QUEUE + ["begin", CLAIM % 1, "@2 " + CLAIM % 2, "@3 " + CLAIM % 3, "rollback"] + SEEN,
    QUEUE + ["begin", CLAIM % 1, "@2 " + RR, "@2 " + CLAIM % 2, "commit", "@2 rollback"] + SEEN,
    # a query about the row is asked again, and one about none keeps its answer
    on("begin", "update t set d = 1, b = 11 where a = 1", "insert into u values (11, 11), (12, 12)", "@2 update t set c = 'n' || (select count(*) from u where u.a <= t.b), b = (select max(a) from u) where a = 1 and (select count(*) from u where u.b >= t.b) > 0 returning *", "commit"),
    on("begin", "update t set b = 200 where a = 1", "@2 update t set c = 'hit' where a = 1 and b in (select b from u where u.a <= t.a + 1) returning *", "commit"),
    on("begin", "update t set b = 200 where a = 1", "@2 update t set c = 'hit' where a = 1 and exists (select 1 from u where u.a > t.a and u.b = t.b offset 0) returning *", "commit"),
    on("begin", "update t set a = 9 where a = 1", "@2 update t set b = (select count(*) from t) where a = (select 1) returning *", "commit"),
    on("begin", "update t set b = 5 where a = 1", "@2 update t set b = u.b + (select max(x.b) from t x) from u where u.a = t.a and t.a < 3 and t.b > (select 4) returning *", "commit"),
    on("begin", "update t set b = 5 where a = 1", "@2 delete from t where a = 1 and b = (select 5) returning *", "commit"),
    on("begin", "update t set b = 5 where a = 1", "@2 insert into t values (1, 1) on conflict (a) do update set b = t.b + (select b from t x where x.a = excluded.a) returning b, (select b from t x where x.a = 1)", "commit"),
    on("begin", "insert into t values (5, 5)", "@2 insert into t values (5, 6) on conflict (a) do update set b = t.b + (select count(*) from t) returning b, (select count(*) from t)", "commit"),
    on("begin", "delete from t where a = 1", "@2 update t set b = (select sum(b) from t) returning a, (select count(*) from t)", "commit"),
    # statements in WITH that wait
    on("begin", "with x as (select a from t where a < 3 for update), y as (update t set b = 0 where a in (select a from x) returning a) select count(*) from y", "@2 with x as (delete from t where a = (select a from t order by a limit 1 for update skip locked) returning *) insert into u select a + 10, b, c from x returning *", "commit"),
    on("with x as (update t set b = 0 where a = 1 returning a), y as (select a from t where a < 3 for update) select (select count(*) from x), (select count(*) from y)", "with y as (select a from t where a < 3 for update), x as (update t set b = 1 where a = 1 returning a) select (select count(*) from y), (select count(*) from x)",
       "with x as (delete from t where a = 1 returning a) select x.a, t.a from x, t where t.a < 3 for update of t", "with x as (delete from t where a = 2 returning a) select a from x for update"),
    QUEUE + ["create table taken (id int, who int)", "@2 begin", "@3 begin"] + ["@%d with j as (delete from jobs where id = (select id from jobs order by id limit 1 for update skip locked) returning id) insert into taken select id, %d from j returning *" % (i, i) for i in (1, 2, 3, 1)] + ["@2 rollback", "@3 commit", "with j as (delete from jobs where id = (select id from jobs order by id limit 1 for update skip locked) returning id) insert into taken select id, 1 from j returning *", "select * from taken order by id"] + SEEN,
    on("begin", "update t set b = 11 where a = 1", "@2 with x as (delete from t where a <= 2 returning a, b) insert into u select a + 10, b from x returning *", "commit"),
    on("begin", "delete from t where a = 1", "@2 with x as (update t set b = 0 where a <= 2 returning a) select count(*), (select count(*) from t) from x", "commit"),
    on("begin", "update t set b = 11 where a = 1", "@2 with x as (update t set c = 'x' where a = 2 returning a) update t set c = 'y' where a <= 2 returning a, b, c", "commit"),
    on("begin", "update t set b = 11 where a = 1", "@2 " + RR, "@2 with x as (delete from t where a = 1 returning a) select * from x", "commit", "@2 rollback"),
    on("begin", "insert into u values (9, 9)", "@2 with x as (insert into u values (9, 1) on conflict (a) do update set b = u.b + 1 returning b) select * from x", "commit"),
    # The tables that parts change are held like a target, also when the plan is there already.
    on("@2 with x as (delete from t where a = 1 returning a, b), y as (insert into u select a + 20, b from x returning a) select a from y", "begin", "lock table u in share mode", "@2 with x as (delete from t where a = 1 returning a, b), y as (insert into u select a + 20, b from x returning a) select a from y", "commit", "begin", "lock table t in share mode", "@2 with x as (delete from t where a = 2 returning a, b), y as (insert into u select a + 20, b from x returning a) select a from y", "commit"),
    on("@2 begin", "@2 with x as (delete from t where a = 3 returning a, b), y as (insert into u select a + 20, b from x returning a) select a from y", "lock table t in share mode nowait", "lock table t in row exclusive mode nowait", "lock table u in share mode nowait", "@2 commit"),
    on("@2 begin", "@2 with x as (select a from t for update), y as (delete from t where a = 1 returning a) select count(*) from x", "lock table t in share mode nowait", "@2 commit"),
    on("@2 with x as (update u set b = 1 where a = 1 returning a) select * from x", "drop table u", "@2 with x as (update u set b = 1 where a = 1 returning a) select * from x"),
    on("begin", "update t set b = 11 where a = 1", "@2 with x as (delete from u where a = 5), y as (delete from t where a = 1) select 1", "rollback"),
    # many rows, so that each statement stops and goes on
    ["create table t /* big */ (a int primary key, b int)", "insert into t select g, g % 7 from generate_series(1, 2000) g", "update t set b = (select count(*) from t x where x.a < 5) + b where a in (select a from t where b < 5)", "select count(*), sum(b) from t",
     "update t set (a, b) = (select a + 5000, max(x.b) from t x where x.a = t.b) where a % 50 = 0", "select count(*), min(a), max(a), sum(b) from t", "delete from t where b in (select b from t group by b having count(*) > 300) returning (select count(*) from t) = 2000", "delete from t where b in (select b from t group by b having count(*) > 300)", "select count(*), sum(b) from t",
     "insert into t select a, b + 1 from t on conflict (a) do update set b = excluded.b + (select min(a) from t)", "select count(*), sum(b) from t"],
]
# WITH in front.
WITHS = [
    each("with q as (select max(b) m from u) update t set b = (select m from q)", "with q as (select a, b from u) update t set b = q.b from q where q.a = t.a returning *", "with q as (select a, b from u) update t set b = q.b + (select count(*) from q) from q where q.a = t.a returning *, (select max(b) from q)",
         "with q as (select t.b) update t set b = 1", "with t as (select 5 as a) update t set b = t.a", "with t as (select 5 as a) update t set b = x.a from t x returning t.a, t.b", "with q as (select a from t) update t set a = a + 10 where a in (select a from q) returning (select count(*) from q)",
         "with recursive q (n) as (select 1 union all select n + 1 from q where n < 3) update t set b = (select sum(n) from q) where a in (select n from q) returning a, b", "with recursive q (n) as (select 1 union all select n + 1 from q) update t set b = (select n from q limit 1)",
         "with q as (select 1), q as (select 2) update t set b = 1", "with q as (select 1 / 0 as z) update t set b = 1", "with q as (select 1 / 0 as z) update t set b = (select z from q)", "with q as (select $$5$$) update t set b = (select * from q)", "with p as (select a from u), q as (select a + 1 as a from p) update t set (b, d) = (select max(q.a), count(*) from q, p) where a in (select a from q)",
         "with q (x, y) as materialized (select a, b from u) update t as o set b = (with r as (select * from q where x <= o.a) select sum(r.y) + max(s.y) from r, r s) returning *", "with q as (select 1) update q set a = 1"),
    each("with q as (select a from u) delete from t using q where q.a = t.a returning t.a, q.a", "with q as (select a from t) delete from t where a in (select a + 1 from q) or a in (select a from q x where x.a > 2) returning *, (select count(*) from q)", "with q as (select t.b) delete from t using u where u.a = t.a", "with q as (select 1) delete from t where z = 1",
         "with q as (select a from u) delete from t where exists (select 1 from q where q.a = t.a) returning (select max(a) from q)", "with q as (select a from u) delete from t where a = q.a", "with t as (select 1 as a) delete from t returning *", "with q as (select a from u) delete from t using q x, q y where x.a = t.a and y.a = x.a + 1 returning *"),
]
# Statements in WITH that change rows.
PARTS = [
    each("with gone as (delete from t where a <= 2 returning *) insert into u (a, b, c) select a + 10, b, c from gone returning *", "with x as (insert into u values (9, 9, 'new') returning a, b) select x.*, (select count(*) from u) from x", "with x as (delete from t) select count(*) from t",
         "with x as (update t set b = 1 where a = 3) select * from x", "with recursive x as (delete from t where a in (select a from x) returning a) select * from x", "select * from (with x as (delete from t returning a) select * from x) y", "insert into u with x as (delete from t returning a, b, c) select * from x",
         "with x as (delete from t where a = 4 returning *) insert into t select a, 0, 'again' from x", "with x(p, q) as (delete from t where a = 2 returning a, b) select p + q from x", "with x(p, q, r) as (delete from t returning a, b) select 1", "with x as (delete from t returning a), x as (select 1) select 1",
         "with x as (update t set b = 0 returning old.b as was, new.b as now, a) select sum(was), sum(now) from x where a < 3", "with x as (select max(a) m from t), y as (insert into t select m + 1, m from x returning a) select a, m from x, y", "with x as (delete from t returning a), y as (select a from x where a > 1) insert into u select a + 20 from y",
         "with recursive n (i) as (select 1 union all select i + 1 from n where i < 3), x as (delete from t where a in (select i from n) returning a) select sum(a) from x", "with x as (delete from t where a = 1 returning a) update u set b = x.a from x where u.a = x.a returning *", "with x as (insert into u values (1, 1) returning a) select 1",
         "with x as (delete from t returning a) delete from u using x where x.a = u.a returning u.a, (select count(*) from x), (select count(*) from u)", "with x as (update nosuch set a = 1) select 1", "with x as (update t set nosuch = 1) select 1", "with x as (insert into t values (9) returning a) select a from x union all select a from x"),
    # all of it runs, however little is read
    each("with x as (delete from t returning a) select 1", "with x as (delete from t returning a) select a from x order by a limit 1", "with x as (delete from t returning a) select count(*) from x limit 0", "with x as (delete from t returning a) insert into u select a from x where false", "with x as (insert into u select a + 30, b from t returning a) select 1 where exists (select 1 from x)",
         "with x as (update t set b = 5 where a = 1), y as (delete from u where a = 1), z as (insert into u values (77)) select (select count(*) from t), (select count(*) from u)", "with x as (delete from t returning a), y as (select 1 / 0 from x) select 1", "with x as (update t set b = 1 / (a - 2)) select 1", "with x as (delete from t returning a) select 1 / 0"),
    # two parts and one row
    each("with x as (delete from t where a = 3 returning a), y as (update t set b = 0 where a = 3 returning a) select 'x', a from x union all select 'y', a from y", "with y as (update t set b = 0 where a = 3 returning a), x as (delete from t where a = 3 returning a) select (select count(*) from x), (select count(*) from y)",
         "with x as (update t set c = 'one' where a = 2 returning a) update t set c = 'two' where a in (select a from x) returning a, c", "with x as (update t set c = 'one' where a = 2) update t set c = 'two' where a <= 2 returning a, c", "with x as (update t set c = 'one' where a = 2) delete from t where a <= 2 returning a, c",
         "with x as (delete from t where a = 2) update t set c = 'two' where a <= 2 returning a, c", "with x as (update t set b = b + 1 where a = 1 returning b), y as (update t set b = b + 10 where a = 1 returning b) select x.b, (select count(*) from y) from x", "with x as (update t set a = 50 where a = 1 returning a) update t set b = 1 where a = 1 or a = 50 or a in (select a from x)",
         "with x as (insert into u values (1, 1, 'z') on conflict (a) do update set c = 'upd' returning a, c), y as (insert into u values (1, 1, 'z') on conflict (a) do update set c = 'upd2' returning a, c) select * from x, y", "with x as (insert into u values (50, 1, 'z') returning a), y as (insert into u values (50, 1, 'z') on conflict do nothing returning a) select (select count(*) from x), (select count(*) from y)",
         "with x as (delete from t where a = 1 returning a) insert into t select a, 5 from x on conflict (a) do update set b = 6 returning b", "with x as (insert into t values (8, 8) returning a) update t set b = 9 where a in (select a from x) returning *", "with x as (insert into t values (8, 8) returning a) delete from t where a in (select a from x) returning *"),
    each("with x as (delete from t where b = (select max(b) from t) returning a) insert into t select x.a, (select count(*) from t) from x returning *", "with x as (update t set b = (select sum(b) from t) returning a, b) select sum(b), (select sum(b) from t) from x", "with x as (delete from t where a = 1 returning a) insert into t values (1, 1)",
         first=["update t set b = coalesce(b, 0) + 1", "delete from t where a = 2", "insert into t values (7, 70)", "update t set a = 8 where a = 4"]),
    on("begin", "with x as (delete from t where a = 1 returning *) insert into u select a + 10, b, c from x", "savepoint s", "with x as (delete from t returning *) insert into u select a, b, c from x", "rollback to s", "with x as (delete from t where a = 3 returning *), y as (insert into u values (3)) select 1", "rollback to s", "with x as (update t set b = 1 returning a) select count(*) from x", "commit"),
    ["create table log (n serial primary key, a int, what text default 'none')", *on("with x as (insert into log (a, what) select a, 'x' from t returning n), y as (insert into log (a) select a from t returning n) select (select count(*) from x), (select sum(n) from y)", "select count(*), count(distinct n), min(what) from log",
     "with x as (update t set b = b + 1 where a = 1 returning old.b as was, b) insert into log (a, what) select was, 'to ' || b from x returning n, a, what", "with x as (insert into log (a) values (1) returning n) select currval('log_n_seq') = n from x")],
    ["create table p (a int primary key, b int check (b < 50))", "create table k (i int primary key, a int references p, g int generated always as (i * 2) stored)", "insert into p values (1, 1), (2, 2)", "insert into k values (1, 1)",
     "with x as (insert into p values (5, 5) returning a) insert into k select 5, a from x returning *", "with x as (insert into k values (6, 6)) insert into p values (6, 6)", "with x as (insert into k values (7, 7)) insert into p values (8, 8)", "with x as (delete from p where a = 1) delete from k where a = 1", "with x as (delete from p where a = 6) select 1",
     "with x as (insert into p values (9, 90) returning a) select 1", "with x as (insert into k (i, g) values (1, 1)) select 1", "with x as (delete from k returning i, g) select sum(i), sum(g) from x", "select * from p order by a", "select * from k order by i"],
    ["create table t /* big */ (a int primary key, b int)", "create table u (a int primary key, b int)", "insert into t select g, g % 7 from generate_series(1, 2000) g", "with x as (delete from t where b < 3 returning a, b) insert into u select a, b from x where b > 0", "select count(*), sum(a) from t", "select count(*), sum(a) from u",
     "with x as (update t set b = b + 1 returning a, b), y as (delete from u returning a) select (select sum(b) from x), (select count(*) from y), (select sum(b) from t), count(*) from u", "select count(*), sum(b) from t", "with x as (delete from t returning a, b) select a from x order by a limit 2", "select count(*) from t", "select count(*) from u"],
]
# What a UNION gives, in columns of other types.
UNIONS = [
    ["create table t (a serial, b int, v varchar(3), n numeric(4,1), f float4 default 1.5)", "create sequence s", "insert into t (b) select 1.6 union all select 2 returning *", "insert into t (b) select 5000000000 union all select 2", "insert into t (v) select 'abcdef' union all select 'x'", "insert into t (v) select 'abcdef'::text union select 'x'", "insert into t (v) select 'ab   '::text union select 'x' order by 1 returning v",
     "insert into t (n) select 1.25 union all select 2 returning n", "insert into t (n, f) select b, b from t where b = 2 union select 2.33, 0.1 returning n, f", "insert into t (b) select 'x'::text union all select 'y'", "insert into t (b) select '1' union all select '2'", "insert into t (b) select null union all select null", "insert into t (b) select null union all select 1 returning b", "insert into t (b) select nextval('s') union all select 7 returning b",
     "insert into t (b, n) (select 1::int8, 2) intersect select 1, 2 returning b, n", "insert into t (b, n) (select 1::int8, 2) except all select 3, 2 returning b, n", "insert into t (b) with q as (select 5::int8 as z) select z from q union all select z + 1 from q returning b", "insert into t (b) select 1::int8 union all select 1 / 0", "insert into t (b, v) select 1 union all select 2", "insert into t (b) select 1, 2 union all select 2, 3", "insert into t (v) select true union all select false", "select b, v, n, f from t order by 1, 2, 3, 4"],
    # nulls and literals that have no type of their own, in any part
    [
     "create table u (x int primary key, y int not null, w text)", "insert into u (x, y) select 120, 1 union all values (121, null)", "select * from (select 120, 1 union all values (121, null)) q", "select 120, 1 union all values (121, null)",
     "select 1 union all select null", "select * from (select 1 union all select null) q", "select 1 union all (select null union all select 2)", "select * from (select 1 union all (select null union all select null)) q",
     "select 1 union all values (null), (null)", "insert into u (x, y) values (1, 2) union all values (3, null)", "select 1 union all values (null)", "select 1 union all values ('2')",
     "select 1 union all values ('2'), ('3')", "values (null) union all select 1", "values ('4'), (null) union all select 1", "select * from (values ('4') union all select 1) q",
     "select 1 union (select null union select null)", "(select null union all select null) union all select 1", "(select '1' union all select null) union all select 1", "select 1 union all (select null union all select 2) union all select '3'",
     "select null union all select null union all select 1", "select '7' union all select '8' union all select 1", "select 1 union all select * from (select null) q", "select 1 union all select * from (values (null)) q",
     "select 1 union all (values (null) order by 1)", "select 1 union all (values (null) limit 1)", "select 1 union all (select null order by 1)", "select 1 union all (select null limit 1)",
     "select 1 union all (with q as (select 1) select null from q)", "select 1 union all (with q as (select 1) values (null))", "select 1 union all select '2' order by 1", "select * from (select 1 union all (select '2' union all select '3')) q",
     "insert into u (x, y) select 5, 5 union all (select 6, null union all select 7, 7)", "insert into u (x, y) select 5, 5 union all (select 6, null union all select 7, null)", "insert into u (x, y) (select 15, '5' union all select 16, '6')", "insert into u (x, y) select 25, 5 union all select '26', '6'",
     "insert into u (x, y) values (35, 5) union all values ('36', '6')", "insert into u (x, y) values (45, 5) union all values ('46', '6'), ('47', '7')", "insert into u (x, y) select 55, '5' order by 1", "insert into u (x, y) values (56, '5') order by 1",
     "insert into u (x, y) values (57, '5'), (58, '6') limit 1", "insert into u (x, y, w) select 59, 5, 'a' union all select 60, 6, null", "insert into u (x, y, w) select 61, 5, null union all select 62, 6, null", "insert into u (x, y, w) select 63, null, null union all select 64, null, null",
     "with q as (select 1 as a union all values (null)) select * from q", "with recursive q as (select 1 as a union all values (null)) select * from q", "select (select 1 union all values (null) limit 1)", "select 1 in (select 1 union all values (null))",
     "select 1 intersect values (null)", "select 1 except values (null)", "select 1.5 union all values (null, 2)", "select 1, 2 union all values (null, '5')",
     "select 'a' union all values (null)", "select 'a'::varchar(3) union all values ('b')", "select null union all values (null)", "prepare p as select 1 union all values ($1)",
     "execute p(3)", "prepare p2 as select 1 union all values ($1), ($2)", "execute p2(3, 4)", "prepare p3 as insert into u (x, y) select 71, 1 union all values ($1, $2)",
     "execute p3(72, 73)", "select * from u order by x"],
]

DOCUMENTS = [
    ["create table docs (id int primary key, d jsonb default '{}')",
     "insert into docs(id, d['items'][1]['n']) values (1, '1') returning d",
     "insert into docs(id, d[2]) values (2, 'false') returning d",
     "insert into docs(id, d['2']) values (3, 'false') returning d",
     "update docs set d['items'][-1]['n']='7', d['other']=null where id=1 returning d",
     "update docs set d[2]='true' where id=2 returning d",
     "update docs set d[2]='true' where id=3 returning d",
     "update docs set d[1]['k']='5' where id=2",
     "update docs set d[null]='1' where id=1",
     "select * from docs order by id"]
]

CHOSEN = UNIONS + UPDATES + WITHS + PARTS + DELETES + ENDS + OWN + COUNTED + RULES + DOCUMENTS

VALUES = ["max(b)", "min(a)", "count(*)", "sum(b)", "max(d)", "count(b)"]


def number(r, row, depth=0, is_safe=False):
    """Something that's a number, mostly with a query in it. `row` is the name of the row around it, if there's one. A safe
    one gives a row at most: which of several conditions is asked first is open, so there no query may fail."""
    k = r.random()
    table = r.choice("tu")
    if k < 0.25:
        return "(select %s from %s)" % (r.choice(VALUES[:4]), table)
    if k < 0.4:
        return "(select %s from %s x where %s)" % (r.choice(["max(x.b)", "count(*)", "sum(x.a)"]), table, about(r, "x", row))
    if k < 0.55:
        return "(select x.%s from %s x where x.a = %s)" % (r.choice("ab"), table, r.choice([row + ".a", row + ".b", str(r.randint(1, 8))]) if row else r.randint(1, 8))
    if k < 0.62:
        return "(select x.b from %s x where %s order by x.a limit 1)" % (table, about(r, "x", row))
    if k < 0.66 and not is_safe:
        return "(select x.b from %s x where %s)" % (table, about(r, "x", row))
    if k < 0.72:
        return "(with w as (select * from %s) select max(w.a) + count(*) from w, w v where w.a = v.b)" % table
    if k < 0.76 and depth < 2:
        return "(select max(x.b) + %s from %s x)" % (number(r, None, depth + 1, is_safe), table)
    if k < 0.9 and row:
        return "%s.%s + %d" % (row, r.choice("aab"), r.randint(0, 3))
    return str(r.randint(0, 30))


def about(r, x, row):
    if row and r.random() < 0.7:
        return "%s.%s %s %s.%s" % (x, r.choice("ab"), r.choice(["=", "<", "<=", "<>"]), row, r.choice("ab"))
    return r.choice(["%s.a < 4", "%s.b is not null", "%s.b > 20", "%s.a in (select a from u)", "%s.a = (select max(a) from t)"]) % x


def condition(r, row):
    k, table = r.random(), r.choice("tu")
    if k < 0.25:
        return "%s.%s %s (select x.%s from %s x%s)" % (row, r.choice("aab"), r.choice(["in", "in", "not in", "= any", ">= all", "<> all"]), r.choice("aab"), table, r.choice(["", " where " + about(r, "x", row)]))
    if k < 0.45:
        return "%sexists (select 1 from %s x where %s)" % (r.choice(["", "", "not "]), table, about(r, "x", row))
    if k < 0.65:
        return "%s.%s %s %s" % (row, r.choice("ab"), r.choice(["=", "<", ">=", "<>"]), number(r, row, is_safe=True))
    if k < 0.75:
        return "(%s or %s)" % (condition(r, row), condition(r, row))
    return "%s.a %s %d" % (row, r.choice(["=", "=", "<", ">"]), r.randint(1, 8))


def where(r, row):
    return " where " + " and ".join(condition(r, row) for _ in range(r.choice([1, 1, 2]))) if r.random() < 0.8 else ""


def back(r, row):
    if r.random() < 0.4:
        return ""
    return " returning " + ", ".join(r.choice([row + ".a", row + ".b", "old.b", "new.b", number(r, row), number(r, row), number(r, r.choice(["old", "new"]))]) for _ in range(r.randint(1, 3)))


def sets(r, row):
    k = r.random()
    if k < 0.35:
        return "b = " + number(r, row)
    if k < 0.55:
        return "(b, c) = (select x.b, x.c from %s x where x.a = %s.%s)" % (r.choice("tu"), row, r.choice("aab"))
    if k < 0.65:
        return "(c, b) = (select max(x.c), count(*) from %s x where %s), d = %s" % (r.choice("tu"), about(r, "x", row), number(r, row))
    if k < 0.8:
        return "a = %s.a + %d%s" % (row, r.choice([1, 10, 20]), r.choice(["", ", b = " + number(r, row)]))
    if k < 0.85:
        return "a = " + number(r, row)
    return "b = %s, d = %s" % (number(r, row), number(r, row))


def statement(r):
    """Mostly one of `plain`, and sometimes a WITH in front that takes the place of `u`."""
    if r.random() < 0.2:
        return parts(r)
    out = plain(r)
    if not re.match("update|delete from t", out) or r.random() < 0.7:
        return out
    rows = r.choice(["select * from u", "select a, b, c from t", "select a + 1 as a, b, c from u where b is not null", "select * from u where a in (select b / 10 from t)", "select x.a, y.b, x.c from u x join t y on x.a = y.a"])
    out = re.sub(r"\b(from|using) u\b", r"\1 w1 as u" if r.random() < 0.5 else r"\1 w2 as u", out).replace("as u x", "x").replace("as u o", "o")
    return "with w1 as %s(%s), w2 as (%s) %s" % (r.choice(["", "materialized ", "not materialized "]), rows, r.choice([rows, "select * from w1 where a < 4", "select x.* from w1 x, w1 y where x.a = y.a"]), out)


def part(r):
    k = r.random()
    if k < 0.35:
        return "delete from %s where a %s %d" % (r.choice("ttu"), r.choice(["=", "<", ">"]), r.randint(1, 6))
    if k < 0.7:
        return "update %s set %s where a %s %d" % (r.choice("ttu"), r.choice(["b = " + number(r, None, 0, True), "c = 'part'", "b = b + 1"]), r.choice(["=", "<", ">"]), r.randint(1, 6))
    end = r.choice(["", " on conflict do nothing", " on conflict (a) do update set b = excluded.b"])
    if k < 0.85:
        return "insert into %s (a, b, c) values (%d, %s, 'part')%s" % (r.choice("tu"), r.randint(1, 30), number(r, None, 0, True), end)
    return "insert into %s (a, b, c) select a + %d, b, c from %s%s" % (r.choice("tu"), r.choice([10, 20, 30]), r.choice("tu"), end)


def parts(r):
    """Statements in WITH that change rows, which others there and the one behind them read, or not."""
    count, made = r.choice([1, 1, 2, 3]), []
    for i in range(count):
        made.append("p%d as (%s returning a, b, c)" % (i, part(r)) if i == 0 or r.random() < 0.7 else "p%d as (select a, b, c from p%d where b is not null)" % (i, i - 1))
    p = "p%d" % r.randrange(count)
    end = r.choice([
        "select count(*), sum(a), max(b) from %s" % p, "select * from %s order by a, b, c" % p, "select (select count(*) from t), (select count(*) from u)", "select x.a, t.b from %s x join t on t.a = x.a order by 1, 2" % p, "select a from %s order by a limit 1" % p,
        "insert into %s (a, b, c) select a + %d, b, c from %s%s returning a, b" % (r.choice("tu"), r.choice([0, 0, 10, 40]), p, r.choice(["", " on conflict do nothing", " on conflict (a) do update set c = 'end'"])),
        "delete from %s where a in (select a from %s) returning a" % (r.choice("tu"), p), "update t set b = x.b from %s x where x.a = t.a returning t.a, t.b" % p, "update t set c = 'end' where a < %d returning a, (select count(*) from %s)" % (r.randint(1, 6), p), plain(r)])
    return "with %s %s" % (", ".join(made), end)


def plain(r):
    k = r.random()
    row = r.choice(["t", "t", "o"])
    name = "t" if row == "t" else "t as o"
    if k < 0.4:
        return "update %s set %s%s%s" % (name, sets(r, row), where(r, row), back(r, row))
    if k < 0.5:
        return "update %s set %s from u where u.a = %s.a and %s%s" % (name, sets(r, row), row, condition(r, r.choice([row, "u"])), back(r, row))
    if k < 0.62:
        return "delete from %s%s%s" % (name, where(r, row), back(r, row))
    if k < 0.67:
        return "delete from %s using u where u.a = %s.a and %s%s" % (name, row, condition(r, r.choice([row, "u"])), back(r, row))
    if k < 0.8:
        rows = ", ".join("(%d, %s, '%s')" % (r.randint(1, 12), number(r, None), r.choice("pqr")) for _ in range(r.choice([1, 2, 3])))
        source = "values " + rows if r.random() < 0.6 else "select a + %d, b, c from %s" % (r.choice([0, 5, 10]), r.choice("tu"))
        end = r.choice([" on conflict do nothing", " on conflict (a) do update set %s%s" % (sets(r, row), where(r, row)), " on conflict (a) do update set b = excluded.b + %s" % number(r, "excluded")])
        return "insert into %s (a, b, c) %s%s%s" % (name, source, end, back(r, row))
    if k < 0.9:
        return "insert into u values (%d, %d, '%s') on conflict (a) do update set b = excluded.b + %d" % (r.randint(1, 9), r.randint(0, 40), r.choice("stu"), r.randint(0, 2))
    return r.choice(["delete from u where a = %d" % r.randint(1, 9), "select a, b, c, d from t order by a", "insert into t (a, b) values (%d, %d)" % (r.randint(1, 20), r.randint(0, 40))])


def script(r):
    out = [r.choice([T, T, T.replace("b int", "b int unique"), T.replace("a int primary key", "a int, primary key (a)").replace("d int default 7", "d int default 7, e int generated always as (b + 1) stored")]), U]
    if r.random() < 0.5:
        out.append(r.choice(["create index on t (b)", "create index on t (b, a) where b > 5", "create index on u (b)"]))
    out += [ROWS, MORE]
    if r.random() < 0.6:
        in_block = False
        for _ in range(r.randint(5, 14)):
            if not in_block and r.random() < 0.3:
                out.append("begin")
                in_block = True
            elif in_block and r.random() < 0.25:
                out.append(r.choice(["commit", "rollback"]))
                in_block = False
            else:
                out.append(statement(r))
        return out + ["commit"] * in_block + ALL
    began = set()
    for _ in range(r.randint(8, 20)):
        who = r.randint(1, 3)
        if who not in began and r.random() < 0.5:
            out.append("@%d %s" % (who, RR if r.random() < 0.25 else "begin"))
            began.add(who)
        elif who in began and r.random() < 0.35:
            out.append("@%d %s" % (who, r.choice(["commit", "commit", "rollback"])))
            began.discard(who)
        else:
            out.append("@%d %s" % (who, statement(r)))
    return out + ["@%d commit" % i for i in (1, 2, 3, 1, 2, 3)] + ALL
