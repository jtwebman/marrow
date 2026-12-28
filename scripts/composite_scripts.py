"""Scripts that compare rows field by field, for sql_diff.py: keys of several columns, and paging by them."""

ROWS = ["create table t (id int primary key, a int, b int, c text)", "insert into t values (1, 1, 1, 'x'), (2, 1, 2, 'y'), (3, 1, null, 'z'), (4, 2, 1, null), (5, null, 1, 'x'), (6, null, null, null)"]

CHOSEN = [
    ROWS + ["select id from t where %s order by id" % c for c in [
        "(a, b) = (1, 2)", "(a, b) <> (1, 2)", "(a, b) < (1, 2)", "(a, b) <= (1, 2)", "(a, b) > (1, 1)", "(a, b) >= (1, 1)", "(a, b) < (1, null)", "(a, b) < (2, null)", "(a, b) < (null, 1)", "row(a, b) = row(1, 2)", "row(a) = row(1)", "(1, 2) = (a, b)", "(1, 2) < (a, b)",
        "(a, b) in ((1, 2), (2, 1))", "(a, b) not in ((1, 2), (2, 1))", "(a, b) in ((1, 2), (2, null))", "(a, b) not in ((1, 2), (2, null))", "(a, b) in ((1, 2))", "(a, b) in ((b, a), (a, 1))", "(a, b) between (1, 2) and (2, 1)", "(a, b) not between (1, 2) and (2, 1)", "(a, b) between symmetric (2, 1) and (1, 2)", "(a, b) not between symmetric (2, 1) and (1, 2)",
        "(a, b) is null", "(a, b) is not null", "not (a, b) is null", "row(a) is null", "row() is null", "row() is not null", "(a, b) is distinct from (1, null)", "(a, b) is not distinct from (1, null)", "not (a, b) < (1, 2)", "not (a, b) = (1, 2)", "((a, b) < (1, 2)) is null", "((a, b) = (1, 2)) is not true", "(t.*) is null", "row(t.*) is not null", "(t.*, 1) = (1, 1, 1, 'x', 1)", "row(t.*) < row(3, 1, 1, 'x')",
        "(a, b, c) < (1, 2, 'y')", "(a, c) >= (1, 'y')", "(a + b, c) > (2, 'a')", "(a, b) < (1, 2) or (a, b) > (1, 2)", "(a, b) > (1, 1) and (a, b) < (2, 2)", "(a, b) = (select 1, 2)", "(a, b) < (select 1, 2)", "(a, b) >= (select a, b from t where id = 2)", "(a, b) = (select a, b from t where false)", "(a, b) = (select a, b from t)", "(a, b) = (select 1)", "(a, b) = (select 1, 2, 3)", "(a, b) = (select t.b, t.a)",
    ]],
    ROWS + ["select %s" % x for x in [
        "(1, 2) < (1, 2, 3)", "row() = row()", "row() < row()", "row() is distinct from row()", "row() is not distinct from row()", "(1, 2) is distinct from (1, 2, 3)", "(1, 2) + (1, 2)", "row(1) + row(2)", "(1, 2) @> (1, 2)", "('a', 'b') ~~ ('a', 'b')", "('a', 'b') || ('a', 'b')", "('a', 1) < ('b', '2')", "('10', 1) < (9, 1)", "('x', 1) < (9, 1)", "(1, 'a') = (1.0, 'a'::char(3))", "(1, 2) = (1, 2.0)", "(null, 1) = (1, 2)", "(null, 1) < (1, 2)", "(1, null) = (2, 1)", "(1, null) < (2, 1)", "(1, 2) operator(pg_catalog.<) (1, 3)", "(1, 1 / 0) < (2, 1)", "(1, 1 / 0) < (1, 1)", "(true, false) < (true, true)", "('{1}'::int[], 1) < ('{1,2}'::int[], 0)", "('{}'::json, 1) = ('{}'::json, 1)", "('{}'::jsonb, 1) < ('{\"a\": 1}'::jsonb, 1)",
        "(1, 2) in ((1, 2), (1, 2, 3))", "(1, 2) in ((1, 1 / 0), (1, 2))", "(1, 2) between (1, 1) and (1, 3)", "(1, 2) between (1, 1) and (1, 2, 3)", "case when (1, 2) < (1, 3) then 'less' end", "count(*) filter (where (a, b) > (1, 1)) from t", "a, count(*) from t group by a having (a, count(*)) > (1, 1) order by a", "a, b, count(*) from t group by a, b having (a, b) >= (1, 1) order by a, b", "a, count(*) from t group by a having (a, b) >= (1, 1)", "(a, b) < (1, 2), count(*) from t group by (a, b) < (1, 2) order by 1", "(a, b) < (1, 2) as x from t order by (a, b) < (1, 2), id", "distinct (a, b) < (1, 2) from t order by 1",
    ]],
    ROWS + [
        "create table u (a int, b int, d date, check ((a, b) < (5, 6)), check ((a, d) <> (3, '2024-01-01')))", "insert into u values (5, 5, null), (4, 9, null), (null, 1, null)", "insert into u values (5, 6, null)", "insert into u values (6, 1, null)", "insert into u values (3, 1, '2024-01-01')", "select pg_get_constraintdef(oid) from pg_constraint where conrelid = 'u'::regclass order by 1",
        "create index part on t (id) where (a, b) >= (1, 2)", "select pg_get_indexdef('part'::regclass)", "select id from t where (a, b) >= (1, 2) order by id", "select id from t where not (a, b) < (1, 2) order by id",
        "select t.id, u.a from t join u on (t.a, t.b) < (u.a, u.b) order by 1, 2", "select t.id, u.a from t left join u on (t.a, t.b) = (u.a, u.b - 4) order by 1, 2", "select t.id, u.a from t left join u on t.id = u.a where (u.a, t.id) > (0, 0) order by 1, 2",
        "update t set b = 9 where (a, b) in ((1, 2), (2, 1)) returning *", "update t set (a, b) = (b, a) where (a, b) > (1, 1) returning *", "delete from t where (a, b) = (9, 1) returning id", "select * from t order by id",
    ],
    ROWS + ["create table u (x int, y int, z text)", "insert into u values (1, 1, 'x'), (1, 2, 'y'), (2, null, 'z'), (null, null, null)", "create table none (n int, m int)"]
    + ["select id from t where %s order by id" % c for c in [
        "(a, b) in (select x, y from u)", "(a, b) not in (select x, y from u)", "(a, b) not in (select x, y from u where y is not null)", "(a, b) in (select n, m from none)", "(a, b) not in (select n, m from none)", "((a, b) in (select x, y from u)) is null", "((a, b) not in (select x, y from u)) is null", "(a, b, c) in (select * from u)", "(t.a, b) in (select x, y from u where z = t.c)", "(a, b) not in (select x, y from u where u.x = t.id)",
        "(a, b) = any (select x, y from u)", "(a, b) <> any (select x, y from u)", "(a, b) <> all (select x, y from u)", "(a, b) = all (select 1, 2)", "(a, b) < any (select x, y from u)", "(a, b) <= all (select x, y from u where y < 5)", "(a, b) > any (select x, y from u)", "(a, b) >= all (select x, y from u where x = 1)", "(a, b) < all (select n, m from none)", "not (a, b) < any (select x, y from u)",
        "(a, b) in (select 1, 'x')", "(a, b) in (select x from u)", "(a, b) in (select * from u)", "(a, b) in (select x, z from u)", "(a, b) in (values (1, 2), (2, 1))", "(a, b) in (select x, y from u union all select 2, 1)", "(a, b) in (select 1::bigint, 2.0)", "row(a) in (select x from u)", "(a + 1, b) in (select x, y from u)", "(c, a) in (select z, x from u)", "row() in (select from u)", "(a, b) + any (select x, y from u)", "(a, b) in (select x, max(y) from u group by x)", "exists (select 1 from u where (x, y) = (t.a, t.b))", "(a, b) in (select x, y from u where (x, y) in (select a, b from t t2 where t2.id > t.id))",
    ]]
    + ["select (1, 2) in (select 1, 2)", "select (1, 2) in (select 1, null), (1, 2) in (select 2, null)", "select id, (a, b) in (select x, y from u), (a, b) >= any (select x, y from u) from t order by id", "select t.id, u.x from t left join u on (t.a, t.b) in (select u.x, u.y) order by 1, 2", "delete from t where (a, b) in (select x, y from u) returning id", "update t set b = 0 where (a, b) not in (select x, y from u where y > 5) returning id", "insert into none select 1, 2 where (1, 2) not in (select n, m from none) returning *", "insert into none select 1, 2 where (1, 2) not in (select n, m from none) returning *"],
    # Paging: each page goes on after the last row of the one before.
    ["create table p (id int primary key, at timestamp not null, n int)", "insert into p select g, timestamp '2024-01-01' + (g / 3) * interval '1 day', g % 7 from generate_series(1, 200) g", "create index on p (at, id)", "create index on p (n desc, id desc)", "create index on p (n, at desc, id)"]
    + ["select id, at from p where (at, id) %s (timestamp '2024-01-%02d', %d) order by at %s, id %s limit 5" % (op, d, i, way, way) for op, way in [("<", "desc"), (">", "asc"), ("<=", "desc"), (">=", "asc"), ("<", "asc"), (">", "desc")] for d, i in [(1, 1), (11, 30), (11, 31), (11, 32), (30, 0)]]
    + ["select id from p where n = 3 and (at, id) < (timestamp '2024-02-01', 90) order by at desc, id limit 5", "select id, n from p where (n, id) < (3, 100) order by n desc, id desc limit 5", "select id, n from p where (n, id) > (3, 100) order by n, id limit 5", "select id, n from p where (n, at) >= (3, '2024-01-15') order by n, at, id limit 5", "select count(*) from p where (at, id) > (select at, id from p where id = 100)", "select count(*) from p where (at, id) > (null, 5)", "select count(*) from p where (at, id) > ('2024-01-11', null)", "select count(*) from p where (n, id) > (3, 3000000000)", "select count(*) from p where (n, id) < (3, 3000000000)", "select count(*) from p where (n, id) < (3000000000, 1)", "select count(*) from p where (n, id) < (3.5, 1)", "select count(*) from p where (at, id) > (date '2024-01-11', 33)"],
]

# What a column can be, and values that are close to each other.
KINDS = {
    "int": ["0", "1", "2", "3", "null", "3000000000", "1.5", "'2'", "2::smallint"],
    "bigint": ["0", "1", "2", "3", "null", "2::smallint", "1.0"],
    "smallint": ["0", "1", "2", "3", "null", "70000", "-70000"],
    "text": ["'a'", "'B'", "'b'", "''", "'ab'", "null", "'b '", "'c'::char(2)"],
    "text collate \"C\"": ["'a'", "'B'", "'b'", "''", "'ab'", "null"],
    "char(3)": ["'a'", "'b'", "'B '", "'ab'", "null", "'b '::text"],
    "date": ["'2024-01-01'", "'2024-01-02'", "'2024-01-03'", "null", "timestamp '2024-01-02 12:00'", "timestamp '2024-01-02'"],
    "timestamp": ["'2024-01-01'", "'2024-01-02'", "'2024-01-02 12:00'", "null", "date '2024-01-02'"],
    "numeric": ["0", "1", "1.0", "1.5", "2", "null", "'NaN'"],
    "real": ["0", "1", "1.5", "0.1", "null", "'NaN'"],
    "boolean": ["true", "false", "null"],
}
PLAIN = {k: [x for x in v if "::" not in x and " '" not in x] for k, v in KINDS.items()}
PLAIN["int"] = PLAIN["smallint"] = PLAIN["bigint"] = ["0", "1", "2", "3", "null"]


def make_table(r, name):
    columns = [(c, r.choice(["int", "int", "int"] + list(KINDS))) for c in "abc"[:r.choice([2, 2, 3])]]
    sure = {c for c, _ in columns if r.random() < 0.2}
    made = ["create table %s (id int primary key, %s)" % (name, ", ".join("%s %s%s" % (c, k, " not null" if c in sure else "") for c, k in columns))]
    names = [c for c, _ in columns] + ["id"]
    for _ in range(r.choice([0, 1, 1, 2])):
        keys = r.sample(names, r.choice([2, 2, 3]))
        made.append("create index on %s (%s)%s" % (name, ", ".join(k + r.choice(["", "", "", " desc", " desc nulls last", " nulls first"]) for k in keys), r.choice([""] * 6 + [" where %s" % compared(r, columns + [("id", "int")], "")])))
    for i in range(0, 24, 8):
        made.append("insert into %s values %s" % (name, ", ".join("(%d, %s)" % (i + j, ", ".join(r.choice([x for x in PLAIN[k] if c not in sure or x != "null"]) for c, k in columns)) for j in range(8))))
    return columns + [("id", "int")], made


def fields(r, columns, others=(), before="", count=None):
    """Some columns, and what to compare them with."""
    left, right = [], []
    for c, k in r.sample(columns, count or r.choice([2, 2, 2, 3])):
        mates = [x for x, l in others if l == k]
        left.append(before + c if r.random() < 0.95 else "coalesce(%s%s, null)" % (before, c))
        right.append(r.choice(mates) if mates and r.random() < 0.6 else r.choice(KINDS[k]))
    return left, right


def compared(r, columns, before, others=()):
    left, right = fields(r, columns, others, before)
    row = lambda x: r.choice(["(%s)", "(%s)", "row(%s)"]) % ", ".join(x)
    k = r.random()
    if k < 0.55:
        two = [row(left), row(right)]
        if r.random() < 0.2:
            two.reverse()
        text = "%s %s %s" % (two[0], r.choice(["<", "<", "<=", ">", ">", ">=", "=", "<>"]), two[1])
    elif k < 0.7:
        again = [r.choice(KINDS[dict(columns)[x[len(before):]]]) if x[len(before):] in dict(columns) else "null" for x in left]
        text = r.choice(["%s in (%s, %s)", "%s not in (%s, %s)", "%s between %s and %s", "%s between symmetric %s and %s"]) % (row(left), row(right), row(again))
    elif k < 0.8:
        text = "%s is %sdistinct from %s" % (row(left), r.choice(["", "not "]), row(right))
    elif k < 0.9:
        text = "%s is %snull" % (row(left), r.choice(["", "not "]))
    else:
        c, d = r.choice(columns), r.choice(columns)
        text = "(%s, %s%s) %s (%s, %s)" % (before + c[0], before, d[0], r.choice(["<", ">", ">=", "<="]), r.choice(KINDS[c[1]]), r.choice(KINDS[d[1]]))
    return "not " + text if r.random() < 0.1 else text


def condition(r, columns, before="", others=()):
    all = [compared(r, columns, before, others) for _ in range(r.choice([1, 1, 1, 2]))]
    if r.random() < 0.4:
        c, k = r.choice(columns)
        all.append("%s%s %s %s" % (before, c, r.choice(["=", "=", "<", ">="]), r.choice(KINDS[k])))
    r.shuffle(all)
    return r.choice([" and ", " and ", " and ", " or "]).join(all)


def order(r, columns):
    names = [c for c, _ in columns if c != "id"]
    keys = r.sample(names, r.choice([1, 2])) + ["id"]
    way = r.choice(["", " desc"])
    return " order by " + ", ".join(k + (way if r.random() < 0.8 else r.choice(["", " desc", " nulls first"])) for k in keys)


def like(r, columns, kind):
    """A column of that type, or a value."""
    mates = [c for c, k in columns if k == kind]
    return "u." + r.choice(mates) if mates and r.random() < 0.85 else r.choice(KINDS[kind])


def script(r):
    t, out = make_table(r, "t")
    u, more = make_table(r, "u")
    out += more
    for _ in range(r.randint(8, 16)):
        k = r.random()
        if k < 0.55:
            out.append("select * from t where %s%s%s" % (condition(r, t), order(r, t), r.choice(["", " limit %d" % r.randint(1, 6)])))
        elif k < 0.65:
            out.append("select id, %s as x, %s as y from t order by id" % (compared(r, t, ""), compared(r, t, "")))
        elif k < 0.78:
            out.append("select t.id, u.id from t %s u on %s order by 1, 2" % (r.choice(["join", "left join", "full join"]) if r.random() < 0.7 else "join", condition(r, t, "t.", [("u." + c, l) for c, l in u])))
        elif k < 0.86:
            left, right = fields(r, u, [("t." + c, l) for c, l in t], "u.")
            out.append("select id, (select count(*) from u where (%s) %s (%s)) from t order by id" % (", ".join(left), r.choice(["=", "<", ">="]), ", ".join(right)))
        elif k < 0.89:
            many = r.choice([2, 2, 3])
            left, _ = fields(r, t, count=many, before="t.")
            kinds = dict(t)
            out.append("select id from t where (%s) %s (select %s from u%s) order by id" % (", ".join(left), r.choice(["in", "in", "not in", "= any", "<> all", "< any", ">= all", "<= any"]), ", ".join(like(r, u, kinds.get(x[2:], "int")) for x in left), " where %s" % condition(r, u, "u.", [("t." + c, l) for c, l in t]) if r.random() < 0.7 else ""))
        elif k < 0.93:
            left, _ = fields(r, t)
            if any("(" in x for x in left):
                continue
            out.append("select id from t where (%s) %s (select %s from t where id = %d) order by id" % (", ".join(left), r.choice(["=", "<", "<=", ">", ">=", "<>"]), ", ".join(left), r.randint(0, 25)))
        elif k < 0.96:
            c, l = r.choice(t[:-1])
            out.append("update t set %s = %s where %s returning id" % (c, r.choice(PLAIN[l]), condition(r, t)))
        else:
            out.append("delete from t where %s returning id" % condition(r, t))
    return out + ["select * from t order by id"]
