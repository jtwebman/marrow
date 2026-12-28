"""Scripts with INSERT .. ON CONFLICT for sql_diff.py: some chosen ones, and random ones, also with clients that wait for each other."""

import re

import foreign_scripts
from foreign_scripts import SEE, kid

T = "create table t (a int primary key, b int unique, c text, d int default 7)"
ROWS = "insert into t values (1, 10, 'x'), (2, 20, 'y'), (3, null, 'z')"
ALL = "select * from t order by a"
RR = "begin isolation level repeatable read"
UP = "do update set c = excluded.c"


def on(*statements, first=T, rows=ROWS):
    return [first, rows, *statements, ALL]


CHOSEN = [
    on("insert into t values (1, 11, 'n') on conflict do nothing", "insert into t values (4, 10, 'n') on conflict do nothing", "insert into t values (4, 40, 'n') on conflict do nothing", "insert into t values (1, 1), (5, 50), (5, 51), (6, 50), (7, null), (8, null) on conflict do nothing returning *",
       "insert into t values (1, 99) on conflict (a) do nothing", "insert into t values (9, 10) on conflict (a) do nothing", "insert into t values (1, 10) on conflict (b) do nothing", "insert into t values (2, 10) on conflict (b) do nothing", "insert into t values (1, 20) on conflict (a) do nothing returning a"),
    on("insert into t values (1, 11, 'n') on conflict (a) do update set b = excluded.b, c = t.c || excluded.c returning *", "insert into t values (1, 12, 'm') on conflict (a) do update set b = excluded.b returning old.*, new.*, a", "insert into t values (4, 40, 'm') on conflict (a) do update set b = excluded.b returning old.*, new.*, a, t.c",
       "insert into t as x values (1, 13, 'm') on conflict (a) do update set b = x.b + excluded.b where x.b < 100 returning x.*", "insert into t as x values (1, 13, 'm') on conflict (a) do update set b = t.b", "insert into t values (1, 13, 'm') on conflict (a) do update set b = 20", "insert into t values (9, 20, 'm') on conflict (a) do update set c = 'q'", "insert into t values (1, 20, 'm') on conflict (b) do update set c = 'q', d = d",
       "insert into t values (1, 20, 'm') on conflict (b) do update set c = 'q', d = t.d + excluded.d returning *", "insert into t values (1, 13, 'm') on conflict (a) do update set b = default, c = default, d = default returning *", "insert into t values (1, 13, 'm') on conflict (a) do update set (b, c) = (excluded.d, excluded.a || 'w') returning *", "insert into t values (1, 13, 'm') on conflict (a) do update set (b, c) = row(1, default) returning *"),
    # moves to another key, and rows that come up again
    on("insert into t values (1, 10) on conflict (a) do update set a = 100 + excluded.a returning *", "insert into t values (1, 11), (1, 12) on conflict (a) do update set b = excluded.b", "insert into t values (2, 11), (2, 12) on conflict (a) do update set b = excluded.b", "insert into t values (2, 11), (2, 12) on conflict (a) do update set b = excluded.b where false returning *",
       "insert into t values (2, 11), (2, 12) on conflict (a) do update set a = excluded.a + 50 returning *", "insert into t values (52, 1), (53, 1) on conflict (a) do update set a = 53", "insert into t values (3, 30), (3, 31), (30, 30) on conflict do nothing returning *", "insert into t values (60, 60), (60, 61) on conflict (a) do update set c = 'q'", "insert into t values (2, 1), (3, 2), (2, 3) on conflict (a) do update set d = 0"),
    # in one transaction each statement can change them once more
    on("begin", "insert into t values (1, 11), (5, 50) on conflict (a) do update set d = t.d + 1 returning *", "insert into t values (1, 11), (5, 50) on conflict (a) do update set d = t.d + 1 returning *", "savepoint s", "insert into t values (1, 11), (5, 50) on conflict (a) do update set d = t.d + 1 returning *", "insert into t values (5, 11), (5, 50) on conflict (a) do update set d = t.d + 1", "rollback to s", "insert into t values (1, 11), (5, 50) on conflict (a) do update set d = t.d + 1 returning *",
       "update t set d = 0 where a = 1", "insert into t values (1, 11) on conflict (a) do update set d = t.d + 1 returning *", "delete from t where a = 1", "insert into t values (1, 11), (1, 12) on conflict (a) do nothing returning *", "delete from t where a = 5", "insert into t values (5, 55) on conflict (a) do update set d = -1 returning old.a, new.*", "insert into t values (5, 55) on conflict (a) do update set d = -1 returning old.a, new.*", "commit"),
    # which index it's about
    on("insert into t values (1, 1) on conflict (c) do nothing", "insert into t values (1, 1) on conflict (a, b) do nothing", "insert into t values (1, 1) on conflict (nope) do nothing", "insert into t values (1, 1) on conflict (a, a) do nothing", "insert into t values (1, 1) on conflict ((a)) do nothing", "insert into t values (1, 1) on conflict (t.a) do nothing", "insert into t values (1, 1) on conflict ((t.a)) do nothing", "insert into t values (1, 1) on conflict (excluded.a) do nothing",
       "insert into t values (1, 1) on conflict (a desc) do nothing", "insert into t values (1, 1) on conflict (a nulls first) do nothing", "insert into t values (1, 1) on conflict (a collate \"C\") do nothing", "insert into t values (1, 1) on conflict (a int4_ops) do nothing", "insert into t values (1, 1) on conflict (a int8_ops) do nothing", "insert into t values (1, 1) on conflict (a nope_ops) do nothing", "insert into t values (1, 1) on conflict (a) where b > 3 do nothing", "insert into t values (1, 1) on conflict (a) where nope > 3 do nothing", "insert into t values (1, 1) on conflict (a) where b do nothing",
       "insert into t values (1, 1) on conflict ((a + 0)) do nothing", "insert into t values (1, 1) on conflict ((1)) do nothing", "insert into t values (1, 1) on conflict (sum(a)) do nothing", "insert into t values (1, 1) on conflict on constraint t_pkey do nothing", "insert into t values (1, 10) on conflict on constraint t_b_key do update set c = 'by b' returning *", "insert into t values (1, 1) on conflict on constraint nope do nothing", "insert into t values (1, 1) on conflict do update set c = 'q'", "insert into t values (7, 10) on conflict on constraint t_pkey do nothing"),
    ["create table t (a int primary key, b int not null, c text, constraint k check (b > 0))", "create unique index i on t (c)", "insert into t values (1, 1, 'x')", "insert into t values (1, 1) on conflict on constraint k do nothing", "insert into t values (1, 1) on conflict on constraint t_b_not_null do nothing", "insert into t values (1, 1) on conflict on constraint i do nothing",
     "insert into t values (1, 0) on conflict (a) do nothing", "insert into t values (1, null) on conflict (a) do nothing", "insert into t values (1, 5) on conflict (a) do update set b = 0", "insert into t values (1, 5) on conflict (a) do update set b = null", "insert into t values (1, 5) on conflict (a) do update set b = excluded.b returning b", "insert into t values (2, 5, 'x') on conflict (c) do update set b = excluded.b + 1 returning *", ALL],
    ["create table t (a int, b text, c int, d int)", "create unique index i on t (lower(b))", "create unique index j on t (a) where c > 5", "create unique index k on t (a, (c + d)) where d is not null", "insert into t values (1, 'Aa', 9, 1), (2, 'Bb', 3, null), (2, 'Cc', 3, null)",
     "insert into t values (1, 'aA') on conflict (lower(b)) do update set d = 5, b = excluded.b returning *", "insert into t values (1, 'aA') on conflict ((lower(b))) do nothing", "insert into t values (1, 'aA') on conflict (lower(t.b)) do nothing", "insert into t values (1, 'aA') on conflict (b) do nothing", "insert into t values (1, 'aA') on conflict (upper(b)) do nothing", "insert into t values (1, 'q', 8) on conflict (a) do nothing",
     "insert into t values (1, 'q', 8) on conflict (a) where c > 5 do update set b = excluded.b returning *", "insert into t values (1, 'q', 8) on conflict (a) where c > 7 do nothing", "insert into t values (1, 'q', 8) on conflict (a) where c > 4 do nothing", "insert into t values (1, 'r', 2) on conflict (a) where c > 5 do nothing returning *", "insert into t values (1, 's', 2) on conflict (a) where c = 7 do nothing returning *",
     "insert into t values (1, 'v', 4, 6) on conflict (a, (c + d)) where d is not null do update set b = 'w' returning *", "insert into t values (1, 'v', 4, 6) on conflict ((c + d), a) where d = 3 do update set b = 'w' returning *", "insert into t values (1, 'v2', 4, 6) on conflict ((d + c), a) where d = 3 do nothing", "insert into t values (1, 'v3', 4, 6) on conflict ((c + d)) where d = 3 do nothing", "insert into t values (1, 'v4', 4, 6) on conflict do nothing", "select * from t order by b"],
    # names
    on("insert into t values (1, 1) on conflict (a) do update set c = b", "insert into t values (1, 1) on conflict (a) do update set c = c", "insert into t values (1, 1) on conflict (a) do update set nope = 1", "insert into t values (1, 1) on conflict (a) do update set t.c = 1", "insert into t values (1, 1) on conflict (a) do update set excluded.c = 1", "insert into t values (1, 1) on conflict (a) do update set c = excluded.nope", "insert into t values (1, 1) on conflict (a) do update set c = nope.c",
       "insert into t values (1, 1) on conflict (a) do update set c = 'x', c = 'y'", "insert into t values (1, 1) on conflict (a) do update set c = 'x' where d > 1", "insert into t values (1, 1) on conflict (a) do update set c = 'x' where t.d", "insert into t values (1, 1) on conflict (a) do update set c = 'x' returning excluded.a", "insert into t as excluded values (1, 1) on conflict (a) do update set c = 'x'", "insert into t as excluded values (1, 1) on conflict (a) do nothing", "insert into t values (1, 1) on conflict (a) do update set c = count(t.a)",
       "insert into t values (1, 1) on conflict (a) do update set b = 'x'", "insert into t values (1, 1) on conflict (a) do update set b = 1.5 returning b", "insert into t values (1, 1) on conflict (a) do update set b = excluded.c", "insert into t select 1, 1 from t x where x.a = 1 on conflict (a) do update set b = x.b", "insert into t values (1, 1) on conflict (a) do update set (b, c) = (1)", "insert into t values (1, 1) on conflict (a) do update set (b, c) = (1, 2, 3)", "insert into t values (1, 1) on conflict (a) do update set c = 1 / (t.a - 1)", "insert into t values (1, 1) on conflict (a) do update set c = 'x' where 1 / (t.a - 1) > 0"),
    # from queries, of its own table too
    on("insert into t select a, b, c || c from t on conflict (a) do update set c = excluded.c returning *", "insert into t select a + 1, b + 100 from t on conflict (a) do update set b = excluded.b returning a, b", "insert into t select a % 2, a from t on conflict (a) do update set b = 0", "insert into t select a % 2, a from t order by a desc on conflict do nothing returning *", "with x as (select 5 as n) insert into t select n, n from x on conflict (a) do nothing returning *", "with x as (select 5 as n) insert into t select n, n from x on conflict (a) do update set d = excluded.a returning *",
       "insert into t select a, max(b) from t group by a having a > 1 on conflict (a) do update set b = t.b + excluded.b where t.a > 2 returning *", "insert into t select 9, 9 union all select 9, 10 on conflict do nothing", "insert into t select x.a, y.b from t x left join t y on x.a = y.a + 1 on conflict (a) do update set b = coalesce(excluded.b, 0) - x.a", "insert into t select x.a, y.b - 1000 from t x left join t y on x.a = y.a + 1 on conflict (a) do update set b = coalesce(excluded.b, 0) - t.a returning *"),
    # sequences, identity and generated columns
    ["create table t (i int generated always as identity, a int unique, g int generated always as (a * 10) stored, b int default 3, s serial)", "insert into t (a) values (1), (2) returning *", "insert into t (a) values (1), (3) on conflict (a) do nothing returning *", "insert into t (a) values (1), (4) on conflict (a) do update set b = excluded.g + excluded.i returning *", "insert into t (a) values (1) on conflict (a) do update set a = 8 returning *", "insert into t (a) values (8) on conflict (a) do update set g = 8",
     "insert into t (a) values (8) on conflict (a) do update set i = 8", "insert into t (a) values (8) on conflict (a) do update set i = default, g = default, s = default returning *", "insert into t (i, a) values (5, 8) on conflict (a) do nothing", "insert into t (i, a) overriding system value values (5, 8) on conflict (a) do update set b = excluded.i returning *", "insert into t default values on conflict do nothing returning *", "insert into t default values on conflict (a) do update set b = 1 returning *", "select * from t order by s"],
    ["create table t (a int unique nulls not distinct, b int default 1)", "insert into t values (null, 1)", "insert into t values (null, 2) on conflict (a) do update set b = t.b + excluded.b returning *", "insert into t default values on conflict (a) do update set b = t.b + excluded.b returning *", "insert into t default values on conflict do nothing returning *", "select * from t"],
    # big values, on both sides
    ["create table t (a int primary key, b text, c text unique)", "insert into t values (1, repeat('0123456789abcdef', 2000), 'x')", "insert into t values (1, repeat('fedcba9876543210', 3000), 'y') on conflict (a) do update set b = excluded.b || t.b returning length(b), left(b, 20), c", "insert into t values (1, repeat('q', 30000), 'z') on conflict do nothing", "insert into t values (2, repeat('q', 30000), 'x') on conflict (c) do update set c = 'w' where length(excluded.b) > length(t.b) returning a",
     "insert into t values (2, repeat('q', 90000), 'x') on conflict (c) do update set c = 'w', a = 3 where length(excluded.b) > length(t.b) returning a, length(b)", "insert into t values (2, repeat('q', 90000), 'w') on conflict (a) do update set c = 'v'", "select a, length(b), c from t order by a"],
    # a null is never in the way, though the same row may be there
    ["create table t (a int primary key, b int unique, c text)", "insert into t values (4, null, 'x')", "insert into t values (4, null, 'y') on conflict (b) do update set c = 'z'", "insert into t values (4, null, 'y') on conflict (b) do nothing", "insert into t values (4, null, 'y') on conflict (a) do update set c = 'z' returning *", "insert into t values (4, null, 'y') on conflict do nothing", ALL],
    # functions that give rows
    ["create table t (a int primary key, b text default 'd', c int unique)", "insert into t values (generate_series(1, 3), 'x')", "insert into t values (generate_series(2, 5), 'y') on conflict (a) do update set b = t.b || excluded.b returning *", "insert into t values (generate_series(4, 7), default, 9) on conflict do nothing returning *", "insert into t values (unnest(array[1, 1]), 'z') on conflict (a) do update set b = excluded.b", "insert into t select g, 'g' from generate_series(5, 9) g on conflict (a) do update set b = excluded.b || t.a where t.a > 6 returning old.b, new.b", "insert into t values (1) on conflict (a) do update set a = generate_series(1, 2)", "insert into t values (1) on conflict (a) do update set b = 'q' where generate_series(1, 2) > 1", ALL],
    # nothing but one index can be what it's about, and others still count
    on("insert into t values (1, 20, 'q') on conflict (a) do update set b = excluded.b", "insert into t values (1, 20, 'q') on conflict (a) do update set c = excluded.c returning *", "insert into t values (5, 20, 'q') on conflict (a) do update set c = excluded.c returning *", "insert into t values (1, 20, 'q') on conflict do nothing returning *", "insert into t values (1, 20, 'q') on conflict (b) do update set a = 1", "insert into t values (1, 20, 'q') on conflict (b) do update set a = 5, b = 1 returning *"),
    ["create table t (a int, b text collate \"C\", unique (b, a))", "create unique index i on t (a, b text_pattern_ops)", "insert into t values (1, 'x') on conflict (a, b) do nothing", "insert into t values (1, 'x') on conflict (b, a) do nothing", "insert into t values (1, 'x') on conflict (a, b collate \"C\") do nothing", "insert into t values (1, 'x') on conflict (a, b collate \"POSIX\") do nothing", "insert into t values (1, 'x') on conflict (a, b collate \"nope\") do nothing", "insert into t values (1, 'x') on conflict (a, b text_ops) do nothing",
     "insert into t values (1, 'x') on conflict (a, b text_pattern_ops) do nothing", "insert into t values (1, 'x') on conflict (a, b collate \"C\" text_pattern_ops) do update set a = 2 returning *", "select * from t"],
]


def waits(change, *others, end="commit", first=T, more=()):
    """Client 1 waits for a transaction of client 2 that does the others."""
    return [first, ROWS, *more, "@2 begin"] + ["@2 " + x for x in others] + [change, "@2 " + end, "commit", ALL]


NEW = "insert into t values (5, 50, 'new') on conflict %s returning *"
OLD = "insert into t values (1, 11, 'new') on conflict %s returning old.*, new.*"
BUMP = "(a) do update set d = t.d + 1, c = t.c || excluded.c"

CROWDS = [waits(change % clause, *others, end=end) for clause in ["do nothing", "(a) do nothing", BUMP] for end in ["commit", "rollback"] for change, others in [
    (NEW, ["insert into t values (5, 51, 'theirs')"]),
    (NEW, ["insert into t values (5, 51, 'theirs')", "delete from t where a = 5"]),
    (NEW, ["update t set a = 5 where a = 1"]),
    (OLD, ["delete from t where a = 1"]),
    (OLD, ["delete from t where a = 1", "insert into t values (1, 11, 'theirs')"]),
    (OLD, ["update t set a = 5 where a = 1"]),
    (OLD, ["update t set a = 5 where a = 1", "update t set a = 1 where a = 2"]),
]] + [waits(OLD % clause, *others, end=end) for clause in [BUMP, "(a) do update set c = 'q' where t.d < 9", "(a) do update set a = 9, b = 90"] for end in ["commit", "rollback"] for others in [
    ["update t set d = d + 1 where a = 1"], ["update t set d = 9, c = 'theirs' where a = 1"], ["update t set b = 77 where a = 1", "update t set d = 3 where a = 1"],
]] + [waits("insert into t values (8, 10, 'new') on conflict (b) do update set d = t.d + 1, c = t.c || excluded.a returning *", *others, end=end) for end in ["commit", "rollback"] for others in [
    ["update t set b = 11 where a = 1"], ["update t set d = 9 where a = 1"], ["delete from t where a = 1"], ["update t set a = 9 where a = 1"], ["update t set b = 11 where a = 1", "update t set b = 10 where a = 2"], ["delete from t where a = 1", "insert into t values (1, 20000)", "insert into t values (6, 10)"],
]] + [
    # both add the same ones, in turn and against each other
    [T, "begin", "@2 begin", "insert into t values (1, 1) on conflict (a) do update set d = t.d + 1", "@2 insert into t values (1, 1) on conflict (a) do update set d = t.d + 1", "commit", "@2 commit", ALL],
    [T, "begin", "@2 begin", "insert into t values (1, 1) on conflict (a) do update set d = t.d + 1", "@2 insert into t values (2, 2) on conflict (a) do update set d = t.d + 1", "@2 insert into t values (1, 1) on conflict (a) do update set d = t.d + 1", "@3 insert into t values (1, 1) on conflict (a) do nothing", "commit", "@2 commit", ALL],
    [T, "begin", "@2 begin", "insert into t values (1, 1)", "@2 insert into t values (2, 2)", "@2 insert into t values (3, 1) on conflict (a) do nothing", "rollback", "@2 commit", ALL],
    # while someone waits for the row that an index led to, it gets another key there
    *[[T, ROWS, "@2 begin", "@2 update t set d = 9 where a = 1", "insert into t values (8, 10, 'new') on conflict (b) do update set d = t.d + 1, c = t.c || excluded.a returning *", *["@2 " + x for x in more], "@2 " + end, ALL]
      for end in ["commit", "rollback"] for more in [["update t set b = 11 where a = 1"], ["update t set b = 11 where a = 1", "update t set b = 10 where a = 2"], ["update t set b = 11 where a = 1", "insert into t values (6, 10)"], ["update t set a = 9 where a = 1"], ["update t set a = 9 where a = 1", "insert into t values (1, 12)"], ["delete from t where a = 1", "insert into t values (1, 12)"]]],
    # rows that are only locked
    [T, ROWS, "@2 begin", "@2 insert into t values (1, 1), (2, 2) on conflict (a) do update set d = 0 where false", "insert into t values (1, 5), (3, 20) on conflict do nothing", "insert into t values (2, 20) on conflict (a) do update set d = t.d + 1 returning *", "@2 commit", ALL],
    # what only shows after the snapshot
    [T, ROWS, "@2 begin", "@2 update t set d = 1 where a = 1", "@3 begin", "@3 update t set d = 1 where a = 2", "insert into t values (1, 1), (2, 2), (5, 5) on conflict (a) do update set d = t.d + 1 returning *", "@3 insert into t values (5, 500)", "@2 commit", "@3 commit", ALL],
] + [
    # a transaction that keeps its snapshot
    [T, ROWS, RR, "select count(*) from t", *["@2 " + x for x in others], change % clause, "rollback", ALL]
    for clause in ["do nothing", "(a) do nothing", "(b) do nothing", BUMP, "(a) do update set c = 'q' where false"] for change, others in [
        (NEW, ["insert into t values (5, 51, 'theirs')"]), (NEW, ["insert into t values (6, 50, 'theirs')"]), (OLD, ["update t set d = 9 where a = 1"]), (OLD, ["update t set d = 9 where a = 2"]), (OLD, ["update t set a = 5 where a = 1", "update t set a = 1 where a = 2"]),
        ("insert into t values (8, 10, 'new') on conflict %s returning *", ["update t set d = 9 where a = 1"]), ("insert into t values (8, 10, 'new') on conflict %s returning *", ["begin", "update t set d = 9 where a = 2", "commit"])]
]


TABLES = [
    ("create table t (a int primary key, b int unique, c text, d int default 7)", ["(a)", "(b)", "on constraint t_pkey", "on constraint t_b_key"]),
    ("create table t (a int, b int, c text, d int default 7, primary key (a, b))", ["(a, b)", "(b, a)", "on constraint t_pkey"]),
    ("create table t (a int unique, b int unique, c text, d int default 7)", ["(a)", "(b)", "on constraint t_a_key"]),
    ("create table t (a int, b int, c text primary key, d int default 7, check (d < 40))", ["(c)", "(c text_ops)", "on constraint t_pkey"]),
    ("create table t (a int not null, b int, c text, d int default 7, g int generated always as (a + b) stored)", []),
]
INDEXES = [("(a) where b > 2", ["(a) where b > 2", "(a) where b > 3"]), ("(lower(c))", ["(lower(c))", "((lower(c)))"]), ("((a + b))", ["((a + b))"]), ("(b desc)", ["(b)"]), ("(b, a) nulls not distinct", ["(a, b)"]), ("(c text_pattern_ops)", ["(c)", "(c text_pattern_ops)"]), ("(a, (b % 2)) include (d) where d > 5", ["(a, (b % 2)) where d > 5", "((b % 2), a) where d = 7"])]


def number(r):
    return r.choice(["null"] + [str(r.randint(1, 6))] * 12)


def text(r):
    return r.choice(["null"] + ["'%s'" % r.choice(["a", "A", "b", "B", "c", "ab"])] * 9)


def source(r):
    if r.random() < 0.2:
        return "(a, b, c, d) select %s from t %s" % (r.choice(["a, b, c, d + 1", "b, a, c, d", "a + 1, b, c || 'q', d", "a % 3, b % 3, c, 6"]), r.choice(["order by a, b, c, d", "where a < 4 order by a, b, c, d"]))
    rows = ["(%s, %s, %s, %s)" % (number(r), number(r), text(r), r.choice(["default", "default", number(r), "8"])) for _ in range(r.choice([1, 1, 1, 2, 3, 5]))]
    return "(a, b, c, d) values " + ", ".join(rows)


def statement(r, targets):
    x = r.random()
    if x < 0.12:
        return "update t set %s where %s" % r.choice([("d = d + 1", "d > %d" % r.randint(1, 6)), ("a = a + 1", "b = %d" % r.randint(1, 6)), ("b = b + 1", "a = %d" % r.randint(1, 6)), ("c = lower(c)", "a = %d" % r.randint(1, 6)), ("a = b, b = a", "a = %d" % r.randint(1, 6))])
    if x < 0.24:
        return "delete from t where " + r.choice(["a = %s", "b = %s", "b > %s and a > 3"]) % r.randint(1, 6)
    out = "insert into t " + source(r)
    if x < 0.32:
        return out
    target = r.choice(targets + ["(a)"] * (r.random() < 0.1)) if targets else "(a)"
    if r.random() < 0.35:
        out += " on conflict " + r.choice(["", target + " "]) + "do nothing"
    else:
        sets = r.sample(["a = excluded.a", "b = excluded.b", "c = t.c || excluded.c", "d = t.d + 1", "d = excluded.d", "a = t.a + 1", "b = default", "(a, b) = (excluded.b, t.a)", "d = coalesce(t.b, 0) * 2", "c = excluded.c"], r.choice([1, 1, 2, 2, 3]))
        names = [n for s in sets for n in s.split(" = ")[0].strip("()").split(", ")]
        if len(names) != len(set(names)) and r.random() < 0.95:
            sets = ["d = t.d + 1"]
        out += " on conflict %s do update set %s" % (target, ", ".join(sets))
        if r.random() < 0.3:
            out += " where " + r.choice(["t.d < 9", "t.b is distinct from excluded.b", "excluded.c > t.c", "t.a > 3", "false"])
    return out + (r.choice([" returning *", " returning old.*, new.*", " returning a, b"]) if r.random() < 0.5 else "")


FOREIGN = [
    # what's looked after is the row as it went in, or was changed; one that's left out needs nothing
    kid("") + ["insert into k values (1, 9) on conflict do nothing", "insert into k values (5, 9) on conflict do nothing", "insert into k values (1, 9) on conflict (i) do update set a = 3", "insert into k values (1, 3) on conflict (i) do update set a = 9", "insert into k values (1, 9) on conflict (i) do update set a = excluded.a where k.a is null", "insert into k values (4, 9) on conflict (i) do update set a = excluded.a where k.a is null", "insert into k values (5, 3), (1, 3), (6, 9) on conflict (i) do update set a = excluded.a"] + SEE,
    kid("") + ["insert into p values (1, 11, 'new') on conflict (a) do update set b = excluded.b, c = excluded.c", "insert into p values (1) on conflict (a) do update set a = 7", "insert into p values (3) on conflict (a) do update set a = 7", "insert into p values (1) on conflict (a) do update set a = p.a returning old.a, new.a"] + SEE,
    kid(" on update restrict") + ["insert into p values (1) on conflict (a) do update set a = 7", "insert into p values (3) on conflict (a) do update set a = 7"] + SEE,
    kid(" on update cascade") + ["insert into p values (1), (3), (9) on conflict (a) do update set a = p.a + 10 returning *", "insert into p values (2, 5), (5, 6) on conflict (a) do update set a = excluded.b", "insert into p values (5) on conflict (a) do update set a = 2"] + SEE,
    kid(" on update set null") + ["insert into p values (1), (2) on conflict (a) do update set a = p.a + 10"] + SEE,
    kid(" on update cascade") + ["begin", "savepoint x", "insert into p values (1) on conflict (a) do update set a = 7", "insert into k values (1, 7) on conflict (i) do update set a = 2", "rollback to x", "insert into k values (8, 1), (3, 3) on conflict (i) do update set a = excluded.a", "commit"] + SEE,
    ["create table t (a int primary key, up int references t on update cascade)", "insert into t values (1, 1), (2, 1), (3, 2)", "insert into t values (4, 5), (5, 4), (1, 5) on conflict (a) do update set up = excluded.up", "insert into t values (2, 3) on conflict (a) do update set a = 20, up = 20", "insert into t values (6, 7), (1, 1) on conflict (a) do update set a = 7", "insert into t values (1) on conflict (a) do update set up = 99", ALL],
    # with others at work
    kid("") + ["begin", "insert into k values (1, 3) on conflict (i) do update set a = excluded.a", "@2 insert into p values (3) on conflict (a) do update set c = 'other'", "@2 insert into p values (3) on conflict (a) do update set a = 33", "commit"] + SEE,
    kid("") + ["begin", "insert into k values (5, 3)", "@2 insert into p values (3) on conflict (a) do update set a = 33", "rollback"] + SEE,
    kid(" on update cascade") + ["begin", "insert into k values (5, 3)", "@2 insert into p values (3) on conflict (a) do update set a = 33, c = 'q' returning *", "commit"] + SEE,
    kid(" on update cascade") + ["begin", "insert into p values (2) on conflict (a) do update set a = 22", "@2 insert into k values (3, 1) on conflict (i) do update set i = 33", "@3 insert into k values (9, 22) on conflict do nothing", "commit"] + SEE,
    kid("") + ["begin", "delete from p where a = 3", "@2 insert into k values (5, 3) on conflict do nothing", "@3 insert into k values (5, 1) on conflict (i) do update set a = 2", "commit"] + SEE,
    kid("") + ["begin", "delete from p where a = 3", "@2 insert into k values (5, 3) on conflict (i) do update set a = 2", "@3 insert into k values (5, 1) on conflict do nothing", "rollback"] + SEE,
    kid("") + ["begin", "insert into p values (8)", "@2 insert into p values (8) on conflict do nothing", "commit", "@2 insert into k values (8, 8) on conflict do nothing"] + SEE,
    kid("") + ["begin", "insert into p values (1) on conflict (a) do update set c = 'q' where false", "@2 insert into k values (8, 1) on conflict do nothing", "@2 delete from p where a = 1", "commit"] + SEE,
    kid("") + ["begin isolation level repeatable read", "select count(*) from k", "@2 insert into k values (5, 3)", "insert into p values (3) on conflict (a) do update set a = 33", "rollback"] + SEE,
    kid("") + ["begin isolation level repeatable read", "select count(*) from k", "@2 delete from p where a = 3", "insert into k values (5, 3) on conflict do nothing", "rollback"] + SEE,
]


def related(r):
    """Tables that refer to each other, where what's inserted may be there."""
    def upsert(m):
        t = m[2]
        k = r.random()
        if k < 0.2:
            return m[0]
        if k < 0.35:
            return m[0] + " on conflict do nothing"
        change = r.choice(["b = excluded.b", "x = excluded.x, y = excluded.y", "a = %s.a + 6" % t, "a = %d" % r.randint(1, 9), "x = %s.y, y = %s.x" % (t, t), "a = excluded.x", "x = excluded.a", "b = %s.b" % t, "x = default", "a = %s.a, x = excluded.y" % t])
        return m[0] + " on conflict (%s) do %s" % (r.choice("aaaab"), r.choice(["nothing", *["update set " + change] * 5, "update set %s where %s.b is null" % (change, t)]))
    return [re.sub(r"^((?:@\d )?insert into (\w) values .*)$", upsert, x) for x in foreign_scripts.script(r)]


def script(r):
    return related(r) if r.random() < 0.3 else upserts(r)


def upserts(r):
    table, targets = r.choice(TABLES)
    out, targets = [table], list(targets)
    for on_what, named in r.sample(INDEXES, r.choice([0, 0, 1, 1, 2]) if targets else r.choice([1, 2, 3])):
        out.append("create unique index on t " + on_what)
        targets += named * 2
    if r.random() < 0.4:
        out.append("create index on t " + r.choice(["(d)", "(d, a)", "((d + 1)) where a > 2", "(c, b)"]))
    out += ["insert into t %s on conflict do nothing" % source(r) for _ in range(2)]
    all_of_it = "select a, b, c, d from t order by a, b, c, d"
    if r.random() < 0.4:
        in_block = False
        for _ in range(r.randint(5, 15)):
            if not in_block and r.random() < 0.2:
                out.append("begin")
                in_block = True
            elif in_block and r.random() < 0.3:
                out.append(r.choice(["commit", "rollback"]))
                in_block = False
            else:
                out.append(statement(r, targets))
        return out + ["commit"] * in_block + [all_of_it]
    began = set()
    for _ in range(r.randint(8, 25)):
        who = r.randint(1, 3)
        if who not in began and r.random() < 0.5:
            out.append("@%d %s" % (who, RR if r.random() < 0.25 else "begin"))
            began.add(who)
        elif who in began and r.random() < 0.3:
            out.append("@%d %s" % (who, r.choice(["commit", "commit", "rollback"])))
            began.discard(who)
        else:
            out.append("@%d %s" % (who, statement(r, targets)))
    return out + ["@%d commit" % i for i in (1, 2, 3, 1, 2, 3)] + [all_of_it]


CHOSEN += FOREIGN
