"""Scripts about functions that give rows for sql_diff.py. Such a function is one more table for the makers of random queries."""

import ask_scripts
import group_scripts
import join_scripts
from join_scripts import TYPES, Item, Made, column, conditions, kin, query, sources

LISTS = ["create table t (id int primary key, a int[], b text[], c int)", "insert into t values (1, '{1,2,3}', '{x,y}', 2), (2, '{}', null, 3), (3, null, '{z}', 0), (4, '{4,null}', '{p,q,r}', 1), (5, '{{7,8},{9,10}}', '{y}', 2)"]

CHOSEN = [
    LISTS + [
        "select * from unnest(array[1,2,3])", "select * from unnest(array['a','b']) with ordinality as x(v, n)", "select * from unnest(array[1,2], array['a','b','c']) with ordinality", "select * from unnest(array[1,2], array['a','b','c']) as u(a, b)", "select * from unnest(array[1,2], array['a','b','c']) as u(a, b, c)", "select * from unnest(array[1,2], array['a','b','c']) with ordinality as u(a, b, c, d)",
        "select * from unnest('{1,2}')", "select * from unnest(null)", "select * from unnest(null::int[])", "select * from unnest('{}'::int[]) with ordinality", "select * from unnest('[3:4][2:3]={{1,2},{3,null}}'::int[]) with ordinality", "select * from unnest(1)", "select * from unnest()", "select * from unnest('{ab,c}'::varchar(1)[]) x where x = 'a'", "select * from unnest(array[1,2]) a join unnest(array[2,3]) b on a = b", "select * from unnest(array[1,2]) a (x) full join unnest(array[2,3]) b (x) using (x) order by 1",
        "select t.id, x.* from t, unnest(t.a) with ordinality x(v, n) order by 1, 3", "select t.id, x.* from t left join unnest(t.a, t.b) with ordinality x(v, w, n) on true order by 1, 4", "select t.id, x.* from t cross join lateral unnest(t.b) x order by 1, 2", "select t.id, x.* from t right join unnest(t.b) x on true", "select t.id, x.* from t full join unnest(t.b) x on true", "select t.id, x.* from t left join unnest(t.b) x on x > 'x' order by 1, 2",
        "select id, v from unnest(a) v, t", "select t.id, (select sum(v) from unnest(t.a) v) from t order by 1", "select t.id from t where exists (select from unnest(t.a) v where v > 3) order by 1", "select id from t where 2 in (select unnest from unnest(a)) order by 1", "select x, y from unnest(array[1,2]) x, generate_series(x, 2) y order by 1, 2", "select * from t, unnest(t.a) v, generate_series(1, v) g where t.id = 1 order by id, v, g",
        "select a.*, b.* from t join lateral unnest(t.a, t.b) a (x, y) on x > 1 left join unnest(array[a.x, t.id]) with ordinality b (z, n) on b.z = a.x order by 1, 2, 3, 4", "select id, (select array_length(a, 1) from generate_subscripts(a, 1) limit 1) from t order by 1", "select u.* from unnest(array[1,2]) u", "select u.u, u from unnest(array[1,2]) u", "select unnest.unnest, unnest from unnest(array[1,2])", "select * from unnest(array[1,2]) as a (b), unnest(array[1,2]) as a (c)",
        "select * from unnest(array[1,2]), unnest(array[1,2])", "select v from unnest(array['b','a','ä','B']) v order by v", "select v from unnest(array['b','a','ä','B'] collate \"de-x-icu\") v order by v", "select v from unnest(array['b' collate \"C\",'a','ä','B']) v order by v", "select v from unnest(array['b' collate \"C\"], array['a' collate \"de-x-icu\"]) x (v, w) where v > w",
    ],
    LISTS + [
        "select * from generate_series(1, 5)", "select * from generate_series(5, 1, -2) g", "select * from generate_series(5, 1)", "select g + 1 from generate_series(5, 1, -2) g", "select * from generate_series(1, 5, 0)", "select * from generate_series(1, null)", "select * from generate_series(1, 5, null)", "select * from generate_series(2147483646, 2147483647)", "select * from generate_series(-2147483647, -2147483648, -1)", "select * from generate_series(2147483000, 2147483647, 2147483647)", "select * from generate_series(9223372036854775806, 9223372036854775807)", "select * from generate_series(1::bigint, 3)",
        "select * from generate_series(1::smallint, 3::smallint)", "select * from generate_series('1', '2')", "select * from generate_series(1, 3.5)", "select * from generate_series(1.5, 3)", "select * from generate_series(1::numeric, 3, 0.5) with ordinality", "select * from generate_series(3::numeric, 1, -1)", "select * from generate_series(1::numeric, 3, 0)", "select * from generate_series('nan'::numeric, 3)", "select * from generate_series(1, 'nan'::numeric)", "select * from generate_series(1, 3, 'nan'::numeric)", "select * from generate_series('infinity'::numeric, 3)", "select * from generate_series(1, '-infinity'::numeric)", "select * from generate_series(1, 3, 'infinity'::numeric)", "select * from generate_series(1::float8, 3)",
        "select * from generate_series(timestamp '2020-01-01', '2020-01-03', '12 hours')", "select * from generate_series(timestamp '2020-01-31', '2020-06-30', '1 month') with ordinality", "select * from generate_series(timestamp '2020-01-03', '2020-01-01', '-1 day')", "select * from generate_series(timestamp '2020-01-03', '2020-01-01', '1 day')", "select * from generate_series(timestamp '2020-01-03', '2020-01-01', '0')", "select * from generate_series(timestamp '2020-01-01', '2020-01-02', 'infinity')", "select * from generate_series(timestamp '2020-01-01', '2020-01-02', '-infinity')", "select * from generate_series(timestamp '294276-12-31', 'infinity', '1 day')", "select * from generate_series(timestamp '-infinity', '2020-01-01', '1 day') limit 2",
        "select * from generate_series(timestamptz '2020-01-01', '2020-03-01', '1 month')", "select * from generate_series(timestamptz '2020-03-28 12:00', '2020-03-31', '1 day', 'Europe/Berlin')", "select * from generate_series(timestamptz '2020-03-28 12:00', '2020-03-31', '1 day', 'Nowhere')", "select * from generate_series(date '2020-01-01', date '2020-01-03', '1 day')", "select * from generate_series(date '2020-01-01', date '2020-01-03', interval '1 day') d (day)", "select g::date from generate_series('2020-01-01'::timestamp, '2020-01-03', '1 day') g", "select * from generate_series('2020-01-01', '2020-01-03', '1 day'::interval)",
        "select * from generate_series(1, 100000) limit 3", "select count(*), sum(g), min(g), max(g) from generate_series(1, 100000) g", "select g from generate_series(1, 10) g where g % 3 = 0 order by g desc", "select * from generate_series(1, (select max(id) from t)) g", "select (select sum(g) from generate_series(1, t.id) g) from t order by 1", "select t.id, g from t join generate_series(1, 3) g on g = t.c order by 1", "select t.id, g from t full join generate_series(1, 4) g on g = t.c order by 1, 2", "select g, count(t.id) from generate_series(0, 4) g left join t on t.c = g group by g order by g", "select t.id, g from t, generate_series(t.id, t.c) g order by 1, 2",
        "select g, g.g, g.* from generate_series(1, 2) g", "select generate_series.generate_series from generate_series(1, 2)", "select g.g, g.ordinality from generate_series(1, 2) with ordinality g", "insert into t (id) select g from generate_series(10, 12) g returning id", "update t set c = g from generate_series(10, 11) g where g = id returning id, c", "delete from t using generate_series(10, 11) g where g = id returning id", "with recursive r (n) as (select 1 union all select n + g from r, generate_series(1, 2) g where n < 3) select * from r order by 1", "with q as (select * from generate_series(1, 3) g) select x.g, y.g from q x join q y on x.g = y.g + 1",
        "select * from generate_series(1, 3) g order by g desc limit 1 offset 1", "select * from generate_series(1, 2) union all select * from generate_series(5, 6)", "select distinct g / 2 from generate_series(1, 5) g order by 1", "select 1 from generate_series(1, 3)", "select from generate_series(1, 3)", "select count(*) from generate_series(1, 3), generate_series(1, 4)",
    ],
    LISTS + [
        "select * from generate_subscripts('{{1,2},{3,4},{5,6}}'::int[], 1) s", "select * from generate_subscripts('{{1,2},{3,4},{5,6}}'::int[], 2, true) s", "select * from generate_subscripts('{{1,2},{3,4},{5,6}}'::int[], 2, false) s", "select * from generate_subscripts('{{1,2},{3,4},{5,6}}'::int[], 3) s", "select * from generate_subscripts('{1}'::int[], 0) s", "select * from generate_subscripts('{1}'::int[], -1) s", "select * from generate_subscripts('[-2:0]={1,2,3}'::int[], 1)", "select * from generate_subscripts('{}'::int[], 1)", "select * from generate_subscripts(null::int[], 1)", "select * from generate_subscripts('{1}'::int[], null)", "select id, i, a[i] from t, generate_subscripts(a, 1) i order by 1, 2", "select id, i, j, a[i][j] from t, generate_subscripts(a, 1) i, generate_subscripts(a, 2) j order by 1, 2, 3",
        # any function
        "select * from current_schema()", "select * from lower('ABC') x", "select * from lower('ABC') x (y)", "select * from lower(null) with ordinality", "select * from coalesce(1, 2)", "select * from coalesce(1, 2) with ordinality x", "select x.* from abs(-4) x(n)", "select * from t, abs(t.id - 3) d order by 1", "select * from t left join abs(t.id - 3) d on d > 0 order by 1", "select * from greatest(1, 2), least(1, 2)", "select * from nope(1)", "select * from abs('a')", "select * from nullif(1, 1)", "select * from cast(1 as text)", "select * from current_date where false", "select * from length('abc') as l, upper('x') as u",
        "select * from rows from (generate_series(1, 3), unnest(array['a']), abs(-1)) with ordinality", "select * from rows from (generate_series(1, 3), unnest(array['a'], array[1,2])) as z(a, b, c)", "select * from rows from (abs(-1))", "select * from rows from (abs(-1), abs(-2))", "select t.id, z.* from t, rows from (generate_series(1, t.c), unnest(t.b)) with ordinality z order by 1, 4", "select * from rows from (unnest(array[1,2]), nope(1))",
        # refused
        "select * from count(1)", "select * from t, max(t.id)", "select * from generate_series(1, generate_series(1, 2))", "select * from abs(generate_series(1, 2))", "select * from coalesce(generate_series(1, 2), 1)", "select * from generate_series(1, id)", "select * from t, generate_series(1, t.nope)", "select * from t right join generate_series(1, t.id) on true", "select * from t, (select * from generate_series(1, t.id)) x", "select * from t, lateral (select * from generate_series(1, t.id)) x order by 1, 5", "select * from t where id in (select * from generate_series(1, 2)) order by 1", "select * from generate_series(1, 2) as g (a int)", "select * from generate_series(1, 2) for update", "select * from t, generate_series(1, 2) for update of generate_series",
        "select * from generate_series(1, count(*))", "select id, count(*) from t group by id having exists (select from generate_series(1, count(*)::int)) order by 1", "select count(*), (select sum(g) from generate_series(1, count(*)::int) g) from t", "select max(id), (select max(id) from generate_series(1, 2)) from t", "select id, (select max(t.id) from generate_series(1, 2)) from t group by id order by 1",
    ],
]


def listed(r, x, t):
    """An array around a value, and what it's an array of."""
    return "array[%s]" % ", ".join([x] + [r.choice([x, "%s::%s" % (r.choice(TYPES[t]), t)]) for _ in range(r.choice([0, 1, 2, 4]))])


def constant(r):
    t = r.choice(["int", "int", "int", "bigint", "numeric", "text", "text", "char(3)", "bpchar", "timestamp", "date", "bool"])
    return "%s::%s" % (r.choice(TYPES[t]), t), t


def small(r, seen):
    """A little whole number."""
    some = [x for x, t in seen if t in ("int", "smallint")]
    return "least(%s, 9)" % r.choice(some) if some and r.random() < 0.6 else r.choice(["1", "2", "3", "0", "5", "null::int"])


def call(r, seen):
    """A function that gives rows, and the types of its columns. It can use what's `seen`."""

    def one():
        return r.choice(seen) if seen and r.random() < 0.7 else constant(r)

    k = r.random()
    if k < 0.45:
        some = [one() for _ in range(r.choice([1, 1, 1, 2, 3]))]
        return "unnest(%s)" % ", ".join(listed(r, *x) for x in some), [t for _, t in some]
    if k < 0.75:
        t = r.choice(["int", "int", "bigint", "numeric"])
        step = r.choice(["", "", ", 1", ", 2", ", -1", ", -2"]) if t != "numeric" else r.choice(["", ", 0.5", ", -1"])
        cast = "" if t == "int" else "::" + t
        return "generate_series(%s%s, %s%s%s)" % (small(r, seen), cast, small(r, seen), cast, step), [t]
    if k < 0.8:
        t = r.choice(["timestamp", "timestamptz"])
        return "generate_series(%s '2020-03-%d', '2020-04-%02d', '%s')" % (t, r.randint(20, 31), r.randint(1, 9), r.choice(["1 day", "36 hours", "1 month", "-1 day"])), [t]
    if k < 0.9:
        return "generate_subscripts(%s, 1%s)" % (listed(r, *one()), r.choice(["", ", true"])), ["int"]
    x, t = one()
    return "coalesce(%s, %s)" % (x, x), [t]


def function(r, used, seen, forms=1):
    """One in a FROM, as a table."""
    text, types = call(r, seen)
    if r.random() < 0.08:
        more, others = call(r, seen)
        text, types = "rows from (%s, %s)" % (text, more), types + others
    name = "f%d" % len(used)
    used.append(name)
    names = r.sample("abcdefgh", len(types))
    if r.random() < 0.35:
        text += " with ordinality"
        types = types + ["bigint"]
        names += ["n"] if r.random() < 0.7 else ["ordinality"]
    given = len(names) - (names[-1] == "ordinality")
    columns = list(zip(names, types))
    return Item("%s%s%s (%s)" % (text, r.choice([" ", " as "]), name, ", ".join(names[:given])), {name: columns}, columns)


def beside(r, tables):
    """Tables and queries with functions that use what's to their left."""
    used = []
    item, parts = sources(r, tables, r.choice([1, 1, 2]), used)
    for _ in range(r.choice([1, 1, 2])):
        seen = [("%s.%s" % (n, c), t) for n, cs in item.named.items() for c, t in cs]
        f = function(r, used, seen)
        how = r.choice([", %s", ", lateral %s", " cross join %s", " join %s on true", " left join %s on true", " left join %s on ", " join %s on "])
        text = item.text + how % f.text
        named, columns = {**item.named, **f.named}, item.columns + f.columns
        if how.endswith("on "):
            text += join_scripts.on(r, item, f)
        item, parts = Item(text, named, columns), parts + 1
    return item, parts


def script(r):
    tables = [Made(r, n) for n in "tuv"[: r.randint(1, 3)]]
    out = [t.create for t in tables]
    for t in tables:
        out += t.rows(r)
    join_scripts.CALLS = lambda used: function(r, used, [])
    for _ in range(r.randint(8, 14)):
        k = r.random()
        if k < 0.5:
            item, parts = beside(r, tables)
            if r.random() < 0.3:
                out.append(group_scripts.grouped(r, tables, item, 1))
                continue
            outputs = [column(r, item)[0] for _ in range(r.randint(1, 4))]
            tail = " order by " + ", ".join(str(i + 1) for i in range(len(outputs))) + r.choice(["", " limit 3", " offset 2"]) if r.random() < 0.4 else ""
            out.append("select %s from %s%s%s" % (r.choice(["*", ", ".join(outputs), ", ".join(outputs)]) if not tail else ", ".join(outputs), item.text, conditions(r, item, 1), tail))
        elif k < 0.75:
            out.append(join_scripts.select(r, tables))
        elif k < 0.9:
            out.append(ask_scripts.select(r, tables))
        else:
            out.append(query(r, tables, 0)[0])
    join_scripts.CALLS = None
    return out
