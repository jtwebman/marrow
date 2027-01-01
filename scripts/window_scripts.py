"""Scripts with window functions for sql_diff.py: some chosen ones, and random ones over a table with many ties."""
from join_scripts import TYPES

ROWS = [
    "create table t (id int primary key, a int, b int, s text, n numeric, f float8, d date, ts timestamptz, i interval)",
    "insert into t select g, g % 3, nullif(g % 5, 0), 'x' || g % 4, g / 4.0, g / 8.0, date '2020-01-01' + g, timestamptz '2020-01-01 00:00Z' + g * interval '1 hour', g * interval '1 day' from generate_series(1, 12) g",
]

CHOSEN = [
    ROWS + [
        "select id, rank() over w, dense_rank() over w, percent_rank() over w, cume_dist() over w from t window w as (order by a) order by id",
        "select row_number() from t",
        "select row_number(1) over () from t",
        "select lag(id, 1, 'x') over () from t",
        "select id, lag(id, 1, 2.5) over (order by id) from t order by id",
        "select nosuch(id) over () from t",
        "select lower(s) over () from t",
        "select sum(distinct id) over () from t",
        "select sum(id order by id) over () from t",
        "select rank() filter (where true) over () from t",
        "select sum(sum(id) over ()) over () from t",
        "select sum(id) over (order by sum(id) over ()) from t",
        "select id from t where row_number() over () = 1",
        "select id from t group by row_number() over ()",
        "select count(*) from t having row_number() over () = 1",
        "select id from t limit row_number() over ()",
        "insert into t values (row_number() over ())",
        "update t set a = row_number() over ()",
        "update t set a = 1 returning row_number() over ()",
        "select id from t join t u on row_number() over () = 1",
        "select sum(count(*) over ()) from t",
        "select sum(id) over w from t",
        "select sum(id) over w from t window w as (), w as ()",
        "select sum(id) over (w partition by a) from t window w as ()",
        "select sum(id) over (w order by a) from t window w as (order by a)",
        "select sum(id) over (w) from t window w as (rows unbounded preceding)",
        "select sum(id) over (w rows current row) from t window w as (order by id rows unbounded preceding)",
        "select sum(id) over (w order by id) from t window w as (partition by a)",
        "select sum(id) over (rows id preceding) from t",
        "select sum(id) over (rows 'x' preceding) from t",
        "select sum(id) over (rows -1 preceding) from t",
        "select sum(id) over (rows null preceding) from t",
        "select sum(id) over (order by id rows 1.5 preceding) from t",
        "select sum(id) over (range 1 preceding) from t",
        "select sum(id) over (order by a, b range 1 preceding) from t",
        "select sum(id) over (order by s range 1 preceding) from t",
        "select sum(id) over (order by id range -1 preceding) from t",
        "select sum(id) over (order by id range null preceding) from t",
        "select sum(id) over (order by d range 1 preceding) from t",
        "select id, sum(id) over (order by d range '2 days' preceding) from t",
        "select id, sum(id) over (order by ts range '2 days' preceding) from t",
        "select id, sum(id) over (order by i range '2 days' preceding) from t",
        "select id, sum(id) over (order by n range 1 preceding) from t",
        "select id, sum(id) over (order by f range 1 preceding) from t",
        "select id, sum(id) over (groups 1 preceding) from t",
        "select id, sum(id) over (order by a groups 1 preceding) from t order by id",
        "select id, sum(id) over (order by a groups -1 preceding) from t",
        "select id, sum(id) over (order by a groups null preceding) from t",
        "select ntile(0) over () from t",
        "select ntile(null) over () from t",
        "select nth_value(id, 0) over () from t",
        "select nth_value(id, null) over () from t",
        "select id, lag(b) ignore nulls over (order by id), lead(b, 2) ignore nulls over (order by id), first_value(b) ignore nulls over (order by id rows between 1 preceding and 1 following) from t",
        "select row_number() ignore nulls over () from t",
        "select sum(id) ignore nulls over () from t",
        "select lower(s) ignore nulls from t",
        "select lag(id) ignore nulls from t",
        "select lag(id) respect nulls over () from t",
        "select generate_series(1, 2) over () from t",
        "select sum(generate_series(1, 2)) over () from t",
        "select sum(id) over (order by generate_series(1, 2)) from t",
        "select id, row_number() over (order by id), generate_series(1, 2) from t where id < 3",
        "select row_number() over (order by 1), id from t order by id",
        "select row_number() over (order by x), id as x from t",
        "select row_number() over (order by 'a') from t limit 1",
        "select row_number() over (order by null) from t limit 1",
        "select row_number() over (partition by json '1') from t limit 1",
        "select row_number() over (order by json '1') from t limit 1",
        "select a, sum(count(*)) over (order by a) from t group by a order by a",
        "select a, sum(b) over () from t group by a",
        "select a, rank() over (order by sum(b)) from t group by a order by a",
        "select row_number() over () from t for update",
        "select distinct a, count(*) over (partition by a) from t order by a",
        "select id from t order by row_number() over (order by id desc)",
        "select id, row_number() over (order by id) as r from t order by r desc limit 2",
        "select count(*) over (), count(distinct a) from t",
        "select sum(id) over (order by id rows between 2 following and 3 following exclude current row) from t",
        "select id, array_agg(id) over (order by a groups current row exclude ties) from t order by id",
        "select id, string_agg(s, ',') over (order by id rows 1 preceding) from t order by id",
        "select last_value(a) over (order by a) from t order by 1",
        "select first_value(id, 1) over () from t",
        "select lag() over () from t",
        "select lag(variadic array[1]) over () from t",
        "select row_number() over (order by id) + 1 as z from t order by z limit 2",
        "select (select row_number() over ()) from t limit 1",
        "select (select sum(t.id) over ()) from t limit 1",
        "select sum(a) over (order by b nulls first range between 1 preceding and current row), b from t order by b nulls first, 1",
        "select row_number() over w from t window w as (order by id), v as (order by nope)",
        "select pg_catalog.row_number() over () from t limit 1",
        "select sum(n) over (order by id rows 1 preceding), avg(n) over (order by id rows 1 preceding), stddev(n) over (order by id rows 2 preceding) from t order by id",
    ],
    ROWS + [
        # what else a query has
        "select a, count(*), sum(count(*)) over (order by a), rank() over (order by count(*) desc, a) from t group by a order by a",
        "select a, sum(sum(id)) over () from t group by a order by a", "select a, sum(id) over () from t group by a", "select a, rank() over (order by b) from t group by a", "select a, b, sum(count(*)) over (partition by a) from t group by rollup (a, b) order by a, b",
        "select count(*) over () from t having count(*) > 1", "select rank() over (order by max(a)), max(a) from t", "select a from t group by a order by rank() over (order by a desc)", "select a, grouping(a), rank() over (partition by grouping(a) order by a) from t group by cube (a) order by 1, 2",
        "select distinct a, count(*) over (partition by a) from t order by a", "select distinct rank() over (order by a) from t order by rank() over (order by a)", "select distinct a from t order by rank() over (order by a)", "select distinct on (a) a, row_number() over (order by id) from t order by a, id desc",
        "select id, row_number() over (order by id) from t order by id limit 3", "select id, row_number() over (order by id) from t order by id limit 3 offset 2", "select id, row_number() over (order by id desc) from t order by id limit 3", "select id from t order by row_number() over (order by id desc) limit 3", "select id, count(*) over () from t order by id limit 1",
        "select * from (select id, row_number() over (partition by a order by id) n from t) q where n <= 2 order by id", "select * from (select id, rank() over (order by a) n from t) q where n = 1 order by id", "select id from (select id, 1 / (id - 1) x, row_number() over (order by id desc) n from t) q where n < 3 order by id", "select id from (select id, sum(1 / (id - 1)) over () from t) q order by id",
        "with q as (select id, lag(id) over (order by id) p from t) select * from q where p is null", "with recursive r(n, k) as (select 1, 1::bigint union all select n + 1, row_number() over (order by n) from r where n < 4) select * from r order by n", "select id, (select sum(u.id) over () from t u where u.id = t.id) from t order by id", "select id, (select count(*) over (partition by t.a) from t u limit 1) from t order by id", "select id, sum((select u.b from t u where u.id = t.id)) over (order by id) from t order by id", "select id, x from t, lateral (select row_number() over (order by u.id desc) x, u.id uid from t u where u.a = t.a) q where uid = id order by id",
        "select id, generate_series(1, row_number() over (order by id)) from t where id < 4 order by 1, 2", "select id, sum(generate_series(1, 2)) over () from t", "select id, sum(id) over (order by generate_series(1, 2)) from t", "select sum(id) over (order by id), unnest(array[1, 2]) from t where id < 3",
        "insert into t (id, a) select id + 100, row_number() over (order by id desc) from t where id < 4 returning id, a", "update t set b = n from (select id i, rank() over (order by a) n from t) q where i = id and id > 100 returning id, b", "delete from t where id in (select id from (select id, row_number() over (order by id desc) n from t) q where n <= 3)", "select max(id), count(*) from t",
        "create view w as select id, sum(id) over (partition by a order by id) from t", "select id, sum(id) over (order by id) from t union all select 0, 0 order by 1, 2", "select id, first_value(s) over (order by s collate \"C\" desc, id) from t order by id", "select id, rank() over (order by s collate nope) from t",
        "select count(*) over (order by id) + 1, -sum(id) over (order by id), sum(id) over (order by id) / 2 from t order by id limit 4", "select case when id > 3 then row_number() over (order by id) end from t order by id limit 6", "select false and rank() over () = 1, count(*) over () from t limit 1",
        # what they're given
        "select lag(id, null) over (order by id) from t", "select id, lag(id, -2) over (order by id) from t order by id", "select id, lag(id, 0) over (order by id), lead(id, 100, -1) over (order by id) from t order by id", "select id, lag(id, a, -id) over (order by id), lead(id, b) over (order by id) from t order by id", "select id, lag(1 / (id - 12)) over (order by id) from t order by id", "select id, lag(id, 1, 1 / (id - 1)) over (order by id) from t order by id", "select id, lag(null) over (order by id), lag('x') over (order by id), lag('x', 1, 'none') over (order by id) from t order by id",
        "select id, nth_value(id, b) over (order by id) from t order by id", "select id, nth_value(id, null) over (order by id) from t order by id", "select id, nth_value(id, 3) over (order by id) from t order by id", "select id, nth_value(id, -1) over (order by id) from t", "select id, ntile(b) over (order by id) from t order by id", "select id, ntile(b) over (order by id desc) from t order by id", "select id, ntile(100) over (order by id), ntile(1) over (order by id), ntile(5) over (order by id), ntile(null) over (order by id) from t order by id", "select ntile(-1) over () from t", "select ntile(1.5) over () from t",
        "select id, string_agg(s, ',') over (order by id rows 2 preceding), array_agg(b) over (order by id rows between 1 preceding and 1 following exclude current row), json_agg(a) over (partition by a order by id), jsonb_object_agg(id, s) over (order by id rows 1 preceding) from t order by id", "select id, array_agg(array[id]) over (order by id rows 1 preceding) from t order by id", "select id, corr(a, b) over (order by id), stddev(f) over (order by id rows 3 preceding), variance(id) over (order by id rows 3 preceding), bool_and(a > 0) over (order by id rows 1 preceding), bit_xor(id) over (order by id) from t order by id",
        "select id, sum(id) filter (where a = 1) over (order by id), count(*) filter (where false) over () from t order by id", "select id, count(t) over (order by id), count(t.*) over () from t order by id", "select id, sum(n) over (order by id rows 2 preceding), avg(n) over (order by id rows 2 preceding), avg(id) over (order by id rows between current row and 2 following) from t order by id", "select id, max(ts) over (order by id rows 1 preceding), min(i) over (order by id rows between 1 following and 2 following), sum(i) over (order by id) from t order by id",
        "select id, sum(id) over (order by id rows 9223372036854775807 preceding), sum(id) over (order by id rows between 9223372036854775807 following and unbounded following), sum(id) over (order by a groups between 9223372036854775807 preceding and 9223372036854775807 following) from t order by id", "select sum(id) over (order by id range between 9223372036854775807 preceding and 9223372036854775807 following) from t",
        "select rank(1) over () from t", "select nth_value(id) over () from t", "select lag() over () from t", "select pg_catalog.rank() over (order by a) from t order by 1", "select pg_catalog.sum(id) over () from t limit 1", "select nope.rank() over () from t", "select count(distinct a) over () from t", "select rank(variadic array[1]) over () from t", "select first_value(all id) over () from t limit 1",
    ],
    [
        "create table q (id int primary key, x float8, m numeric, k smallint, l bigint, r real, h time, z timestamp, o text, y date, v interval)",
        "insert into q values (1, 'nan', 'nan', 1, 9223372036854775807, 1.5, '00:00', 'infinity', 'a', 'infinity', '1 mon'), (2, 'infinity', 'infinity', null, 9223372036854775806, 'nan', '01:00', '2020-01-31', 'b', '2020-01-31', '30 days'), (3, '-infinity', '-infinity', 3, -9223372036854775808, null, '23:59', '2020-02-29', null, '2020-02-29', '720:00'), (4, 0, 0.00, 3, 0, 0, '24:00', '-infinity', 'B', '-infinity', null), (5, 1.5, 1.50, 4, 1, 'infinity', null, null, 'a ', null, '-1 day'), (6, null, null, 32767, null, 2.5, '02:00', '2020-03-01', 'A', '2020-03-01', '0')",
        *["select id, count(*) over w, array_agg(id) over (order by %s%s, id) from q window w as (order by %s%s range between %s and %s) order by id" % (c, d, c, d, lo, hi)
          for c, by in [("x", ["1", "'infinity'", "0"]), ("m", ["1", "'infinity'", "0.5"]), ("k", ["1", "2::bigint", "70000", "'2'"]), ("l", ["1", "9223372036854775807"]), ("r", ["1", "'infinity'"]), ("h", ["'1 hour'", "'1 day'", "'1 mon'"]), ("z", ["'1 mon'", "'1 day'"]), ("y", ["'1 mon'", "'30 days'"]), ("v", ["'1 day'", "'1 mon'"])]
          for d in ["", " desc", " nulls first"] for by in by[:2] for lo, hi in [("%s preceding" % by, "current row"), ("%s following" % by, "unbounded following"), ("%s preceding" % by, "%s preceding" % by)]],
        "select sum(id) over (order by x range 'nan' preceding) from q", "select sum(id) over (order by m range 'nan' preceding) from q", "select sum(id) over (order by z range '-1 day' preceding) from q", "select sum(id) over (order by k range 1.5 preceding) from q", "select sum(id) over (order by m range 1::float8 preceding) from q", "select sum(id) over (order by m range 1 preceding) from q", "select sum(id) over (order by x range 1 preceding) from q", "select sum(id) over (order by l range 1::smallint preceding) from q", "select sum(id) over (order by h range '-1 hour' preceding) from q",
    ],
]

NUMBERS = ("int", "smallint", "bigint", "numeric")


def frame(r, unit, order_type):
    far = lambda: str(r.choice([0, 1, 1, 2, 3, 5]))
    if unit == "range":
        if order_type in NUMBERS:
            far = lambda: str(r.choice([0, 1, 2, 5]))
        elif order_type in ("timestamptz", "timestamp"):
            far = lambda: "'%d hours'" % r.choice([0, 1, 12, 100])
        else:
            far = None
    starts = ["unbounded preceding", "current row"] + (["%s preceding" % far(), "%s preceding" % far(), "%s following" % far()] if far else [])
    start = r.choice(starts)
    ends = ["unbounded following", "current row"] + (["%s following" % far(), "%s following" % far()] if far else [])
    if far and start.endswith("preceding"):
        ends.append("%s preceding" % far())
    if start.endswith("following"):
        ends = [e for e in ends if e.endswith("following")]
    text = "%s between %s and %s" % (unit, start, r.choice(ends)) if r.random() < 0.8 or start.endswith("following") else "%s %s" % (unit, start)
    if r.random() < 0.25:
        text += r.choice([" exclude current row", " exclude group", " exclude ties", " exclude no others"])
    return text


def window(r, columns):
    """The inside of an OVER, and whether no two rows of a partition are alike in what it sorts by."""
    parts = []
    if r.random() < 0.5:
        parts.append("partition by " + ", ".join(r.choice(columns)[0] for _ in range(r.choice([1, 1, 2]))))
    order = [r.choice(columns) for _ in range(r.choice([0, 1, 1, 1, 2]))]
    is_total = r.random() < 0.6
    names = [n + r.choice(["", "", " desc", " nulls first", " desc nulls last"]) for n, _ in order] + ([r.choice(["id", "id desc"])] if is_total else [])
    if names:
        parts.append("order by " + ", ".join(names))
    if r.random() < 0.6:
        unit = r.choice(["range", "groups", "rows"] if is_total else ["range", "groups"])
        if unit == "groups" and not names:
            unit = "range"
        of = None if len(names) != 1 else "int" if is_total else order[0][1]
        parts.append(frame(r, unit, of))
    return " ".join(parts), is_total


def call(r, columns, is_total):
    x, t = r.choice(columns)
    n, _ = r.choice([c for c in columns if c[1] in NUMBERS])
    loose = ["rank()", "dense_rank()", "percent_rank()", "cume_dist()", "count(*)", "count(%s)" % x, "sum(%s)" % n, "avg(%s)" % n, "min(%s + 0.00)" % n, "max(%s + 0.00)" % n, "bool_or(%s is null)" % x, "variance(%s)" % n, "bool_and(%s <> 1)" % n, "bit_xor(id)", "sum(%s)" % n, "sum(id * interval '1 hour')", "stddev_pop(%s + 0.5)" % n]
    if r.random() < 0.1:
        return r.choice(["count(*)", "sum(%s)" % n, "max(%s)" % n]) + " filter (where %s)" % r.choice(["%s is not null" % x, "id % 2 = 0", "false"])
    if not is_total or r.random() < 0.35:
        return r.choice(loose)
    far = r.choice(["", ", 1", ", 2", ", 0", ", -1", ", 7", ", id %% 3", ", null"])
    chosen = r.choice([
        "row_number()", "ntile(%d)" % r.choice([1, 2, 3, 5, 50]), "lag(%s%s)" % (x, far), "lead(%s%s)" % (x, far), "lag(id, %d, -id)" % r.choice([1, 2, 4]), "lead(id, id % 4, id * 100)",
        "first_value(%s)" % x, "last_value(%s)" % x, "nth_value(%s, %s)" % (x, r.choice(["1", "2", "3", "id % 3 + 1"])), "array_agg(id)", "string_agg(id::text, '-')", "sum(id::float8 / 3)", "min(%s)" % x if t not in ("xid", "bool", "uuid", "json") else "count(%s)" % x,
        "jsonb_agg(id)", "any_value(id)", "sum(%s)" % n,
    ]).replace("%%", "%")
    if chosen.startswith(("lag(", "lead(", "first_value(", "last_value(", "nth_value(")):
        chosen += r.choice(["", " respect nulls", " ignore nulls", " ignore nulls"])
    return chosen


def statement(r, columns):
    names, calls = {}, []
    for _ in range(r.choice([1, 1, 2, 3, 4])):
        inside, is_total = window(r, columns)
        if r.random() < 0.3:
            name = "w%d" % len(names)
            names[name] = inside
            over = name
            if "between" not in inside and " preceding" not in inside and " row" not in inside and r.random() < 0.4:
                over = "(%s%s)" % (name, "" if "order by" in inside or is_total else " order by id")
                is_total = is_total or "order by" not in inside
        else:
            over = "(%s)" % inside
        for _ in range(r.choice([1, 1, 2, 3])):
            calls.append("%s over %s" % (call(r, columns, is_total), over))
    r.shuffle(calls)
    where = r.choice(["", "", "", " where id % 3 <> 0", " where id > 5", " where false"])
    windows = " window " + ", ".join("%s as (%s)" % x for x in names.items()) if names else ""
    k = r.random()
    if k < 0.75:
        return "select id, %s from t%s%s order by %s%s" % (", ".join(calls), where, windows, r.choice(["id", "id", "id desc"]), r.choice(["", "", "", " limit 5", " offset 3"]))
    if k < 0.87:
        return "select id, x from (select id, %s as x from t%s%s) q where x is not null order by id" % (calls[0], where, windows)
    return "select id from t%s%s order by %s, id" % (where, windows, calls[0].replace("array_agg(id)", "count(id)"))


def firsts(r, columns):
    """Only the first rows, of each group or of all, with other functions beside that may need the rest."""
    x, y = r.choice(columns)[0], r.choice(columns)[0]
    by = r.choice(["row_number()", "rank()", "dense_rank()"])
    group = r.choice(["", "partition by %s " % x, "partition by %s " % x])
    ends_in_id = by == "row_number()" or r.random() < 0.3
    order = "order by %s%s%s" % (y, r.choice(["", " desc", " nulls first"]), ", id" if ends_in_id else "")
    beside = "".join(", %s over (%s%s) as x%d" % (
        r.choice(["count(*)", "sum(id)", "rank()", "max(id)", "cume_dist()"] + (["lag(id)", "lead(id)", "lag(id, -1)", "lag(id, 2)", "last_value(id)", "ntile(2)"] if ends_in_id else [])),
        group, r.choice([order, order, order + (" rows 2 preceding" if ends_in_id else " groups 1 preceding"), order + " range between unbounded preceding and unbounded following"]), i) for i in range(r.choice([0, 0, 1, 2])))
    n = r.choice([0, 1, 1, 2, 3, 5, 20, -1])
    where = r.choice(["", "", " where id % 3 <> 0"])
    if r.random() < 0.3 and ends_in_id:
        return "select id, %s over (%s%s) as n%s from t%s order by %s%s limit %d%s" % (by, group, order, beside, where, x + ", " if group else "", order[9:], max(n, 0), r.choice(["", " offset 2", " offset 0"]))
    bar = r.choice(["n <= %d", "n < %d", "n = %d", "%d >= n", "n <= %d and id > 3", "n between 1 and %d", "n <= %d or id = 7", "n <= %d and n < 4", "n > %d", "n <= %d + 0.5"]) % n
    inner = "select id, %s over (%s%s) as n%s from t%s%s" % (by, group, order, beside, where, r.choice(["", "", "", " order by id limit 6"]))
    if r.random() < 0.3:
        return "with q as (%s) select * from q where %s order by id" % (inner, bar)
    if r.random() < 0.2:
        return "select t.id, q.* from t left join (%s) q on q.id = t.id and %s order by t.id" % (inner, bar.replace("n ", "q.n ", 1).replace("id", "q.id") if bar.startswith("n") and " and n" not in bar else "q.n < 3")
    return "select * from (%s) q where %s order by id" % (inner, bar)


def grouped(r, columns):
    a, b = r.sample([c for c in columns if c[1] in ("int", "smallint", "text", "bigint")], 2)
    by = r.choice([a[0], "%s, %s" % (a[0], b[0]), "rollup (%s, %s)" % (a[0], b[0])])
    keys = "a" if by == a[0] else "a, b"
    text = "select %s as a%s, count(*) as n, %%s from t group by %s order by 1, 2, 3, 4" % (a[0], "" if keys == "a" else ", %s as b" % b[0], by)
    n = r.choice(["id", a[0] if a[1] != "text" else "id"])
    return text % r.choice(["sum(count(*)) over (order by count(*))", "rank() over (order by sum(id), min(id) desc)", "sum(sum(id)) over ()", "max(count(*)) over (partition by %s)" % a[0], "sum(count(%s)) over (partition by %s order by min(id) groups 1 preceding)" % (n, a[0])])


def script(r):
    columns = [("id", "int"), ("a", "int"), ("b", "smallint"), ("n", "numeric"), ("s", "text"), ("t1", "timestamptz")]
    for name in ("c", "e"):
        t = r.choice([t for t in TYPES if t not in ("json", "xid")])
        columns.append((name, t))
    count = r.choice([1, 7, 20, 40])
    out = ["create table t (id int primary key, a int, b smallint, n numeric, s text, t1 timestamptz, c %s, e %s)" % (columns[-2][1], columns[-1][1])]
    rows = ["(%d, %s, %s, %s, %s, %s, %s, %s)" % (
        i, r.choice(["null", "0", "1", "2", "3"]), r.choice(["null", "1", "2", "7", "-1"]), r.choice(["null", "1.5", "2", "2.25", "10"]), r.choice(["null", "'a'", "'b'", "'B'", "''"]),
        r.choice(["null", "'2020-01-01 00:00Z'", "'2020-01-01 05:00Z'", "'2020-01-03 00:00Z'"]), r.choice(TYPES[columns[-2][1]]), r.choice(TYPES[columns[-1][1]])) for i in r.sample(range(1, 60), count)]
    out.append("insert into t values " + ", ".join(rows))
    for _ in range(10):
        k = r.random()
        out.append(grouped(r, columns) if k < 0.12 else firsts(r, columns) if k < 0.4 else statement(r, columns))
    return out
