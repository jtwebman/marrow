"""Scripts about ALTER TABLE, for sql_diff.py: chosen ones, and random ones of one or several clients."""

T = ["create table t (a int primary key, b int, c text)", "insert into t values (1, 10, 'x'), (2, 20, 'y'), (3, null, 'z')"]
U = ["create table t (a int, b int, c text)", "insert into t values (3, 30, 'z'), (1, 10, 'x'), (2, 20, 'y')"]
SEE = ["select * from t order by a"]
P = ["create table p (a int primary key, b int unique)", "create table c (x int, y int)", "insert into p values (1, 10), (2, 20), (3, 30)", "insert into c values (1, 10), (2, 1), (null, 7)"]
BOTH = ["select * from p order by a", "select * from c order by x, y"]

CHOSEN = [
    # other types
    ["create type mood as enum ('sad', 'ok')", "create table t (a mood[], b mood, c int, primary key (a), unique (b))", "insert into t values ('{sad}', 'ok', 1), ('{ok,null}', 'sad', 2)", "create index i on t (b, a)", "alter table t alter a type text, alter b type varchar(3)", "select * from t order by a", "alter table t alter a type mood[] using a::mood[], alter b type mood using 'ok'", "alter table t alter a type mood[] using a::mood[], alter b type mood using b::mood", "select * from t order by a", "select a from t where b = 'ok'", "drop type mood", "drop type mood cascade", "select * from t"],
    ["create table t (a int primary key, b text, c varchar(5), d numeric(6,2) default 5, e text default '7')", "insert into t values (1, '10', 'x', 1.25), (2, '-3', null, null)", "alter table t alter b type int", "alter table t alter b type int using b", "alter table t alter b type int using b::int", "select * from t order by b", "alter table t alter c type varchar(20), alter d type numeric(8,2)", "update t set c = repeat('y', 15), d = 123456.78 where a = 2", "alter table t alter c type varchar(3)", "alter table t alter c type varchar(3) using c::varchar(3)", "alter table t alter d type int", "select * from t order by a", "alter table t alter e type int", "alter table t alter e drop default, alter e type int using e::int, alter e set default 9", "insert into t (a) values (3)", "select * from t order by a"],
    ["create table t (a text default '5')", "insert into t values (default), ('x')", "alter table t alter a type int using length(a)", "alter table t alter a drop default", "alter table t alter a type int using length(a)", "select * from t order by 1", "alter table t alter a set default 7", "alter table t alter a type text", "insert into t values (default)", "select * from t order by 1", "alter table t alter a type varchar(1)", "alter table t alter a set default 'long'", "alter table t alter a type varchar(2)", "insert into t values (default)"],
    ["create table t (a int, b int default 3)", "insert into t values (1), (2)", "alter table t alter b type bool", "alter table t alter b type bool using b > 2", "alter table t alter b type text", "alter table t alter b drop default, alter b type bool using b > 2", "select * from t order by a", "alter table t alter b type int using b::int", "alter table t alter b type float8, alter a type numeric(4,1)", "select * from t order by a", "insert into t values (1.25, 1.5)", "select * from t order by a"],
    ["create table t (id int primary key, x text)", "create table u (id int primary key, t int references t on delete cascade)", "insert into t select i, i::text from generate_series(1, 5) i", "insert into u values (1, 1), (2, 5), (3, null)", "alter table t alter id type bigint", "insert into t values (5000000000, 'big')", "insert into u values (4, 7)", "insert into u values (4, 4)", "alter table u alter t type bigint", "insert into u values (5, 5000000000)", "alter table t alter id type int", "delete from t where id > 5", "alter table t alter id type int", "alter table t alter id type text", "alter table t alter id type int using id + 1", "alter table t alter id type int using 7 - id", "select * from t join u on u.t = t.id order by u.id", "alter table t alter id type int using 5", "alter table t alter id type int using nullif(id, 5)", "update t set id = 9 where id = 2", "alter table u alter t type numeric", "alter table u alter t type text", "delete from t where id = 6", "select * from u order by id"],
    ["create table t (a int unique, b int, check (a > b), constraint c check (b < 9))", "create index i on t (b desc) where a > 1", "create index j on t ((a + b))", "insert into t values (3, 1), (5, 2)", "alter table t alter a type bigint, alter b type bigint", "select * from t where b = 2", "select * from t where a + b = 7", "drop index j", "alter table t alter b type text", "alter table t alter b type numeric using b * 10", "alter table t alter b type numeric using -b", "insert into t values (-7, -8), (-9, -8)", "select * from t order by a", "select * from t where b = -2", "alter table t alter a type numeric(3,1)", "insert into t values (5, -20)", "insert into t values (5.04, -20)", "insert into t values (5.05, -20)", "select * from t order by a"],
    ["create table t (a text check (a <> 'x'), b text)", "create index on t (lower(b))", "create index on t (b text_pattern_ops)", "insert into t values ('1', 'B')", "alter table t alter a type int using 1", "alter table t alter a type varchar(9)", "insert into t values ('x', '')", "alter table t alter b type int using 5", "alter table t alter b type varchar(9)", "select * from t where lower(b) = 'b'", "insert into t values ('y', repeat('b', 10))", "drop index t_lower_idx", "alter table t alter b type int using 5", "drop index t_b_idx", "alter table t alter b type int using 5", "select * from t"],
    ["create table t (a int, b int generated always as (a * 2) stored, c int)", "insert into t values (1), (2)", "alter table t alter a type bigint", "alter table t alter b type int using 5", "alter table t alter b type text", "select * from t order by a", "alter table t alter b type date", "alter table t alter c type text, drop b", "alter table t alter a type numeric", "select * from t order by a"],
    ["create table t (id int generated always as identity, s serial, v text)", "insert into t (v) values ('a'), ('b')", "alter table t alter id type bigint", "alter table t alter s type bigint", "insert into t (v) values ('c')", "select * from t order by id", "alter table t alter id type text", "alter table t alter id type smallint", "select seqtypid::regtype, seqmax from pg_sequence order by 1, 2", "alter table t alter id type int, alter id set (increment 5), alter id set (restart 100)", "insert into t (v) values ('d'), ('e')", "select * from t order by id", "select setval('t_id_seq', 100000)", "alter table t alter id type smallint"],
    ["create table t (a int, b int, c int)", "insert into t values (1, 2, 3)", "alter table t alter a type int using b + c, drop b", "select * from t", "alter table t drop a, alter c type text using a::text", "select * from t", "alter table t alter c type int using c::int, add d int default 4, add e int generated always as (c + 1) stored, add check (c = 5)", "select * from t", "alter table t alter c type text, alter c type int", "alter table t alter d type int using d + 1, alter d type int using d * 10, alter d type int", "select * from t", "alter table t alter nope type int", "alter table t alter ctid type int", "alter table t alter c type nope", "alter table t alter c type int using nope", "alter table t alter c type int using sum(d)", "alter table t alter c type int using (select 1)", "alter table t alter c type int using generate_series(1, 2)", "alter table t alter c type int using count(*) over ()"],
    ["create table t (a text not null, b text collate \"C\" unique)", "insert into t values ('B', 'B'), ('a', 'a'), ('A', 'A')", "select b from t order by b", "alter table t alter b type text collate \"POSIX\"", "alter table t alter b type text collate \"en-x-icu\"", "select b from t order by b", "alter table t alter a type int collate \"C\" using 1", "alter table t alter a type text using nullif(a, 'a')", "alter table t alter a drop not null, alter a type text using nullif(a, 'a')", "select * from t order by b"],
    ["create table t (a timestamptz, b timestamp, c date, d time)", "set timezone = 'America/New_York'", "insert into t values ('2026-01-02 03:04:05.678+00', '2026-01-02 03:04:05.678', '2026-01-02', '03:04:05.678')", "alter table t alter a type timestamp, alter b type timestamptz, alter c type timestamp, alter d type time(1)", "select * from t", "alter table t alter a type date, alter b type timestamptz(1), alter c type timestamptz", "select * from t", "alter table t alter a type int", "alter table t alter a type timestamptz, alter d type interval", "select * from t"],
    ["create type mood as enum ('sad', 'ok')", "create table t (a text default 'ok' check (a <> 'no'), b text default 'ok')", "insert into t values ('sad', 'ok')", "alter table t alter b type mood using b::mood", "alter table t alter b drop default, alter b type mood using b::mood, alter b set default 'sad'", "insert into t values ('x')", "select * from t order by a", "alter table t alter a type mood using 'sad'", "alter table t drop constraint t_a_check, alter a drop default, alter a type mood using 'sad'", "alter table t alter b type text", "insert into t values ('ok')", "select a, b from t order by 1, 2", "alter table t alter b type mood[] using array[b::mood, 'ok']", "select * from t order by 1, 2"],
    ["create table t (a int primary key, b int)", "insert into t select i, i from generate_series(1, 50) i", "begin", "alter table t alter a type text", "select count(*), min(a), max(a) from t", "rollback", "select max(a) from t", "begin", "savepoint x", "alter table t alter b type text", "insert into t values (51, 'x')", "rollback to x", "insert into t values (51, 51)", "commit", "select max(b) from t", "@2 begin isolation level repeatable read", "@2 select sum(b) from t", "alter table t alter b type text using b || '!'", "@2 select sum(b) from t", "@2 commit", "@2 select max(b) from t"],
    ["create table t (a int primary key, up int references t, b int)", "insert into t values (1, null, 1), (2, 1, 1), (3, 2, 1)", "alter table t alter a type bigint", "alter table t alter up type bigint", "alter table t alter up type int using up + 1", "alter table t alter up type int using 3 - up, alter b type text", "select * from t order by a", "alter table t alter a type text, alter up type text", "alter table t alter a type int using 4 - a", "select * from t order by a"],
    # who runs the statement
    ["create schema s", "create table t (id int primary key, a text default current_user, b name default session_user, c text default current_database(), d text default current_schema, e name[] default current_schemas(true), f text default user, g varchar(30) default current_role, h text default 'by ' || current_user, i text default current_catalog)", "insert into t (id) values (1)", "set search_path = s, public", "insert into t (id) select 2", "insert into t (id, a, d) values (3, default, default) returning *", "update t set a = 'x', d = 'y'", "update t set d = default, a = default where id = 1 returning id, a, d", "alter table t add k text default current_schema(), add l text not null default current_user", "select id, a, b, d, e, g, h, k, l from t order by id", "set search_path = nope", "insert into public.t (id) values (4) returning a, d, k, l, e", "create table public.u (a text, b text generated always as (a || current_user) stored)", "create table public.u (a int, b text default current_schemas(null))", "insert into public.u values (1) returning *", "create index i on public.t (id) where a = current_user", "prepare p as insert into public.t (id) values ($1) returning a, d", "execute p (7)", "set search_path = s", "execute p (8)", "insert into public.t (id) values (8) on conflict (id) do update set d = default, a = excluded.a returning id, a, d"],
    ["create table t (a varchar(3) default current_user)", "insert into t values (default)", "insert into t values ('a')", "alter table t add b varchar(3) default current_user", "alter table t add b name default current_user unique", "select * from t", "alter table t alter a set default current_schema", "insert into t (b) values ('x')", "alter table t add c text default current_user check (c <> current_user)"],
    # what older rows have in a new column
    T + ["alter table t add d int, add e text"] + SEE + ["insert into t values (4, 40, 'q', 44, 'e')", "insert into t values (5, 50)", "insert into t (e, a) values ('only', 6)"] + SEE
    + ["update t set d = 7 where a = 1", "update t set b = b + 1", "update t set e = c where d is null returning *"] + SEE + ["select a from t where d is null order by a", "select count(d), count(*), max(e) from t", "delete from t where e is null returning *", "select t from t order by a", "select t.* from t order by a"],
    T + ["alter table t add d int unique", "insert into t values (4, 4, 'w', 5)", "insert into t values (5, 4, 'w', 5)", "update t set d = 5 where a = 1", "update t set d = 6 where a = 1"] + SEE + ["create index on t (d desc)", "select * from t where d = 6", "select a, d from t order by d desc nulls last, a"],
    # columns that go
    T + ["alter table t drop b"] + SEE + ["insert into t values (4, 'w')", "insert into t values (5, 'w', 1)", "insert into t (a, b) values (5, 1)", "update t set b = 1", "update t set c = 'new' where a = 1 returning *", "select b from t", "select t.b from t", "select * from t x (one, two) order by one", "select * from t x (one, two, three)"] + SEE + ["alter table t add b text"] + SEE + ["insert into t values (6, 'v', 'b')", "update t set b = c where a < 3"] + SEE,
    T + ["alter table t drop a"] + ["select * from t order by b", "insert into t values (10, 'x')", "insert into t values (10, 'x')", "select b, count(*) from t group by b order by b", "delete from t where b = 10", "select * from t order by b"],
    T + ["alter table t drop b, drop c, drop a", "select * from t", "select count(*) from t", "insert into t default values", "insert into t values (1)", "select from t", "alter table t add z int", "select * from t", "update t set z = 1", "select * from t"],
    ["create table t (a int, b int not null, c int check (c > 0), d int unique)", "insert into t values (1, 2, 3, 4)", "alter table t drop b, drop c, drop d", "insert into t values (5)", "select * from t order by a", "insert into t select * from t", "select * from t order by a", "alter table t add c int", "insert into t values (1, -1)", "select * from t order by a, c"],
    # what a dropped column had matters to nobody
    ["create table t (a int primary key, b int generated always as (a + 1) stored, c int)", "insert into t values (1, default, 3)", "alter table t alter b drop expression", "insert into t values (2, 7, 7)", "update t set a = 5 where a = 1", "select * from t order by a"],
    ["create table t (a int primary key, b int not null, c int default 5)", "alter table t alter b drop not null, alter c drop default, alter a set default 9", "insert into t values (1)", "insert into t default values", "select * from t order by a", "alter table t alter c set default a", "alter table t alter c set default 1 + 1", "insert into t (a) values (2)", "select * from t order by a"],
    ["create table t (a int not null, b int)", "insert into t values (5, 5)", "alter table t alter a add generated by default as identity (start 10)", "insert into t (b) values (1), (2)", "alter table t alter a set generated always", "insert into t values (1, 1)", "alter table t alter a restart with 3", "alter table t alter a set start 7 set increment 2 restart", "insert into t (b) values (3), (4)", "select * from t order by a", "alter table t alter a drop identity", "insert into t (b) values (3)", "insert into t values (1, 1)", "select * from t order by a"],
    # names, in everything that uses them
    ["create table t (a int primary key, b int check (b > 0), c int generated always as (b * 2) stored, d int default 3, constraint two check (t.a < public.t.b), unique (b))", "create index i on t ((b + a)) where b > 5", "alter table t rename b to \"B b\"", "insert into t values (1, 7)", "insert into t values (2, 0)", "insert into t values (2, 1)", "insert into t values (2, 7)", "select * from t where \"B b\" + a = 8 and \"B b\" > 5", "update t set \"B b\" = 9 returning *", "alter table t rename to u", "insert into t values (1, 7)", "insert into u values (3, 1)", "insert into u values (3, 30)", "select * from u order by a",
     "select conname, pg_get_constraintdef(oid) from pg_constraint where conrelid = 'u'::regclass order by conname", "select indexname, indexdef from pg_indexes where tablename = 'u' order by indexname", "select pg_get_expr(adbin, adrelid) from pg_attrdef where adrelid = 'u'::regclass order by adnum"],
    ["create table p (a int primary key)", "create table k (a int references p)", "insert into p values (1)", "insert into k values (1)", "alter table p rename a to id", "alter table k rename a to pid", "alter table p rename to parent", "insert into k values (2)", "delete from parent", "select pg_get_constraintdef(oid) from pg_constraint where contype = 'f'", "alter table k drop constraint k_a_fkey", "insert into k values (2)", "delete from parent", "select * from k order by pid", "drop table parent"],
    ["create schema s", "create table t (a serial primary key, b text)", "insert into t (b) values ('x')", "alter table t set schema s", "insert into s.t (b) values ('y')", "select * from t", "select * from s.t order by a", "select pg_get_serial_sequence('s.t', 'a')", "alter schema s rename to r", "insert into r.t (b) values ('z')", "select * from r.t order by a", "select * from s.t", "select nextval('r.t_a_seq')", "drop schema r cascade"],
    # constraints that go
    ["create table u (a int unique, b int check (b > 0), c int not null)", "insert into u values (1, 1, 1)", "insert into u values (1, 0, null)", "alter table u drop constraint u_a_key, drop constraint u_b_check", "insert into u values (1, 0, null)", "alter table u alter c drop not null", "insert into u values (1, 0, null)", "select * from u order by a, b, c"],
    # within a transaction, and back again
    T + ["begin", "alter table t add d int", "insert into t values (4, 4, 'w', 4)", "savepoint x", "alter table t drop b", "insert into t values (5, 'five', 5)"] + SEE + ["rollback to x"] + SEE + ["insert into t values (6, 6, 'six', 6)", "rollback"] + SEE + ["insert into t values (4, 4, 'w', 4)", "insert into t values (4, 4, 'w')"] + SEE,
    T + ["begin", "alter table t rename to u", "create table t (z int)", "insert into t values (9)", "commit", "select * from t", "select * from u order by a"],
    T + ["begin", "alter table t drop c", "alter table t add c int", "update t set c = a", "alter table t drop c", "alter table t add c text", "commit"] + SEE,
    # comments
    T + ["comment on table t is 'a table'", "comment on column t.b is 'a column'", "comment on constraint t_pkey on t is 'a key'", "create index i on t (b)", "comment on index i is 'an index'", "select objoid::regclass, classoid::regclass, objsubid, description from pg_description where objoid = 't'::regclass or objoid = 'i'::regclass order by 1, 3", "select obj_description('t'::regclass), obj_description('t'::regclass, 'pg_class'), obj_description('t'::regclass, 'pg_constraint'), obj_description('t'::regclass, 'nope'), col_description('t'::regclass, 2), col_description('t'::regclass, 1), col_description('t'::regclass, 0), col_description(1, 1)",
         "select conname, obj_description(oid, 'pg_constraint') from pg_constraint where conrelid = 't'::regclass order by 1", "select description from pg_description where objoid = 't'::regclass and objsubid = 2", "comment on table t is null", "select obj_description('t'::regclass)", "alter table t drop b", "select description from pg_description where objoid >= 16384", "drop table t", "select description from pg_description where objoid >= 16384"],
    # what tools see of it
    T + ["alter table t drop b", "alter table t add d numeric(5,2)", "select attnum, attname, atttypid::regtype, atttypmod, attisdropped, attnotnull, atthasdef, atthasmissing from pg_attribute where attrelid = 't'::regclass and attnum > 0 order by attnum", "select column_name, ordinal_position, data_type from information_schema.columns where table_name = 't' order by 2", "select relnatts from pg_class where oid = 't'::regclass", "select has_column_privilege('t', 'd', 'select'), has_column_privilege('t', 2::int2, 'select'), has_column_privilege('t', 3::int2, 'select')", "select has_column_privilege('t', 'b', 'select')", "select format_type(atttypid, atttypmod) from pg_attribute where attrelid = 't'::regclass and attisdropped"],
    # rules that the rows there must keep to
    T + ["alter table t alter b set not null", "alter table t alter c set not null", "insert into t values (4, 1, null)", "update t set c = null", "update t set b = 0 where b is null", "alter table t alter b set not null", "insert into t values (4)"] + SEE + ["select * from t where b is null"],
    T + ["alter table t add check (b > 10)", "alter table t add constraint k check (b < 100)", "alter table t add constraint k check (b < 100)", "insert into t values (4, 100, 'w')", "insert into t values (4, null, 'w')", "alter table t add check (c <> 'z') not valid", "insert into t values (5, 5, 'z')", "update t set b = 5 where a = 3", "update t set c = 'v' where a = 3", "alter table t validate constraint t_c_check", "alter table t validate constraint t_c_check", "alter table t validate constraint nope"] + SEE,
    T + ["alter table t add constraint n not null b not valid", "insert into t values (4)", "select * from t where b is null", "update t set c = 'q' where a = 3", "alter table t alter b set not null", "alter table t validate constraint n", "update t set b = 7 where a = 3", "alter table t validate constraint n", "select * from t where b is null", "select conname, convalidated, pg_get_constraintdef(oid) from pg_constraint where conrelid = 't'::regclass order by 1"],
    T + ["alter table t add check (b is not null), add constraint n not null b not valid", "alter table t add constraint n not null b not valid, add check (b is null or b > 0)", "alter table t add check (b is not null)", "alter table t add check (b is not null), validate constraint n", "select * from t where b is null"],
    T + ["alter table t add check (a / (b - 10) > 5)", "alter table t add check (a + b > 0), add check (length(c) = 1), alter c set not null", "alter table t add d int check (d > 0)", "alter table t add e int check (e is not null)", "alter table t add f int not null", "alter table t add g int not null, drop c"] + SEE,
    ["create table t (a int)", "alter table t add b int not null, add c int check (c is not null), add d int unique", "insert into t values (1, 2, 3, 4)", "insert into t values (1, 2, 3, 4)", "insert into t values (1, 2, 3)", "insert into t values (1, null, 3)"],
    ["create table t (a int, b text)", "insert into t select n, repeat('x', n * 40) from generate_series(1, 300) n", "alter table t add check (length(b) < 12000), add check (length(b) = a * 40)", "alter table t add check (length(b) < 11000)", "alter table t add constraint u unique (a), alter b set not null", "insert into t values (300, 'w')", "insert into t values (301, null)", "select count(*), sum(length(b)) from t"],
    # keys
    T + ["alter table t add unique (c), add constraint bb unique (b)", "insert into t values (4, 4, 'z')", "insert into t values (4, null, 'w')", "alter table t add constraint bn unique nulls not distinct (b)", "insert into t values (5, 5, 'v')", "update t set b = 6 where a = 4", "alter table t add constraint bn unique nulls not distinct (b)", "insert into t values (6, null, 'u')", "select * from t where c = 'z'", "select * from t where b = 10"] + SEE,
    T + ["insert into t values (4, 10, 'x')", "alter table t add unique (b)", "alter table t add unique (b, c)", "alter table t add unique (a, c)", "alter table t add unique (nope)", "alter table t add unique (a, a)", "delete from t where a = 4", "alter table t add unique (b)", "alter table t add unique (b)", "alter table t rename b to bb", "insert into t values (4, 10, 'w')"] + SEE,
    T + ["create unique index i on t (b)", "create unique index j on t (c, b)", "create unique index k on t (b) nulls not distinct", "alter table t add constraint u unique using index i", "insert into t values (4, null, 'w'), (5, 10, 'v')", "insert into t values (4, null, 'w')", "update t set b = 11 where a = 3", "alter table t add unique using index j, add unique using index k", "insert into t values (4, 5, 'x'), (5, 20, 'x')", "delete from t where b = 20", "update t set b = null where a = 1", "alter table t add unique using index u", "alter table t drop constraint u", "alter table t rename constraint j to jj", "select * from t where c = 'z' and b = 11", "select * from t where b is null"] + SEE,
    T + ["create unique index e on t ((a + 1))", "create unique index p on t (b) where b > 0", "create index n on t (b)", "create unique index d on t (b desc)", "create unique index o on t (c text_pattern_ops)", "create table z (a int)", "create unique index zi on z (a)", "alter table t add unique using index e", "alter table t add unique using index p", "alter table t add unique using index n", "alter table t add unique using index d", "alter table t add unique using index o", "alter table t add unique using index zi", "alter table t add unique using index nope", "alter table z add constraint t unique using index zi", "alter table z add constraint zz unique using index zi, drop column a"] + SEE,
    ["create table t (a int primary key, b int)", "create unique index i on t (b)", "create table r (x int references t (b))", "insert into t values (1, 1), (2, null)", "insert into r values (1)", "alter table t add constraint u unique using index i", "insert into r values (1), (null)", "insert into r values (2)", "delete from t where a = 1", "alter table t drop constraint u", "alter table t drop constraint u cascade", "insert into r values (2)"],
    # foreign keys
    P + ["alter table c add constraint f foreign key (x) references p", "alter table c add foreign key (y) references p", "alter table c add foreign key (y) references p (b)", "alter table c add foreign key (y) references p (n)", "insert into c values (9, 1)", "delete from p where a = 1", "alter table c drop constraint f", "delete from p where a = 1"] + BOTH,
    P + ["insert into c values (9, 1), (8, null)", "alter table c add constraint f foreign key (x) references p not valid", "insert into c values (7, 1)", "update c set y = 2 where x = 9", "update c set x = 9 where x = 9", "update c set x = 7 where x = 9", "alter table c validate constraint f", "delete from p where a = 1", "delete from c where x = 9", "alter table c validate constraint f", "delete from c where x > 5", "alter table c validate constraint f", "alter table c validate constraint f", "insert into c values (7, 1)", "select conname, convalidated, pg_get_constraintdef(oid) from pg_constraint where conrelid = 'c'::regclass and contype = 'f'"] + BOTH,
    P + ["alter table c add constraint f foreign key (x) references p on delete cascade, add constraint g foreign key (y) references p on delete set null on update cascade", "delete from p where a = 2", "update p set a = 10 where a = 1", "update p set a = 11 where a = 3"] + BOTH,
    P + ["alter table p add up int references p", "insert into p (a, b, up) values (4, 40, 1), (5, 50, 6), (6, 60, 5)", "insert into p (a, up) values (7, 8)", "alter table p add unique (b, a), add constraint s foreign key (b, up) references p (b, a)", "update p set up = a", "alter table p add constraint s foreign key (b, up) references p (b, a)", "update p set up = 2 where a = 1", "alter table p add d int, add e int references p, add check (e is null or e > 0)", "update p set e = 1 where a = 2", "update p set e = 100 where a = 2"] + BOTH,
    P + ["alter table c add foreign key (x, y) references p (a, b)", "alter table p add unique (a, b)", "alter table c add constraint f foreign key (x, y) references p (a, b) match full", "update c set y = x * 10", "alter table c add constraint f foreign key (x, y) references p (a, b) match full", "insert into c values (null, null)", "insert into c values (1, null)", "alter table c drop constraint f", "insert into c values (1, null)", "alter table c add constraint f foreign key (x, y) references p (a, b)", "alter table c add constraint g foreign key (x, y) references p (a, b) match full"] + BOTH,
    ["create table p (a numeric primary key, d date unique, s varchar(5) unique)", "create table c (a int, f float8, d timestamp, s text, n int)", "insert into p values (1.50, '2020-01-01', 'x'), (2.0, '2020-01-02', 'y')", "insert into c values (2, 2, '2020-01-02', 'y'), (null, null, '2020-01-01', 'x')", "alter table c add foreign key (a) references p, add foreign key (f) references p, add foreign key (d) references p (d), add foreign key (s) references p (s)", "alter table c add foreign key (a) references p, add foreign key (d) references p (d), add foreign key (s) references p (s)", "alter table c add foreign key (a) references p, add foreign key (s) references p (s)", "insert into c (a) values (1)", "insert into c (s) values ('z')", "alter table c add foreign key (n) references p (s)", "alter table c add foreign key (s) references p (a)"],
    ["create table p (a int primary key)", "create table c (id int primary key, x int)", "insert into p select generate_series(1, 700)", "insert into c select n, n % 700 + 1 from generate_series(1, 2500) n", "alter table c add constraint f foreign key (x) references p on delete cascade", "alter table c drop constraint f", "update c set x = 701 where id = 2222", "alter table c add constraint f foreign key (x) references p", "alter table c add constraint f foreign key (x) references p on delete cascade not valid", "delete from p where a < 100", "select count(*) from c", "delete from p where a = 701", "alter table c validate constraint f", "update c set x = 700 where id = 2222", "alter table c validate constraint f"],
    P + ["insert into c values (9, 1)", "alter table c validate constraint f, add constraint f foreign key (x) references p not valid", "alter table c validate constraint c_x_fkey, add foreign key (x) references p not valid", "delete from c where x = 9", "alter table c validate constraint f, add constraint f foreign key (x) references p not valid", "alter table c validate constraint f, drop constraint f"] + BOTH,
    P + ["begin", "@2 alter table c add constraint f foreign key (x) references p", "@2 insert into c values (9, 9)", "insert into c values (3, 3)", "commit"] + BOTH,
    P + ["begin", "insert into c values (9, 1)", "@2 alter table c add constraint f foreign key (x) references p", "commit"] + BOTH,
    P + ["begin", "delete from p where a = 1", "@2 alter table c add constraint f foreign key (x) references p", "commit"] + BOTH,
    P + ["begin", "delete from p where a = 1", "alter table c add constraint f foreign key (x) references p", "rollback", "begin", "insert into p values (9, 90)", "insert into c values (9, 9)", "alter table c add constraint f foreign key (x) references p", "@2 insert into c values (9, 9)", "commit"] + BOTH,
    # others can change rows while constraints are validated
    T + ["alter table t add constraint k check (b > 0) not valid, add constraint n not null b not valid", "begin", "insert into t values (4, 4)", "@2 alter table t validate constraint k", "@2 begin", "@2 delete from t where a = 3", "@2 alter table t validate constraint n", "insert into t values (5, 5)", "@3 alter table t validate constraint n", "commit", "update t set b = null where a = 5", "@2 commit"] + SEE + ["select conname, convalidated from pg_constraint where conrelid = 't'::regclass order by 1"],
    T + ["alter table t add constraint k check (b > 0) not valid", "begin", "alter table t validate constraint k", "@2 insert into t values (5, 5)", "@2 insert into t values (6, -5)", "@2 alter table t add z int", "commit"] + SEE,
    P + ["alter table c add constraint f foreign key (x) references p not valid", "begin", "alter table c validate constraint f", "@2 insert into c values (3, 3)", "@2 insert into p values (4, 4)", "@2 delete from p where a = 1", "@2 delete from p where a = 4", "@2 alter table p drop b", "commit"] + BOTH,
    P + ["alter table c add constraint f foreign key (x) references p not valid", "begin", "delete from p where a = 1", "@2 alter table c validate constraint f", "delete from c where x = 1", "commit"] + BOTH,
    P + ["insert into c values (9, 9)", "alter table c add constraint f foreign key (x) references p not valid", "begin", "insert into p values (9, 90)", "@2 alter table c validate constraint f", "commit", "alter table c validate constraint f"] + BOTH,
    P + ["alter table c add constraint f foreign key (x) references p deferrable initially deferred", "begin", "insert into c values (9, 9)", "alter table c add foreign key (y) references p", "rollback", "begin", "insert into c values (9, 9)", "insert into p values (9, 9)", "commit"] + BOTH,
    # ---- several clients ----
    T + ["begin isolation level repeatable read", "select * from t order by a", "@2 update t set b = 5 where a = 3", "@2 alter table t alter b set not null", "select * from t where b is null", "commit", "select * from t where b is null"],
    T + ["begin isolation level repeatable read", "select * from t order by a", "@2 update t set b = 5 where a = 3", "alter table t alter b set not null", "select * from t where b is null", "rollback", "alter table t alter b set not null"] + SEE,
    T + ["begin isolation level repeatable read", "select * from t order by a", "@2 update t set b = 99 where a = 1", "alter table t add unique (b)", "select * from t where b = 10", "select * from t where b = 99", "commit", "select * from t where b = 10", "select * from t where b = 99"],
    T + ["begin", "alter table t add check (b > 0)", "@2 insert into t values (4, -1)", "commit"] + SEE,
    T + ["begin", "insert into t values (4, -1)", "@2 alter table t add check (b > 0)", "commit"] + SEE,
    T + ["begin", "alter table t add unique (c)", "@2 insert into t values (4, 4, 'x')", "rollback"] + SEE,
    T + ["begin", "savepoint x", "alter table t add unique (b)", "insert into t values (4, 10)", "rollback to x", "insert into t values (4, 10)", "alter table t add unique (b)", "rollback"] + SEE,
    T + ["begin", "alter table t add d int", "@2 select * from t order by a", "@3 insert into t values (4)", "commit", "@2 select * from t order by a"] + SEE,
    T + ["begin", "alter table t drop b", "@2 insert into t values (4, 4, 'w')", "rollback"] + SEE,
    T + ["begin", "alter table t drop b", "@2 insert into t values (4, 4, 'w')", "commit"] + SEE,
    T + ["begin", "alter table t rename to u", "@2 insert into t values (4, 4, 'w')", "commit", "@2 insert into u values (4, 4, 'w')", "select * from u order by a"],
    T + ["begin", "insert into t values (4)", "@2 alter table t add d int", "@3 insert into t values (5)", "commit"] + SEE + ["@2 insert into t values (6, 6, 'six', 6)"] + SEE,
    T + ["begin", "update t set b = 0", "@2 alter table t drop b", "@3 update t set c = 'three'", "commit"] + SEE,
    T + ["begin isolation level repeatable read", "select * from t order by a", "@2 insert into t values (4)", "commit"] + SEE,
    T + ["begin", "alter table t add d int", "@2 alter table t add d int", "@3 alter table t add if not exists d int", "commit"] + SEE,
    T + ["begin", "comment on table t is 'one'", "@2 comment on table t is 'two'", "@3 select obj_description('t'::regclass)", "commit", "select obj_description('t'::regclass)"],
    # new columns that aren't null in the rows that are there
    T + ["alter table t add d int default 7, add e text default 'was here', add f int not null default 1 check (f = 1)"] + SEE + ["insert into t (a) values (4)", "alter table t alter d set default 8", "insert into t (a) values (5)", "update t set c = 'new' where a = 1", "update t set d = null where a = 2"] + SEE
    + ["select a from t where d = 7", "select count(*), sum(d), max(e) from t", "create index on t (d, a)", "select a from t where d = 7", "alter table t alter d drop default", "insert into t (a) values (6)"] + SEE,
    T + ["alter table t add d timestamptz default now(), add e numeric(5, 1) default 1.26, add f varchar(3) default 'abc  ', add g char(4) default 'x', add h int[] default '{1,null}', add i jsonb default '{\"a\": 1}', add j date default '2026-02-01', add k text default current_setting('server_encoding')", "select a, d <= now(), e, f, g, h, i, j, k from t order by a", "select count(distinct d) from t",
         "select attname, atthasmissing, atthasdef, attmissingval::text from pg_attribute where attrelid = 't'::regclass and attnum > 0 and attname <> 'd' order by attnum"],
    T + ["alter table t add d int default 1 / 0", "alter table t add d int default 'x'", "alter table t add d int default a", "alter table t add d varchar(2) default 'long'", "alter table t add d int default null", "alter table t add e int default null not null", "alter table t add e int not null", "alter table t add e int default 5 check (e < 5)", "alter table t add e int default 5 unique", "alter table t add e int default 5 primary key", "alter table t add e text default 1", "alter table t add f int default '7'"] + SEE,
    # those that need every row to be written
    T + ["alter table t add d serial"] + SEE + ["insert into t (a) values (4)", "alter table t add e int generated always as identity (start 10 increment 5), add f bigint generated by default as identity"] + SEE + ["insert into t (a) values (5)", "insert into t (a, e) values (6, 1)", "insert into t (a, f) values (6, 1)"] + SEE + ["select pg_get_serial_sequence('t', 'e')", "alter table t drop d, drop f"] + SEE + ["select nextval('t_d_seq')"],
    T + ["create sequence s", "alter table t add d int default nextval('s') unique, add e int default 3"] + SEE + ["insert into t (a) values (4)", "insert into t (a, d) values (5, 4)", "alter table t add f int default nextval('s') * 0 + 1 unique", "select currval('s')", "alter table t add f int default nextval('s'), alter f set default 0"] + SEE + ["insert into t (a) values (6)"] + SEE + ["drop sequence s"],
    T + ["alter table t add d serial, alter d set default 5", "insert into t (a) values (4)"] + SEE + ["drop sequence t_d_seq", "insert into t (a) values (5)"] + SEE,
    T + ["create index on t (c)", "create unique index on t (b) where b > 0", "alter table t add constraint u unique (c, b)", "alter table t add d int generated always as (b * 2) stored, add e text generated always as (upper(c)) stored unique, add f int default 1 + 1"] + SEE + ["update t set b = 7, c = 'q' where a = 3 returning *", "insert into t values (4, 20)", "insert into t values (4, 21, 'x')", "insert into t values (4, 21, 'w') returning *", "alter table t drop b", "alter table t drop b cascade"] + SEE + ["select a from t where c = 'q'", "alter table t add g int generated always as (d + 1) stored", "alter table t add g int generated always as (a / 0) stored", "alter table t add g int generated always as (nullif(a, 2)) stored not null", "alter table t add g int generated always as (a) stored check (g < 3)"],
    ["create table t (a int, b text)", "insert into t select n, repeat('long', n * 200) from generate_series(1, 9) n", "alter table t add c text default repeat('x', 5000)", "select a, length(b), length(c), md5(b || c) from t order by a", "alter table t add d float default random() * 0", "select a, length(b), length(c), md5(b || c), d from t order by a", "update t set b = 'short' where a = 9", "alter table t drop c, add e serial", "select a, length(b), d, e > 0 from t order by a", "insert into t (a) values (10)", "select a from t where a = 10"],
    # enums
    ["create type mood as enum ('sad', 'ok', 'happy')"] + T + ["alter table t add d mood default 'ok', add e mood[] default '{sad,happy}', add f mood not null default 'happy' check (f > 'sad')"] + SEE + ["insert into t (a, d) values (4, 'sad')", "select a from t where d = 'ok' order by a", "create index on t (d, a)", "select a, d from t order by d, a", "alter table t add g mood default 'nope'", "alter table t add h mood default (case when random() < 2 then 'sad' end)::mood unique", "alter table t add h mood generated always as (case when a < 3 then d else 'happy' end) stored"] + SEE + ["update t set d = 'happy' where a = 2"] + SEE + ["create type size as enum ('s', 'l')", "alter table t add j size default 'l', add k size default (case when random() < 2 then 's' end)::size, add l size[] default '{l}'"] + SEE + ["drop table t", "drop type mood", "drop type size"],
    # keys of other tables
    P + ["insert into p values (7, 70)", "alter table c add constraint k foreign key (x) references p", "alter table p add n int default nextval('pg_catalog.x')", "create sequence s", "alter table p add n int default nextval('s') * 0, add constraint own foreign key (a) references p", "delete from p where a = 1", "insert into c values (8)", "insert into c values (3)", "alter table c add z int default 7 references p, add w int default 20 references p (b)", "alter table c add v int default 8 references p"] + BOTH + ["update p set a = 6 where a = 7", "delete from p where a = 2"] + BOTH,
    # in transactions
    T + ["begin", "alter table t add d int default 1", "update t set d = 2 where a = 3", "savepoint x", "alter table t add e serial"] + SEE + ["rollback to x"] + SEE + ["alter table t add e int default random() * 0", "insert into t (a) values (4)", "delete from t where a = 2"] + SEE + ["commit"] + SEE + ["insert into t (a) values (5)"] + SEE,
    T + ["begin", "alter table t add d float default random() * 0", "@2 select * from t order by a", "@3 insert into t values (4)", "rollback"] + SEE + ["@2 begin isolation level repeatable read", "@2 select * from t order by a", "alter table t add e float default random() * 0", "@2 select * from t order by a", "@2 commit"] + SEE,
    T + ["begin isolation level repeatable read"] + SEE + ["alter table t add d int default 5"] + SEE + ["alter table t add e float default random() * 0"] + SEE + ["update t set b = 1"] + SEE + ["commit"] + SEE,
    T + ["alter table t add d int primary key", "alter table t add constraint k primary key (b)"] + SEE,
    # primary keys that come and go
    U + ["alter table t add primary key (a)"] + SEE + ["select b from t where a = 2", "insert into t values (2, 5, 'q')", "insert into t values (null, 5, 'q')", "update t set a = a + 10 where a > 1"] + SEE + ["alter table t alter a drop not null", "alter table t drop constraint t_pkey", "insert into t values (null, 5, 'q')", "alter table t alter a drop not null", "insert into t values (null, 5, 'q'), (1, 6, 'r')"] + SEE + ["alter table t add primary key (a)", "delete from t where a is null", "alter table t add primary key (a)", "delete from t where b = 6", "alter table t add primary key (a)"] + SEE,
    U + ["create index i on t (c desc)", "create unique index j on t (b) where b > 15", "alter table t add unique (c), add constraint k primary key (c, a), add check (a > 0)", "select a from t where c = 'y'", "select c from t order by c desc", "select a from t where b = 20 and b > 15", "insert into t values (9, 20, 'n')", "insert into t values (9, 21, 'x')", "insert into t values (0, 21, 'n')", "insert into t values (9, 21, 'n')", "alter table t drop constraint k, add primary key (b)", "select * from t order by b", "select a from t where c = 'n'", "insert into t values (9, 21, 'm')", "alter table t drop constraint k, drop constraint t_pkey", "alter table t drop constraint t_pkey", "insert into t values (8, 21, 'm')", "insert into t values (8, 7, 'm')", "select * from t order by a, b"],
    U + ["alter table t add constraint k primary key (b, a, c)", "alter table t add primary key (a)", "alter table t drop constraint k, add primary key (a, b)", "alter table t drop constraint t_pkey, add constraint z primary key (a, b)", "alter table t drop b"] + SEE + ["insert into t values (1, 'x')"] + SEE + ["alter table t add primary key (a, c)", "alter table t drop c, add primary key (a)", "delete from t where a = 1", "alter table t drop c, add primary key (a)"] + SEE,
    ["create table t (a int, b text)", "insert into t values (1, 'x'), (2, 'y'), (3, 'z')", "alter table t add id serial primary key"] + SEE + ["insert into t (a) values (4) returning *", "update t set id = 1 where a = 2", "alter table t drop id"] + SEE + ["alter table t add id bigint generated always as identity (start 10 increment 5) primary key"] + SEE + ["insert into t (a) values (5) returning *", "alter table t drop id, add k int default 1 primary key", "alter table t drop id, add k uuid default gen_random_uuid() primary key", "select a, b from t order by a", "select count(distinct k) from t", "alter table t drop k, add k int generated always as (a * -2) stored primary key", "select * from t where k = -6", "insert into t values (2, 'q')"] + SEE,
    # with an index that's there
    U + ["create unique index u on t (b)", "create table r (x int references t (b), y int references t (b) on delete cascade)", "insert into r values (10, 10), (null, 20)", "alter table t add constraint k primary key using index u"] + SEE + ["insert into r values (11)", "insert into r values (20)", "delete from t where b = 10", "update t set b = 21 where b = 20", "delete from r where x = 20", "delete from t where b = 20", "select * from r order by x, y", "alter table t drop constraint k", "alter table t drop constraint k cascade", "insert into r values (11)", "insert into t values (1, 10, 'w')"] + ["select * from t order by a, c", "alter table t add primary key using index k", "alter table t add primary key using index u"],
    U + ["insert into t values (4, null, 'w')", "create unique index u on t (b) with (fillfactor = 60)", "create unique index e on t ((a + 1))", "create unique index w on t (a) where a > 0", "create index n on t (a)", "create unique index d on t (a desc)"] + ["alter table t add primary key using index " + x for x in "uewndq"] + ["delete from t where b is null", "alter table t add primary key using index u, add primary key (a)", "alter table t add primary key using index u", "insert into t values (4, null, 'w')", "insert into t values (4, 20, 'w')", "alter table t add constraint x primary key using index d"] + SEE,
    # what isn't sure yet, and tables that refer to themselves
    ["create table t (a int, b int, c int)", "insert into t values (2, 1, 1), (1, 1, null)", "alter table t add constraint n not null c not valid", "alter table t add primary key (c)", "alter table t add constraint m not null a not valid", "alter table t add primary key (a)", "alter table t validate constraint m", "alter table t add primary key (a)"] + SEE + ["insert into t values (null, 1, 1)"],
    ["create table t (a int, b int)", "insert into t values (3, 1), (2, 1), (1, null)", "alter table t add primary key (a), add foreign key (b) references t", "insert into t values (4, 9)", "insert into t values (4, 4)", "delete from t where a = 1", "alter table t drop constraint t_pkey", "alter table t drop constraint t_pkey cascade", "insert into t values (4, 9)", "alter table t add primary key (a), add foreign key (b) references t", "select * from t order by a, b"],
    # long values, many rows and many kinds of keys
    ["create table t (a int, b text, c text)", "insert into t select (n * 7919) % 3000, repeat(chr(97 + n % 26), n % 40 * 100), md5(n::text) from generate_series(1, 3000) n", "create index on t (b, a)", "alter table t add primary key (c)", "select count(*), sum(a), sum(length(b)), min(c), max(c), md5(string_agg(a || b, ',' order by c)) from t", "alter table t drop constraint t_pkey, add primary key (a)", "select count(*), sum(a), md5(string_agg(a || b, ',' order by c)) from t", "select a from t order by a limit 3 offset 2000", "select a, length(b) from t where b = repeat('c', 200) order by a limit 5", "alter table t drop constraint t_pkey", "select count(*), sum(a), md5(string_agg(a || b, ',' order by c)) from t", "update t set c = 'same' where a in (5, 2500)", "alter table t add primary key (c)", "select count(*) from t"],
    ["create table t (a numeric(8,2), b timestamptz, c varchar(9), d float8, e bool, f date)", "insert into t values (1.50, '2020-01-01 00:00Z', 'b', 'nan', true, '2020-01-01'), (-3, '1999-01-01 00:00Z', 'B', '-inf', false, 'infinity'), (1.5, '-infinity', 'a', 0, true, '1970-01-01')"] + [x for k in ["b", "c", "d", "f", "e, a", "e, b, d", "a"] for x in ["alter table t add primary key (%s)" % k, "select * from t order by %s" % k, "alter table t drop constraint t_pkey"]],
    ["create table t (a json, b jsonb, c int[], d \"char\")", "insert into t values ('1', '{\"x\": 2}', '{3,1}', 'x'), ('2', '[]', '{2,9}', 'a')"] + [x for k in "abcd" for x in ["alter table t add primary key (%s)" % k, "select * from t order by %s" % ("c" if k == "a" else k), "alter table t drop constraint t_pkey"]] + ["alter table t add primary key (nope)", "alter table t add primary key (c, c)", "alter table t add primary key (ctid)", "alter table t add primary key (c) deferrable"],
    # in transactions, and with others
    U + ["begin", "alter table t add primary key (a)", "insert into t values (0, 0, 'n')"] + SEE + ["savepoint x", "alter table t drop constraint t_pkey", "insert into t values (0, 1, 'm')", "select * from t order by a, b", "rollback to x", "insert into t values (0, 1, 'm')", "rollback to x"] + SEE + ["commit"] + SEE + ["insert into t values (0, 1, 'm')"],
    U + ["begin", "alter table t add primary key (c)", "@2 select * from t order by a", "@3 insert into t values (4, 4, 'x')", "commit"] + SEE + ["@2 begin isolation level repeatable read", "@2 select * from t order by a", "alter table t drop constraint t_pkey, add primary key (a)", "@2 select * from t order by a", "@2 select * from t where c = 'y'", "@2 commit", "@2 select * from t order by a"],
    U + ["begin", "select * from t where a = 1 for update", "alter table t add primary key (a)", "@2 update t set b = 0 where a = 1", "update t set b = 5 where a = 1", "commit"] + SEE,
]

# How far we are: 1 for what touches no row, 2 for what looks at all rows, 3 for what changes them, 4 for primary keys, 5 for other types.
READY = 5
TYPES = ["int", "int", "int", "text", "bigint", "numeric(6,2)", "varchar(4)"]


def value(r, of):
    if r.random() < 0.2:
        return "null"
    n = r.randint(0, 6)
    return {"text": "'%d'", "varchar(4)": "'%d'"}.get(of, "%d") % n


class Table:
    """What a random script believes that table t has. It may be wrong once a transaction is rolled back, which only makes for more mistakes."""

    def __init__(self, r):
        self.r, self.columns, self.serial = r, {}, 0
        for name in "abc"[: r.choice([2, 3, 3])]:
            self.columns[name] = "int" if name == "a" else r.choice(TYPES)
        self.key = r.random() < 0.6

    def make(self):
        r = self.r
        rest = [", ".join("%s %s%s" % (n, t, " primary key" if n == "a" and self.key else r.choice(["", "", " unique", " not null", " check (%s is not null)" % n, " default null"])) for n, t in self.columns.items())]
        return "create table t (%s)" % ", ".join(rest)

    def some(self):
        return self.r.choice(list(self.columns) or ["a"]) if self.r.random() < 0.95 else self.r.choice("abcdefgh")

    def fresh(self):
        if self.r.random() < 0.1 and self.columns:
            return self.some()
        self.serial += 1
        return self.r.choice([n for n in "abcdefgh" if n not in self.columns] or ["z%d" % self.serial])

    def action(self):
        r, k, c = self.r, self.r.random(), self.some()
        of = self.columns.get(c, "int")
        if k < 0.3 or not self.columns:
            c, of = self.fresh(), r.choice(TYPES)
            whole = [n for n, t in self.columns.items() if t in ("int", "bigint")]
            self.columns.setdefault(c, of)
            if r.random() < 0.5:
                same = r.choice([value(r, of)] * 6 + ["(random() * 0)::int", "nextval('s') * 0 + 1", "coalesce(%s, 1 + 2)" % value(r, of) if "int" in of else "null"])
                if whole and r.random() < 0.15:
                    self.columns[c] = "int"
                    return "add %s int generated always as (%s + 1) stored%s" % (c, r.choice(whole), r.choice(["", "", " unique", " not null"]))
                return "add %s %s default %s%s" % (c, of, same, r.choice(["", "", "", " not null", " unique", " check (%s is not null)" % c, " check (%s = %s)" % (c, value(r, of)), " references p"]))
            return "add %s %s%s" % (c, of, r.choice(["", "", "", " unique", " null", " check (%s is null or %s is not null)" % (c, c)][: 5 if READY == 1 else 6]))
        if k < 0.5:
            self.columns.pop(c, None)
            return "drop %s%s" % (c, r.choice(["", "", " cascade"]))
        if k < 0.6:
            return "alter %s set default %s" % (c, value(r, of))
        if k < 0.68:
            return "alter %s drop default" % c
        if k < 0.72:
            return "alter %s drop not null" % c
        if READY > 4 and k < 0.84 and c in self.columns:
            to = r.choice(TYPES + ["float8", "varchar(9)"])
            self.columns[c] = to
            other = self.some()
            using = r.choice(["", "", " using %s::%s" % (c, to), " using %s" % c, " using %s::text::%s" % (other, to), " using nullif(%s::text, '3')::%s" % (c, to), " using coalesce(%s::text, '1')::%s" % (c, to)])
            return "alter %s type %s%s" % (c, to, using)
        if READY > 3 and k < 0.87:
            keys = r.choice(["(%s)" % c, "(%s)" % c, "(%s, %s)" % (c, self.some()), "using index t_%s_idx" % c, "using index t_%s_idx" % c])
            return r.choice(["add primary key %s", "add primary key %s", "add constraint t_pkey primary key %s", "drop constraint if exists t_pkey", "drop constraint if exists t_pkey, add primary key %s", "drop constraint if exists t_pkey, add primary key %s"]).replace("%s", keys)
        if READY > 1 and k < 0.94:
            if r.random() < 0.35:
                to = r.choice(["p", "p", "p", "t", "t (%s)" % self.some()])
                how = r.choice(["", "", " on delete cascade", " on delete set null on update cascade", " match full", " not valid", " not valid"])
                return r.choice(["add foreign key (%s) references %s%s", "add constraint f foreign key (%s) references %s%s", "add constraint f foreign key (%s) references %s%s"]) % (c, to, how) if r.random() < 0.7 else "validate constraint f"
            return r.choice(["alter %s set not null", "alter %s set not null", "add check (%s is not null)", "add check (%s is null or %s = %s) not valid", "add unique (%s)", "add constraint t_%s_key unique (%s, " + self.some() + ")", "validate constraint t_%s_check", "add unique using index t_%s_idx", "add constraint u unique using index t_%s_idx", "add constraint t_%s_not_null not null %s not valid"]).replace("%s", c)
        return "drop constraint if exists %s" % r.choice(["t_%s_key", "t_%s_check", "t_%s_not_null"]).replace("%s", c)

    def alter(self):
        r, k = self.r, self.r.random()
        if k < 0.75:
            return "alter table t " + ", ".join(self.action() for _ in range(r.choice([1, 1, 1, 2, 3])))
        if k < 0.92:
            c, to = self.some(), self.fresh()
            if c in self.columns and to not in self.columns:
                self.columns = {to if n == c else n: t for n, t in self.columns.items()}
            return "alter table t rename %s to %s" % (c, to)
        c = self.some()
        return "alter table t rename constraint t_%s_%s to t_%s_%s" % (c, r.choice(["key", "check"]), self.some(), r.choice(["key", "check"]))

    def index(self):
        r, c = self.r, self.some()
        where = " where %s is not null" % self.some() if r.random() < 0.3 else ""
        return "create %sindex on t (%s)%s" % (r.choice(["", "", "unique "]), r.choice(["%s", "%s desc", "(%s is null)", "%s, (" + self.some() + "::text)"]).replace("%s", c), where)

    def change(self, crowd=False):
        r, k = self.r, self.r.random()
        names = list(self.columns)
        if not names:
            return "insert into t default values"
        if k < 0.45:
            some = names if r.random() < 0.4 else r.sample(names, r.randint(1, len(names)))
            rows = ", ".join("(%s)" % ", ".join(value(r, self.columns[n]) for n in some) for _ in range(1 if crowd else r.choice([1, 1, 2, 3])))
            return "insert into t%s values %s" % ("" if some == names else " (%s)" % ", ".join(some), rows)
        c, w = r.choice(names), r.choice(names)
        fits = "%s = %s" % (w, value(r, self.columns[w])) if r.random() < 0.7 else "%s is %snull" % (w, r.choice(["", "not "]))
        if k < 0.8:
            return "update t set %s = %s where %s" % (c, value(r, self.columns[c]), fits)
        return "delete from t where %s" % fits

    def look(self):
        r, names = self.r, list(self.columns)
        if not names:
            return "select * from t"
        if r.random() < 0.3:
            return "select %s, count(*) from t group by %s order by %s" % ((self.some(),) * 3)
        return "select * from t order by " + ", ".join(names)


def script(r):
    t = Table(r)
    out = ["create table p (a int primary key)", "insert into p select generate_series(0, 6)", "create table q (x int)", "insert into q values (1), (null)", "create sequence s"] + [t.make()] + [t.change() for _ in range(r.randint(1, 4))]
    if r.random() < 0.5:
        out.append(t.index())
    crowd = r.random() < 0.2
    open_at = None
    for _ in range(r.randint(5, 14)):
        k = r.random()
        if k < 0.45:
            s = t.alter()
        elif k < 0.75:
            s = t.change(crowd)
        elif k < 0.93:
            s = t.look()
        elif k < 0.96:
            s = t.index()
        elif k < 0.98:
            s = r.choice(["delete from p where a = %d", "insert into p values (%d)", "insert into q values (%d)", "update p set a = 9 where a = %d"]) % r.randint(0, 9)
        elif k < 0.99:
            s = "alter table q add constraint r foreign key (x) references t%s" % r.choice(["", " (%s)" % t.some(), " not valid"])
        else:
            s = "truncate t"
        if not crowd and r.random() < 0.15:
            s2 = {None: "begin", 0: "savepoint x", 1: r.choice(["rollback to x", "release x"])}[open_at]
            open_at = {None: 0, 0: 1, 1: 0}[open_at]
            out.append(s2)
        elif not crowd and open_at is not None and r.random() < 0.2:
            out.append(r.choice(["commit", "commit", "rollback"]))
            open_at = None
        out.append(("@%d " % r.choice([1, 2, 2]) if crowd else "") + s)
        if crowd and r.random() < 0.3:
            out.append("@%d %s" % (r.choice([1, 2]), r.choice(["begin", "commit", "commit", "rollback"])))
    if open_at is not None:
        out.append("commit")
    return out + [t.look(), "select * from p order by a"] if not crowd else out
