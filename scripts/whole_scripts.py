"""Scripts with whole rows as values, for sql_diff.py: a table's row, ROW(..), their fields, JSON made of them, and rows that an outer join doesn't have."""

from composite_scripts import condition, make_table

BOTH = [
    "create table t (id int primary key, a int, s text)", "insert into t values (1, 10, 'x'), (2, null, null), (3, 5, 'q\"r')",
    "create table u (id int primary key, t_id int, w text)", "insert into u values (1, 1, 'one'), (2, 1, 'two'), (3, 9, 'nine'), (4, 3, null)",
    "create table d (id int, j jsonb, k json)", "insert into d values (1, '{\"a\": 1, \"b\": [2]}', '{\"x\": \"y\", \"n\": null}'), (2, '{}', null)",
]

CHOSEN = [
    # A row of a table, and one that's written out.
    BOTH + ["select %s" % x for x in [
        "t from t order by id", "t.* from t order by id", "row(1, 'a', null, true), (1, 2), row()", "row('a b', 'c,d', '', null, '\"', '()', 1.50, date '2020-01-01', array[1, 2], '{\"a\": 1}'::jsonb)",
        "row(1.50, 'a'::char(3), 1.5::float4, '1 day'::interval, '\\x00'::bytea, 'x'::name)", "row(1, row(2, 3)), row(1, row(2, 'b c'))", "(t).id, (t).s from t order by 1", "(t).* from t order by 1", "(t).nope from t", "(1).x from t", "(t).a from t where (t).id = 1",
        "(x.r).id from (select t as r from t) x order by 1", "(x.r).* from (select t as r from t) x order by 1", "x from (select id, a from t) x order by id", "row_to_json(x) from (select id, a as b from t) x order by id", "(x).f2 from (select row(1, 'b'::text) x) y", "(x).f3 from (select row(1, 2) x) y",
        "((select t from t where id = 1)).s", "((select t from t where id = 1)).*", "((select row(1, 2))).f2", "(row(1, row(2, 3))).f2.f1", "((array[row(1, 2)])[1]).f1", "pg_typeof(t), pg_typeof(row(1)) from t limit 1", "t::text from t order by id", "'x' || t::text from t order by id", "concat(t, '|', row(1, 2)) from t where id = 1", "format('%s', t) from t where id = 1", "length(t::text) from t order by id", "'(1,2)'::record",
        "row_to_json(x) from t x (i, k) order by i", "(x).i, (x).id, (x).k from t x (i, k) order by 1", "(x).* from t x (i, k) order by 1", "(x).i, (x).s from t x (i, k) order by 1", "(x).id, (x).a from t x (a, id) order by 1", "(row(x.i)).i from t x (i, k)", "(row(x.i)).f1 from t x (i, k) order by 1", "(y.x).id from (select x from t x (i, k)) y order by 1", "(y.x).i from (select x from t x (i, k)) y", "row(t.*, 1), (t.*, 2) from t order by 1", "row(t, 1) from t order by 1", "((row(t, 1)).f1).s from t order by 1", "t.t from t", "s(t.a) from t", "nope.* from t", "row(1, 2) + 1", "row(1, 2) || row(3, 4)", "sum(row(1, 2))", "upper(row(1, 2))",
        "t from (values (1, 'a'), (2, 'b')) t (x, y) order by 1", "row_to_json(t) from (values (1, 'a'), (2, 'b')) t (x, y) order by (t).x", "g, row(g, g + 1) from generate_series(1, 3) g", "g from generate_series(1, 2) with ordinality g", "u from unnest(array[1, 2], array['a', 'b']) u",
    ]],
    # Null tests look into a row, and everything else at whether it's there.
    BOTH + ["select %s" % x for x in [
        "t is null, t is not null, not (t is null) from t order by id", "x.r is null, x.r is not null from (select t as r from t) x order by (x.r).id", "row(null, null) is null, row(null, null) is distinct from null", "x is null, x is not null, x is distinct from null from (select row(null, null) x) y", "id from t where t is not null order by id", "id from t where not t is null order by id", "id from (select null::int as id, null::text as b) t where t is null", "row(null, row(null, null)) is null", "row() is null, row() is not null", "coalesce(u, null) from u order by id", "case when id > 1 then t end from t order by id", "nullif(t, t) from t",
        "t, u from t left join u on u.t_id = t.id order by t.id, u.id", "t, u from t full join u on u.t_id = t.id order by t.id, u.id", "count(u), count(*), count(u.w), count(distinct u) from t left join u on u.t_id = t.id", "t, x from t left join (select * from u where w is not null) x on x.t_id = t.id order by t.id, x.id", "t, x from t left join (select w, t_id from u limit 10) x on x.t_id = t.id order by t.id, x.w", "t.id, x, x is distinct from null, x::text, row_to_json(x), count(x) over () from t left join (select null::int as a, t_id from u) x on x.t_id = t.id order by 1", "t.id, x from t left join (select 1 as a from u where id = 1) x on t.id = 1 order by 1", "t.id, x from t left join (select w, t_id from u limit 10) x on x.t_id = t.id where x is distinct from null order by 1, x.w", "t.id, x.n from t left join (select t_id, count(*) as n from u group by 1) x on x.t_id = t.id where x is distinct from null and x.n > 0 order by 1", "count(*) from t left join (select id from u limit 2) x on true where x is distinct from null", "t.id, g from t left join generate_series(1, 2) g on g = t.id where g is distinct from null order by 1", "t.id, x from t left join (values (1, 'a'), (3, null)) x (i, w) on x.i = t.id where x is distinct from null order by 1", "relname, n is distinct from null from pg_class c left join pg_namespace n on n.oid = c.relnamespace and n is distinct from null where n is distinct from null and relname = 'pg_type'", "t.id, x from t left join (select * from (select w, t_id from u where id > 1) y) x on x.t_id = t.id order by 1", "t.id, x from t full join (select t_id, w from u where id > 1) x on x.t_id = t.id order by 1, x.t_id", "t.id, x, y from t left join (u x join u y on x.t_id = y.t_id and x.id < y.id) on x.t_id = t.id order by 1",
        "(x).id, x is null, x is not null, x is distinct from null from t left join u x on x.t_id = t.id order by t.id, 1", "z from (select t.id, u as r from t left join u on u.t_id = t.id) z order by z.id, (z.r).id", "z.r is distinct from null, (z.r).w from (select t.id, u as r from t left join u on u.t_id = t.id) z order by z.id, (z.r).id", "j from (t join u using (id)) j order by j.id", "j is null, j from (t join u using (id)) as j right join generate_series(1, 5) g on g = j.id order by g",
        "t.id, u from t left join u on u.t_id = t.id and u is null order by 1", "t.id from t left join u on u.t_id = t.id where u is null order by 1", "t.id, u.id from t left join u on u.t_id = t.id where u is not null order by 1, 2", "t.id, l.r from t left join lateral (select u as r from u where u.t_id = t.id order by u.id limit 1) l on true order by 1",
    ]],
    # Comparing, sorting and grouping them.
    BOTH + ["select %s" % x for x in [
        "u from u order by u desc", "id from t order by (t).a nulls first, t limit 2", "distinct t from t order by t", "row(t_id, 1), count(*) from u group by row(t_id, 1) order by 1", "distinct on (u.t_id) u.t_id, u from u order by u.t_id, u desc", "max(u), min(u) from u", "max(row(id, a)) from t", "d from d order by d", "d = d from d", "count(distinct (t_id, 1)) from u", "greatest(t, t), least(t, t) from t order by 1", "greatest(row(1, 2), row(1, 3))",
        "t, count(*) from t left join u on u.t_id = t.id group by t order by t", "t, count(*) from t left join u on u.t_id = t.id group by t.id order by t.id", "t.a from t group by t", "row(1, null) = row(1, null), row(1, null) is not distinct from row(1, null)", "x = y, x < y, x is not distinct from y from (select row(1, null::int) x, row(1, null::int) y) z", "x = y from (select row(1, 2) x, row(1, 2, 3) y) z", "x = y from (select row(1, 2) x, row(1, '2'::text) y) z", "x = y from (select row(1, 2) x, row(1, 2::bigint) y) z",
        "x between row(1, 1) and row(1, 3) from (select row(1, 2) x) y", "x in (row(1, 1), row(1, 2)) from (select row(1, 2) x) y", "x in (select row(1, 2)) from (select row(1, 2) x) y", "x = (select row(1, 2)) from (select row(1, 2) x) y", "(select row(1, 2)) = row(1, 2)", "(1, 2) = (select row(1, 2))", "row(1, 2) = any (array[row(1, 2), row(3, 4)])", "row(1, 2) = any (select row(1, 2))", "row(1, 2) in (row(1, 2), row(3, 4))", "(select t from t where id = 1) = (select t from t where id = 2)", "row(1, 2) < null, null = row(1, 2), row(1, 2) in (null)",
        "t.id from t where t in (select t from t where a is not null) order by 1", "t.id from t where (t.id, t) in (select id, t from t) order by 1", "t from t except select t from t where id = 2 order by 1", "t from t intersect select t from t where id = 2", "a, b from t a join t b on a < b order by a.id, b.id", "a.id, b.id from t a join t b on a is not distinct from b order by a.id", "array[row(1, 2)] = array[row(1, 2)], array[row(1, 2)] < array[row(1, 3)]", "row(1, 'a'::text) union select row(1, 'a'::text)",
        "x from (select s collate \"C\" as s from t) x order by x", "x = x from (select s collate \"C\" as s from t) x",
    ]],
    # JSON, arrays and other functions, and functions with several columns.
    BOTH + ["select %s" % x for x in [
        "row_to_json(t) from t order by id", "row_to_json(t, true) from t order by id", "to_json(t), to_jsonb(t) from t order by id", "json_agg(t order by id desc) from t", "jsonb_agg(t order by id) from t", "json_agg(x) from (select id from t where id > 5) x", "json_build_object('t', t, 'u', u) from t join u on u.t_id = t.id order by t.id, u.id", "json_object_agg(id, t order by id) from t", "jsonb_object_agg(id, t) from t", "json_build_array(t, 1) from t where id = 2", "to_json(array[t]) from t order by id", "row_to_json(row(1, 'a', null, 1.5, true, array[1, null], '{\"a\": 1}'::jsonb))", "to_jsonb(row(1, row(2, 'x'), array[row(1, 2)]))", "row_to_json(1)", "row_to_json(null)",
        "t.id, json_agg(u order by u.id) from t left join u on u.t_id = t.id group by t.id order by 1", "t.id, coalesce(json_agg(u order by u.id) filter (where u.id is not null), '[]') from t left join u on u.t_id = t.id group by t.id order by 1", "t.id, (select json_agg(x) from (select u.id, u.w from u where u.t_id = t.id order by 1) x) from t order by 1", "row_to_json(x) from (select t.*, (select json_agg(u order by u.id) from u where u.t_id = t.id) as us from t) x order by id",
        "array_agg(u order by id desc) from u", "array[row(1, 2), row(3, 4)]", "unnest(array[row(1, 'a'::text), row(2, 'b')])", "unnest(array_agg(t)) from t", "array_length(array_agg(t), 1), (array_agg(t order by id))[2] from t", "((array_agg(t order by id))[1]).s from t", "array[t, t] from t where id = 1", "array_agg(distinct t order by t) from t",
        "json_each('{\"a\": 1, \"b\": \"x\"}')", "jsonb_each(j) from d order by 1", "(jsonb_each(j)).* from d order by 1", "id, (json_each_text(k)).value from d", "(json_each_text(k)).key, json_each_text(k) from d", "json_each(k), generate_series(1, 3) from d where id = 1", "e.key, row_to_json(e) from d, jsonb_each(j) e order by 1", "x from d, lateral (select id, j) x order by x.id",
        "(select t) from t order by 1", "(select row_to_json(t)) from t order by t.id", "t.id from t where exists (select 1 from u where u.t_id = (t).id) order by 1", "t.id, (select array_agg(u order by u.id) from u where u.t_id = t.id) from t order by 1",
    ]] + ["with recursive r as (select t, 1 as n from t where id = 1 union all select r.t, n + 1 from r where n < 3) select * from r", "with r as materialized (select t, id from t) select (t).s, id from r order by 2", "with r as materialized (select id, w from u where id < 3) select t.id, r from t left join r on r.id = t.id where r is distinct from null order by 1"],
    # Columns that were dropped, whose type may be gone too.
    BOTH + ["alter table t drop column a", "alter table u add column late int default 7", "alter table u drop column w", "create table n (x int, id int)", "insert into n values (5, 1), (null, 4)", "alter table n drop column x"] + ["select %s" % x for x in [
        "t, u from t left join u on u.t_id = t.id order by t.id, u.id", "t, n, n is null from t full join n on n.id = t.id order by t.id, n.id", "n, (u).late from n left join u on u.id = n.id order by n.id", "t.id, count(u), row_to_json(max(u)) from t left join u on u.t_id = t.id group by t.id order by 1",
    ]],
    # In statements that change rows.
    BOTH + [
        "update t set a = 1 where t = row(3, 5, 'q\"r'::text) returning t", "update t set s = (t).s || row(1, 2)::text where id = 1 returning (t).*, t", "update t set a = x.id from (select t.id, u from t left join u on u.t_id = t.id and u.id = 2) x where x.id = t.id and t.id = 1 returning t, x, x.u", "update u set w = 'zwei' where id = 2 returning u, row_to_json(u)", "delete from u using t where t.id = u.t_id and t.id = 3 returning u, t", "insert into t select 10 + (x).id, (x).a, 'n' from t x where id = 1 returning t",
        "insert into t values (1, 1, 'c') on conflict (id) do update set s = excluded.s || t::text returning t", "insert into u values (7, 7, 'seven') returning u, (u).w", "select t from t order by id for update", "select t, u from t join u on u.t_id = t.id order by u.id for update of t", "select t, u from t left join u on u.t_id = t.id order by t.id, u.id for update of t", "with x as (update t set a = 0 where id = 1 returning t) select (t).a, t from x", "select t from t order by id",
    ],
]


def names(columns):
    return [c for c, _ in columns]


def row(r, name, columns):
    """A row of a table, or of some of its columns."""
    k = r.random()
    if k < 0.5:
        return name
    some = ["%s.%s" % (name, c) for c in r.sample(names(columns), r.choice([1, 2, 2]))]
    if k < 0.6:
        some.insert(r.randint(0, len(some)), r.choice([name, "1", "%s.*" % name, "row(%s.id, null::int)" % name]))
    return "row(%s)" % ", ".join(some)


def shown(r, name, columns):
    x = row(r, name, columns)
    field = r.choice(names(columns))
    return r.choice([x, x, x, "row_to_json(%s)" % x, "to_jsonb(%s)" % x, "%s::text" % x, "%s is null" % x, "%s is not null" % x, "%s is distinct from null" % x, "(%s).%s" % (name, field), "array[%s]" % x, "json_build_array(%s, 1)" % x, "case when %s.id > 9 then %s end" % (name, x)])


def pair(r, a, b, columns):
    """The same row of two tables, or of one."""
    if r.random() < 0.4:
        return a, b
    some = r.sample(names(columns), r.choice([1, 2]))
    make = lambda n: "row(%s)" % ", ".join("%s.%s" % (n, c) for c in some)
    return make(a), make(b)


def source(r, columns):
    """Table u, or queries and views that stand for it."""
    some = "select * from u where %s" % condition(r, columns)
    k = r.random()
    if k < 0.5:
        return "u"
    return r.choice(["(select * from u) u", "(%s) u" % some, "(%s) u" % some, "(select * from (%s) y) u" % some, "(select u.* from u join t z on z.id = u.id) u", "(select u.* from t z left join u on z.id = u.id) u", "(select %s from u) u" % ", ".join("coalesce(%s, null) as %s" % (c, c) for c in names(columns)), "(%s offset 0) u" % some, "seen u", "(select * from seen) u"])


def script(r):
    t, out = make_table(r, "t")
    u, more = make_table(r, "u")
    out += more + ["create view seen as select * from u where %s" % condition(r, u)]
    fk = r.choice([c for c, k in t if k in ("int", "bigint", "smallint")])
    on = lambda: "u.id = t.%s" % fk if r.random() < 0.7 else condition(r, t, "t.", [("u." + c, l) for c, l in u])
    for _ in range(r.randint(8, 16)):
        k = r.random()
        if k < 0.12:
            out.append("select %s, %s from t where %s order by id" % (shown(r, "t", t), shown(r, "t", t), condition(r, t)))
        elif k < 0.3:
            out.append("select %s, %s from t %s join %s on %s%s order by t.id, u.id" % (shown(r, "t", t), shown(r, "u", u), r.choice(["left", "left", "left", "right", "full", "inner"]), source(r, u), on(), r.choice(["", "", " where u is not null", " where u is null", " where t is distinct from null", " where u is distinct from null", " where t is not distinct from null", " where u is not distinct from null and t.id > 1"])))
        elif k < 0.4:
            f = r.choice(names(u))
            out.append("select x.id, %s, (x.r).%s from (select t.id, u as r from t left join %s on %s%s) x order by 1, (x.r).id" % (r.choice(["x", "x.r", "x.r is null", "x.r is distinct from null", "row_to_json(x)", "coalesce(x.r, null)", "row_to_json(x.r)"]), f, source(r, u), on(), r.choice(["", "", " offset 0"])))
        elif k < 0.52:
            what = [r.choice(["json_agg(u order by u.id)", "count(u)", "count(distinct u)", "array_agg(u order by u.id)", "max(row(u.id, 1))", "json_agg(u order by u.id) filter (where u is not null)", "jsonb_agg(row(u.id, t.id) order by u.id)", "min(u)", "count(*) filter (where u is null)"]) for _ in range(2)]
            out.append("select t.id, %s from t left join %s on %s group by t.id order by 1" % (", ".join(what), source(r, u), on()))
        elif k < 0.6:
            x, y = pair(r, "a", "b", t)
            out.append("select a.id, b.id from t a %s join t b on %s %s %s order by 1, 2" % (r.choice(["", "left"]), x, r.choice(["=", "=", "<", ">=", "<>", "is not distinct from"]), y))
        elif k < 0.68:
            x = row(r, "t", t)
            out.append("select t.id from t order by %s%s, id%s" % (x, r.choice(["", " desc", " nulls first"]), r.choice(["", " limit 5"])))
        elif k < 0.75:
            x = row(r, "t", t)
            out.append(r.choice(["select distinct %s as x from t order by 1", "select %s as x, count(*) from t group by 1 order by 1", "select %s as x, sum(id) from t group by 1 having count(*) > 1 order by 1"]) % x)
        elif k < 0.8:
            x = row(r, "t", t)
            out.append("select %s from t where %s %s select %s from t where %s order by 1" % (x, condition(r, t), r.choice(["union", "union all", "intersect", "except"]), x, condition(r, t)))
        elif k < 0.88:
            x = row(r, "t", t)
            out.append("select t.id from t where %s %s (select %s from t where %s) order by 1" % (x, r.choice(["in", "not in", "= any", "< any", ">= all"]), x, condition(r, t)))
        elif k < 0.92:
            out.append("with x as %s(select %s as r, id from t) select r, id from x where %s order by 2" % (r.choice(["", "materialized "]), row(r, "t", t), r.choice(["r is not null", "r is null", "r = (select r from x where id = 3)", "r > (select r from x where id = 3)"])))
        elif k < 0.95:
            out.append("select t.id, (select %s from u where %s) from t order by 1" % (r.choice(["json_agg(%s order by u.id)", "array_agg(%s order by u.id)", "max(%s::text)"]) % row(r, "u", u), on()))
        elif k < 0.98:
            out.append("update t set %s = null where %s returning %s, %s" % (r.choice(names(t[:-1])), condition(r, t), shown(r, "t", t), shown(r, "t", t)))
        else:
            out.append("delete from t where %s returning %s" % (condition(r, t), shown(r, "t", t)))
    return out + ["select t from t order by id"]
