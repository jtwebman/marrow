"""Scripts with GROUP BY for sql_diff.py: some chosen ones, and random ones over one table or a join."""
from join_scripts import TYPES, Item, Made, column, conditions, sources

ROWS = [
    "create table t (id int primary key, a int, b text, c numeric, j json, x xid, jb jsonb, f float8, p char(3))", "create table u (x int, y int, z text, primary key (x, y))",
    "insert into t values (1, 1, 'a', 1.0, '1', '1', '1', 0, 'q'), (2, 1, 'b', 1.00, '1', '1', '1.0', '-0', 'q '), (3, 2, null, null, null, null, null, 'nan', 'r'), (4, null, 'b', 2, '{}', '7', '{}', 'nan', null)",
    "insert into u values (1, 1, 'x'), (1, 2, 'y'), (3, 1, 'z')",
]

CHOSEN = [
    ROWS + [
        # numbers and names
        "select a, count(*) from t group by 1 order by 1", "select a, count(*) from t group by 3", "select a, count(*) from t group by 0", "select a, count(*) from t group by -1", "select a, count(*) from t group by 'a'", "select a, count(*) from t group by 1.5", "select a, count(*) from t group by null",
        "select a, count(*) from t group by 2", "select a, count(*) from t group by count(*)", "select a, sum(id) + 1 as s from t group by s", "select a from t group by sum(a) + 1", "select a as b, count(*) from t group by b", "select b as a, count(*) from t group by a", "select a as q, count(*) from t group by q order by q", "select a as q, b as q from t group by q", "select a as q, a as q from t group by q order by 1",
        "select a from t group by nope", "select nope from t group by a", "select a, zz from t group by b", "select a from t where count(*) > 1 group by a", "select a from t group by (select 1)", "select b x, a from t group by x, a order by 1, 2", "select 'x' as k from t group by k", "select null as k, count(*) from t group by k", "select null, 'y' from t group by 1, 2",
        "select a, count(*) from t group by all a order by 1", "select a, count(*) from t group by distinct a, a order by 1", "select a, count(*) from t group by all", "select a, b, count(*) from t group by ((a, b), a) order by 1, 2", "select a, b, count(*) from t group by (a, b) order by 1, 2",
        # which columns are left
        "select a, b from t group by a", "select b, a from t group by a", "select a from t group by a + 1", "select a from t group by a order by b", "select a from t group by a having b = 'a'", "select count(*) from t group by a order by id", "select max(b) from t group by b collate \"C\" order by 1", "select b from t group by b collate \"C\"", "select case when a = 1 then b end from t group by a", "select a, count(b), b || 'x' from t group by a", "select t.* from t group by a", "select count(b) filter (where a = 1), a from t group by b",
        # what is the same expression
        "select a + 1 from t group by a + 1 order by a + 1", "select a + 1 from t group by a order by a + 1", "select (a + 1) * 2 from t group by a + 1 order by 1", "select 1 + a from t group by a + 1", "select a between 1 and 2 from t group by a between 1 and 2 order by 1", "select (a + 1) between 1 and 2 from t group by (a + 1) between 1 and 2 order by 1", "select (a + 1) between 1 and 2 from t group by (a + 1) between 1 and 3", "select a in (1, id) from t group by a in (1, id) order by 1", "select a = any ('{1,2}') from t group by a = any ('{1,2}') order by 1",
        "select a = any (array[id, 1]) from t group by a = any (array[id, 1]) order by 1", "select case a when 1 then 'x' else b end, count(*) from t group by case a when 1 then 'x' else b end order by 1", "select case when a = 1 then b end from t group by a, b order by 1", "select coalesce(b, 'none'), count(*) from t group by coalesce(b, 'none') order by 1", "select upper(b), upper(b) || 'x', count(*) from t group by upper(b) order by 1", "select a::text, count(*) from t group by a::text order by 1", "select a::bigint from t group by a order by 1", "select a from t group by a::bigint", "select a, a::int from t group by a::int order by 1",
        "select b like 'a%', count(*) from t group by b like 'a%' order by 1", "select a is null, a is null and count(*) > 0 from t group by a is null order by 1", "select (a, b) = (1, 'a') from t group by a, b order by a, b", "select nullif(a, 1) from t group by nullif(a, 1) order by 1", "select greatest(a, id) from t group by greatest(a, id) order by 1", "select array[a, id], count(*) from t group by array[a, id] order by 1", "select (array[a, id])[1] from t group by array[a, id] order by 1",
        # the key settles the rest
        "select id, a, b, c, f from t group by id order by id", "select b, count(*) from t group by id, a order by id", "select b, a from t group by id having a > 0 order by c, id", "select z from u group by x, y order by x, y", "select z from u group by y, x order by z desc", "select z from u group by x", "select z from u group by x, y + 0", "select t.b, u.z, count(*) from t left join u on t.id = u.x group by t.id, u.x, u.y order by t.id, u.y", "select t.b, u.z from t left join u on t.id = u.x group by t.id", "select u.z, count(t.id) from t right join u on t.id = u.x and u.y = 1 group by u.x, u.y order by 1",
        "select t.b, u.b from t full join t u on t.id = u.id + 1 group by t.id, u.id order by t.id, u.id", "select b from t x group by x.id order by x.id", "select t.b from t x group by x.id", "select k.b from (t join u on t.id = u.x) k group by k.id", "select upper(b) from t group by id order by 1", "update t set b = 'c' where id = 4 returning b, count(*)",
        # what can be equal
        "select j from t group by j", "select count(*) from t group by j", "select x, count(*) from t group by x order by 2, x is null", "select x, count(*) from t group by x order by x", "select count(*) from t group by jb order by 1", "select count(*), c = 1 from t group by c order by 2", "select count(*), f = 0 from t group by f order by 2", "select count(*), p = 'q' from t group by p order by 2", "select count(*) from t group by t.*",
        # HAVING, ORDER BY and LIMIT
        "select a from t group by a having count(*) > 1", "select a from t group by a having a > 1", "select a from t group by a having false", "select a from t group by a having null", "select a from t group by a having 1", "select sum(id) from t group by b having sum(id) = (1) order by 1", "select a from t group by a order by count(*), a", "select a, count(*) c from t group by a order by c desc, a limit 1 offset 1", "select id from t group by a, id order by a desc, id", "select a from t group by a order by 1 limit 0", "select a from t group by a having count(*) > 0 order by sum(c), a nulls first", "select count(*) from t having count(*) > 9", "select a from t having true", "select a from t having count(*) > 0 order by b", "select 1 from t having true", "select 1 from t having false",
        # without rows, or without tables
        "select a, count(*) from t where false group by a", "select a, count(*) from t where id > 99 group by a", "select count(*) from t where false", "select 1 group by 1", "select 1 where false group by 1", "select 'x' group by 1", "select 2 as k, count(*) group by k", "select 1 + 1, count(*) from t group by 1 + 1", "select 1 from t group by id + 0 order by 1", "select 1 from t where id > 99 group by 1",
        # mistakes in values
        "select 1 / (a - 1) from t group by a", "select count(*) from t group by 1 / (a - 1)", "select a from t group by a having 1 / (a - 1) > 0", "select sum(1 / (a - 1)) from t group by b", "select 1 / 0, a from t where false group by a", "select a from t where false group by a, 1 / 0", "select sum(a) filter (where 1 / (id - 1) > 0) from t group by a",
        # from and into other tables
        "insert into u select a + 10, count(*), min(b) from t where a > 0 group by a returning *", "insert into u (x, y) select id, count(*) from t group by id, nope", "insert into u select a + 20, 1.6, 'x' from t where a > 0 group by a", "select * from u order by x, y",
        "select t.a, u.z, count(*), sum(t.id) from t, u where t.a = u.x group by t.a, u.z order by 1, 2", "select t.a, count(*) from t join t u using (a) group by a order by 1", "select a, u.a, count(*) from t join t u using (a) group by a", "select a, count(*) from t left join t u using (a) group by t.a order by a", "select a, count(*) from t right join t u using (a) group by t.a", "select a, count(*) from t full join t u using (a) group by a order by a", "select a + 1, count(*) from t full join t u using (a) group by a order by 1", "select b, count(*) from t join t u using (a) group by b", "select id as b, count(*) from t join t u using (a) group by b",
        "select a, count(*) from t group by a, () order by 1", "select count(*) from t group by ()", "select a, count(*) from t group by rollup (a)", "select a, count(*) from t group by cube (a)", "select a, b, count(*) from t group by grouping sets ((a), (b))",
    ],
    ROWS + [
        # DISTINCT, and what ORDER BY may have then
        "select distinct a from t order by a", "select distinct a from t order by a desc", "select distinct a, b from t order by b nulls first, a", "select distinct a from t order by b", "select distinct a from t order by a + 1", "select distinct a + 1 from t order by a + 1", "select distinct a + 1 as k from t order by k limit 1", "select distinct j from t", "select distinct 1, j from t", "select distinct x from t", "select distinct a, j from t order by b",
        "select distinct a, a from t order by 1", "select distinct a from t order by 1, a", "select distinct null, a from t order by 2", "select distinct 'x' from t", "select distinct from t", "select distinct 1 + 1 order by 1", "select distinct 1, 2", "select distinct * from u order by y, x", "select distinct * from t", "select distinct jb from t order by 1", "select distinct c + 0.00 from t order by 1", "select distinct f + 0 from t order by 1", "select distinct p::text from t order by 1", "select distinct array[a, 1] from t order by 1", "select all a from t order by 1", "select distinct b collate \"C\" from t order by b", "select distinct b from t order by b collate \"C\"", "select distinct 1 from t where false", "select distinct 1 / (a - 1) from t",
        "select distinct a from t order by a limit 1 offset 1", "select distinct a from t order by a limit 0", "select distinct id from t order by id desc", "select distinct id from t order by id limit 2", "select distinct x from u order by x", "select distinct x, y from u order by x", "select distinct x, y from u order by x desc, y desc", "select distinct x, z from u order by x, z",
        "select distinct count(*) from t group by a, b order by 1", "select distinct count(*) from t", "select distinct a from t group by a, b order by count(*)", "select distinct b from t group by a", "select distinct a, count(*) from t group by a having count(*) > 1", "select distinct b, u.y from t, u where t.a = u.x order by 1, 2", "insert into u select distinct a + 10, a, 'x' from t where a > 0 returning *", "insert into u select distinct a + 20, 1, null from t where a > 0", "insert into u select distinct on (a) a + 30, id, b from t where a > 0 order by a, id desc returning *", "select distinct a from t for update",
        # DISTINCT ON
        "select distinct on (a) a, b from t order by a, b desc", "select distinct on (a) a, b from t order by b", "select distinct on (a) b from t order by b", "select distinct on (a, b) a, b, id from t order by b, a, id desc", "select distinct on (a, b) id from t order by b, a, id desc", "select distinct on (a, b) id from t order by b, id", "select distinct on (1) a, b from t order by 1, 2", "select distinct on (k) a as k, b from t order by 1, 2", "select distinct on (b) a as b, b as c from t order by 1, 2", "select distinct on (a, a) a, b from t order by a, b", "select distinct on (3) a, b from t", "select distinct on (0) a, b from t", "select distinct on ('x') a, b from t", "select distinct on (null) a, b from t", "select distinct on (j) a from t", "select distinct on (nope) a from t",
        "select distinct on (count(*)) a from t group by a order by count(*), a", "select distinct on (a) count(*), a from t group by a order by a, count(*)", "select distinct on (id) a from t group by a", "select distinct on (a) a, id from t order by a, id desc limit 1 offset 1", "select distinct on (a + 1) a, b from t order by a + 1, b", "select distinct on (a) a, b from t order by a desc nulls last, b", "select distinct on (a) id from t order by a, 1", "select distinct on (a, b) a from t order by a", "select distinct on (a, b) a from t order by a, id", "select distinct on (a, id) a, b from t order by a, id, a", "select distinct on (a) a, id from t order by a, id, a", "select distinct on (x) * from u order by x, y desc", "select distinct on (y) z from u order by y desc, x desc", "select distinct on (id) id from t order by id", "select distinct on (id) id, a from t order by id, a", "select distinct on (a) a from t for update", "select distinct on (count(id)) 1 from t", "select distinct on (t.a) t.a, u.z from t left join u on t.id = u.x order by t.a, u.z desc, t.id",
    ],
    ["create table e ()", "select count(*) from e group by 1", "insert into e default values", "insert into e default values", "select 1, count(*) from e group by 1", "select count(*) from e group by 1 + 1"],
]


def shown(x, t):
    """The same for all values that are equal, since any of them may stand for the group."""
    if t == "numeric":
        return x + " + 0.00"
    if t in ("float8", "real"):
        return x + " + 0"
    if t in ("char(3)", "bpchar"):
        return x + "::text"
    return x + " > '1 day'" if t == "interval" else x


def some_value(r, t):
    return r.choice([v for v in TYPES[t] if v != "null"])


def made_of(r, x, t):
    """An expression to group by, and whether equal values of it look alike."""
    k = r.random()
    if k < 0.55:
        return x, t
    if k < 0.62:
        return "%s is null" % x, "bool"
    if k < 0.7 and t in ("int", "smallint", "bigint", "numeric"):
        return "%s %s" % (x, r.choice(["+ 1", "* 2", "% 2", "/ 2"])) if t != "numeric" else shown(x, t), "int"
    if k < 0.78 and t != "bool":
        lo, hi = some_value(r, t), some_value(r, t)
        return "%s between %s and %s" % (x, lo, hi), "bool"
    if k < 0.84:
        return "coalesce(%s, %s)" % (x, some_value(r, t)), t
    if k < 0.9:
        return "case when %s = %s then 'x' else 'y' end" % (x, some_value(r, t)), "text"
    if k < 0.95 and t in ("text", "varchar(4)"):
        return "upper(%s)" % x, "text"
    return shown(x, t), "done"


def aggregate(r, item):
    x, t = column(r, item)
    k = r.random()
    if k < 0.3:
        out = "count(*)"
    elif k < 0.5:
        out = "count(%s)" % x
    elif t in ("int", "smallint", "bigint", "numeric") and k < 0.8:
        out = "%s(%s)" % (r.choice(["sum", "avg", "sum"]), x)
    elif t in ("bool", "uuid", "xid", "interval"):
        out = "count(%s)" % x
    else:
        out = "%s(%s)" % (r.choice(["min", "max"]), shown(x, t))
    if r.random() < 0.12:
        y, u = column(r, item)
        out += " filter (where %s %s)" % (y, r.choice(["is null", "is not null", "= " + some_value(r, u)]))
    return out


def grouped(r, tables, item, parts):
    by = [made_of(r, *column(r, item)) for _ in range(r.choice([1, 1, 1, 2, 2, 3]))]
    outputs = [shown(x, t) for x, t in by if r.random() < 0.85]
    known = [t for t in tables if t.key and t.name in item.named and [c for c, _ in item.named[t.name]] == [c for c, _ in t.columns]]
    if known and r.random() < 0.3:
        t = r.choice(known)
        by = [(t.name + "." + n, dict(t.columns)[n]) for n in r.sample(t.key, len(t.key))] + [b for b in by if r.random() < 0.3]
        outputs = [shown(t.name + "." + n, u) for n, u in t.columns if r.random() < 0.7]
    outputs += [aggregate(r, item) for _ in range(r.choice([0, 1, 1, 1, 2, 3]))]
    if r.random() < 0.15:
        x, t = r.choice(by)
        outputs.append(r.choice(["(%s) is null" % x, "count(*) + 1", "count((%s)) = count(*)" % x, "coalesce(count(*), 0)"]))
    if r.random() < 0.05 or not outputs:
        x, t = column(r, item)
        outputs.append(shown(x, t))
    r.shuffle(outputs)
    names = [x for x, _ in by]
    for i, x in enumerate(names):
        if x in outputs and r.random() < 0.3:
            names[i] = str(outputs.index(x) + 1)
    text = "select %s from %s%s group by %s" % (", ".join(outputs), item.text, conditions(r, item, parts), ", ".join(names))
    if r.random() < 0.3:
        x, t = r.choice(by)
        text += " having " + r.choice(["count(*) > 1", "count(*) < 3", "(%s) is not null" % x, "%s > 0" % aggregate(r, Item("", {}, [("1", "int")])), "false", "count(*) > 1 or (%s) is null" % x])
    if r.random() < 0.6:
        order = [str(i + 1) + r.choice(["", "", " desc", " nulls first", " desc nulls last"]) for i in r.sample(range(len(outputs)), len(outputs))]
        if r.random() < 0.2:
            order.insert(0, r.choice(["count(*)", "count(*) desc", "(%s) is null" % by[0][0]]))
        text += " order by " + ", ".join(order) + r.choice(["", "", " limit 3", " limit 2 offset 1", " offset 1"])
    return text


def distinct(r, item, parts):
    by = [made_of(r, *column(r, item)) for _ in range(r.choice([1, 1, 2, 2, 3]))]
    outputs = [shown(x, t) for x, t in by]
    n = len(outputs)
    tail = r.choice(["", "", " limit 3", " limit 2 offset 1", " offset 1"])
    way = lambda: r.choice(["", "", " desc", " nulls first", " desc nulls last"])
    if r.random() < 0.6:
        order = [r.choice([str(i + 1), outputs[i]]) + way() for i in r.sample(range(n), n)]
        if r.random() < 0.05:
            order.append(column(r, item)[0])
        return "select distinct %s from %s%s" % (", ".join(outputs), item.text, conditions(r, item, parts)) + (" order by %s%s" % (", ".join(order), tail) if r.random() < 0.8 else "")
    # Everything that's shown is sorted by, so that it's certain which row comes first.
    on = r.sample(range(n), r.randint(1, n))
    outputs += [shown(*column(r, item)) for _ in range(r.randint(0, 2))]
    order = [outputs[i] + way() for i in r.sample(on, len(on))]
    if r.random() < 0.05:
        r.shuffle(order)
        order.insert(0, column(r, item)[0])
    order += [str(i + 1) + way() for i in r.sample(range(len(outputs)), len(outputs)) if i not in on]
    return "select distinct on (%s) %s from %s%s order by %s%s" % (", ".join(r.choice([str(i + 1), outputs[i]]) for i in on), ", ".join(outputs), item.text, conditions(r, item, parts), ", ".join(order), tail)


def script(r):
    tables = [Made(r, n) for n in "tuv"[: r.randint(1, 3)]]
    out = [t.create for t in tables]
    for t in tables:
        for _ in range(r.choice([1, 2, 3])):
            out += t.rows(r)
    for _ in range(r.randint(8, 14)):
        if r.random() < 0.65:
            t = r.choice(tables)
            item, parts = Item(t.name, {t.name: t.columns}, t.columns), 1
        else:
            item, parts = sources(r, tables, 3)
        out.append(grouped(r, tables, item, parts) if r.random() < 0.7 else distinct(r, item, parts))
    return out
