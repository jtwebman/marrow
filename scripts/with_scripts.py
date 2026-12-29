"""Scripts about WITH for sql_diff.py. What a WITH names is one more table for the makers of random queries."""

import ask_scripts
import group_scripts
import join_scripts
from join_scripts import LOOK_ALIKE, Made, column, conditions, query, set_query, sources
from sub_scripts import ROWS

TREE = ["create table tree (id int primary key, up int, name text)", "insert into tree values (1, null, 'root'), (2, 1, 'b'), (3, 1, 'a'), (4, 2, 'c'), (5, 4, 'd'), (6, 3, 'e')", "create table edge (a int, b int, primary key (a, b))", "insert into edge values (1, 2), (2, 3), (3, 1), (3, 4), (5, 6)"]

CHOSEN = [
    ROWS + [
        # read from inside others only
        "with a as materialized (select id from t), b as (with c as (select id from a) select id from c) select id from b order by id", "with a as materialized (select id from t), b as materialized (with c as materialized (select id from a), d as (select id from c) select id from d) select id from b order by id",
        "with a as (values (1), (2)), b as materialized (with recursive c (n, m) as (select 1, column1 from a union all select n + 1, m from c where n < 2) select n, m from c) select * from b x join b y on x.m = y.m and x.n = y.n order by 1, 2", "with a as materialized (select id from t), b as (with a as materialized (select id + 1 as id from a) select id from a) select id from b order by id",
        "with a as materialized (select id from t) select (with b as materialized (select id from a) select count(*) from b)", "with a as materialized (select 1 / 0 as n), b as (with c as (select n from a) select n from c) select 1",
        # names
        "with q as (select id from t) select * from q order by id", "with q (n) as (select id, b from t) select n, b from q order by n", "with q (n, m, o) as (select id, b from t) select 1", "with q as (select 1), q as (select 2) select 1", "with t as (select 9 as id) select id from t", "with t as (select id + 1 as id from t) select id from t order by id", "with t as (select 9 as id) select id from public.t order by id", "with q as (select 1 as n) select * from public.q", "with q as (select 1 as n) select q.n, x.n from q, q x", "with q as (select 1 as n) select * from q, q", "with q as (select 1 as n) select * from q x (m)", "with q as (select 1 as n) select * from q x (m, o)", "with q as (select 1 as n) select x.n from q", "with q as (select 1 as a, 2 as a) select * from q", "with q as (select 1 as a, 2 as a) select a from q",
        "with a as (select * from b), b as (select 1 as n) select * from a", "with recursive a as (select * from b), b as (select 1 as n) select * from a", "with recursive a as (select * from b), b as (select * from a) select * from a", "with a as (select 1 as n), b as (select n + 1 as n from a) select * from a, b", "with q as (select 1 as n) select (with q as (select 2 as n) select n from q), n from q", "with q as (select 1 as n) select * from (with r as (select n + 1 as m from q) select * from r) x, q", "with q as (select 1 as n) (with q as (select 2 as n) select * from q)", "with q as (select 1) with r as (select 2) select 1", "with q as (select 1 as n), r as (with q as (select 2 as n) select * from q) select q.n, r.n from q, r", "with q as (select nope from t) select 1", "with q as (select * from nope) select 1", "with q as (select 1 / 0 as n) select 1", "with q as (select 1 / 0 as n) select * from q", "select * from t where id in (with q as (select x from u) select x from q) order by id", "with q as (select 'x') select * from q", "with q as (select null as n) select n || 'a' from q", "with q as (select from t) select count(*) from q", "with q as (values (1, 'a'), (2, 'b')) select * from q order by column1", "with q (n) as (values (1), (2)) select sum(n) from q", "with q as (select 1 as n) values (2)", "with q as (select 1 as n) values ((select n from q))", "with q as (select 1 as n) table q", "with q as (select 1 as n) select n from q union all select n + 1 from q order by 1", "(with q as (select 1 as n) select n from q) union all select 5 order by 1", "with q as (select 1 as n) (select n from q) order by n", "with q as (select z from u) select z from q order by z", "with q as (select z collate \"und-x-icu\" from u) select z from q order by z",
        # read once, often, or never
        "with q as materialized (select id from t) select * from q order by id", "with q as not materialized (select id from t) select x.id, y.id from q x, q y order by 1, 2", "with q as (select id from t) select x.id, y.id from q x join q y on x.id = y.id + 1 order by 1", "with q as (select id, a from t) select * from q where a = (select max(a) from q) order by id", "with q as (select id, a from t) select id, (select count(*) from q y where y.a = q.a) from q order by id", "with q as (select id, a from t) select t.id, exists (select 1 from q where q.a = t.id) from t order by 1", "with q as (select id from t) select t.id, l.m from t, lateral (select max(q.id) as m from q where q.id < t.id) l order by 1", "with a as (select id from t), b as (select id from a), c as (select id from a) select count(*) from b, c", "with a as (select id from t where id > 1), b as (select count(*) as n from a) select a.id, b.n from a, b order by 1", "with q as materialized (select id, 1 / (id - 1) as bad from t) select id from q", "with q as not materialized (select id, 1 / (id - 1) as bad from t) select id from q order by id", "select id, (with q as (select t.id + 1 as n) select x.n + y.n from q x, q y) from t order by id", "select id, (with q as materialized (select x from u where u.x = t.id) select count(*) from q) from t order by id", "select id, (with q as (select x from u where u.x = t.id) select count(*) from q x, q y) from t order by id", "select t.id, l.* from t, lateral (with q as (select t.id as n union all select t.a) select max(x.n), count(y.n) from q x, q y) l order by 1", "with q as (select id from t order by id limit 2) select * from q x, q y order by 1, 2", "with q as (select a, count(*) as n from t group by a) select x.a, x.n, y.n from q x left join q y on x.a = y.a order by 1", "with q as (select distinct a from t) select count(*) from q x, q y", "with q as (select id from t union select x from u) select x.id from q x join q y using (id) order by 1", "with q as (select sum(id) as s from t) select id, s from t, q order by id", "with q as (select id from t) select (select min(id) from q), (select max(id) from q)",
        # INSERT
        "with q as (select 200 as n) insert into t (id) select n from q returning id", "insert into t (id) with q as (select 201 as n) select n from q returning id", "with q as (select 202 as n) insert into t (id) with r as (select n + 1 as n from q) select n from q union all select n from r returning id", "with q as (select 210 as n) insert into t (id) values ((select n from q)), ((select n + 1 from q)) returning id", "with q as (select 1) insert into t default values", "with t as (select 220 as id) insert into t (id) select id from t returning id", "with q as (select 230 as n) insert into t (id) select n from q returning (select n from q)", "with recursive q (n) as (select 240 union all select n + 1 from q where n < 243) insert into t (id) select n from q", "with q as (select nope) insert into t (id) values (250)", "select id from t where id > 100 order by id",
    ],
    ROWS + ["create sequence s"] + [
        # A sequence counts as often as rows are asked for.
        "with q as (select nextval('s') as n from t) select 1", "with q as (select nextval('s') as n from t) select n from q", "with q as (select nextval('s') as n from t) select x.n, y.n from q x, q y order by 1, 2", "with q as (select nextval('s') as n from t) select n from q limit 1", "with q as (select nextval('s') as n from t) select count(*) from q", "with q as materialized (select nextval('s') as n from t) select n from q limit 1", "with q as not materialized (select nextval('s') as n from t) select count(x.n = y.n) from q x, q y",
        "with q as (select nextval('s') as n) select n, n from q, t", "with q as (select nextval('s') as n) select (select n from q), (select n from q)", "with q as (select nextval('s') as n from t), p as (select n from q limit 2) select n from p", "with recursive r (n, m) as (select 1, nextval('s') union all select n + 1, nextval('s') from r where n < 4) select n, m from r", "with recursive r (n, m) as (select 1, nextval('s') union all select n + 1, nextval('s') from r) select n, m from r limit 2", "with q as (select nextval('s') as n) insert into t (id) select n + 1000 from q returning id - 1000", "select nextval('s')",
    ],
    TREE + [
        # recursion
        "with recursive r (n) as (values (1) union all select n + 1 from r where n < 5) select * from r", "with recursive r (n) as (select 1 union all select n + 1 from r) select * from r limit 5", "with recursive r (n) as (select 1 union all select n + 1 from r) select * from r offset 3 limit 2", "with recursive r (n) as (select 1 union select (n + 1) % 3 from r) select * from r order by n", "with recursive r (n) as (select null::int union select null::int from r) select * from r", "with recursive r as (select 1 as n union all select n * 2 from r where n < 100) select sum(n), count(*) from r", "with recursive r as (select id, name, 0 as depth from tree where up is null union all select t.id, t.name, depth + 1 from tree t join r on t.up = r.id) select * from r order by id", "with recursive r as (select id, name as path from tree where up is null union all select t.id, r.path || '/' || t.name from r, tree t where t.up = r.id) select path from r order by path", "with recursive r as (select id, up from tree where id = 5 union all select t.id, t.up from tree t, r where t.id = r.up) select id from r order by id", "with recursive r as (select 1 as n union select b from edge, r where a = n) select * from r order by n", "with recursive r as (select 1 as n union select b from r left join edge on a = n) select * from r order by n", "with recursive r as (select a, b from edge union select r.a, e.b from r join edge e on e.a = r.b) select * from r order by 1, 2",
        "with recursive r (n) as (select 1 union all select n + 1 from r where n < 4) select x.n, y.n from r x join r y on x.n = y.n - 1 order by 1", "with recursive r (n) as (select 1 union all select n + 1 from r where n < 4) select n, (select count(*) from r y where y.n > r.n) from r order by n", "with recursive a (n) as (select 1 union all select n + 1 from a where n < 3), b (n) as (select n from a union all select n + 10 from b where n < 20) select n, count(*) from b group by n order by n", "with recursive a (n) as (select 1 union all select n + 1 from a where n < 3), b (n) as (select 1 union all select b.n + a.n from a, b where b.n < 4) select n, count(*) from b group by n order by n", "with recursive r (n) as (select 1 union all select n + 1 from r where n < (select max(id) from tree)) select count(*) from r", "with recursive r (n) as (select 1 union all select n + 1 from r where exists (select 1 from tree where id = n)) select max(n) from r", "with recursive r (n) as (select 1 union all select n + 1 from (select n from r where n < 5) q) select max(n) from r", "with recursive r (n) as (select 1 union all select l.m from r, lateral (select n + 1 as m) l where n < 5) select max(n) from r", "with recursive r (n) as (select 1 union all (select n + 1 from r where n < 5 order by 1 limit 1)) select max(n) from r", "with recursive r (n) as (select 1 union all select distinct n + 1 from r where n < 5) select max(n) from r", "with recursive r (n) as (select 1 union all (with x as (select n from r) select n + 1 from x where n < 5)) select max(n) from r", "with recursive r (n) as (select 1 union all (with x as (select n from r) select x.n + 1 from x, x y where x.n < 5)) select max(n) from r", "with recursive r (n) as (select 1 union all select * from (values (2), (3)) v (m) where m = 0 and exists (select 1 from r)) select * from r",
        "with recursive r (n) as ((select 1 union all select 2) union all select n + 2 from r where n < 6) select * from r order by n", "with recursive r (n) as (select 1 union all select 2 union all select n + 2 from r where n < 6) select * from r order by n", "with recursive r (n, s) as (select 1, 'a' union all select n + 1, s || 'b' from r where n < 3) select * from r", "with recursive r (n, s) as (select 1, 'a'::varchar(5) union all select n + 1, s || 'b' from r where n < 3) select * from r", "with recursive r (n) as (select 1 union all select n + 1.0 from r where n < 3) select * from r", "with recursive r (n) as (select 1.0 union all select n + 1 from r where n < 3) select * from r", "with recursive r (n) as (select 1::bigint union all select 2 from r where n < 2) select * from r", "with recursive r (s) as (select 'a' collate \"C\" union all select s || 'b' from r where length(s) < 3) select * from r", "with recursive r (s) as (select 'a' union all select s collate \"C\" || 'b' from r where length(s) < 3) select * from r",
        "with recursive r as (select 1 union all select 2) select * from r", "with recursive r as (select 1 as n) select * from r", "with recursive r as (select * from r) select * from r", "with recursive r (n) as (select n from r union all select 1) select * from r", "with recursive r (n) as (select 1 union all select 1 from r, r x) select * from r", "with recursive r (n) as (select 1 union all select 2 from tree where id in (select n from r)) select * from r", "with recursive r (n) as (select 1 union all select 2 from tree left join r on id = n) select * from r", "with recursive r (n) as (select 1 union all select 2 from r right join tree on id = n) select * from r", "with recursive r (n) as (select 1 union all select 2 from r full join tree on id = n) select * from r", "with recursive r (n) as (select 1 intersect select n from r) select * from r", "with recursive r (n) as (select 1 union all (select 5 except select n from r)) select * from r", "with recursive r (n) as (select 1 union all (select 5 intersect select n from r)) select * from r", "with recursive r (n) as (select 1 union all select sum(n) from r) select * from r", "with recursive r (n) as (select 1 union all select max(n) + 1 from r where n < 3) select * from r", "with recursive r (n) as (select 1 union all select n + 1 from r order by 1) select * from r", "with recursive r (n) as (select 1 union all select n + 1 from r limit 3) select * from r", "with recursive r (n) as (select 1 union all select n + 1 from r offset 3) select * from r", "with recursive r (n) as (select 1, 2 union all select n from r) select * from r", "with recursive r (n) as (select 1 union all select r.n / 0 from r) select * from r", "with recursive r (n) as (select 1 union all select 10 / (n - 3) from r) select * from r limit 1", "with recursive r (n) as (select 1 union select n from r) select * from r", "with recursive r (n) as (with recursive x (m) as (select 1 union all select m + 1 from x where m < 3) select m from x union all select n + 10 from r where n < 20) select n from r order by n",
        "select v.n, (with recursive r (m) as (select v.n union all select m - 1 from r where m > 1) select sum(m) from r) from (values (1), (3), (10)) v (n) order by 1", "select v.n, l.* from (values (1), (3)) v (n), lateral (with recursive r (m) as (select v.n union all select m - 1 from r where m > 1) select * from r) l order by 1, 2", "with recursive r (n) as (select 1 union all select n + 1 from r where n < 3) select r.n, x.n from r left join r x on x.n = r.n + 1 order by 1",
    ],
]


class Named:
    """A query of a WITH, as a table for the other makers."""

    def __init__(self, name, columns):
        self.name, self.columns, self.key = name, columns, []


def rounds(r, tables):
    """A query that reads itself, for a few rounds, and its columns. The first one counts them."""
    used = ["r"]
    item, parts = sources(r, tables, r.choice([1, 1, 2]), used, 2)
    some = [column(r, item) for _ in range(r.choice([0, 1, 1, 2]))]
    types = [t for _, t in some]
    names = ["n"] + r.sample("abcdef", len(some))
    first = "select %s from %s%s" % (", ".join(["1"] + ["%s::%s" % c for c in some]), item.text, conditions(r, item, parts))
    own = [("r." + n, t) for n, t in zip(names[1:], types)]
    text, seen = "r", own
    if r.random() < 0.6:
        other, parts = sources(r, tables, 1, used, 2)
        seen = own + [column(r, other, 0) for _ in range(4)]
        on = join_scripts.pair(r, join_scripts.Item("", {"r": list(zip(names, ["int"] + types))}, []), other)
        text = r.choice(["r join %s on %s", "%s join r on %s"]) % (other.text, "%s = %s" % on[:2] if on else "true")
    values = [r.choice([x for x, u in seen if u == t]) for t in types]
    if r.random() < 0.2:
        text = text.replace("r ", "(select * from r) r ", 1) if text.startswith("r ") else text
    again = "select %s from %s where r.n < %d" % (", ".join(["r.n + 1"] + ["%s::%s" % c for c in zip(values, types)]), text, r.choice([1, 2, 2, 3]))
    op = "union all" if any(t in LOOK_ALIKE or t == "xid" for t in types) or r.random() < 0.4 else "union"
    return "%s %s %s" % (first, op, again), list(zip(names, ["int"] + types))


def with_query(r, tables, depth, end=None):
    """A query with a WITH, and its columns, if `end` doesn't make it."""
    recursive = r.random() < 0.45
    parts = []
    seen = list(tables)
    for i in range(r.choice([1, 1, 2, 2, 3])):
        name = "c%d%d" % (depth, i) if r.random() < 0.95 else r.choice(tables).name
        if recursive and name[0] == "c" and r.random() < 0.6:
            text, columns = rounds(r, seen)
            text = text.replace("from r ", "from %s r " % name).replace("join r ", "join %s r " % name)
        else:
            text, columns = with_query(r, seen, depth + 1) if depth < 2 and r.random() < 0.1 else query(r, seen, depth + 1)
        shown = name
        if text.startswith("select 1, ") or text.startswith("select 1 "):
            shown += " (%s)" % ", ".join(n for n, _ in columns)
        elif len(set(n for n, _ in columns)) < len(columns) or r.random() < 0.2:
            columns = [(n, t) for n, (_, t) in zip(r.sample("abcdefgh", len(columns)), columns)]
            shown += " (%s)" % ", ".join(n for n, _ in columns)
        parts.append("%s as %s(%s)" % (shown, r.choice(["", "", "", "materialized ", "not materialized "]), text))
        new = Named(name, columns)
        # A new one hides what had its name.
        seen = [t for t in seen if t.name != name] + [new] * 3
    head = "with %s%s " % ("recursive " if recursive else "", ", ".join(parts))
    if end:
        return head + end(seen), []
    text, columns = query(r, seen, depth + 1)
    return head + text, columns


def script(r):
    tables = [Made(r, n) for n in "tuv"[: r.randint(1, 3)]]
    out = [t.create for t in tables]
    for t in tables:
        out += t.rows(r)
    for _ in range(r.randint(8, 14)):

        def end(seen):
            k = r.random()
            if k < 0.35:
                return join_scripts.select(r, seen)
            if k < 0.65:
                return ask_scripts.select(r, seen)
            if k < 0.75:
                return set_query(r, seen, 0)[0]
            if k < 0.9:
                item, parts = sources(r, seen, 2)
                return group_scripts.grouped(r, seen, item, parts)
            return query(r, seen, 0)[0]

        out.append(with_query(r, tables, 0, end)[0])
    return out
