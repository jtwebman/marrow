"""Scripts with sequences, identity and generated columns for sql_diff.py: some chosen ones, and random ones."""

START = "discard sequences"
WORDS = "create table w (a int, b text); insert into w values (1, 'c'), (2, 'a'), (3, 'b'), (4, 'a')".split("; ")

CHOSEN = [
    [START, "select lastval()", "create sequence s", "select currval('s')", "select nextval('s')", "select nextval('s'), nextval('s')", "select currval('s'), lastval()", "select nextval('public.s'), nextval('\"s\"'), nextval(' S ')",
     "select setval('s', 40)", "select currval('s'), nextval('s')", "select setval('s', 50, false)", "select currval('s')", "select nextval('s')", "select setval('s', 0)", "select setval('s', null), setval(null, 3), nextval(null), currval(null)", "select setval('s', 7, null)",
     "select nextval('nope')", "select nextval('no.pe')", "select currval('nope')", "select nextval('')", "select nextval('a.b.c.d')", "create table t (a int)", "select nextval('t')", "select nextval('s'::regclass), nextval('s'::text)",
     "@2 discard sequences", "@2 select currval('s')", "@2 select lastval()", "@2 select nextval('s')", "select nextval('s'), currval('s')", "@2 select currval('s'), lastval()", "discard sequences", "select currval('s')", "select lastval()", "select nextval('s')", "discard all", "select currval('s')",
     "drop sequence s", "select nextval('s')", "drop sequence s", "drop sequence if exists s, t", "select nextval(x) from (values ('s'), ('public.s')) v (x)"],
    [START, "create sequence s increment -1", "select nextval('s'), nextval('s')", "alter sequence s increment by 5 minvalue -10 maxvalue 10 restart", "select nextval('s'), nextval('s'), nextval('s')", "values (nextval('s')), (nextval('s'))", "select nextval('s'), nextval('s'), nextval('s')", "alter sequence s cycle", "select nextval('s'), nextval('s')",
     "alter sequence s restart with 11", "alter sequence s restart with 9", "select nextval('s'), nextval('s')", "alter sequence s start with 3", "alter sequence s restart", "select nextval('s')", "alter sequence s maxvalue 2", "alter sequence s as smallint no maxvalue no minvalue no cycle", "select nextval('s')", "select setval('s', 40000)", "select setval('s', 32767)", "select nextval('s')", "alter sequence s cache 0", "alter sequence s increment 0", "alter sequence nope restart", "alter sequence if exists nope restart", "alter sequence s"],
    [START, "create sequence s as smallint maxvalue 40000", "create sequence s as text", "create sequence s minvalue 5 maxvalue 5", "create sequence s start 0", "create sequence s start 11 maxvalue 10", "create sequence s increment 1 increment 2", "create sequence s owned by nope.a", "create sequence s owned by a", "create table t (a int)", "create sequence s owned by t.nope", "create sequence s owned by t.a", "create sequence s", "create sequence if not exists s", "create sequence t",
     "select pg_get_serial_sequence('t', 'a')", "select pg_get_serial_sequence('t', 'b')", "select pg_get_serial_sequence('u', 'b')", "select pg_get_serial_sequence('t', null)", "alter sequence s owned by none", "select pg_get_serial_sequence('t', 'a')", "alter sequence s owned by t.a", "drop table t", "select nextval('s')", "create table s (a int)", "drop sequence s", "alter sequence s restart"],
    # rolled back and committed
    [START, "create sequence s", "begin", "select nextval('s')", "rollback", "select nextval('s')", "begin", "alter sequence s restart with 100", "select nextval('s')", "rollback", "select nextval('s')", "begin", "select setval('s', 200)", "rollback", "select nextval('s')", "begin", "savepoint x", "select nextval('s')", "rollback to x", "select nextval('s'), currval('s')", "commit",
     "begin", "create sequence q", "select nextval('q')", "rollback", "select nextval('q')", "begin", "drop sequence s", "select nextval('s')", "rollback", "select nextval('s')", "begin read only", "select nextval('s')", "rollback", "begin read only", "select setval('s', 1)", "rollback", "begin read only", "select currval('s'), lastval()", "commit"],
    # two at once
    [START, "create sequence s", "@2 discard sequences", "begin", "select nextval('s')", "@2 select nextval('s')", "@2 begin", "@2 select nextval('s')", "select nextval('s')", "@2 rollback", "rollback", "select nextval('s')", "begin", "alter sequence s restart", "@2 select nextval('s')", "commit", "@2 select nextval('s')", "begin", "select nextval('s')", "@2 drop sequence s", "commit", "select nextval('s')", "@2 select currval('s')"],
    # serial
    [START, "create table t (a serial primary key, b text)", "insert into t (b) values ('x'), ('y') returning *", "insert into t values (default, 'z') returning a", "insert into t values (4, 'taken')", "insert into t (b) values ('no')", "insert into t (b) values ('yes') returning a", "select currval('t_a_seq'), lastval(), currval(pg_get_serial_sequence('t', 'a'))", "insert into t (b) select b from t order by a returning *", "update t set a = default where a = 1 returning a",
     "insert into t values (null, 'q')", "drop sequence t_a_seq", "alter sequence t_a_seq owned by none", "drop table t", "select nextval('t_a_seq')", "create table t (a serial, b serial, c smallserial, d bigserial, e serial4, f serial2, g serial8)", "insert into t default values", "insert into t default values returning *", "select nextval('t_a_seq1')", "create table u (a serial default 5)", "create table u (a serial null)", "create table u (a serial[])", "truncate t", "insert into t default values returning a, b", "truncate t restart identity", "insert into t default values returning a, b", "begin", "truncate t restart identity", "insert into t default values returning a, b", "rollback", "insert into t default values returning a, b", "truncate t continue identity", "insert into t default values returning a, b"],
    # names that are taken
    [START, "create sequence t_a_seq", "create table t (a serial)", "insert into t default values returning a", "select nextval('t_a_seq1'), nextval('t_a_seq')", "create sequence s", "create table u (a int default nextval('s'), b int default nextval('nope'))", "create table u (a int default nextval('s') * 10, b int default 1)", "insert into u values (default, 3), (7, default), (default, default) returning *", "drop sequence s", "drop sequence s cascade", "insert into u default values returning *", "insert into u (a) values (default) returning *"],
    # identity
    [START, "create table t (a int generated always as identity, b text)", "insert into t (b) values ('x') returning *", "insert into t values (5, 'x')", "insert into t values (default, 'y') returning *", "insert into t values (default, 'y'), (3, 'z')", "insert into t overriding system value values (9, 'x') returning *", "insert into t overriding user value values (9, 'x') returning *", "insert into t overriding user value values (default, 'x'), (4, 'y') returning *", "insert into t (a) select 3", "insert into t (a, b) overriding user value select 3, 'c' returning *", "insert into t (b, a) overriding system value select 'd', 30 returning *",
     "insert into t (a, b) overriding user value select 77, x from (values ('p'), ('q')) v (x) returning *", "update t set a = 4", "update t set a = default where b = 'x' returning *", "update t set b = 'n' where a = 1 returning *", "insert into t values (null, 'x')", "insert into t overriding system value values (null, 'x')", "select pg_get_serial_sequence('t', 'a')", "alter sequence t_a_seq restart with 100", "alter sequence t_a_seq owned by none", "drop sequence t_a_seq", "insert into t default values returning a", "truncate t restart identity", "insert into t default values returning a", "drop table t", "select nextval('t_a_seq')"],
    [START, "create table t (a bigint generated by default as identity (start 10 increment 5 maxvalue 22) primary key, b text default 'd')", "insert into t default values returning *", "insert into t values (1, 'x') returning *", "insert into t overriding user value values (2, 'x') returning *", "insert into t overriding user value values (2, 'y') returning *", "insert into t default values returning *", "update t set a = 3 where a = 1 returning *", "select * from t order by a",
     "create table u (a text generated always as identity)", "create table u (a int generated always as identity generated always as identity)", "create table u (a int default 3 generated always as identity)", "create table u (a int generated always as identity null)", "create table u (a serial generated always as identity)", "create table u (a smallint generated always as identity (maxvalue 40000))", "create table u (a int generated always as identity (sequence name q start 3), b int generated by default as identity (cycle maxvalue 2))", "insert into u default values", "insert into u default values", "insert into u default values returning *", "select nextval('q')", "create table v (a int generated always as identity (sequence name public.v2))", "insert into v default values returning a"],
    # generated
    [START, "create table t (a int, b int generated always as (a * 2) stored, c text generated always as (coalesce(d, '?') || 'x') stored not null, d text)", "insert into t values (1) returning *", "insert into t (a, d) values (2, 'q'), (null, null) returning *", "insert into t (a, b) values (1, 2)", "insert into t (a, b) values (1, default) returning *", "insert into t values (1, default, default, 'k'), (2, default, default, 'l') returning *", "insert into t values (1, default), (2, 3)", "insert into t (b) select 1", "insert into t (a, b) overriding system value values (1, 2)", "insert into t (a, b) overriding user value values (1, 2)",
     "update t set a = a + 1 returning *", "update t set a = 5, d = 'm' where a = 2 returning old.*, new.*", "update t set b = 3", "update t set b = default returning *", "select * from t where b > 4 order by a, c", "delete from t where b = 10 returning b, c", "insert into t (a) values (2000000000)", "update t set a = 2000000000 where a is not null"],
    [START, "create table t (a int, b int generated always as (a * 2) stored unique check (b < 100), c int not null generated always as (nullif(a, 7)) stored)", "insert into t values (1), (2) returning *", "insert into t values (2)", "insert into t values (50)", "insert into t values (7)", "update t set a = 2 where a = 1", "update t set a = 7 where a = 1", "update t set a = 60 where a = 1", "update t set a = a + 10 returning *", "create table p (a int, b int generated always as (a + 1) stored primary key, c text)", "insert into p values (1, default, 'x'), (2, default, 'y')", "update p set a = 9 where b = 2 returning *", "update p set a = 9 where b = 3", "select * from p where b = 10", "update p set c = 'z' where b = 10 returning *"],
    [START, "create table t (a int generated always as (b) stored, b int generated always as (1) stored)", "create table t (a int generated always as (a) stored)", "create table t (a int generated always as (nope) stored)", "create table t (a int, b int generated always as (sum(a)) stored)", "create table t (a int, b timestamptz generated always as (now()) stored)", "create sequence s", "create table t (a int, b int generated always as (nextval('s')) stored)", "create table t (a int, b int default 3 generated always as (a) stored)", "create table t (a int, b int generated always as identity generated always as (a) stored)", "create table t (a int, b int generated by default as (a) stored)", "create table t (a int, b text generated always as (a) stored)",
     "create table t (a int, b varchar(3) generated always as (a::text) stored)", "insert into t values (123) returning *", "insert into t values (1234)", "create table u (a text, b int generated always as (a::int) stored)", "insert into u values ('x')", "insert into u values ('5') returning *"],
    # everywhere a number can be asked for
    [START, "create sequence s", "create sequence q start 100"] + WORDS + ["select a, nextval('s') from w", "select nextval('s'), b from w order by b, a", "select nextval('s') from w limit 2", "select nextval('s')", "select nextval('s'), a from w order by a desc limit 2", "select nextval('s')", "select a from w where nextval('s') % 2 = 0", "select currval('s'), nextval('q') from w where a < 3", "select nextval('s') + nextval('q'), currval('s') from w order by a", "select case when a > 2 then nextval('s') else -a end from w order by a", "select coalesce(a, nextval('s')) from w order by a", "select currval('s')",
     "select a from w order by nextval('s') desc", "select sum(nextval('s')) from w", "select nextval('s'), count(*) from w", "select b, count(*), nextval('s') from w group by b order by b", "select b from w group by b having nextval('s') > 0 order by b", "select nextval('s'), nextval('s') from w offset 3", "select currval('s')", "values (nextval('s')), (nextval('s')), (0)", "insert into w values (nextval('s'), 'n'), (nextval('s'), 'm') returning a, nextval('s')", "insert into w select nextval('s'), b from w where a < 3 returning *", "update w set a = nextval('s') where b = 'n' returning a, nextval('q')",
     "update w set a = nextval('s') + a where nextval('q') > 0 and b = 'm' returning a", "delete from w where nextval('s') > 0 and b = 'c' returning nextval('s')", "select setval('s', max(a)) from w", "select nextval('s')", "select setval('s', a) from w order by a", "select nextval('s')", "select setval('s', coalesce(max(a), 1), max(a) is not null) from w where a < 0", "select nextval('s')", "select x.a, nextval('s') from w x join w y on x.a = y.a order by x.a", "select x.a, y.a, nextval('s') from w x left join w y on x.a = y.a + 1 order by x.a", "select count(*) from w x join w y on x.a = y.a and nextval('s') > 0", "select distinct b, nextval('q') > 0 from w order by b", "select nextval('s') / 0", "select nextval('s')", "select a, nextval('s') from w where a = nextval('q')", "select nextval(b) from w", "select nextval('s') as x from w order by x desc", "select nextval('s') as x, a from w order by a limit nextval('q')"],
    # rows that fail take their numbers with them
    [START, "create table t (a serial, b int check (b < 5), c int not null default 0)", "insert into t (b) values (9)", "insert into t (b) values (1) returning a", "insert into t (b, c) values (1, null)", "insert into t (b) values (2) returning a", "begin", "insert into t (b) values (3) returning a", "insert into t (b) values (9)", "rollback", "insert into t (b) values (3) returning a"],
    # a value that fails, before or after the row's number
    [START, "create table t (a int generated always as identity, b int, c int default 7)", "create sequence s", "insert into t (b) values (currval('s'))", "insert into t (b) values (0) returning a", "insert into t (b) values (currval('s')), (1)", "insert into t (b) values (0) returning a",
     "insert into t (b) values (1), (currval('s'))", "insert into t (b) values (0) returning a", "insert into t (b) values (1), (2), (currval('s')), (3)", "insert into t (b) values (0) returning a", "insert into t (b) select currval('s')", "insert into t (b) values (0) returning a",
     "insert into t (b) select currval('s') from generate_series(1, 3)", "insert into t (b) values (0) returning a", "insert into t (b) values (1), (currval('t_a_seq')) returning a, b", "insert into t (b) values (currval('t_a_seq')) returning a, b", "insert into t (b) values (currval('t_a_seq')), (currval('t_a_seq')) returning a, b",
     "insert into t (b) select currval('t_a_seq') returning a, b", "insert into t (b) select currval('t_a_seq') from generate_series(1, 2) returning a, b", "insert into t (b) values (1 / (select 0))", "insert into t (b) values (0) returning a", "insert into t (b) values (1), (1 / (select 0))", "insert into t (b) values (0) returning a"],
    [START, "create table t (b int, a serial, c int)", "create sequence s", "insert into t (b, c) values (1, currval('s'))", "insert into t (b) values (0) returning a", "insert into t (b) values (currval('s'))", "insert into t (b) values (0) returning a", "insert into t (b, c) values (1, currval('s')), (2, 3)", "insert into t (b) values (0) returning a",
     "insert into t (b, c) values (currval('t_a_seq'), currval('t_a_seq')) returning *", "insert into t values (currval('t_a_seq'), default, currval('t_a_seq')) returning *", "insert into t values (currval('t_a_seq'), default, currval('t_a_seq')), (currval('t_a_seq'), default, currval('t_a_seq')) returning *", "insert into t (c, b) values (nextval('t_a_seq'), nextval('t_a_seq')) returning *",
     "insert into t (c, b) values (nextval('t_a_seq'), nextval('t_a_seq')), (nextval('t_a_seq'), nextval('t_a_seq')) returning *", "insert into t (c, b) select nextval('t_a_seq'), nextval('t_a_seq') returning *", "insert into t values (1, nextval('s'), default), (2, default, currval('s')), (3, default, nextval('s')) returning *",
     "insert into t (b, c) values (1, currval('s')) on conflict do nothing returning *", "insert into t (b, c) values (9, 2147483648)", "insert into t (b) values (0) returning a", "insert into t (b, c) values (9, 2147483648), (1, 1)", "insert into t (b) values (0) returning a", "prepare p (int8) as insert into t (b, c) values (1, $1), (2, 2)", "execute p (2147483648)", "insert into t (b) values (0) returning a"],
    [START, "create table t (a int generated by default as identity, b int, c int)", "create sequence s"] + [x for row in [
        "(default, currval('s'), 1)", "(1, currval('s'), 1), (default, 1, 1)", "(default, currval('s'), 1), (default, 1, 1)", "(default, 1, 1), (default, currval('s'), 1)", "(default, 1, 1), (100, currval('s'), 1)", "(default, 1, 1), (default, 2, 1), (default, 3, currval('s'))", "(default, 1 / (b - b), 1)", "(default, 1 / (select 0), 1), (default, 1, 1)"
    ] for x in ("insert into t values " + row, "insert into t (b) values (0) returning a", "insert into t (b, a, c) values " + row, "insert into t (b) values (0) returning a")] + ["insert into t (b, a) values (currval('s'), default), (1, default)", "insert into t (b) values (0) returning a", "insert into t (b, a) values (1, default), (currval('s'), default)", "insert into t (b) values (0) returning a", "insert into t (b, a) values (currval('s'), default)", "insert into t (b) values (0) returning a",
     "insert into t (b, c) values (1, 1), (nextval('s'), currval('t_a_seq')), (nextval('s'), currval('nope'))", "insert into t (b) values (nextval('s')), (nextval('s')) returning a, b", "insert into t (b, a) values (currval('t_a_seq'), default), (currval('t_a_seq'), default) returning a, b", "insert into t (a, b) values (default, currval('t_a_seq')), (default, currval('t_a_seq')) returning a, b",
     "create table u (a serial, b int, c int default currval('s'), d int default nextval('s'))", "insert into u (b) values (1), (2) returning *", "insert into u (b, c) values (1, default), (2, 5) returning *", "discard sequences", "insert into u (b) values (1), (2) returning *", "insert into u (c, b) values (1, 1) returning *", "insert into u (b, c) values (1, default), (2, 5)", "insert into u (c, b) values (1, 1) returning *"],
    [START, "create sequence s"] + [x for own in ["always", "by default"] for x in ["drop table if exists t", "create table t (a int generated %s as identity, b int)" % own, "insert into t values (default, 1 / (select 0)), (default, 1)", "insert into t (b) values (0) returning a", "insert into t values (default, currval('t_a_seq')), (default, currval('t_a_seq')) returning a, b",
     "insert into t overriding system value values (default, currval('t_a_seq')), (default, currval('t_a_seq')) returning a, b", "insert into t overriding user value values (default, currval('t_a_seq')), (default, currval('t_a_seq')) returning a, b", "insert into t (a) values (default), (default) returning a, b", "insert into t (b, a) values (currval('t_a_seq'), default), (3, default) returning a, b"]],
    # who holds what
    [START, "create sequence s", "begin", "select nextval('s')", "@2 alter sequence s restart", "@3 select nextval('s')", "commit", "@2 select nextval('s')", "@3 select nextval('s')", "begin", "@2 begin", "select nextval('s')", "@2 select nextval('s')", "@2 select setval('s', 90)", "select nextval('s')", "commit", "@2 commit", "create table t (a int default nextval('s'))", "begin", "insert into t default values returning a", "@2 insert into t default values returning a", "commit", "select * from t order by a"],
    [START, "create schema x", "create schema y", "create sequence x.s start 5", "create sequence y.s start 50", "select nextval('x.s'), nextval('y.s')", "set search_path = x", "select nextval('s')", "create table t (a int default nextval('s'))", "insert into t default values returning a", "set search_path = y", "select nextval('s')", "insert into x.t default values returning a", "select pg_get_serial_sequence('x.t', 'a')", "reset search_path", "drop schema x", "drop schema y cascade", "drop schema x cascade", "select nextval('x.s')"],
    # in queries inside queries: once if they're given nothing, and otherwise anew for each row
    [START, "create sequence s"] + WORDS + ["select (select nextval('s')) from w", "select (select nextval('s')), (select nextval('s')) from w", "select a, (select nextval('s') + w.a * 0) from w", "select a, (select nextval('s') where v.a > 0), (select nextval('s') where v.a > 0) from (values (1), (1), (1)) v (a)", "select a, (select (select nextval('s')) + w.a * 0) from w", "select a, (select (select nextval('s') + w.a * 0)) from w", "select (select sum((select nextval('s') + w.a * 0 + v.b * 0)) from (values (1), (2)) v (b)) from w", "select a, (select max(x) from (select (select nextval('s') + w.a * 0) x from (values (1), (2)) v (b)) y) from w",
     "select exists (select nextval('s')), nextval('s')", "select exists (select 1 where nextval('s') > 0), nextval('s')", "select a, exists (select nextval('s') from w x where x.a = w.a) from w", "select nextval('s')", "select exists (select 1 from (select nextval('s') from w) x)", "select nextval('s')", "select a from w where (select nextval('s')) > 0", "select nextval('s')", "select a from w where (select nextval('s') + w.a * 0) % 2 = 0", "select nextval('s')", "select a from w where a in (select nextval('s') - 40 from w x) order by a", "select nextval('s')", "select a from w where a in (select nextval('s') * 0 + w.a)", "select nextval('s')",
     "select array(select nextval('s') from w), a from w", "select array(select nextval('s') + w.a * 0 from (values (1), (2)) v (b)), a from w", "select sum((select nextval('s'))) from w", "select sum((select nextval('s') + w.a * 0)) from w", "select nextval('s')", "select case when a > 2 then (select nextval('s')) end from w", "select case when a > 2 then (select nextval('s') + w.a * 0) end from w", "select nextval('s')", "select distinct (select nextval('s')) from w", "select a, (select nextval('s') + w.a * 0) from w order by (select nextval('s') + w.a * 0) desc", "select (select nextval('s') + w.a * 0) from w group by (select nextval('s') + w.a * 0) order by 1", "select nextval('s')", "select (select nextval('s') from w)", "select a from w order by a limit (select nextval('s') * 0 + 2)", "select nextval('s')", "select x.a, (select nextval('s') + x.a * 0) from w x join w y on x.a = y.a order by x.a", "select nextval('s') from w group by b having (select nextval('s')) > 0", "insert into w select (select nextval('s') + w.a * 0), b from w returning a, b", "insert into w values ((select nextval('s')), 'v'), ((select nextval('s')), (select nextval('s'))::text) returning *", "select currval('s')", "select (select sum((select w.a + 0)) from (values (1), (2)) v (b)) from w"],
    # in a FROM, where they're worked out even if nobody reads them
    [START, "create sequence s"] + WORDS + ["select n, n from (select nextval('s') n from w) x", "select a from (select a, nextval('s') n from w) x", "select nextval('s')", "select a from (select a, 1 / (a - a) z, nextval('s') n from w where a < 0) x", "select n from (select nextval('s') n from w) x limit 1", "select nextval('s')", "select n from (select nextval('s') n from w) x where n % 2 = 0", "select nextval('s')", "select count(*) from (select nextval('s') from w) x", "select nextval('s')", "select 1 from (select a from w order by nextval('s')) x", "select nextval('s')", "select n, n from (select nextval('s') n) x", "select 1 from (select nextval('s') n) x", "select nextval('s')",
     "select 1 from (select n from (select nextval('s') n from w) y) x", "select nextval('s')", "select 1 from (values (nextval('s')), (nextval('s'))) x", "select nextval('s')", "select b from (values (nextval('s'), 1), (nextval('s'), 2)) x (a, b)", "select nextval('s')", "select 1 from (select (select nextval('s') + w.a * 0) from w) x", "select nextval('s')", "select a, n from w, lateral (select nextval('s') + a * 0 n) x", "select a, n from w, lateral (select nextval('s') n) x", "select w.a from w, lateral (select nextval('s') + w.a * 0 n) x", "select nextval('s')", "select w.a, x.n from w left join (select a, nextval('s') n from w) x on x.a = w.a order by 1",
     "select nextval('s') union all select nextval('s') from w", "select nextval('s') union select nextval('s') from w order by 1", "select 1 from (select nextval('s') union select nextval('s')) x", "select nextval('s')", "select 1 from (select nextval('s'), 2 union all select nextval('s'), 3) x", "select nextval('s')", "select a from (select a, nextval('s') from w union all select a, 7 from w) x order by a", "select nextval('s')", "select nextval('s') n from w union all select 0 limit 2", "select nextval('s')", "insert into w select nextval('s'), n::text from (select nextval('s') n from w) x returning *", "select a, nextval('s') from (select a from w where a < 4 order by a desc) x order by a", "select nextval('s')", "select b, n from (select b, count(*), nextval('s') n from w where a < 4 group by b order by b) x", "select nextval('s')"],
]


class Table:
    def __init__(self, name):
        self.name, self.columns, self.made = name, ["a", "b", "c"], None


def options(r, new):
    out = []
    if r.random() < 0.4:
        out.append("increment %s" % r.choice(["1", "2", "3", "-1", "-2", "7", "by 5"]))
    if r.random() < 0.2:
        out.append(r.choice(["no maxvalue", "maxvalue %d" % r.randint(3, 60)]))
    if r.random() < 0.2:
        out.append(r.choice(["no minvalue", "minvalue %d" % r.randint(-60, 2)]))
    if r.random() < 0.3:
        out.append(r.choice(["cycle", "cycle", "no cycle"]))
    # Stock leaves out numbers where sessions take several at once.
    if r.random() < 0.1:
        out.append("cache 1")
    if r.random() < 0.25:
        out.append("start %d" % r.randint(-5, 30))
    if not new and r.random() < 0.6:
        out.append(r.choice(["restart", "restart with %d" % r.randint(-5, 40)]))
    r.shuffle(out)
    return " ".join(out)


def number(r):
    s = r.choice(["s", "s", "q"])
    return r.choice(["nextval('%s')" % s] * 6 + ["currval('%s')" % s, "nextval('public.%s'::regclass)" % s])


def expression(r):
    n = number(r)
    return r.choice([n, n, n + " + 1", "case when a > 3 then %s else -1 end" % n, "coalesce(a, %s)" % n, "%s * 0 + a" % n, "a"])


def column(r, name):
    return r.choice([name + " int"] * 2 + [name + " serial", name + " bigserial", name + " int default nextval('s')", name + " int default nextval('q') * 100", name + " int generated always as identity", name + " bigint generated by default as identity (%s)" % options(r, True), name + " int generated always as (coalesce(k, 0) * 3) stored", name + " text generated always as (w || k) stored"])


def new_table(r, name):
    return "create table %s (k int%s, %s, %s, w text default 'w')" % (name, r.choice(["", " primary key", " unique", " not null", " check (k < 40)"]), column(r, "a"), column(r, "b"))


def values(r):
    return r.choice(["%d" % r.randint(1, 60), "default", "default", "null", number(r)])


def change(r):
    t = r.choice(["t", "t", "u"])
    k = r.random()
    returning = r.choice(["", " returning *", " returning *", " returning a, b, " + number(r), " returning currval('s'), a"])
    if k < 0.45:
        cols = r.sample(["k", "a", "b", "w"], r.randint(1, 4))
        how = r.choice([""] * 4 + [" overriding system value", " overriding user value"])
        # Stock works out the values that USER leaves out.
        value = values if "user" not in how else lambda r: r.choice(["default", str(r.randint(1, 60))])
        rows = ["(%s)" % ", ".join(r.choice(["'v'", "default"]) if c == "w" else str(r.randint(1, 60)) if c == "k" else value(r) for c in cols) for _ in range(r.randint(1, 3))]
        return "insert into %s (%s)%s values %s%s" % (t, ", ".join(cols), how, ", ".join(rows), returning)
    if k < 0.55:
        return "insert into %s (k, %s)%s select k + %d, %s from %s order by k, a, b limit 4%s" % (t, r.choice("ab"), r.choice(["", "", " overriding system value", " overriding user value"]), r.randint(1, 60), r.choice([number(r), "k"]), "u" if t == "t" else "t", returning)
    if k < 0.65:
        return "insert into %s default values%s" % (t, returning)
    if k < 0.9:
        return "update %s set %s = %s where k = %d%s" % (t, r.choice("kabw"), r.choice(["default", "k + 1", number(r)]), r.randint(1, 60), returning)
    return "delete from %s where k = %d%s" % (t, r.randint(1, 60), returning)


def asked(r):
    return r.choice(["%s"] * 4 + ["(select %s)", "(select max(n) from (values (%s), (1)) v (n))"]) % number(r)


def question(r):
    t = r.choice(["t", "t", "u"])
    k = r.random()
    if k < 0.3:
        return "select " + ", ".join(asked(r) for _ in range(r.randint(1, 3)))
    if k < 0.45:
        # A query is asked before the rows are sorted, and `currval` tells whether they had to be.
        n = r.choice([number, number, lambda r: "(select nextval('%s'))" % r.choice("sq")])
        return "select %s from %s order by k, a, b limit %d%s" % (", ".join(["k", n(r), n(r)][: r.randint(1, 3)]), t, r.randint(1, 4), r.choice(["", "", " offset 1", " offset 3"]))
    if k < 0.55:
        return "select setval('%s', %s%s)" % (r.choice("sq"), r.randint(-10, 70), r.choice(["", ", false", ", true"]))
    if k < 0.65:
        return "select setval('%s', coalesce(max(k), 1)) from %s" % (r.choice("sq"), t)
    if k < 0.72:
        return "select w, count(*), %s from %s group by w order by w" % (asked(r), t)
    if k < 0.8:
        return "select count(*), sum(%s) from %s" % (asked(r), t)
    if k < 0.86:
        return "select pg_get_serial_sequence('%s', '%s')" % (t, r.choice("ab"))
    if k < 0.93:
        return "select x.n, currval('s') from (select k, %s n from %s order by k, a, b limit %d) x limit %d" % (asked(r), t, r.randint(1, 5), r.randint(1, 3))
    return "select * from %s order by k, a, b" % t


def failing_inserts(r):
    """Rows of which some may fail before or after they took their numbers, and what the next number is then."""
    own = r.choice(["serial", "int generated by default as identity", "int generated always as identity"])
    columns = ["a " + own, "b int", "c int" + r.choice(["", " default currval('s')", " default 7", " default nextval('s')"])]
    r.shuffle(columns)
    out = [START, "create sequence s", "create table t (%s)" % ", ".join(columns), "create table two (n int)", "insert into two values (1), (2)"]
    for _ in range(12):
        if r.random() < 0.15:
            out.append(r.choice(["discard sequences", "select nextval('s')"]))
        names = r.sample(["a", "b", "c"], r.randint(1, 3))

        def value(name, plain):
            if name == "a":
                return r.choice(["default", "currval('t_a_seq') + 100"]) if plain and "always" not in own else "default" if plain else "currval('t_a_seq')"
            return r.choice(["1", "2", "currval('s')", "currval('t_a_seq')", "nextval('s')", "1 / (select 0)", "(select n from two)", "(select currval('s'))"] + (["default"] * 2 if plain else []))

        if r.random() < 0.7:
            rows = ", ".join("(%s)" % ", ".join(value(n, True) for n in names) for _ in range(r.randint(1, 3)))
            source = "values " + rows
        else:
            # Without the OFFSET, stock works out some of these together with the defaults, and then a row that fails may have its number.
            names = [n for n in names if n != "a"] or ["b"]
            one = lambda: "select " + ", ".join(value(n, False) for n in names) + r.choice(["", " from two", " from two where n > 1", " from two order by n desc"]) + " offset 0"
            source = one() if r.random() < 0.7 else "(%s) union all (%s)" % (one(), one())
        out.append("insert into t (%s) %s%s%s%s" % (", ".join(names), r.choice(["", "", "", "overriding user value ", "overriding system value "]), source, r.choice(["", " on conflict do nothing"]), r.choice(["", " returning *", " returning a, currval('s')", " returning nextval('s')"])))
        out += ["select nextval('t_a_seq')", "select currval('s')"]
    return out


def script(r):
    """One client's statements, or those of two that never hold each other up, or that do."""
    if r.random() < 0.3:
        return failing_inserts(r)
    out = [START, "@2 discard sequences", "create sequence s " + options(r, True), "create sequence q " + options(r, True), new_table(r, "t"), new_table(r, "u")]
    crowd = r.random() < 0.5
    for _ in range(r.randint(8, 24)):
        k = r.random()
        if k < 0.45:
            line = change(r)
        elif k < 0.75:
            line = question(r)
        elif k < 0.83:
            line = "alter sequence %s %s" % (r.choice(["s", "q", "t_a_seq", "t_b_seq"]), options(r, False) or "restart")
        elif k < 0.86:
            line = r.choice(["truncate t", "truncate t restart identity", "truncate t, u restart identity", "drop sequence s", "drop sequence if exists q cascade", "create sequence if not exists s", "drop table u", "discard sequences"])
        else:
            line = r.choice(["begin", "begin", "commit", "commit", "rollback", "savepoint x", "rollback to x"])
        out.append(("@%d " % r.choice([1, 2]) if crowd else "") + line)
    return out
