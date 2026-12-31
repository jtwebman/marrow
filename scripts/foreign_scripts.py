"""Scripts about foreign keys, for sql_diff.py: chosen ones, and random ones of one or several clients."""

ONE = ["create table p (a int primary key, b int unique, c text)", "insert into p values (1, 10, 'x'), (2, 20, 'y'), (3, 30, 'z'), (4, null, 'n')"]
SEE = ["select * from p order by a", "select * from k order by i"]


def kid(rest, more=""):
    return ONE + ["create table k (i int primary key, a int references p%s%s)" % (rest, more), "insert into k values (1, 1), (2, 1), (3, 2), (4, null)"]


def late(when, rest="", more=""):
    return kid(rest + " deferrable " + when, more)


# Another client moves the rows away from the one that's deleted: a snapshot from before that still shows them.
LEFT = ["create table p (a int primary key)", "create table q (a int primary key, x int references p on delete cascade, y int references p)", "insert into p values (0), (1)", "insert into q values (1, 0, null), (2, null, 0), (3, 1, 1)"]
LEAVES = ["@1 select * from q order by a", "@2 update q set x = 1 where a = 1", "@2 update q set y = 1 where a = 2", "@1 delete from p where a = 0", "@1 select * from p order by a", "@1 select * from q order by a", "@1 commit", "@1 select * from q order by a"]

KEYED = ["create table p (id int primary key, a int unique, b int unique, c text)", "create table k (i int primary key, a int references p (a))", "create table l (i int primary key, b int references p (b))", "insert into p values (1, 1, 1, 'a'), (2, 2, 2, 'b'), (3, 3, 3, 'c')"]
SEE_KEYED = ["select * from %s order by 1" % t for t in "pkl"]

CHOSEN = [
    LEFT + ["@1 begin"] + LEAVES,
    LEFT + ["@1 begin isolation level repeatable read"] + LEAVES,
    # what's told of one that refers to nothing, and of one that's still needed
    kid("") + ["insert into k values (5, 9)", "insert into k values (5, 3), (6, 9)", "update k set a = 9 where i = 1", "update k set a = 3 where i = 1", "update k set a = null where i = 2", "delete from p where a = 1", "delete from p where a = 2", "delete from p", "update p set a = 9 where a = 3", "update p set a = 9 where a = 1", "update p set a = 3, c = 'same' where a = 3", "update p set b = 11 where a = 3", "insert into k select i + 10, a + 1 from k", "delete from k returning *", "delete from p returning *"] + SEE,
    kid(" on delete restrict on update restrict") + ["delete from p where a = 1", "update p set a = 9 where a = 1", "update p set a = a", "update p set c = 'other'", "delete from p where a = 4", "update p set a = 9 where a = 3"] + SEE,
    kid(" on delete cascade on update cascade") + ["update p set a = 9 where a = 1", "select * from k order by i", "delete from p where a = 9 returning *"] + SEE + ["delete from p"] + SEE,
    kid(" on delete set null on update set null") + ["update p set a = 9 where a = 1", "select * from k order by i", "delete from p where a = 2"] + SEE,
    kid(" on delete set default on update set default", " default 3") + ["update p set a = 9 where a = 1", "select * from k order by i", "delete from p where a = 2", "select * from k order by i", "delete from p where a = 3", "update p set a = 5 where a = 3"] + SEE,
    kid(" on delete set default", " default 77") + ["delete from p where a = 1", "insert into p values (77)", "delete from p where a = 1"] + SEE,
    kid(" on delete set null", " not null") + ["delete from p where a = 1", "insert into k values (4, null)"] + SEE,
    kid(" on delete set default", " default 1 / 0") + ["delete from p where a = 1"] + SEE,
    ["create sequence s start 5", "create table p (a int primary key)", "insert into p values (1), (2), (5), (6), (7)", "create table k (i int primary key, a int default nextval('s') references p on delete set default)", "insert into k values (1, 1), (2, 2), (3, 2)", "delete from p where a in (1, 2)"] + SEE,
    # several columns, in another order than the key's
    ["create table p (a int, b text, c int, primary key (b, a), unique (c, a))", "insert into p values (1, 'x', 1), (1, 'y', 2), (2, 'x', 3)", "create table k (i int primary key, x int, y text, foreign key (x, y) references p (a, b) on update cascade on delete set null (y))", "insert into k values (1, 1, 'x'), (2, 1, null), (3, null, 'nothing'), (4, 2, 'x')", "insert into k values (5, 2, 'y')", "update p set a = 7 where c = 1", "select * from k order by i", "delete from p where c = 3", "select * from k order by i", "update p set a = 8, b = 'z'  where a = 7", "select * from k order by i", "update p set c = 5"] + ["select * from p order by c, a, b"],
    ["create table p (a int, b text, primary key (a, b))", "insert into p values (1, 'x'), (1, 'y'), (2, 'x')", "create table k (i int primary key, x int, y text, foreign key (x, y) references p match full on delete set null)", "insert into k values (1, 1, 'x'), (4, null, null)", "insert into k values (2, 1, null)", "insert into k values (3, null, 'x')", "update k set x = null where i = 1", "update k set x = null, y = null where i = 4", "delete from p where a = 1", "select * from k order by i"],
    ["create table p (a int, b text, primary key (a, b))", "insert into p values (1, 'x')", "create table k (i int primary key, x int, y text, foreign key (x, y) references p match full on delete set null (y))", "insert into k values (1, 1, 'x')", "delete from p", "select * from k order by i"],
    # tables that refer to themselves
    ["create table t (a int primary key, up int references t)", "insert into t values (1, 2), (2, 3), (3, 1)", "insert into t values (4, 5)", "insert into t values (5, 5)", "delete from t where a = 1", "delete from t where a = 5", "delete from t", "insert into t values (1, null), (2, 1), (3, 2)", "update t set a = 9, up = 9 where a = 3", "update t set a = 7 where a = 1", "delete from t where a = 9", "update t set up = a", "select * from t order by a"],
    ["create table t (a int primary key, up int references t on delete cascade on update cascade)", "insert into t values (1, null), (2, 1), (3, 1), (4, 2), (5, 4), (6, null), (7, 6)", "update t set a = 20 where a = 2", "select * from t order by a", "delete from t where a = 1", "select * from t order by a", "update t set up = 7 where a = 6", "delete from t where a = 7", "select * from t order by a"],
    ["create table t (a int primary key, up int references t on delete set null)", "insert into t values (1, null), (2, 1), (3, 1), (4, 2)", "delete from t where a in (1, 2) returning *", "select * from t order by a", "delete from t", "select * from t"],
    # rows that go from table to table
    ["create table a (x int primary key)", "create table b (x int primary key references a on update cascade on delete cascade, y int)", "create table c (i int primary key, x int references a on update cascade on delete cascade, z int references b on update cascade on delete cascade, foreign key (x) references b on update cascade)", "insert into a values (1), (2)", "insert into b values (1, 1), (2, 2)", "insert into c values (1, 1, 1), (2, 1, 2), (3, 2, 1)", "update a set x = 5 where x = 1", "select * from b order by x", "select * from c order by i", "delete from a where x = 5", "select * from b order by x", "select * from c order by i"],
    ["create table a (x int primary key)", "create table b (x int primary key references a on update cascade)", "create table c (x int primary key references a on update cascade, foreign key (x) references b)", "insert into a values (1)", "insert into b values (1)", "insert into c values (1)", "update a set x = 2", "select a.x, b.x, c.x from a, b, c", "insert into c values (3)", "delete from b", "delete from a"],
    ["create table a (x int primary key)", "create table b (y int primary key, x int references a on delete cascade)", "create table c (y int references b)", "insert into a values (1)", "insert into b values (1, 1), (2, 1)", "insert into c values (2)", "delete from a", "select * from b order by y", "delete from c", "delete from a", "select * from b"],
    # what's as good as equal
    ["create table p (a numeric primary key)", "insert into p values (1.0), (2.50)", "create table k (i int, a numeric references p on update cascade)", "insert into k values (1, 1), (2, 2.5)", "update p set a = 1.000 where a = 1", "select * from k order by i", "create table l (a int references p, b float8)", "insert into l values (1)", "insert into l values (2)", "delete from p where a = 1", "delete from k", "delete from l", "delete from p"],
    ["create table p (a numeric primary key)", "insert into p values (1.0)", "create table k (a numeric references p on update restrict)", "insert into k values (1)", "update p set a = 1.00", "update p set a = 2", "select * from p"],
    ["create table p (a int primary key)", "create table k (i int, a int8 references p, b int2 references p)", "insert into p values (1), (40000)", "insert into k values (1, 1, 1), (2, 40000, 1)", "insert into k values (3, 10000000000, 1)", "insert into k values (3, 1, 2)", "delete from p where a = 40000", "delete from p where a = 1"],
    ["create table p (a int8 primary key)", "create table k (a int2 references p on update cascade)", "insert into p values (1)", "insert into k values (1)", "update p set a = 10000000000", "update p set a = 30000", "select * from k"],
    ["create table p (a char(5) primary key)", "create table k (a text references p on update cascade, b varchar(3) references p)", "insert into p values ('ab')", "insert into k values ('ab  ', 'ab')", "delete from p", "update k set b = null", "update p set a = 'c'", "select a || '|' from k", "insert into k values ('d')"],
    ["create table p (a text primary key)", "create table k (a char(4) references p, b varchar(3) references p)", "insert into p values ('ab'), ('c ')", "insert into k values ('ab', 'ab')", "insert into k values ('c')", "insert into k values (null, 'c ')", "delete from p where a = 'ab'", "delete from k where a = 'ab'", "delete from p where a = 'ab'"],
    ["create table p (a timestamp primary key)", "create table k (a date references p, b timestamptz references p)", "insert into p values ('2020-01-01'), ('2020-01-01 12:00')", "insert into k values ('2020-01-01', '2020-01-01 12:00')", "insert into k values ('2020-01-02')", "insert into k values (null, '2020-01-02')", "delete from p where a = '2020-01-01'", "delete from p where a > '2020-01-01'"],
    ["create table p (a date primary key)", "create table k (a timestamp references p on update cascade)", "insert into p values ('2020-01-01')", "insert into k values ('2020-01-01')", "insert into k values ('2020-01-01 12:00')", "update p set a = '2020-02-02'", "select * from k", "delete from p"],
    ["create table p (a real primary key)", "create table k (a float8 references p)", "insert into p values (0.1), ('nan'), ('-0')", "insert into k values (0.1)", "insert into k values (0.1::real), ('nan'), (0)", "delete from p where a = 0", "delete from p where a > 1"],
    ["create table p (a uuid primary key, b int[] unique)", "create table k (a uuid references p, b int[] references p (b))", "insert into p values ('11111111-1111-1111-1111-111111111111', '{1,2}')", "insert into k values ('11111111-1111-1111-1111-111111111111', '{1,2}')", "insert into k values (null, '{1}')", "delete from p"],
    # keys that come again within a statement or a transaction
    kid("") + ["begin", "insert into p values (8)", "insert into k values (8, 8)", "delete from k where i = 8", "delete from p where a = 8", "insert into k values (9, 8)", "rollback"] + SEE,
    kid(" on delete cascade") + ["create index on k (a)", "begin", "savepoint x", "delete from p where a = 1", "select * from k order by i", "rollback to x", "select * from k order by i", "delete from p where a = 2", "commit"] + SEE,
    # rules of the other table that what follows breaks
    ["create table p (a int primary key)", "create table k (a int primary key references p on update cascade, check (a < 5))", "insert into p values (1), (2)", "insert into k values (1), (2)", "update p set a = 9 where a = 1", "update p set a = 3 where a = 1", "select * from k order by a"],
    ["create table p (a int primary key)", "create table k (a int references p on delete set default default 2 unique)", "insert into p values (1), (2)", "insert into k values (1), (2)", "delete from p where a = 1", "select * from k order by a"],
    ["create table p (a int primary key)", "create table k (a int references p on update cascade, b int generated always as (a * 2) stored, unique (b))", "insert into p values (1), (2)", "insert into k values (1), (2)", "update p set a = 7 where a = 1", "select * from k order by a"],
    # in the system tables
    ["create table p (a int primary key, b text, \"C c\" int, unique (b, \"C c\"))", "create schema s", "create table s.k (i int constraint one references p on delete cascade on update set null, b text, c int, constraint two foreign key (c, b) references p (\"C c\", b) match full on delete set default (b) on update restrict)"]
    + ["select conname, contype, condeferrable, condeferred, convalidated, conrelid::regclass, confrelid::regclass, conindid::regclass, conkey, confkey, confupdtype, confdeltype, confmatchtype, confdelsetcols, connoinherit, conislocal, conbin, pg_get_constraintdef(oid) from pg_constraint where contype = 'f' order by 1", "select relname, relhastriggers from pg_class where relname in ('p', 'k') order by 1", "select conname, refobjid::regclass, refobjsubid, deptype from pg_depend join pg_constraint c on c.oid = objid where contype = 'f' and classid = 'pg_constraint'::regclass order by 1, 2, 3", "drop table p", "truncate p", "drop schema s cascade", "select count(*) from pg_constraint where contype = 'f'", "drop table p"],
    # ---- several clients ----
    # a key that someone needs can't go, but the rest of its row can change
    kid("") + ["begin", "insert into k values (5, 3)", "@2 update p set c = 'other' where a = 3", "@2 delete from p where a = 3", "commit"] + SEE,
    kid("") + ["begin", "insert into k values (5, 3)", "@2 delete from p where a = 3", "rollback"] + SEE,
    kid("") + ["begin", "insert into k values (5, 3)", "@2 update p set a = 33 where a = 3", "@3 insert into k values (6, 3)", "commit"] + SEE,
    kid("") + ["begin", "delete from p where a = 3", "@2 insert into k values (5, 3)", "commit"] + SEE,
    kid("") + ["begin", "delete from p where a = 3", "@2 insert into k values (5, 3)", "rollback"] + SEE,
    kid("") + ["begin", "update p set c = 'other' where a = 3", "@2 insert into k values (5, 3)", "commit"] + SEE,
    kid("") + ["begin", "insert into p values (8)", "@2 insert into k values (5, 8)", "commit", "@2 insert into k values (5, 8)"] + SEE,
    kid("") + ["begin", "insert into p values (8)", "delete from p where a = 8", "@2 insert into k values (5, 8)", "commit"] + SEE,
    kid("") + ["begin", "delete from p where a = 3", "insert into p values (3)", "delete from p where a = 3", "@2 insert into k values (5, 3)", "rollback"] + SEE,
    kid("") + ["begin", "insert into p values (8)", "savepoint x", "delete from p where a = 8", "rollback to x", "@2 insert into k values (5, 8)", "commit"] + SEE,
    kid("") + ["begin", "update p set a = 8 where a = 3", "@2 insert into k values (5, 3)", "@3 insert into k values (6, 8)", "commit"] + SEE,
    # children that are about to go, or to refer to something else
    kid("") + ["begin", "delete from k where a = 2", "@2 delete from p where a = 2", "commit"] + SEE,
    kid("") + ["begin", "delete from k where a = 2", "@2 delete from p where a = 2", "rollback"] + SEE,
    kid(" on delete restrict") + ["begin", "update k set a = 3 where a = 2", "@2 delete from p where a = 2", "commit"] + SEE,
    kid(" on delete cascade") + ["begin", "update k set a = 3 where a = 2", "@2 delete from p where a = 2", "commit"] + SEE,
    kid(" on delete cascade") + ["begin", "insert into k values (7, 2)", "@2 delete from p where a = 2", "commit"] + SEE,
    kid(" on delete set null") + ["begin", "delete from p where a = 2", "@2 update k set a = 3 where i = 3", "commit"] + SEE,
    kid(" on update cascade") + ["begin", "update p set a = 22 where a = 2", "@2 update k set i = 33 where i = 3", "@3 insert into k values (9, 22)", "commit"] + SEE,
    # a transaction that keeps to its snapshot
    kid("") + ["begin isolation level repeatable read", "select count(*) from k", "@2 insert into p values (8)", "insert into k values (5, 8)", "rollback"] + SEE,
    kid("") + ["begin isolation level repeatable read", "select count(*) from k", "@2 delete from p where a = 3", "insert into k values (5, 3)", "rollback"] + SEE,
    kid("") + ["begin isolation level repeatable read", "select count(*) from k", "@2 insert into k values (5, 3)", "delete from p where a = 3", "rollback"] + SEE,
    kid(" on delete cascade") + ["begin isolation level repeatable read", "select count(*) from k", "@2 insert into k values (5, 3)", "delete from p where a = 3", "rollback"] + SEE,
    kid(" on delete cascade") + ["begin isolation level repeatable read", "select count(*) from k", "@2 delete from k where a = 2", "delete from p where a = 2", "commit"] + SEE,
    kid(" on delete set null") + ["begin isolation level repeatable read", "select count(*) from k", "@2 update k set i = 33 where a = 2", "delete from p where a = 2", "rollback"] + SEE,
    kid("") + ["begin isolation level repeatable read", "select count(*) from k", "@2 delete from k where a = 2", "delete from p where a = 2", "commit"] + SEE,
    kid("") + ["begin isolation level repeatable read", "insert into p values (8)", "insert into k values (8, 8)", "@2 delete from p where a = 3", "delete from k where i = 8", "delete from p where a = 8", "commit"] + SEE,
    # what a savepoint took is given back
    kid("") + ["begin", "savepoint x", "insert into k values (5, 3)", "@2 delete from p where a = 3", "rollback to x", "commit"] + SEE,
    kid("") + ["begin", "insert into k values (5, 3)", "savepoint x", "insert into k values (6, 3)", "insert into k values (7, 1)", "delete from k where i < 3", "rollback to x", "@2 delete from p where a = 3", "commit"] + SEE,
    # two that need each other's keys don't wait for each other
    kid("") + ["begin", "@2 begin", "insert into k values (5, 1)", "@2 insert into k values (6, 2)", "insert into k values (7, 2)", "@2 insert into k values (8, 1)", "commit", "@2 commit"] + SEE,
    kid("") + ["begin", "@2 begin", "insert into k values (5, 1)", "@2 insert into k values (6, 3)", "delete from p where a = 3", "@2 update p set a = 11 where a = 1", "commit", "@2 commit"] + SEE,
    # tables that come and go meanwhile
    kid("") + ["begin", "insert into k values (5, 3)", "@2 truncate p, k", "commit"] + SEE + ["insert into k values (5, 3)", "insert into p values (3)", "insert into k values (5, 3)"] + SEE,
    kid("") + ["begin", "delete from p where a = 3", "@2 create table l (a int references p)", "commit", "insert into l values (3)", "insert into l values (2)", "delete from p where a = 2", "drop table k", "delete from p where a = 2", "drop table l", "delete from p where a = 2", "select * from p order by a"],
    kid("") + ["begin isolation level repeatable read", "select count(*) from k", "@2 truncate p, k", "@2 insert into p values (1)", "insert into k values (5, 1)", "rollback"] + SEE,
    # keys other than the primary key, which go from row to row
    *[KEYED + ["begin", "savepoint x"] + changes + ["@2 insert into k values (1, 3)", "@3 insert into l values (1, 3)", end, "commit"] + SEE_KEYED for end in ("commit", "rollback", "rollback to x") for changes in (
        ["delete from p where a = 3", "insert into p values (4, 3, 4)"],
        ["update p set a = null where a = 3", "update p set a = 3 where id = 2"],
        ["update p set b = 7 where a = 3", "update p set b = 3 where a = 3"],
        ["update p set b = 7, c = 'z' where a = 3", "update p set c = 'y' where a = 3"],
        ["insert into p values (4, 8, 8)", "delete from p where a = 3", "update p set a = 3, b = 3 where id = 4"],
        ["update p set id = 9 where a = 3"],
        ["update p set id = id, a = a, b = b, c = 'x' where id = 3"],
    )],
    # one that needs a key waits only for those who may take that key
    *[KEYED + ["begin", hold, "@2 " + change, "@3 insert into k values (9, 2)", then, "commit"] + SEE_KEYED for hold in ("insert into k values (1, 3)", "insert into l values (1, 3)", "select c from p where id = 3 for key share") for change in ("update p set a = 9 where id = 3", "update p set b = 9 where id = 3", "delete from p where id = 3") for then in ("update p set c = 'mine' where id = 3", "select * from p where id = 3 for update", "update p set a = 8, b = 8 where id = 3")],
    KEYED + ["create unique index on p (c)", "begin", "select id from p for key share", "@2 update p set c = 'z' where id = 1", "@3 update p set c = c, a = a where id = 2", "commit", "begin", "update p set c = 'y' where id = 2", "@2 insert into k values (1, 2)", "commit"] + SEE_KEYED,
    # the same value twice
    *[KEYED + ["begin", "savepoint x", change, "@2 insert into p values (5, 3, 5)", end, "commit"] + SEE_KEYED for change in ("delete from p where id = 3", "update p set a = 9 where id = 3", "update p set a = a where id = 3") for end in ("commit", "rollback", "rollback to x")],
    *[KEYED + ["begin", "savepoint x", "insert into p values (5, 9, 5)", other, end, "commit"] + SEE_KEYED for other in ("@2 insert into p values (6, 9, 6)", "@2 update p set a = 9 where id = 2") for end in ("commit", "rollback", "rollback to x")],
    # ---- checks that wait ----
    late("initially deferred") + ["begin", "insert into k values (5, 5)", "insert into p values (5)", "commit", "begin", "insert into k values (6, 6)", "commit", "select 1", "insert into k values (6, 6)", "insert into k values (6, 6) returning *", "delete from p where a = 1", "update p set a = 9 where a = 1"] + SEE,
    late("initially deferred") + ["begin", "insert into k values (6, 6)", "commit and chain", "select 1", "rollback", "begin isolation level repeatable read", "insert into k values (6, 3)", "commit and chain", "show transaction_isolation", "insert into k values (7, 7)", "delete from k where i = 7", "commit"] + SEE,
    late("") + ["insert into k values (6, 6)", "begin", "set constraints all deferred", "insert into k values (6, 6)", "delete from p where a = 1", "update k set i = i + 10", "insert into p values (6), (1)", "set constraints all immediate", "delete from p where a = 6", "rollback", "begin", "set constraints k_a_fkey deferred", "delete from p", "delete from k", "commit"] + SEE,
    late("initially deferred") + ["begin", "insert into k values (6, 6)", "savepoint x", "set constraints all immediate", "rollback to x", "insert into p values (6)", "set constraints all immediate", "insert into k values (7, 7)", "rollback to x", "insert into k values (7, 7)", "insert into p values (6), (7)", "commit"] + SEE,
    # what was satisfied after a savepoint isn't any more after going back to it
    late("initially deferred") + ["begin", "insert into k values (6, 6)", "savepoint x", "insert into p values (6)", "set constraints all immediate", "set constraints all deferred", "rollback to x", "commit"] + SEE,
    late("initially deferred") + ["begin", "savepoint x", "insert into k values (6, 6)", "savepoint y", "insert into k values (7, 7)", "rollback to x", "insert into k values (8, 3)", "savepoint z", "insert into k values (9, 9)", "rollback to z", "release x", "commit"] + SEE,
    # only NO ACTION waits
    late("initially deferred", " on delete cascade on update restrict") + ["begin", "update p set a = 9 where a = 1", "rollback", "begin", "delete from p where a = 1", "select * from k order by i", "commit"] + SEE,
    late("initially deferred", " on delete set default on update set null", " default 6") + ["begin", "delete from p where a = 1", "select * from k order by i", "insert into p values (6)", "commit", "delete from p where a = 2"] + SEE + ["update p set a = 9 where a = 6"] + SEE,
    ["create table p (a int primary key)", "create table k (i int primary key, a int constraint one references p deferrable initially deferred, b int constraint two references p deferrable, c int constraint three references p)", "begin", "set constraints one, two deferred", "insert into k values (1, 5, 6)", "insert into k values (2, null, null, 5)", "rollback", "begin", "set constraints two deferred", "insert into k values (1, 5, 6)", "insert into p values (6)", "set constraints two immediate", "insert into k values (2, null, 7)", "rollback", "begin", "insert into k values (1, 5)", "set constraints two immediate", "insert into p values (5)", "set constraints one immediate", "insert into k values (2, 7)", "rollback", "set constraints three deferred", "set constraints three immediate", "set constraints nope deferred", "set constraints public.one, k_pkey deferred", "set constraints nope.one immediate", "set constraints public.nope deferred", "set constraints a.b.c.d immediate", "select * from k"],
    ["create table p (a int primary key)", "create schema s", "create table s.k (a int constraint one references p deferrable)", "create table k (a int constraint one references p deferrable)", "create table l (a int constraint one references p deferrable)", "begin", "set constraints one deferred", "insert into k values (1)", "insert into l values (1)", "insert into s.k values (1)", "rollback", "begin", "set constraints s.one deferred", "insert into s.k values (1)", "set constraints one immediate", "insert into k values (1)", "rollback"],
    # tables with checks to come
    late("initially deferred") + ["begin", "insert into k values (6, 6)", "drop table k", "rollback", "begin", "insert into k values (6, 6)", "truncate k", "rollback", "begin", "insert into k values (6, 6)", "create index on k (a)", "rollback", "begin", "insert into k values (6, 6)", "create index on p (c)", "truncate p", "rollback", "begin", "delete from p where a = 1", "drop table p cascade", "rollback", "begin", "insert into k values (6, 6)", "drop table p cascade", "commit", "select * from k order by i"],
    late("initially deferred") + ["begin", "savepoint x", "create table l (a int references p deferrable initially deferred)", "insert into l values (9)", "rollback to x", "insert into k values (6, 3)", "commit"] + SEE,
    # several clients
    late("initially deferred") + ["begin", "insert into k values (5, 3)", "@2 delete from p where a = 3", "commit"] + SEE,
    late("initially deferred") + ["begin", "insert into k values (5, 3)", "@2 begin", "@2 delete from p where a = 3", "commit", "@2 commit"] + SEE,
    late("initially deferred") + ["begin", "insert into k values (5, 3)", "@2 begin", "@2 delete from p where a = 3", "commit", "@2 rollback"] + SEE,
    late("initially deferred") + ["begin", "delete from p where a = 3", "@2 insert into k values (5, 3)", "commit"] + SEE,
    late("initially deferred") + ["begin", "set constraints all immediate", "insert into k values (5, 3)", "@2 delete from p where a = 3", "commit"] + SEE,
    late("initially deferred") + ["begin isolation level repeatable read", "select count(*) from k", "@2 insert into p values (8)", "insert into k values (5, 8)", "commit"] + SEE,
    # a key that a row needs is taken, is going, or is gone
    kid("") + ["begin", "insert into k values (5, 3)", "@2 insert into p values (3)", "insert into p values (3)", "commit"] + SEE,
    kid("") + ["begin", "insert into k values (5, 3)", "delete from k where i = 5", "delete from p where a = 3", "@2 insert into p values (3)", "commit"] + SEE,
    kid("") + ["begin", "insert into k values (5, 3)", "@2 delete from p where a = 3", "@3 insert into p values (3)", "commit"] + SEE,
    kid("") + ["begin", "insert into k values (5, 3)", "delete from k where i = 5", "@2 delete from p where a = 3", "commit", "@3 insert into p values (3)"] + SEE,
    kid("") + ["begin", "insert into p values (8)", "insert into k values (5, 8)", "@2 insert into p values (8)", "commit"] + SEE,
    kid("") + ["begin", "insert into p values (8)", "insert into k values (5, 8)", "@2 insert into p values (8)", "rollback"] + SEE,
]

ACTIONS = ["", "", "cascade", "cascade", "set null", "set default", "restrict", "no action"]


def rule(r):
    out = ""
    for event in r.sample(["delete", "update"], 2):
        a = r.choice(ACTIONS)
        out += " on %s %s" % (event, a) if a else ""
    return out


def family(r):
    """A few tables that refer to each other or themselves. Returns the statements, and each table's columns with how often
    they're null."""
    out, tables, waits = [], {}, r.random() < 0.4
    for name in ["p", "q", "k", "l"][: r.choice([2, 3, 3, 4])]:
        earlier = list(tables)
        columns = "a int primary key, b int%s" % r.choice([" unique", " unique", ""])
        refers = []
        for c in ["x", "y"]:
            on = r.choice(earlier + earlier + [name]) if earlier else r.choice([name, None])
            columns += ", %s int%s" % (c, r.choice(["", "", " default %d" % r.randint(1, 6)]))
            if on is None:
                continue
            place = r.choice(["", "", " (b)"])
            if place and " b int unique" not in (tables.get(on, (columns,))[0]):
                place = ""
            columns += " references %s%s%s%s" % (on, place, rule(r), r.choice([" deferrable initially deferred", " deferrable"]) if waits and r.random() < 0.6 else "")
        if r.random() < 0.2:
            columns += ", unique (b, a)"
        tables[name] = (columns,)
        out.append("create table %s (%s)" % (name, columns))
        if r.random() < 0.5:
            out.append("create index on %s (x)" % name)
        if r.random() < 0.2:
            out.append("create index on %s (y, b)" % name)
    return out, list(tables)


def value(r, null=0.2):
    return "null" if r.random() < null else str(r.randint(1, 6))


def statement(r, tables, crowd=False):
    """In a crowd it changes one row: in which order several are changed is nobody's promise."""
    t = r.choice(tables)
    k = r.random() * (0.7 if crowd else 1)
    if crowd and r.random() < 0.25:
        return "delete from %s where a = %s" % (t, value(r, 0))
    if k < 0.4:
        rows = 1 if crowd else r.choice([1, 1, 1, 2, 3])
        return "insert into %s values %s" % (t, ", ".join("(%s, %s, %s, %s)" % (value(r, 0), value(r), value(r, 0.4), value(r, 0.4)) for _ in range(rows)))
    if k < 0.7:
        change = r.choice(["a = %s" % value(r, 0), "a = %s" % value(r, 0), "a = a + 6", "b = %s" % value(r), "b = b", "x = %s" % value(r), "y = %s, b = b + 1" % value(r), "x = y, y = x", "a = %s, x = %s" % (value(r, 0), value(r)), "a = a, b = b, x = x, y = y"])
        return "update %s set %s where a = %s" % (t, change, value(r, 0))
    if k < 0.75:
        return "update %s set %s = %s" % (t, r.choice("xy"), value(r, 0.5))
    if k < 0.95:
        return "delete from %s where a = %s" % (t, value(r, 0))
    return "delete from %s where a > %d" % (t, r.randint(1, 5))


def script(r):
    out, tables = family(r)
    looks = ["select * from %s order by a" % t for t in tables]
    crowd = r.random() < 0.5
    out += [statement(r, tables[: 1 + i // 4]) for i in range(10)]
    for i in range(r.randint(10, 40)):
        k = r.random()
        if k < 0.15:
            s = r.choice(["begin", "begin", "begin isolation level repeatable read"])
        elif k < 0.3:
            s = r.choice(["commit", "commit", "rollback"])
        elif k < 0.37:
            s = r.choice(["savepoint x", "rollback to x"])
        elif k < 0.39 and any(" deferrable" in x for x in out):
            s = "set constraints %s %s" % (r.choice(["all", "all", "%s_%s_fkey" % (r.choice(tables), r.choice("xy"))]), r.choice(["deferred", "immediate"]))
        elif k < 0.42:
            s = r.choice(["truncate %s", "truncate %s cascade", "truncate %s", "drop index if exists %s_x_idx"]) % r.choice(tables)
        elif k < 0.5:
            s = r.choice(looks)
        else:
            s = statement(r, tables, crowd)
        out.append(("@%d " % r.randint(1, 3) if crowd else "") + s)
    if crowd:
        out += ["@%d commit" % i for i in (1, 2, 3, 1, 2, 3)]
    else:
        out.append("commit")
    return out + looks
