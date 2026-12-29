"""Scripts about views for sql_diff.py. The random ones make views of random queries, change what these read, and ask on."""

from join_scripts import TYPES, Made, change, column, conditions, query, select, sources

T = [
    "create table t (id int primary key, a int, b text collate \"C\", c numeric(5,2) default 3, at timestamptz)",
    "insert into t values (1, 2, 'x', 1.5, '2026-01-02'), (2, 3, 'y', null, null), (3, null, null, 7, '2026-01-01 12:00')",
]
VIEWS = "select relname, relkind, relnatts, relhasrules, reloptions, reltuples, relreplident from pg_class where relkind = 'v' and relnamespace = 'public'::regnamespace order by 1"
COLUMNS = "select c.relname, a.attname, a.attnum, format_type(a.atttypid, a.atttypmod), a.attnotnull, a.attcollation <> 0 from pg_attribute a join pg_class c on c.oid = a.attrelid where c.relkind = 'v' and c.relnamespace = 'public'::regnamespace order by 1, 3"
NEEDS = """select c.relname, d.refclassid::regclass, case d.refclassid when 'pg_class'::regclass then d.refobjid::regclass::text when 'pg_type'::regclass then d.refobjid::regtype::text end, d.refobjsubid, d.deptype
from pg_depend d join pg_rewrite r on r.oid = d.objid and d.classid = 'pg_rewrite'::regclass join pg_class c on c.oid = r.ev_class where r.rulename = '_RETURN' and c.oid >= 16384 order by 1, 2, 3, 4, 5"""
SAID = "select table_name, table_type from information_schema.tables where table_schema = 'public' order by 1"
USED = "select view_name, table_name, column_name from information_schema.view_column_usage where view_schema = 'public' order by 1, 2, 3"

CHOSEN = [
    # what a view needs of the tables that it joins, and names by their places when others go
    [
        "create table t (a int, b int, c int, d int)",
        "create table u (a int, x int, y int)",
        "create view v1 as select t.a, u.x from t join u on u.x = t.b",
        "create view v2 as select a from t join u using (a)",
        "create view v3 as select t.a from t, u",
        "create view v4 as select t.a from t left join u on true",
        "create view v5 as select q.a from (select * from t) q",
        "create view v6 as select t.a from t where exists (select from u where u.x = t.b)",
        "create view v8 as select count(*) from t natural join u",
        "create view v9 as select j.x from (t join u on t.a = u.a) as j (a, b, c, d, e, x, y)",
        "create view v10 as with q as (select * from t) select a from q",
        "create view v11 as select a from t union select x from u",
        "create view v12 as select 1 from t join u using (a)",
        "create view v13 as select j.x from (t join u using (a)) as j",
        "create view v14 as select a from t full join u using (a)",
        "select v.relname, c.relname, a.attname from pg_depend d join pg_rewrite r on r.oid = d.objid join pg_class v on v.oid = r.ev_class join pg_class c on c.oid = d.refobjid left join pg_attribute a on a.attrelid = c.oid and a.attnum = d.refobjsubid where d.classid = 2618 and d.refclassid = 1259 and d.deptype = 'n' and c.relname in ('t', 'u') order by substr(v.relname, 2)::int, 2, 3",
        "alter table u drop column y",
        "alter table t drop column d",
        "alter table t drop column c",
        "alter table u alter x type bigint",
    ],
    [
        "create table t (a int, b int, c int, d int)",
        "create table u (a int, x int, y int, z int)",
        "insert into t values (1, 2, 3, 4), (5, 6, 7, 8)",
        "insert into u values (1, 2, 30, 40), (5, 60, 70, 80)",
        "create view v1 as select t.a, u.x from t join u on u.x = t.b",
        "create view v2 as select a, u.x from t join u using (a)",
        "create view v4 as select t.a from t left join u on u.x = t.b",
        "create view v8 as select count(*) from t natural join u",
        "create view v9 as select j.p1, j.p6, j.p8 from (t join u on t.a = u.a) as j (p1, p2, p3, p4, p5, p6, p7, p8)",
        "create view v13 as select j.x, j.z from (t join u using (a)) as j",
        "create view v14 as select a, z from t full join u using (a)",
        "create view v15 as select q.a, r.x, r.z from t as q (a, b, c, d) join u as r (a, x, y, z) on q.a = r.a",
        "create view v16 as select j.a, j.z from (t join u using (a) join t t2 using (a)) as j (a, b, c, d, x, y, z, b2, c2, d2)",
        "create view v17 as select a, w.x from t join lateral (select u.x from u where u.a = t.a) w on true",
        "alter table u drop column y",
        "alter table t drop column c",
        "alter table t alter d type bigint",
        "alter table t rename b to bb",
        "alter table u add column b int default 9",
        "alter table t add column z int default 9",
        "select * from v1 order by 1",
        "select * from v2 order by 1",
        "select * from v4 order by 1",
        "select * from v8",
        "select * from v9 order by 1",
        "select * from v13 order by 1",
        "select * from v14 order by 1",
        "select * from v15 order by 1",
        "select * from v16 order by 1",
        "select * from v17 order by 1",
        "alter table u drop column x",
        "alter table u drop column z",
        "alter table t drop column a",
        "alter table u alter z type text",
        "alter table u drop column b",
        "select table_name, table_schema from information_schema.view_table_usage where view_schema = 'public' order by view_name, 1",
        "drop table t, u",
    ],
    [
        "create table t (a int, b int, c int, d int)",
        "create table u (a int, x int, y int, z int)",
        "insert into t values (1, 2, 3, 4), (5, 6, 7, 8)",
        "insert into u values (1, 2, 30, 40), (5, 60, 70, 80)",
        "create view v1 as select q.a, q.d from t as q (a, b, c, d)",
        "create view v2 as select q.a from t as q (a, b)",
        "create view v3 as select j.p1, j.p8 from (t join u on t.a = u.a) as j (p1, p2, p3, p4, p5, p6, p7, p8)",
        "create view v4 as select k.p1, k.z from ((t join u using (a)) as j (p1, p2, p3, p4) join u u2 on u2.a = p1) as k (p1, p2, p3, p4, p5, p6, p7, p8, p9, p10, z)",
        "create view v5 as select q.x from t as q (x, y) where exists (select from u as r (a, b, c, e) where r.a = q.x and r.e > 0)",
        "create view v6 as select q.b from t as q (a)",
        "alter table t drop column c",
        "alter table u drop column y",
        "alter table t add column e int default 5",
        "alter table t add column z int default 6",
        "alter table u add column p1 int default 7",
        "select * from v1 order by 1",
        "select * from v2 order by 1",
        "select * from v3 order by 1",
        "select * from v4 order by 1",
        "select * from v5 order by 1",
        "select * from v6 order by 1",
    ],
    # making them, and names that are taken
    T + [
        "create view v as select id, a, b, c from t", "create view v as select 1", "create table v (a int)", "create view t as select 1", "create or replace view t as select 1", "create sequence v", "create index v on t (a)", "select * from v", "select * from v x where x.a = 2",
        "select v.b, count(*) from v group by v.b order by 1", "select v.id from v, t where v.id = t.id and t.a = 3", "select public.v.id from public.v", "select at from v", "select ctid from v", "select tableoid from v", VIEWS, COLUMNS, NEEDS, SAID, USED,
        "create view d1 as select 1 as a, 2 as a", "create view d2 as select 'x' as t, null as n", "select t || 'y', n || 'z' from d2", "create view d3 (a, b, c) as select 1, 2", "create view d4 as select $1", "create view d5 as select", "select * from d5",
        "create view d6 as select b || 'x' as bb, 'a' collate \"C\" as c from t", "select * from d6", "create view d7 as select * into zz from t", "create view d8 as with x as (delete from t returning *) select * from x", "create view d9 as select row(1, 2) as r",
        "create view d10 as select nope from t", "create view d11 as select * from nope", "create view nosuch.v as select 1", "create view d12 (a, a) as select 1, 2", "create view d14 (x) as select id, a from t", "select * from d14", "create view d15 as values (1, 'a'), (2, 'b')",
        "select * from d15", "create view d16 as select id, a from t union select 9, 9 order by 1 desc limit 2", "select * from d16", "create view d17 as with recursive r as (select 1 as n union all select n + 1 from r where n < 5) select n from r", "select sum(n) from d17",
        "create recursive view d18 (n) as values (1) union all select n + 1 from d18 where n < 4", "select * from d18", "create view d19 as select a, sum(c) as s from t group by a having count(*) > 0", "select * from d19 where s > 1", COLUMNS, NEEDS,
    ],
    # doing it again, and what must stay
    T + [
        "create or replace view v as select id, a, b from t", "create view w as select * from v where a > 2", "create or replace view v as select id, a from t", "create or replace view v as select id, a as x, b from t", "create or replace view v as select id, a::bigint as a, b from t",
        "create or replace view v as select id, a, b collate \"en_US\" as b from t", "create or replace view v as select id, a + 1 as a, b, c, at from t where a > 1", "select * from v", "select * from w", "create or replace view v as select * from v", "create or replace view v as select id, a, b, c, at from w, t",
        "create or replace view w as select id, a, b, 5 as five from t", "create or replace view v as select id, a, b, c, at, five from w join t using (id, a, b)", "select * from v", VIEWS, NEEDS, "drop view w", "drop view w cascade", "drop view v", SAID,
    ],
    # wrong kinds
    T + [
        "create sequence s", "create index ti on t (a)", "create view v as select id, a from t", "drop table v", "drop view t", "drop view s", "drop view ti", "drop view nope", "drop view if exists nope, nope2", "drop view if exists t", "drop index v", "drop sequence v", "truncate v",
        "truncate t, v", "create index on v (a)", "select nextval('v')", "create sequence s2 owned by v.a", "create table w (a int references v (a))", "copy v from stdin", "alter sequence v restart", "drop table t, v", "drop view v, t", "drop view v, v", "select * from v",
        "comment on table v is 'x'", "comment on view v is 'a view'", "comment on view t is 'x'", "comment on column v.a is 'a column'", "comment on column v.nope is 'x'", "select obj_description('v'::regclass), col_description('v'::regclass, 2)",
        "begin", "lock table v", "lock table v in share mode", "commit",
    ],
    # changing them
    T + [
        "create view v as select id, a from t", "alter table v rename to v2", "select * from v", "alter view v2 rename to v", "alter view t rename to x", "alter view v rename column a to aa", "select aa from v", "select a from v", "alter table v rename column aa to a",
        "alter table v rename a to id", "alter table v rename nope to x", "alter table v add column z int", "alter table v drop column a", "alter table v alter column a type text", "alter table v alter column a set not null", "alter table v add constraint q check (a > 1)",
        "alter table v add primary key (a)", "alter view v set (security_barrier = true)", VIEWS, "alter view v set (security_invoker, security_barrier = off)", VIEWS, "alter view v reset (security_barrier)", VIEWS, "alter view v set (nope = 1)", "alter view v set (security_barrier = 7)",
        "create schema s", "alter view v set schema s", "select * from s.v", "select * from v", "alter view if exists v set schema s", "alter view if exists nope rename to x", "alter view s.v rename to w", "select * from s.w", "alter view s.w set schema public", "alter view w owner to current_user",
        "alter view w owner to nobody", "drop schema s", "select * from w",
    ],
    # what they read gets other names, places and columns
    T + [
        "create table u (id int, d text)", "insert into u values (1, 'one'), (3, 'three')", "create view star as select * from t", "create view named as select t.a, t.b from t where t.id < 3", "create view joined as select * from t join u using (id)", "create view natural_ as select * from t natural join u",
        "create view inner_ as select (select max(a) from t) as most, exists (select from u where u.id = t.id) as there from t", "create view aliased as select x.id, x.y from t x (id, y)", "alter table t rename a to a2", "alter table t rename to tt", "alter table u rename d to at",
        "alter table tt add d text default 'new'", "alter table u add a int default 5", "alter table u add z int default 6", *["select * from %s" % v for v in ("star", "named", "joined", "natural_", "inner_", "aliased")],
        "create schema s", "alter table tt set schema s", *["select * from %s" % v for v in ("star", "named", "joined", "natural_", "inner_", "aliased")], "set search_path = s", "select * from public.joined", "reset search_path", COLUMNS, NEEDS,
        "drop table s.tt", "drop table u", "drop table u cascade", SAID, "drop schema s", "drop schema s cascade", SAID,
    ],
    # what they read can't go
    T + [
        "create sequence s", "create type mood as enum ('sad', 'ok')", "alter table t add m mood default 'ok'", "create view v as select id, a from t where b > 'a'", "create view w as select 'sad'::mood as m, nextval('s') as n", "create view x as select count(*) from v",
        "create view y as select m from t", "alter table t drop b", "alter table t drop a", "alter table t drop at", "alter table t drop c, drop b", "drop type mood", "drop sequence s", "drop table t", "drop view v", "alter table t drop b cascade", SAID, "alter type mood rename to feeling",
        "alter type feeling rename value 'sad' to 'low'", "select * from y order by m", "select m from w", "drop sequence s cascade", SAID, "drop type feeling cascade", SAID, "select * from t order by id",
    ],
    # a key that GROUP BY relies on
    T + ["create view g as select id, a, b, count(*) from t group by id", "select * from g", "alter table t drop constraint t_pkey", "alter table t drop constraint t_pkey cascade", SAID, "create view g as select id, a, count(*) from t group by id"],
    # literals and the session
    [
        "create table t (id int, d date, z timestamptz)", "insert into t values (1, '2026-02-01', '2026-02-01 00:00+00')", "set datestyle = 'ISO, DMY'", "set timezone = 'Asia/Kolkata'", "create view v as select id from t where d = '01/02/2026'", "create view w as select z = '2026-02-01 05:30' as same, '2026-02-01 05:30'::timestamptz as lit from t",
        "create view n as select 'now'::timestamptz = 'now'::timestamptz as eq, 'today'::date - 'yesterday'::date as one", "reset datestyle", "set timezone = 'UTC'", "select * from v", "select * from w", "select * from n",
        "create view u as select current_user = session_user as same, now() = now() as eq, '1 day'::interval as d, 'a' as c", "select * from u",
    ],
    # locks go through to the tables
    T + [
        "create view v as select id, a from t where a is not null", "create view w as select v.id, x.b from v join t x using (id)", "begin", "select * from v where id = 1 for update", "@2 select * from t where id = 1 for update nowait", "@2 select * from t where id = 2 for update nowait", "rollback",
        "begin", "select * from w for share of w", "@2 select id from t for update skip locked", "rollback", "select * from (select a, count(*) from v group by a) q for update", "create view c as select count(*) from t", "select * from c for update", "select * from t, c where t.id = 1 for update of t",
    ],
    # in transactions, and beside others
    T + [
        "begin", "create view v as select a from t", "@2 select * from v", "select * from v", "savepoint x", "drop view v", "select * from v", "rollback to x", "commit", "@2 select * from v", "begin", "create or replace view v as select a * 10 as a from t", "@2 select * from v", "commit", "@2 select * from v",
        "begin", "drop view v", "@2 select * from v", "commit", "@2 select * from v", "begin isolation level repeatable read", "select count(*) from t", "@2 create view v as select 7 as a", "select * from v", "commit", "select * from v",
    ],
    # prepared statements see the view of today
    T + [
        "create view v as select id, a from t", "prepare p as select * from v where id < 3", "execute p", "create or replace view v as select id, a + 100 as a from t", "execute p", "create or replace view v as select id, a, b from t", "execute p", "alter table t rename a to q", "drop view v", "execute p",
    ],
    # other types for columns that a view reads, or doesn't
    T + [
        "create view v as select id from t where a > 1", "alter table t alter a type bigint", "alter table t alter a type int", "alter table t alter b type varchar(40)", "alter table t alter id type bigint", "select * from v",
        "create view w as select * from t", "alter table t alter b type text", "alter table t add d int generated always as (a + 1) stored", "create view x as select d from t", "alter table t alter d set expression as (a + 2)", "select * from x order by d",
        "alter view v alter id type bigint", "drop view v, w", "alter table t alter a type bigint", "alter table t alter b type text", "select * from t order by id", SAID,
    ],
    # many deep
    ["create table t (a int)", "insert into t values (1)", "create view v0 as select a from t"] + ["create view v%d as select a + 1 as a from v%d" % (i, i - 1) for i in range(1, 21)] + ["select * from v20", "drop view v3", "drop view v3 cascade", SAID, "select * from v2"],
    T + ["create view v with (security_barrier) as select * from t", "create view v with (nope = 1) as select 1", "create view o2 with (security_barrier, security_barrier) as select 1", "create view o3 with (security_barrier = maybe) as select 1", VIEWS, "select reloptions from pg_class where relname = 'v'"],
]


def rename_column(r, t, tables):
    old, of = r.choice(t.columns)
    new = r.choice("klmnop")
    if new in dict(t.columns):
        return None
    t.columns = [(new if n == old else n, u) for n, u in t.columns]
    t.key = [new if n == old else n for n in t.key]
    return "alter table %s rename column %s to %s" % (t.name, old, new)


def disturb(r, tables, views):
    """Changes something that views read, or a view."""
    k = r.random()
    t = r.choice(tables)
    if k < 0.3:
        return rename_column(r, t, tables)
    if k < 0.45:
        old, t.name = t.name, t.name + "r"
        return "alter table %s rename to %s" % (old, t.name)
    if k < 0.65:
        name = r.choice("abcdefghq")
        if name in dict(t.columns):
            return None
        of = r.choice(["int", "text", "bigint"])
        t.columns.append((name, of))
        return "alter table %s add column %s %s default %s" % (t.name, name, of, r.choice(TYPES[of]))
    if k < 0.8 and views:
        v = r.choice(views)
        return rename_column(r, v, views)
    if k < 0.9 and views:
        v = r.choice(views)
        old, v.name = v.name, v.name + "r"
        return "alter view %s rename to %s" % (old, v.name)
    # Only what a view reads: that it's refused, and why, is what's compared.
    return "drop table %s" % t.name if any(t.name in v.reads for v in views) else None


class View:
    def __init__(self, name, text, columns, tables):
        self.name, self.columns, self.key = name, columns, []
        self.reads = [t.name for t in tables if (" %s " % t.name) in text.replace(",", " ").replace(")", " ").replace("(", " ") + " "]
        self.create = "create view %s as %s" % (name, text)


def script(r):
    tables = [Made(r, n) for n in ("t", "u", "w")[: r.randint(1, 3)]]
    out = [t.create for t in tables]
    for t in tables:
        out += t.rows(r)
    if r.random() < 0.5:
        out += [t.index(r) for t in tables for _ in range(r.randint(0, 2))]
    views = []
    for i in range(r.randint(1, 4)):
        text, columns = query(r, tables + views * 2, r.choice([0, 0, 2]))
        views.append(View("v%d" % i, text, columns, tables + views))
        if r.random() < 0.2:
            names = r.sample("abcdefghijk", len(columns))
            if " as bad" not in text:
                views[-1].create = views[-1].create.replace(" as ", " (%s) as " % ", ".join(names), 1)
                views[-1].columns = [(n, t) for n, (_, t) in zip(names, columns)]
        out.append(views[-1].create)
    for _ in range(r.randint(8, 16)):
        k = r.random()
        if k < 0.3:
            out.append(disturb(r, tables, views) or "select * from %s" % r.choice(views).name)
        elif k < 0.4:
            out.append(change(r, tables))
        elif k < 0.5:
            t = r.choice(tables)
            item, parts = sources(r, tables + views, 2)
            out.append("insert into %s select %s from %s%s" % (t.name, ", ".join(column(r, item)[0] for _ in t.columns), item.text, conditions(r, item, parts)))
        elif k < 0.6:
            out.append("select * from %s" % r.choice(views).name)
        else:
            out.append(select(r, tables + views * 2))
    out += ["select * from " + v.name for v in views] + [COLUMNS, NEEDS, USED]
    t = r.choice(tables)
    return out + ["drop table %s" % t.name, "drop table %s cascade" % t.name, SAID]
