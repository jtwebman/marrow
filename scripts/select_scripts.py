"""Scripts with INSERT .. ON CONFLICT DO SELECT for sql_diff.py: what it gives and locks, also while others change the row."""

import re

import conflict_scripts
from conflict_scripts import ALL, ROWS, RR, T, on, waits
from foreign_scripts import SEE, kid

LOCKS = ["", " for key share", " for share", " for no key update", " for update"]
BACK = " returning *, old.*, new.*"


def each(*statements):
    """Each with every way to lock the row."""
    return [x.replace(" select!", " select" + how) for how in LOCKS for x in statements]


CHOSEN = [
    on(*each("insert into t values (1, 11, 'n') on conflict (a) do select!" + BACK, "insert into t values (8, 20, 'n') on conflict (b) do select!" + BACK, "insert into t values (8, 20, 'n') on conflict on constraint t_b_key do select! returning a, c",
             "insert into t values (1, 11), (2, 30), (1, 12) on conflict (a) do select!" + BACK, "insert into t values (1, 11, 'n') on conflict (a) do select! where t.b < excluded.b returning *", "insert into t values (1, 9, 'n') on conflict (a) do select! where t.b < excluded.b returning *",
             "insert into t values (8, 10) on conflict (a) do select! returning *", "insert into t as x values (1, 11, 'n') on conflict (a) do select! where x.c = 'x' returning x.*, x")),
    # rows that it adds itself, or that the statement changes elsewhere
    on(*[y for x in each("insert into t values (5, 50), (6, 60), (5, 51) on conflict (a) do select!" + BACK, "insert into t select g % 3 + 1, g + 100 from generate_series(1, 7) g on conflict (a) do select!" + BACK, "insert into t select g % 3 + 7, g % 3 from generate_series(1, 7) g on conflict (a) do select! where t.a > 7 returning *",
                          "insert into t select a, b + 5, c || c from t on conflict (a) do select!" + BACK, "with x as (update t set c = 'new' where a = 1 returning a) insert into t values (1, 9), (4, 9) on conflict (a) do select! returning *",
                          "with x as (update t set c = 'new' where a = 1 returning a, c) insert into t select a, 9, c from x on conflict (a) do select where t.a = 2 returning *", "with x as (insert into t values (1, 9), (4, 9) on conflict (a) do select! returning *) select sum(b), count(*) from x",
                          "with x as (insert into t values (1, 9), (4, 9) on conflict (a) do select! returning a, b) insert into t select a + 100, b + 100, 'made' from x returning *", "with q (k) as (values (1), (5)) insert into t select k, k from q on conflict (a) do select! where t.a in (select k from q) returning *, (select count(*) from q)")
         for y in ("begin", x, ALL, "rollback")]),
    # in one transaction, after its own changes
    on("begin", "update t set c = 'mine' where a = 1", *each("insert into t values (1, 11) on conflict (a) do select! returning *"), "delete from t where a = 2", *each("insert into t values (2, 22) on conflict (a) do select!" + BACK), "savepoint s", "update t set a = 9, b = 19 where a = 1",
       *each("insert into t values (9, 9) on conflict (a) do select! returning *", "insert into t values (10, 19) on conflict (b) do select! returning *"), "rollback to s", "insert into t values (9, 9) on conflict (a) do select returning *", "rollback"),
    # queries in it don't see what the statement did
    on("insert into t values (1, 5), (50, 1), (50, 2) on conflict (a) do select where (select count(*) from t x where x.a = 50) > 0 or t.a = 50 returning *, (select count(*) from t)", "insert into t values (1, 5), (2, 5) on conflict (a) do select where t.b = (select min(b) from t) returning (select max(b) from t x where x.a <> t.a), a",
       "insert into t values (1, 5), (2, 5) on conflict (a) do select for share where exists (select from t x where x.a = excluded.b - 2) returning (select string_agg(c, '' order by c) from t), a", "insert into t values (1), (2) on conflict (a) do select where 10 / (t.a - 1) > 0 returning a"),
    # names, and mistakes
    on(*["insert into t values (1, 11) " + x for x in (
        "on conflict (a) do select", "on conflict do select returning *", "on conflict (a) do select where b > 1 returning *", "on conflict (a) do select where nope > 1 returning *", "on conflict (a) do select returning excluded.b", "on conflict (a) do select for update nowait returning *", "on conflict (a) do select for update of t returning *",
        "on conflict (a) do select for update skip locked returning *", "on conflict (a) do select where count(*) > 1 returning *", "on conflict (a) do select where 5 returning *", "on conflict (a) do select where null returning *", "on conflict (a) do select where 'yes' returning *", "on conflict (c) do select returning *", "on conflict (a) do select a returning *",
        "on conflict (a) do select where t.a in (select excluded.a) returning *", "on conflict (a) do select where old.a = 1 returning *", "on conflict (a) do select for update where excluded.c is null and t.c is not null returning with (old as o, new as n) o.a, n.c, t", "on conflict (a) do select for read only returning *",
        "on conflict (a) do select returning count(*)", "on conflict (a) do select returning merge_action()", "on conflict (a) do select for update for share returning *")],
       "begin read only", "insert into t values (1, 11) on conflict (a) do select returning *", "rollback", "prepare p (int, int) as insert into t values ($1, 11) on conflict (a) do select for share where t.b > $2 returning *, $2", "execute p (1, 1)", "execute p (1, 100)", "execute p (6, 1)", "execute p (6, 1)"),
    # what the row must keep to is looked at first, and nothing else comes of it
    ["create table t (i int generated always as identity, a int unique, g int generated always as (a * 10) stored, b int default 3 check (b > 0), s serial)", "insert into t (a) values (1), (2)", "insert into t (a) values (1), (3) on conflict (a) do select returning *", "insert into t (a, b) values (1, 0) on conflict (a) do select returning *",
     "insert into t (a) values (1) on conflict (a) do select for update where t.g = excluded.g and t.i < excluded.i returning a, g", "insert into t (a) values (null), (null) on conflict (a) do select returning *", "select * from t order by i"],
    # other kinds of key
    ["create table t (a int, b text, c int, d int)", "create unique index on t (lower(b))", "create unique index on t (a) where c > 5", "create unique index on t (a, (c + d)) where d is not null", "insert into t values (1, 'Aa', 9, 1), (2, 'Bb', 3, null), (2, 'Cc', 3, null)",
     *each("insert into t values (1, 'aA') on conflict (lower(b)) do select! returning *", "insert into t values (1, 'q', 8) on conflict (a) where c > 5 do select!" + BACK, "insert into t values (1, 'v', 4, 6) on conflict (a, (c + d)) where d is not null do select! where excluded.b > t.b returning *"), "select * from t order by a, b"],
    ["create table t (a int, b int, c text, primary key (a, b))", "insert into t values (1, 1, 'x'), (1, 2, 'y')", *each("insert into t values (1, 2, 'n'), (2, 1, 'n'), (1, 1, 'm') on conflict (b, a) do select!" + BACK, "delete from t where a = 2")],
    ["create table t (a int unique nulls not distinct, b int default 1)", "insert into t values (null, 1)", *each("insert into t values (null, 2) on conflict (a) do select!" + BACK)],
    ["create table t (gone int, a int primary key, b int unique)", "insert into t values (1, 1, 1)", "alter table t drop column gone", "alter table t add column z text default 'added'", *each("insert into t values (1, 5) on conflict (a) do select!" + BACK, "insert into t values (5, 1) on conflict (b) do select!" + BACK)],
    # big values, on both sides, and in a row that it added itself
    ["create table t (a int primary key, b text, c text unique)", "insert into t values (1, repeat('0123456789abcdef', 2000), 'x')", *each("insert into t values (1, repeat('fedcba9876543210', 3000), 'y') on conflict (a) do select! where length(excluded.b) > length(t.b) returning length(b), left(b, 20), right(old.b, 20), c",
     "insert into t values (9, repeat('q', 90000), 'x') on conflict (c) do select! returning a, length(b), c"), "insert into t select 3, repeat(g::text, 50000), 'z' || g from generate_series(4, 6) g on conflict (a) do select returning length(b), left(b, 5), c", "select a, length(b), c from t order by a"],
    # a table without a key
    ["create table t (b int, c text)", "create unique index on t (b)", "insert into t values (1, 'x'), (2, 'y')", *each("insert into t values (1, 'n'), (2, 'm') on conflict (b) do select!" + BACK), "select * from t order by b"],
]

FIND = "insert into t values (1, 11, 'new') on conflict (a) do select! returning *"
BY_B = "insert into t values (8, 10, 'new') on conflict (b) do select! returning *"
IS_NEW = "insert into t values (5, 50, 'new') on conflict (a) do select!" + BACK
CHANGES = [["update t set d = 9 where a = 1"], ["update t set b = 77 where a = 1"], ["delete from t where a = 1"], ["update t set a = 5 where a = 1"], ["update t set a = 5 where a = 1", "update t set a = 1 where a = 2"], ["update t set b = 11 where a = 1", "update t set b = 10 where a = 2"],
           ["delete from t where a = 1", "insert into t values (1, 10, 'theirs')"], ["insert into t values (5, 51, 'theirs')"]]

CROWDS = [
    # someone is changing the row, then the row is locked and someone wants to change it
    waits(change, *others, end=end) for how in LOCKS for change in [x.replace(" select!", " select" + how) for x in (FIND, BY_B, IS_NEW)] for others in CHANGES for end in ("commit", "rollback")
] + [
    [T, ROWS, "create table k (x int references t (%s))" % key, "begin", what.replace(" select!", " select" + how), "@2 " + other, "@3 " + third, "commit", ALL]
    for how in LOCKS for what in (FIND, BY_B) for key, other, third in [
        ("a", "update t set d = 9 where a = 1", "select a from t where b = 10 for update skip locked"), ("a", "insert into k values (1)", "delete from t where a = 1"), ("b", "insert into k values (10)", "update t set b = 12 where a = 1"), ("b", "update t set a = 9 where a = 1", "select a from t where a = 1 for key share skip locked"),
        ("a", FIND.replace(" select!", " select for update"), BY_B.replace(" select!", " select for key share")), ("b", "select a from t where a = 1 for share skip locked", "select a from t where a = 1 for no key update skip locked")]
] + [
    # rows that are only locked, and a row that WHERE leaves out
    [T, ROWS, "@2 begin", "@2 select a from t where a = 1 for update", *["%s%s" % (who, FIND.replace(" select!", " select" + how)) for who, how in zip(["", "@3 "], pair)], "@2 " + end, ALL] for pair in [("", " for key share"), (" for share", " for share"), (" for no key update", " for update")] for end in ("commit", "rollback")
] + [
    [T, ROWS, "begin", "insert into t values (1, 11) on conflict (a) do select for update where false returning *", "@2 update t set d = 1 where a = 1", "@3 select a from t where a = 1 for share skip locked", "commit", ALL],
    [T, ROWS, "@2 begin", "@2 update t set d = 1 where a = 1", "@3 begin", "@3 update t set d = 1 where a = 2", "insert into t values (1, 1), (2, 2), (5, 5) on conflict (a) do select for update returning *", "@3 insert into t values (5, 500)", "@2 commit", "@3 commit", ALL],
    [T, ROWS, "begin", "@2 begin", "insert into t values (1, 1) on conflict (a) do select for update returning a", "@2 insert into t values (2, 2) on conflict (a) do select for update returning a", "insert into t values (2, 2) on conflict (a) do select for update returning a", "@2 insert into t values (1, 1) on conflict (a) do select for share returning a", "commit", "@2 commit", ALL],
    [T, "begin", "@2 begin", "insert into t values (1, 1) on conflict (a) do select returning *", "@2 insert into t values (1, 2) on conflict (a) do select returning *", "@3 insert into t values (1, 3) on conflict (a) do select for update returning *", "commit", "@2 commit", ALL],
] + [
    # a transaction that keeps its snapshot
    [T, ROWS, RR, "select count(*) from t", *["@2 " + x for x in others], change.replace(" select!", " select" + how), "rollback", ALL]
    for how in LOCKS for change in (FIND, BY_B, IS_NEW) for others in [*CHANGES, ["update t set d = 9 where a = 2"], ["begin", "select * from t where a = 1 for share"]]
] + [
    kid("") + ["begin", "insert into p values (3) on conflict (a) do select%s returning *" % how, "@2 delete from p where a = 3", "insert into k values (5, 3)", "commit"] + SEE for how in LOCKS
]


def script(r):
    """Those of ON CONFLICT, with many a clause made into DO SELECT."""
    def change(m):
        if r.random() < 0.15:
            return m[0]
        where = r.choice(["", "", "", " where t.b is distinct from excluded.b", " where excluded.a > 2", " where t.a > 3", " where false", " where (select count(*) from t x where x.a > t.a) < 3"])
        return " on conflict %s do select%s%s%s" % (m[1], r.choice(LOCKS + [""] * 3), where, r.choice([" returning *", BACK, " returning a, b", " returning old.a, (select count(*) from t), t"]))
    return [re.sub(r" on conflict ((?:\(|on ).*) do (?:nothing|update set).*$", change, x) for x in conflict_scripts.upserts(r)]
