"""Scripts about queries in FROM that become part of the query around them, or get its conditions, for sql_diff.py."""

ROWS = [
    "create table t (a int primary key, b int, c text, d numeric)", "create table u (k int primary key, m int not null, w text)", "create sequence s",
    "insert into t values (1, 1, 'x', 1.0), (2, 1, 'y', 1.00), (3, 2, null, null), (4, null, 'x', 2), (5, 0, 'z', 0), (6, 7, 'x', 3)",
    "insert into u values (1, 1, 'x'), (2, 2, 'y'), (3, 9, null), (4, 0, 'z')", "create index on t (b)", "create index on t (c, b)", "create index on u (m)",
]

CHOSEN = [
    ROWS + [
        # what's inside comes first
        "select * from (select a, b from t where b <> 0) x where 10 / b > 5", "select * from (select a, 10 / b as n from t where b <> 0) x where n > 5", "select * from (select a, b from (select * from t where b <> 0) y where 10 / b > 5) x where 1 / (b - 7) = 0",
        "select * from (select a, b from t where b <> 0) x, u where 10 / x.b > 5 and k = a", "select * from (select b, count(*) from t group by b having b <> 0) x where 10 / b > 5", "select * from (select distinct b from t where b <> 0) x where 10 / b > 5",
        "select * from (select b from t where b <> 0 union select m from u where m <> 0) x where 10 / b > 5", "select b from (select b, 1 / 0 as bad from t) x where b = 1", "select * from (select a, b::text as n from t) x where n = '1'",
        # beside an outer join
        "select k, x.* from u left join (select a, b, 7 as n from t where c = 'x') x on x.b = m", "select k, n from u left join (select a, b, 7 as n from t) x on x.b = m and n = 8", "select k, n from u left join (select a, b, 7 as n from t) x on x.b = m where n is null",
        "select k, n from u left join (select a, b, coalesce(d, 5) as n from t) x on x.b = m", "select k, n from u left join (select a, b, coalesce(d, 5) as n from t) x on x.b = m where n = 5", "select k, x from u left join (select a, b from t) x on x.b = m", "select k, x is null, x.b is null from u left join (select a, b from t) x on x.b = m",
        "select k, count(x), count(x.*), count(x.b) from u left join (select b from t) x on x.b = m group by k", "select k, x.* from u right join (select a, b, 7 as n from t where c = 'x') x on x.b = m", "select k, x.* from u right join (select a, b, 7 as n from t where c = 'x') x on x.b = m and x.a > 4",
        "select k, x.* from u full join (select a, b, 7 as n from t where c = 'x') x on x.b = m", "select k, x.* from u full join (select a, b, 7 as n from t) x on x.b = m where n = 7", "select y.n, x.n from (select a, 1 as n from t where a < 3) y full join (select k, 2 as n from u) x on a = k",
        "select k, q.* from u left join (select t.a, v.w, 'in' as n from t left join u v on v.m = t.b where t.a < 5) q on q.a = k + 1", "select k, q.* from u left join (select t.a, v.w, 'in' as n from t join u v on v.m = t.b where t.a < 5) q on q.a = k + 1 where coalesce(q.w, 'none') <> 'x'",
        "select * from (select k, x.n from u left join (select b, 3 as n from t) x on x.b = m) y left join (select a, 4 as p from t) z on z.a = y.n", "select k, n from u left join (select 7 as n) x on k = 1", "select k, n from u left join (select a is null as n, b from t) x on x.b = m",
        "select k, n from u left join (select row(a, c) as n, b from t) x on x.b = m", "select k, n from u left join (select array[a] as n, b from t) x on x.b = m", "select k, n from u left join (select case when a > 1 then 'more' else 'one' end as n, b from t) x on x.b = m where n <> 'one' or n is null",
        # LATERAL
        "select k, x.* from u, lateral (select a, c from t where b = m) x where c = 'x'", "select k, x.* from u left join lateral (select a, c, m + 1 as n from t where b = m) x on true", "select k, x.* from u left join lateral (select t.a, v.w from t join u v on v.m = t.b and v.k = u.k) x on true",
        "select k, x.* from u, lateral (select t.a, v.w from t left join u v on v.m = t.b and v.k = u.k) x", "select k, x.* from u left join lateral (select b, count(*) as n from t where b = m group by b) x on n = 2", "select k, y.* from u, lateral (select * from (select b, count(*) as n from t group by b) x where x.b = m) y",
        "select k, y.* from u, lateral (select * from (select distinct b, c from t) x where x.b = m and c = w) y", "select k, (select max(n) from (select b, count(*) as n from t group by b) x where x.b = m) from u", "select k, (select count(*) from (select b from t union all select m from u) x where x.b = u.m) from u",
    ],
    ROWS + [
        # groups, DISTINCT, UNION
        "select * from (select b, count(*) as n from t group by b) x where b = 1", "select * from (select b, count(*) as n from t group by b) x where b = 1 and n > 1", "select * from (select b, count(*) as n from t group by b) x where b is null", "select * from (select b + 1 as z, count(*) from t group by b + 1) x where z = 2",
        "select * from (select count(*) as n from t) x where n = 0", "select * from (select max(b) as b from t) x where b = 1", "select * from (select 1 as b, count(*) from t) x where b = 2", "select * from (select b, count(*) from t group by rollup (b)) x where b = 1", "select * from (select b, count(*) from t group by rollup (b)) x where b is null",
        "select * from (select c, b, count(*) from t group by grouping sets ((b), (b, c))) x where b = 1", "select * from (select d, count(*) from t group by d) x where d = 1", "select * from (select distinct d from t) x where d = 1",
        "select * from (select distinct on (b) b, c from t order by b, a) x where b = 1", "select * from (select distinct on (b) b, c from t order by b, a) x where c = 'y'", "select * from (select distinct on (b) b, a from t order by b, a desc) x where a = 1", "select * from (select distinct b, c from t) x where c = 'x' and b > 0",
        "select * from (select b from t union select m from u) x where b = 1", "select * from (select b from t union all select m from u) x where b = 1", "select * from (select b from t intersect select m from u) x where b = 1", "select * from (select b from t except select m from u) x where b < 8", "select * from (select b from t except all select m from u) x where b = 1",
        "select * from (select b from t union all select m + 0.5 from u) x where b = 1", "select * from (select b, 'one' as n from t union all select m, 'two' from u) x where n = 'two' and b = 1", "select * from (select b from t union (select m from u order by m limit 2)) x where b = 9", "select * from (select b from t union all select b from (select b from t group by b) y) x where b = 1",
        "select * from (select * from t order by a limit 3) x where b = 1", "select * from (select * from t order by a offset 3) x where b = 7", "select * from (select * from t order by a desc) x where b = 1", "select * from (select b, generate_series(1, 2) as n from t) x where b = 1 and n = 2",
        "select * from (values (1, 'x'), (2, 'y')) x (b, c) where b = 1", "with q as (select b, count(*) as n from t group by b) select * from q where b = 1", "with q as materialized (select b, c from t) select * from q where b = 1", "with q as (select b, c from t) select * from q where b = 1 and c = 'x'", "with q as (select b from t) select x.b, y.b from q x, q y where x.b = 1 and y.b = 2",
        "select * from (with q as (select b from t) select b from q) x where b = 1", "select * from (with q as (select b from t) select b from q union all select b from q) x where b = 1", "with recursive q as (select 1 as n union all select n + 1 from q where n < 5) select * from q where n = 3", "select * from (select b, (select count(*) from u where m = b) as n from t) x where n = 1",
        "select n, n + 1 from (select (select max(m) from u where m < b) as n from t) x where n > 0", "select x.n, y.n from (select exists (select 1 from u where m = b) as n, a from t) x join (select b in (select m from u) as n, a from t) y using (a)",
    ],
    ROWS + [
        # any of equal values
        "select * from (select d, count(*) from t group by d) x where d::text = '1.00'",
    ],
    ROWS + ["select count(*) from (select distinct d from t) x where d::text like '1%'", "select * from (select b, nextval('s') as n from t where a < 4) x where b = 2"],
    ROWS + [
        # changes
        "update t set c = x.w from (select k, m, w from u where m < 5) x where x.k = t.a returning a, c, x.m", "update t set b = n from (select m, count(*) as n from u group by m) x where x.m = t.b and x.m = 1 returning *", "update t set c = 'q' from u left join (select a as i, 7 as n from t where c = 'x') x on x.i = k where k = t.a returning a, x.n, old.c, new.c",
        "delete from t using (select m from u where w = 'z') x where x.m = b returning a, x.m", "insert into t select a + 10, b, c from (select a, b, c from t where c = 'x') x where b > 0 returning a, b", "insert into t (a, b) select b + 20, n from (select b, count(*) as n from t group by b) x where b = 2 on conflict do nothing returning a",
        "with gone as (delete from t where a > 12 returning a, b) select * from (select a, b from gone) x where a = 14", "select * from t order by a", "select * from (select * from t where b = 1 for update) x where a = 1", "select x.a from (select a, b from t) x where x.b = 1 order by a for update", "select k, x.a from u left join (select a, b from t) x on x.b = m where k < 3 for update of u",
        # one of several values
        "prepare p(int[]) as select a, b from t where b = any($1)", "execute p('{1,2,null,1}')", "execute p('{}')", "execute p(null)", "execute p('{{0,7},{8,1}}')", "prepare q(int, int) as select a, b from t where b in ($1, $2, 99999)", "execute q(1, null)", "execute q(7, 7)", "select a from t where b = 1 or b = 7 or b is null",
        "select b, a from t where b in (7, 1, 2, 1) order by b desc, a desc limit 3", "select a from t where a in (3, 1, 3000000000) order by a", "select a from t where a = any('{3,1,3000000000}'::int8[]) order by a desc", "select a from t where c in ('x', 'z', 'x ') and b in (1, 0)", "select a from t where d in (1, 2.00)", "select a from t where b in (select m from u where k < 1)",
        "select a from t where b in (select null::int)", "select a from t where b = any(array(select m from u) || 7) order by b limit 3", "select a from t where b in (select m from u) for update", "select k, a from u left join t on b in (m, k)", "select k, a from u join t on b = any(array[m, k, null]) order by k, a", "select a from t where b in (select 1 / (k - 1) from u)", "select a from t where a > 100 and b in (select 1 / (k - 1) from u)",
        "update t set b = b + 1 where b in (1, 2) returning a, b", "update t set b = b - 1 where b in (select b from t where a < 4) returning a, b", "delete from t where b in (0, 7) and c = 'z' returning *", "select * from t order by a",
        # names and types of what comes out
        "select x.* from (select a as \"One\", c::varchar(3) as v, d::numeric(5, 2) from t) x where \"One\" = 1", "select v || '!' from (select c::char(3) as v, b from t) x where b = 1", "select * from (select c::char(3) as v, count(*) from t group by 1) x where v = 'x '", "select * from (select c collate \"C\" as v from t) x where v > 'x' order by v",
        "select n from (select null as n, b from t) x where b = 1", "select * from (select '5' as n, b from t) x where n = '5' and b = 1", "select x.b, count(*), sum(x.n) from (select b, a * 2 as n from t) x where n > 2 group by x.b having x.b > 0", "select distinct x.n from (select a % 2 as n from t) x order by n", "select n from (select a % 2 as n, a from t) x group by n, a order by a desc limit 2",
    ],
]


def pick(r, *all):
    return r.choice(all)


def value(r):
    return "null" if r.random() < 0.05 else str(r.randrange(8))


def on_table(r):
    c = pick(r, "a", "b", "b", "c", "d")
    if c == "c":
        return "c %s %s" % (pick(r, "=", "=", ">", "<>"), pick(r, "'x'", "'y'", "''"))
    return pick(r, "%s %s %s" % (c, pick(r, "=", "=", "<", ">=", "<>"), value(r)), "%s is null" % c, "%s is not null" % c, "%s between %s and %s" % (c, value(r), value(r)))


def where(r):
    return "" if r.random() < 0.4 else " where " + " and ".join(on_table(r) for _ in range(pick(r, 1, 1, 2)))


def around(r, x):
    op = pick(r, "=", "=", "=", "<", ">=", "<>")
    return pick(
        r, "%sb %s %s" % (x, op, value(r)), "%sb %s %s" % (x, op, value(r)), "%sb %s %s" % (x, op, value(r)), "%sc %s %s" % (x, pick(r, "=", ">"), pick(r, "'x'", "'y'", "null", "'X' collate \"C\"")), "%sb is %snull" % (x, pick(r, "", "not ")),
        "%sb between %s and %s" % (x, value(r), value(r)), "(%sb = %s or %sc = 'x')" % (x, value(r), x), "%sb in (1, %s, null)" % (x, value(r)), "(%sb, %sc) %s (%s, 'x')" % (x, x, op, value(r)), "%sb + 1 %s %s" % (x, op, value(r)),
        "%sb %s %s" % (x, op, pick(r, "(select max(m) from u)", "2.5", "3::int8", "2::float8")), "coalesce(%sb, 3) %s 3" % (x, op), "%sb is distinct from %s" % (x, value(r)), "%sb in (select m from u where k < %s)" % (x, value(r)), "%sb = any(array(select m from u))" % x, "%sb = any('{1,4,null,1}')" % x,
    )


def inner(r, depth):
    n = r.randrange(13 if depth == 0 else 17)
    if n == 0:
        return "select b + 1 as b, c from t" + where(r)
    if n == 1:
        return "select b, c, count(*) as n from t%s group by b, c%s" % (where(r), pick(r, "", " having count(*) > 1", " having b > 2"))
    if n == 2:
        return "select max(b) as b, c from t%s group by c" % where(r)
    if n == 3:
        return "select distinct b, c from t" + where(r)
    if n == 4:
        key = pick(r, "b", "c")
        return "select distinct on (%s) b, c, a from t%s order by %s, a" % (key, where(r), key)
    if n == 5:
        return "select b, c from t%s %s%s select m, w from u" % (where(r), pick(r, "union", "intersect", "except"), pick(r, "", " all"))
    if n == 6:
        return "select b, c, generate_series(1, 2) as n from t" + where(r)
    if n == 7:
        return "select b, w as c, k from t %s u on k = b%s" % (pick(r, "join", "left join", "right join", "full join"), where(r))
    if n == 8:
        return "select m as b, w as c from u where k > %s" % value(r)
    if n == 9:
        return "select b, 'x' as c, 5 as n from t" + where(r)
    if n == 10:
        return "select b, c from t%s order by a%s" % (where(r), pick(r, "", " limit 5"))
    if n == 11:
        return "select b, c, sum(a) from t group by " + pick(r, "rollup (b, c)", "grouping sets ((b), (b, c))", "b, rollup (c)")
    if n in (13, 14):
        return "select b, c from (%s) y where %s" % (inner(r, depth - 1), around(r, ""))
    if n in (15, 16):
        return "select y.b, z.c from (%s) y %s (%s) z on y.b = z.b" % (inner(r, depth - 1), pick(r, "join", "left join"), inner(r, depth - 1))
    return "select a, b, c from t" + where(r)


def line(r):
    x = inner(r, 2)
    one = around(r, "x.")
    more = pick(r, "", " and " + around(r, "x."))
    kind = pick(r, "join", "left join", "left join", "right join")
    n = r.randrange(16)
    if n < 4:
        return "select x.* from (%s) x where %s%s" % (x, one, more)
    if n == 4:
        return "select x.b, x.c, k from u %s (%s) x on x.b = m%s" % (kind, x, more)
    if n == 5:
        return "select x.b, x.c, k from (%s) x %s u on x.b = m%s where %s" % (x, kind, more, pick(r, one, "k > 3"))
    if n in (6, 7):
        return "select k, coalesce(x.b, -1), x.c, x.n from u %s (select b, c, %s as n from t%s) x on x.b = k%s where %s" % (kind, pick(r, "7", "coalesce(d, 7)", "b is null", "a + 1"), where(r), more, pick(r, "x.n is null", "x.n is not null", "k < 9", "coalesce(x.b, 0) < 9"))
    if n == 8:
        return "select x.b, count(*) from (%s) x where %s group by x.b" % (x, one)
    if n == 9:
        return "select k, (select count(*) from (%s) x where x.b = m%s) from u" % (x, more)
    if n == 10:
        return "select k, x.b, x.c from u, lateral (select b, c from t where %s) x where %s" % (pick(r, "b = m", "a = k", "b < k"), one)
    if n == 11:
        return "select k, x.b, x.c, x.n from u left join lateral (select b, c, 7 as n from t where %s) x on %s" % (pick(r, "b = m", "a = k", "b < k"), pick(r, "true", one))
    if n == 12:
        return "select k from u where %sexists (select 1 from (%s) x where x.b = m%s)" % (pick(r, "", "not "), x, more)
    if n == 13:
        return "select x.b, y.c from (%s) x %s (select a, b, c from t) y on x.b = y.b and y.a < 9%s" % (x, kind, more)
    if n == 14:
        return "update t set c = 'z', b = x.m from (select k, m from u where %s) x where a = x.k and x.m < 7 returning a, b, x.k" % pick(r, "m > 2", "w = 'x'", "true")
    return "delete from t using (%s) x where t.b = x.b and %s and t.a = %d returning t.a, t.b" % (x, one, r.randrange(20))


def script(r):
    out = ["create table t (a int primary key, b int, c text, d numeric)", "create table u (k int primary key, m int, w text)"]
    out.append("insert into t values " + ", ".join("(%d, %s, %s, %s)" % (i, value(r), pick(r, "'x'", "'y'", "'X'", "null"), pick(r, "1.0", "1.00", "2", "null")) for i in range(r.randrange(20))) if r.random() < 0.95 else "select 1")
    if out[-1].endswith("values "):
        out.pop()
    out.append("insert into u values " + ", ".join("(%d, %s, %s)" % (i, value(r), pick(r, "'x'", "'y'", "null")) for i in range(1 + r.randrange(9))))
    out += [x for x in ["create index on t (b)", "create index on t (c, b)", "create index on u (m)", "create index on t ((b + 1))", "create index on t (b desc) where c = 'x'"] if r.random() < 0.6]
    return out + [line(r) for _ in range(12)]
