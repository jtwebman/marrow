"""Rows that get another key while others wait for them, or while others go through the table.

Client 3 keeps row 1, so client 1 stops there with its snapshot taken, whatever order it goes in. Client 2 then moves the
rows after it around, and only then client 1 may go on."""

LONG = "repeat('0123456789abcdef', 700)"
T = "create table t (a int primary key, b int, c int)"
ROWS = "insert into t values (1, 1, 1), (4, 4, 4), (7, 7, 7)"
ALL = "select * from t order by a"


def waits(change, *moves, first=T, rows=ROWS, end="commit"):
    """Client 1 waits for a transaction that makes these moves."""
    return [first, rows, "@2 begin"] + ["@2 " + m for m in moves] + [change, "@2 " + end, ALL]


def passes(change, *moves, first=T, rows=ROWS, more=()):
    """Client 1 comes past after these moves, each committed by itself unless they say otherwise."""
    return [first, rows, *more, "@3 begin", "@3 update t set b = b + 1000 where a = 1", change] + ["@2 " + m for m in moves] + ["@3 commit", "@2 commit", ALL]


U = ["create table u (c int, x int)", "insert into u values (1, 10), (4, 40), (4, 41), (7, 70)"]
BY_C = "update t set b = b + 100 where c = 4 returning *"

CROWDS = [
    waits(BY_C, "update t set a = 9 where a = 4"),
    waits("delete from t where c = 4 returning *", "update t set a = 9 where a = 4"),
    waits("update t set b = b + 100 where a = 4 returning *", "update t set a = 9 where a = 4"),
    waits("update t set b = b + 100", "update t set a = 9 where a = 4"),
    waits("update t set a = a + 20 where c = 4 returning old.a, new.*", "update t set a = 9 where a = 4"),
    # several moves, back again, and what else happens to the row on its way
    waits(BY_C, "update t set a = 9 where a = 4", "update t set a = 8 where a = 9", "update t set a = 3 where a = 8"),
    waits(BY_C, "update t set a = 9 where a = 4", "update t set a = 4 where a = 9"),
    waits("delete from t where c = 4 returning *", *["update t set a = 13 - a where c = 4"] * 7),
    waits(BY_C, *["update t set a = 13 - a where c = 4"] * 8),
    waits(BY_C, "update t set a = 9 where a = 4", "delete from t where a = 9"),
    waits(BY_C, "update t set a = 9, b = 50 where a = 4", "update t set b = b + 1 where a = 9"),
    waits(BY_C, "update t set a = 9 where a = 4", "update t set c = 5 where a = 9"),
    waits(BY_C, "update t set b = 50 where a = 4", "update t set a = 9 where a = 4"),
    # undone in part, or all of it
    waits(BY_C, "savepoint x", "update t set a = 9 where a = 4", "rollback to x"),
    waits(BY_C, "savepoint x", "update t set a = 9 where a = 4", "rollback to x", "update t set a = 8 where a = 4"),
    waits(BY_C, "update t set a = 9 where a = 4", "savepoint x", "update t set a = 8 where a = 9", "insert into t values (9, 0, 4)", "rollback to x"),
    waits(BY_C, "update t set a = 9 where a = 4", "savepoint x", "update t set a = 4 where a = 9", "rollback to x", "insert into t values (4, 0, 0)"),
    waits(BY_C, "update t set a = 9 where a = 4", end="rollback"),
    # another row takes the old key
    waits(BY_C, "update t set a = 9 where a = 4", "insert into t values (4, 0, 4)"),
    waits(BY_C, "update t set a = 9 where a = 4", "update t set a = 4, c = 4 where a = 7"),
    waits("delete from t where c = 4", "update t set a = 9 where a = 4", "delete from t where a = 9", "insert into t values (4, 0, 4)"),
    waits(BY_C, "delete from t where a = 4", "insert into t values (4, 0, 4)"),
    passes(BY_C, "update t set a = 9 where a = 4", "insert into t values (4, 0, 4)"),
    passes("update t set b = b + 100", "update t set a = 9 where a = 4", "insert into t values (4, 0, 4)", "update t set a = 5 where a = 4", "insert into t values (4, 1, 4)"),
    passes("delete from t where c in (1, 4)", "update t set a = 9 where a = 4", "update t set a = 4 where a = 7"),
    # rows that go through the same key in one transaction
    passes("update t set b = b + 100 returning *", "begin", "update t set a = 9 where a = 4", "update t set a = 10 where a = 9", "update t set a = 9 where a = 7", "update t set a = 11 where a = 9", "insert into t values (9, 0, 0)"),
    passes("update t set b = b + 100 returning *", "insert into t values (9, 0, 9)", "delete from t where a = 9", "begin", "update t set a = 9 where a = 4", "update t set a = 10 where a = 9", "update t set a = 9 where a = 7", "update t set a = 11 where a = 9", "commit"),
    # from transaction to transaction, and the last one isn't over yet
    passes(BY_C, "update t set a = 9 where a = 4", "update t set a = 2 where a = 9", "update t set b = 50 where a = 2", "begin", "update t set a = 8 where a = 2"),
    passes(BY_C, "update t set a = 9 where a = 4", "begin", "delete from t where a = 9"),
    passes(BY_C, "update t set a = 9 where a = 4", "begin", "update t set b = 0 where a = 9"),
    # whoever has only its old key is no reason to wait
    passes(BY_C, "update t set a = 9 where a = 4", "begin", "insert into t values (4, 0, 4)"),
    passes(BY_C, "delete from t where a = 4", "begin", "insert into t values (4, 0, 4)"),
    passes("update t set a = a + 20 returning *", "update t set a = 9 where a = 4", "begin", "update t set a = 4 where a = 7"),
    passes("delete from t using u where t.c = u.c returning t.*", "update t set a = 9 where a = 4", "begin", "insert into t values (4, 0, 4)", more=U),
    # whoever has the row may change whether it's meant
    passes(BY_C, "update t set c = 5 where a = 4", "begin", "update t set c = 4 where a = 4"),
    passes(BY_C, "update t set a = 9, c = 5 where a = 4", "begin", "update t set c = 4 where a = 9"),
    passes(BY_C, "update t set a = 9 where a = 4", "begin", "update t set c = 5 where a = 9"),
    passes(BY_C, "update t set a = 9, c = 5 where a = 4", "begin", "update t set a = 2, c = 4 where a = 9", "insert into t values (9, 9, 9)"),
    # a row that was followed to a key which the statement comes to later
    passes("update t set b = b + 100", "update t set a = 9 where a = 7", "update t set a = 7 where a = 4"),
    passes("update t set b = b + 100 returning *", "delete from t where a = 7", "update t set a = 7 where a = 4"),
    passes("delete from t where c < 9 returning *", "update t set a = 9 where a = 7", "update t set a = 7 where a = 4", "insert into t values (4, 0, 10)"),
    passes("update t set a = a + 20 returning *", "update t set a = 9 where a = 7", "update t set a = 7 where a = 4"),
    passes("update t set b = b + 100 where c < 7", "update t set a = 9 where a = 7", "update t set a = 7 where a = 4"),
    # a statement that puts its own rows under a key which another row has left
    passes("update t set a = a + 3 returning *", "update t set a = 20 where a = 7"),
    passes("update t set a = a + 3 returning *", "delete from t where a = 7"),
    passes("update t set a = a + 3, b = b + 100 where c <> 1 or c = 1", "update t set a = 20 where a = 7", "insert into t values (30, 0, 0)", "update t set c = 9 where a = 20"),
    passes("update t set a = case a when 7 then 4 else a + 10 end", "update t set a = 9 where a = 4"),
    passes("update t set a = case a when 4 then 7 when 7 then 5 else a end, b = b + 100 returning *", "update t set a = 20 where a = 7"),
    passes("update t set a = case a when 4 then 7 when 7 then 5 else a end, b = b + 100 returning *", "delete from t where a = 7"),
    passes("update t set a = case a when 4 then 7 when 7 then 5 else a end, b = b + 100 returning *", "update t set a = 20 where a = 7", "insert into t values (7, 0, 7)", "delete from t where a = 7"),
    passes("update t set a = case t.a when 4 then 7 when 7 then 5 else t.a end, b = t.b + x from u where t.c = u.c and x <> 41 returning t.*", "update t set a = 20 where a = 7", more=U),
    # with other tables
    waits("update t set b = x from u where t.c = u.c and t.c = 4 and x = 40 returning t.*", "update t set a = 9 where a = 4", first=T, rows=ROWS)[:2] + U + waits("update t set b = x from u where t.c = u.c and t.c = 4 and x = 40 returning t.*", "update t set a = 9 where a = 4")[2:],
    passes("update t set b = t.b + x from u where t.c = u.c and x <> 41", "update t set a = 9 where a = 7", "update t set a = 7 where a = 4", more=U),
    passes("update t set a = t.a + 3 from u where t.c = u.c and x <> 41 returning old.a, new.a, x", "update t set a = 20 where a = 7", more=U),
    passes("update t set a = t.a + 3 from u where t.c = u.c and x <> 41 returning old.a, new.a, x", "delete from t where a = 7", more=U),
    passes("delete from t using u where t.c = u.c returning t.*", "update t set a = 9 where a = 7", "update t set a = 7 where a = 4", "insert into t values (4, 0, 4)", more=U),
    # only another match still holds
    passes("update t set b = x from u where t.c = u.c and x + t.b in (11, 44, 141, 77) returning t.*", "update t set a = 9, b = 100 where a = 4", more=U),
    # other indexes
    passes("update t set c = c + 100 where b in (4, 7) returning *", "update t set a = 9 where a = 7", "update t set a = 7 where a = 4", first="create table t (a int primary key, b int, c int unique)")
    + ["select c from t where c = 104", "insert into t values (50, 50, 104)", "delete from t where a = 7", "insert into t values (50, 50, 104)"],
    passes("delete from t where b in (4, 7) returning *", "update t set a = 9 where a = 7", "update t set a = 7 where a = 4", first="create table t (a int primary key, b int, c int unique)") + ["insert into t values (50, 50, 4), (51, 51, 7)"],
    # found by an index, whose rows it all goes through in the order of the table
    *[passes(change, *moves, rows="insert into t values (1, 1, 4), (4, 4, 4), (7, 7, 4)", more=["create index t_c on t (c) include (b)", "create index on t ((a + b) desc) where b > 3"]) + ["select a, b from t where c = 4 order by a", "select a, b from t where c = 5 order by a"]
      for change in ("update t set b = b + 100 where c = 4 returning *", "update t set c = c + 1 where c = 4 returning *", "update t set a = a + 20 where c = 4 returning *", "delete from t where c = 4 returning *")
      for moves in (["update t set a = 9 where a = 4", "insert into t values (4, 0, 4)"], ["update t set a = 9, c = 5 where a = 4"], ["update t set a = 9 where a = 7", "update t set a = 7 where a = 4"], ["begin", "update t set c = 5 where a = 4", "update t set c = 4, a = 2 where a = 4"])],
    # other keys, and values that take pages of their own
    ["create table t (a text, b bigint, c text, primary key (a, b))", "insert into t values ('a', 1, 'x'), ('a', 2, 'y')", "@2 begin", "@2 update t set a = 'b', b = -5 where b = 2", "update t set c = c || '!' where c = 'y'", "@2 commit", "select * from t order by a, b"],
    ["create table t (a int primary key, b int, c text)", "insert into t values (1, 1, 'x'), (4, 4, %s)" % LONG, "@2 begin", "@2 update t set a = 9 where a = 4", "update t set c = c || 'y' where b = 4", "@2 update t set c = %s || 'z', a = 8 where a = 9" % LONG, "@2 commit", "select a, b, length(c), right(c, 3) from t order by a",
     "@2 begin", "@2 update t set a = 9 where a = 8", "update t set a = 7, c = c || c where b = 4", "@2 commit", "select a, b, length(c), right(c, 3) from t order by a"],
    # whoever keeps to one snapshot is told
    waits(BY_C, "update t set a = 9 where a = 4")[:2] + ["begin isolation level repeatable read", "select 1 from t"] + waits(BY_C, "update t set a = 9 where a = 4")[2:-1] + ["rollback", ALL],
    waits(BY_C)[:2] + ["begin isolation level repeatable read", "select * from t", "@2 update t set a = 9 where a = 4", "@2 insert into t values (4, 0, 4)", "delete from t where c = 4", "rollback", ALL],
    # undone by the one who waited
    waits(BY_C)[:2] + ["begin", "savepoint x", "@2 begin", "@2 update t set a = 9 where a = 4", BY_C, "@2 commit", "rollback to x", ALL, "update t set b = b + 1", "commit", ALL],
    # more than are read at once
    ["create table t (a int primary key, b int, c int)", "insert into t values (1, 1, 1)"] + ["insert into t select a + %d, b, c from t" % n for n in (1, 2, 4, 8, 16, 32, 64, 128)]
    + ["@3 begin", "@3 update t set b = 5 where a = 1", "update t set b = b + 100", "@2 update t set a = a + 1000 where a > 200", "@2 update t set a = a + 100 where a between 101 and 150", "@2 delete from t where a = 30", "@2 insert into t values (30, 7, 7), (1101, 7, 7)", "@3 commit", "select count(*), min(a), max(a), sum(a), sum(b) from t", "select * from t where b <> 101 order by a"],
]


def move(r):
    n, a = r.randint(2, 5), r.randint(2, 9)
    return r.choice(["update t set a = %d where n = %d" % (a, n)] * 6 + ["update t set a = %d where a = %d" % (a, r.randint(2, 9))] * 2
                    + ["delete from t where n = %d" % n, "insert into t values (%d, %d, 0)" % (a, r.randint(2, 7)), "update t set v = v + 1 where n = %d" % n, "update t set n = %d where a = %d" % (r.randint(2, 7), a)])


def change(r):
    n, m = r.randint(2, 5), r.randint(2, 5)
    where = r.choice(["", "", " where n <> %d" % n, " where n in (1, %d, %d)" % (n, m), " where a = 1 or n > %d and v < 2" % n, " where a <> %d" % n])
    if r.random() < 0.3:
        return r.choice(["update t set v = t.v + x from u where t.n = u.n", "delete from t using u where t.n = u.n and x < 5", "update t set a = t.a + 20 from u where t.n = u.n", "update t set a = t.a + 2 from u where t.n = u.n and x > 0"])
    return r.choice(["update t set v = v + 10"] * 4 + ["delete from t"] * 2 + ["update t set a = a + 20"] * 2 + ["update t set a = a + %d" % r.randint(1, 3), "update t set v = v + 10, a = case a when %d then %d when %d then 9 else a end" % (n, m, m), "update t set a = 10 - a, v = v + 10"]) + where


def script(r):
    out = []
    for _ in range(r.randint(1, 3)):
        kept = r.sample(["create index on t (v, n)", "create index on t (n desc) include (v)", "create index on t ((a + n)) where v > 2"], r.choice([0, 0, 1, 2]))
        out += ["create table t (a int primary key, n int%s, v int)" % r.choice(["", "", " unique"]), *kept, "insert into t values (1, 1, 0), (2, 2, 0), (3, 3, 0), (4, 4, 0), (5, 5, 0)", "create table u (n int, x int)", "insert into u values (1, 1), (2, 2), (3, 3), (5, 9)"]
        if r.random() < 0.15:
            out += ["begin isolation level repeatable read", "select * from t order by a"]
        elif r.random() < 0.3:
            out += ["begin", "savepoint x"]
        c = change(r) + r.choice(["", " returning *", " returning old.*, new.*"])
        held = r.random() < 0.85
        if held:
            out += ["@3 begin", "@3 update t set v = v + 1 where a = 1", c]
        for _ in range(r.randint(1, 4)):
            some = [move(r) for _ in range(r.randint(1, 5))]
            if len(some) > 1 and r.random() < 0.7:
                at = r.randint(0, len(some) - 1)
                some = ["begin"] + some[:at] + ["savepoint y"] + some[at:] + r.choice([[], ["rollback to y"], ["rollback to y", move(r)]]) + ["commit"]
            out += ["@2 " + x for x in some]
        # The last of them may still be open.
        if out[-1] == "@2 commit" and r.random() < 0.5:
            out.pop()
        out += (["@3 commit"] if held else [c]) + ["@2 commit", "select * from t order by a", r.choice(["commit", "rollback to x"]), "commit", "select * from t order by a, n", "drop table t", "drop table u"]
    return out
