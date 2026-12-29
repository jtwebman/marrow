"""Scripts for sql_diff.py about conditions that ask a query for each row: EXISTS, IN and their opposites, in SELECT, UPDATE and DELETE."""

import join_scripts
from join_scripts import KINDS, LOOK_ALIKE, TYPES, Made, column, conditions, kin, leaf, sources

ROWS = [
    "create table o (id int primary key, c int, d int, s text)", "create table i (id int primary key, o int, c int not null, s text)", "create table g (id int primary key, i int, k text)",
    "insert into o select n, nullif(n % 7, 3), n % 5, 's' || n % 4 from generate_series(1, 40) n", "insert into i select n, nullif(n % 11, 4), n % 6, 's' || n % 3 from generate_series(1, 30) n", "insert into g select n, n % 13, 'k' || n % 5 from generate_series(1, 25) n",
]
CONDITIONS = [
    "exists (select 1 from i where i.o = o.c)", "not exists (select 1 from i where i.o = o.c)", "exists (select 1 from i where i.o = o.c limit 1)", "exists (select i.id from i where i.o = o.c order by i.id desc limit 5)", "exists (select 1 from i where i.o = o.c limit 0)", "not exists (select 1 from i where i.o = o.c limit 0)", "exists (select 1 from i where i.o = o.c offset 1)", "exists (select 1 from i where i.o = o.c limit null)",
    "exists (select 1 / 0 from i where i.o = o.c)", "exists (select o from i where i.o = o.c group by o)", "exists (select count(*) from i where i.o = o.c)", "exists (select count(*) from i where i.o = o.c group by i.c)", "exists (select o from i where i.o = o.c group by o having count(*) > 2)", "exists (select distinct i.c from i where i.o = o.c)", "exists (select 1 from i where i.o = o.c union all select 1 from g where g.i = o.d)",
    "c in (select o from i)", "c not in (select o from i)", "c not in (select o from i where o is not null)", "c not in (select o from i where false)", "c in (select o from i where false)", "c not in (select c from i)", "id not in (select c from i)", "c + 1 in (select o * 2 from i)", "c in (select o from i limit 3)", "c in (select max(o) from i group by c)", "c in (select o from i union select id from g)", "c in (values (1), (2), (null))", "c not in (values (1), (2))", "c not in (values (1), (null))", "c = any (select o from i where i.c = d)", "c <> all (select o from i where i.c = d)", "not c = any (select o from i)", "not (c <> all (select o from i))", "not c in (select o from i where i.s = o.s)",
    "c < any (select o from i)", "c >= all (select o from i where o is not null)", "c > all (select o from i where i.c = d)", "not c > all (select o from i where i.c = d)", "c <> any (select o from i)", "c = all (select o from i where i.c = d)", "s like any (select left(k, 0) || 's%' from g)",
    "(c, d) in (select o, c from i)", "(c, d) not in (select o, c from i)", "(id, d) not in (select id, c from i)", "(c, d) not in (select o, c from i where o is not null)", "(d, c) = any (select c, o from i)", "(c, d) <> all (select o, c from i)", "(c, s) in (select i.o, i.s from i join g on g.i = i.id)",
    "exists (select 1 from i join g on g.i = i.id where i.o = o.c)", "exists (select 1 from i left join g on g.i = i.id where i.o = o.c and g.id is null)", "exists (select 1 from i left join g on g.i = i.id and g.k = o.s where i.o = o.c)", "not exists (select 1 from i, g where i.o = o.c and g.i = o.d)", "exists (select 1 from i where i.o = o.c and exists (select 1 from g where g.i = i.id))", "exists (select 1 from i where i.o = o.c and not exists (select 1 from g where g.i = i.id and g.id > o.id))", "exists (select 1 from i where i.o = o.c and i.id in (select i from g where k = 'k1'))", "exists (select 1 from (select * from i where c > 2) i where i.o = o.c)", "exists (select 1 from (select o, count(*) as n from i group by o) i where i.o = o.c and n > 2)", "exists (select 1 from i, lateral (select i.c + 1 as e) x where i.o = o.c and x.e = o.d)", "exists (select 1 from (select * from i where i.o = o.c limit 1) x)",
    "exists (select 1 from i where i.o = o.c and o.d > 2)", "not exists (select 1 from i where i.o = o.c and o.d > 2)", "exists (select 1 from i where o.d > 2)", "not exists (select 1 from i where o.d > 2)", "exists (select 1 from i where i.o = o.c and 1 = 2)", "not exists (select 1 from i where i.o = o.c and null)", "exists (select 1 from i where i.o > o.c + 5)", "not exists (select 1 from i where i.o > o.c + 5)", "exists (select 1 where o.c = 1)", "exists (select 1 from i)", "not exists (select 1 from i where i.id = 99)",
    "3 in (select i.c from i where i.o = o.c)", "3 not in (select i.c from i where i.o = o.c)", "null in (select i.c from i where i.o = o.c)", "null not in (select i.c from i where i.o = o.c)", "c in (select o.c)", "c in (select i.o + o.d from i)", "c not in (select i.o + o.d from i)", "o.s in (select s from i)", "s collate \"und-x-icu\" in (select s from i)", "exists (select 1 from o p where p.c = o.d and p.id <> o.id)", "exists (select from i where i.o is not distinct from o.c)", "id in (select id from o where d = 1)", "exists (select 1 from i where i.o = o.c or i.c = o.d)", "exists (select 1 from i where i.id = o.id and i.o = o.c)",
    "exists (select 1 from i where i.o = o.c) or c is null", "case when exists (select 1 from i where i.o = o.c) then true end", "(exists (select 1 from i where i.o = o.c)) is not true", "exists (select 1 from i where i.o = o.c) and c in (select i from g) and d not in (select c from i where c > 3)",
]


def tables_first(more):
    return [
        ROWS + more + ["select id from o where %s order by id" % c for c in CONDITIONS],
        ROWS + more + ["select id, d from o where %s order by id limit 4" % c for c in CONDITIONS] + ["select d, count(*) from o where %s group by d order by d" % c for c in CONDITIONS[::3]],
    ]


JOINED = [
    "select o.id, i.id from o join i on i.id = o.d where exists (select 1 from g where g.i = o.id and g.id > i.id) order by 1, 2", "select o.id, i.id from o left join i on i.id = o.c where i.o in (select i from g) order by 1, 2", "select o.id, i.id from o left join i on i.id = o.c where i.o not in (select i from g) order by 1, 2", "select o.id, i.id from o left join i on i.id = o.c where not exists (select 1 from g where g.i = i.o) order by 1, 2", "select o.id, i.id from o full join i on i.id = o.id + 20 where exists (select 1 from g where g.i = i.id or g.id = o.id) order by 1, 2",
    "select o.id, i.id from o left join i on i.id = o.c where o.id in (select i from g) and i.c = 1 order by 1, 2", "select o.id from o, i, g where o.id = i.o and i.id = g.i and o.c in (select c from i) and g.id not in (select id from i where c = 2) order by 1", "select id from (select * from o where c in (select o from i)) o where d in (select c from i) order by id", "select x.id, x.n from (select o.id, (select count(*) from i where i.o = o.c and i.c in (select g.id from g where g.k = 'k2')) as n from o) x where n > 0 order by 1", "select id from o where c in (select o from i where i.c in (select id from g where k in (select 'k' || c from i where o = 1))) order by id",
    "with w as (select o from i where c = 2) select id from o where c in (select o from w) order by id", "with w as (select o from i where c = 2) select id from o where c not in (select o from w) and exists (select 1 from w where w.o = o.d) order by id", "select id from o where c in (with w as (select o from i where c = 2) select o from w) order by id", "select id from o where c in (select o from i for update) order by id", "select id from o where c in (select o from i) order by id for update", "select id from o where c in (select o from i) order by id limit 2 for update skip locked", "select id from o where exists (select 1 from i where i.o = o.c for share) order by id",
    "select distinct d from o where c in (select o from i) order by d limit 2", "select distinct id from o where c in (select o from i) order by id desc limit 2", "select distinct on (d) d, id from o where c in (select o from i) order by d, id limit 3", "select id, (select count(*) from i where i.o = o.c) from o where exists (select 1 from i where i.o = o.c) order by id limit 3", "select id from o where exists (select 1 from i where i.o = o.c) union all select id from i where o in (select c from o) order by 1", "select count(*), sum(id) from o where c in (select o from i)", "select id from o where c = (select max(o) from i) and exists (select 1 from i where i.id = o.id) order by id",
    "select t.oid::regclass::text from pg_class t where t.relkind = 'r' and exists (select 1 from pg_attribute a where a.attrelid = t.oid and a.attname = 'k') and t.relname in ('o', 'i', 'g')", "select n from generate_series(1, 10) n where n in (select c from i) order by n", "select n from generate_series(1, 10) n where not exists (select 1 from i where i.id = n * 4) order by n", "select id from o where c in (select n from generate_series(0, 3) n) order by id", "select id from o where exists (select 1 from generate_series(1, o.d) n where n = o.c) order by id",
    "select id from o where nextval('s') > 0 and c in (select o from i) order by id", "select id from o where c in (select o from i where nextval('s') > 0) order by id limit 3",
]
# An outer join that such a condition makes a plain one can be locked. Queries that count only on what's further out.
DROPS = [
    "select * from (select i.id from i left join i x1 on i.id = x1.c where exists (select * from g where g.i <> x1.c)) q for no key update", "select * from (select i.id from i left join i x1 on i.id = x1.c where x1.c > 0) q for no key update", "select * from (select i.id from i left join i x1 on i.id = x1.c where x1.c = any (array(select i from g))) q for no key update", "select * from (select i.id from i left join i x1 on i.id = x1.c where x1.c in (select i from g)) q for no key update", "select * from (select i.id from i left join i x1 on i.id = x1.c where x1.c = (select max(i) from g)) q for no key update", "select * from (select i.id from i left join i x1 on i.id = x1.c where exists (select from g where g.i = x1.c)) q for no key update", "select * from (select i.id from i left join i x1 on i.id = x1.c where exists (select from g where g.i <> x1.c)) q for no key update of q",
    "select o.id, i.id from o left join i on i.o = o.c where exists (select 1 from g where g.i = i.id) order by 1, 2 for update", "select o.id, i.id from o left join i on i.o = o.c where i.id in (select i from g) order by 1, 2 for update of i", "select o.id, i.id from o left join i on i.o = o.c where exists (select 1 from g join i i2 on i2.id = g.i where g.i = i.id) and o.id = 1 order by 1, 2 for update", "select o.id, i.id from o left join i on i.o = o.c where exists (select 1 from g where g.i = i.id limit 1) order by 1, 2 for update", "select o.id, i.id from o left join i on i.o = o.c where exists (select 1 from g where g.i = i.id offset 0) order by 1, 2 for update", "select o.id, i.id from o left join i on i.o = o.c where i.id not in (select i from g) order by 1, 2 for update", "select o.id, i.id from o left join i on i.o = o.c where not exists (select 1 from g where g.i = i.id) order by 1, 2 for update", "select o.id, i.id from o left join i on i.o = o.c where (i.id, i.c) in (select i, 5 from g) order by 1, 2 for update", "select o.id, i.id from o left join i on i.o = o.c where i.id in (select i from g group by i) order by 1, 2 for update", "select o.id, i.id from o left join i on i.o = o.c where i.id < any (select i from g) order by 1, 2 for update", "select o.id, i.id from o left join i on i.o = o.c where i.id = (select max(i) from g) order by 1, 2 for update", "select o.id, i.id from o left join i on i.o = o.c where exists (select 1 from g where g.i = i.id or i.c = 5) order by 1, 2 for update", "select o.id, i.id from o left join i on i.o = o.c where exists (select 1 from g where exists (select 1 from g g2 where g2.id = i.id)) order by 1, 2 for update", "select o.id, i.id from o left join i on i.o = o.c where i.id = any (array(select i from g)) order by 1, 2 for update", "select o.id, i.id from o left join i on i.o = o.c where exists (select 1 from g where g.i = i.id and i.c > 1 group by g.id) order by 1, 2 for update", "select o.id, i.id from o full join i on i.o = o.c where exists (select 1 from g where g.i = i.id) order by 1, 2 for update of i", "select o.id from o where not exists (select 1 from g where exists (select 1 from g g2 where g2.id = o.c)) order by 1", "select o.id from o where not exists (select 1 from g where not exists (select 1 from g g2 where g2.id = o.c + 1)) order by 1", "select o.id from o where not exists (select 1 from g where g.id not in (select i.c from i where i.o = o.c)) order by 1", "select o.id from o where exists (select 1 from g where g.id = o.id and o.c in (select i.o from i)) order by 1", "select o.id from o where exists (select 1 from g where g.id = o.id and o.c not in (select i.o from i)) order by 1", "select o.id from o where exists (select 1 from g where g.id = o.id and g.i in (select i.o from i group by i.o having count(*) > 0)) order by 1", "select o.id from o where exists (select 1 from g where g.id = o.id and g.i in (select max(i.o) from i where i.o = o.c)) order by 1", "select o.id from o where not exists (select 1 from g where g.id = o.id and exists (select 1 from i where i.o = o.c and exists (select 1 from g g3 where g3.i = o.id))) order by 1",
]
CHANGES = [
    "update o set d = 100 where exists (select 1 from i where i.o = o.c and i.c = 1) returning id", "update o set c = c + 1 where c in (select o from i where c = 2)", "update o set s = 'none' where c not in (select o from i where o is not null)", "update o set id = id + 100 where not exists (select 1 from o p where p.id = o.id + 1)", "delete from i where o not in (select id from o) returning *", "delete from i where id in (select i from g where k = 'k1') returning id, o", "delete from g where not exists (select 1 from i where i.id = g.i)", "delete from o where id in (select id from o order by id limit 3) returning id", "delete from o where id in (select id from o order by id limit 3 for update) returning id", "update o set d = i.c from i where i.id = o.id and exists (select 1 from g where g.i = i.id) returning o.id, o.d", "delete from o using i where i.id = o.id and o.c not in (select i from g) returning o.id",
    "insert into o select id + 1000, 1, 1, 'new' from i where exists (select 1 from g where g.i = i.id) returning id", "update o set c = (select max(c) from i) where (c, d) in (select o, c from i)", "with gone as (delete from g where i in (select id from i where c = 3) returning id) select id from o where id in (select id from gone) order by id", "merge into o using i on o.id = i.id when matched and i.o in (select i from g) then delete when matched then update set s = 'm'",
]
AFTER = ["select * from o order by id", "select * from i order by id", "select * from g order by id"]
INDEXES = ["create index on o (c)", "create index on i (o, c)", "create index on g (i)", "create index on i (s)", "create index on o (d, c)"]
CHOSEN = tables_first([]) + tables_first(INDEXES) + [ROWS + ["create sequence s"] + m + JOINED + DROPS for m in ([], INDEXES)] + [ROWS + m + [x for c in CHANGES for x in ["begin", c] + AFTER + ["rollback"]] for m in ([], INDEXES)] + [ROWS + CHANGES + AFTER]


def compared(r, item, inner):
    """A column of each that can be compared, and the type."""
    for _ in range(20):
        (x, t), (y, u) = column(r, item, 0), column(r, inner, 0)
        if kin(t, u):
            return x, y, t
    return None


def body(r, tables, item, depth):
    """What an EXISTS or IN reads, after its FROM, and that."""
    used = list(item.named)
    inner, parts = (leaf(r, tables, used), 1) if r.random() < 0.7 else sources(r, tables, 2, used, 2)
    tests = []
    for _ in range(r.choice([0, 1, 1, 1, 2])):
        got = compared(r, inner, item)
        if got:
            tests.append("%s %s %s" % (got[0], r.choice(["=", "=", "=", "=", "=", "<", ">=", "<>"]), got[1]))
    if r.random() < 0.4:
        tests.append(join_scripts.test(r, inner))
    if r.random() < 0.1:
        tests.append(join_scripts.test(r, item))
    if depth < 2 and r.random() < 0.25:
        tests.append(asks(r, tables, inner if r.random() < 0.7 else join_scripts.Item("", {**item.named, **inner.named}, []), depth + 1))
    r.shuffle(tests)
    return inner, inner.text + (" where " + " and ".join(tests) if tests else "")


def asks(r, tables, item, depth=0):
    inner, text = body(r, tables, item, depth)
    k = r.random()
    if k < 0.45:
        x, t = column(r, inner, 0)
        shown = r.choice(["select 1 from ", "select 1 from ", "select * from ", "select 1 / 0 from ", "select %s from " % x])
        end = r.choice([""] * 6 + [" limit 1"] + ([] if "/ 0" in shown else [" limit 2 offset 1"]) + ([" group by %s" % x] if "%s from" % x in shown or "1 from" in shown else []))
        return "%sexists (%s%s%s)" % (r.choice(["", "", "not "]), shown, text, end)
    got = compared(r, item, inner)
    if not got:
        return "true"
    more = compared(r, item, inner) if k > 0.85 and got[2] != "xid" else None
    how = r.choice(["in", "in", "not in", "not in", "= any", "<> all"])
    if more and more[2] != "xid":
        return "(%s, %s) %s (select %s, %s from %s)" % (got[0], more[0], how, got[1], more[1], text)
    end = r.choice([""] * 6 + [" group by %s" % got[1]] + ([" order by 1 limit 2"] if got[2] not in LOOK_ALIKE + ("xid",) else []))
    if r.random() < 0.15:
        how = r.choice(["< any", "> all", ">= any", "<= all", "<> any", "= all"])
    ask = "%s %s (select %s from %s%s)" % (got[0], how if got[2] != "xid" else "in", got[1], text, end)
    return "not (%s)" % ask if r.random() < 0.1 else ask


def script(r):
    tables = [Made(r, n) for n in "tuv"[: r.randint(1, 3)]]
    out = [t.create for t in tables]
    for t in tables:
        for _ in range(r.choice([1, 2, 3])):
            out += t.rows(r)
    for _ in range(r.choice([0, 1, 1, 2])):
        out.append(r.choice(tables).index(r))
    for _ in range(r.randint(8, 14)):
        t = r.choice(tables)
        if r.random() < 0.15:
            item = join_scripts.Item(t.name, {t.name: list(t.columns)}, list(t.columns))
            where = " where " + " and ".join(asks(r, tables, item) for _ in range(r.choice([1, 1, 2])))
            n, of = r.choice(t.columns)
            change = "delete from %s%s" % (t.name, where) if r.random() < 0.4 else "update %s set %s = %s%s" % (t.name, n, r.choice(TYPES[of]), where)
            out += ["begin", change, "select * from " + t.name, "rollback"]
            continue
        item, parts = (leaf(r, tables, [], 9), 1) if r.random() < 0.6 else sources(r, tables, r.choice([2, 3]), [], 2)
        tests = [asks(r, tables, item) for _ in range(r.choice([1, 1, 1, 2]))]
        if r.random() < 0.3:
            tests.append(join_scripts.test(r, item))
        r.shuffle(tests)
        shown = [column(r, item, 0) for _ in range(r.choice([1, 2, 3]))]
        text = "select %s from %s where %s" % (", ".join(x for x, _ in shown), item.text, " and ".join(tests))
        plain = [x for x, t in shown if t not in LOOK_ALIKE + ("xid",)]
        if len(plain) == len(shown) and r.random() < 0.3:
            text += " order by " + ", ".join(plain) + r.choice(["", " limit 1", " limit 3", " limit 2 offset 1"])
        out.append(text)
    return out
