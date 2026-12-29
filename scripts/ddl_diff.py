"""Compares pkg/catalog with stock Postgres. Run it through scripts/ddl-diff.sh.

ddl_diff.py make SEED COUNT CASES     write the chosen scripts and COUNT random ones, one statement a line
ddl_diff.py ask CASES ANSWERS         answer them with stock
ddl_diff.py compare CASES STOCK OURS  report every difference
"""
import random
import re
import sys

from answering import is_lost
from types_diff import esc, read, unesc, write

# Each script starts with nothing but the schema public. `\d` asks for everything that's there.
T = "create table t (id int primary key, a int, b text, c bigint, n numeric(5,2), v varchar(5), p char(5), s timestamp, o oid, x xid, ch \"char\")"
T32 = ", ".join(["a"] * 32)

CHOSEN = [
    # names
    ["create table t (a int)", "create table t (b int)", "create table if not exists t (b int)", "create table T (b int)", 'create table "T" (b int)', "\\d"],
    ["create table a.b (x int)", "create table a.b.c (x int)", "create table postgres.public.c (x int)", "create table public.d (x int)", "create table if not exists nope.d (x int)", "\\d"],
    ["create table pg_catalog.x (a int)", "create table pg_class (a int)", "create table pg_toast.x (a int)", "\\d", "drop table pg_class", "drop table pg_class", "drop table pg_catalog.pg_class", "truncate pg_class"],
    ["create table abcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabcdefghij (abcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabcdefghij int primary key, b int unique check (b > 0), c int not null check (c > b))", "\\d",
     "drop table abcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabcdefghijzzz", "\\d"],
    ["create table abcdefghijabcdefghijabcdefghijabcdefghij (abcdefghijabcdefghijabcdefghijabcdefghij int unique, x int unique, abcdefghijabcdefghijabcdefghijabcdefghik int unique, check (x > 0), check (x > 1))", "\\d"],
    ["create table ééééééééééééééééééééééééééééééé (ééééééééééééééééééééééééééééééé int unique not null)", "create table tééééééééééééééééééééééééééééééé (ééééééééééééééééééééééééééééééé int unique not null)", "\\d"],
    # columns
    ["create table t ()", "\\d"],
    ["create table t (a int, b int, a text)", "create table t (ctid int)", "create table t (a int, tableoid int)", "create table t (xmin int, xmin int)", "create table t (a nope)", "create table t (a int, a nope)", "create table t (a nope, ctid int)", "create table t (oid int)", "\\d"],
    ["create table t (a bool, b boolean, c int2, d smallint, e int, f integer, g int4, h bigint, i int8, j float8, k double precision, l float, m numeric, n numeric(10,2), o decimal(5), p text, q varchar, r varchar(20), "
     "s character varying(3), t timestamp, u timestamp(3), v timestamp with time zone, w timestamptz(0), x uuid, y pg_catalog.int4, z numeric(3,-2), aa char, ab char(1), ac character(20), ad bpchar, ae bpchar(7), af pg_catalog.bpchar, ag nchar(3), ah national character)", "\\d"],
    ["create table t (a varchar(0))", "create table t (a varchar(10485761))", "create table t (a numeric(0))", "create table t (a numeric(1001))", "create table t (a numeric(5,2000))", "create table t (a int(3))", "create table t (a timestamp(9))", "create table t (a varchar(1,2))", "create table t (a char(0))", "create table t (a char(10485761))", "create table t (a bpchar(1,2))", "create table t (a \"char\")", "create table t (a char(10485760))", "\\d", "drop table t",
     "create table t (a text(3))", "create table t (a public.int4)", "create table t (a nope.int4)", "create table t (a pg_catalog.nope)", "\\d"],
    ["create table t (a int, b text collate \"C\", c varchar collate \"POSIX\", d text collate \"default\", e char(3) collate \"C\")", "create table u (a int collate \"C\")", "create table u (a text collate \"nope\")", "create table u (a text collate pg_catalog.\"C\")", "create table v (a text collate nope.\"C\")", "create table v (a text collate public.\"C\")", "\\d"],
    # null and not null
    ["create table t (a int not null, b int null, c int not null not null, d int null null)", "\\d", "create table u (a int null not null)", "create table u (a int not null null)", "create table u (a int null primary key)", "create table u (a int primary key null)", "create table u (a int null, primary key (a))", "\\d"],
    ["create table t (a int constraint x not null, b int constraint y not null not null, c int not null constraint z not null)", "create table u (a int constraint x not null constraint y not null)", "create table v (a int constraint x not null, b int constraint x not null)", "\\d"],
    ["create table t (a int, not null a)", "create table u (a int, constraint n not null a, not null a)", "create table v (a int, not null b)", "create table w (a int not null, constraint n not null a)", "create table x (a int, not null a, not null a)", "create table y (a int null, not null a)", "create table z (a int, constraint p not null a, constraint q not null a)",
     "create table z2 (a int constraint n not null primary key, b int, constraint m primary key (a))", "create table z3 (a int constraint n not null primary key)", "\\d"],
    # keys
    ["create table t (a int primary key, b int primary key)", "create table t (a int primary key, primary key (a))", "create table t (a int, primary key (b))", "create table t (a int, primary key (a, a))", "create table t (a int, unique (a, a))", "create table t (a int, unique (b))", "create table t (primary key (a))",
     "create table t (a int primary key primary key)", "create table t (a int unique unique)", "\\d"],
    ["create table t (a int, b text, c uuid, primary key (b, a), unique (c, a), unique (c), unique (a), unique nulls not distinct (b))", "\\d"],
    ["create table t (a int unique primary key)", "create table u (a int, unique (a), primary key (a))", "create table v (a int, b int, unique (a, b), unique (b, a), unique (a, b))", "create table w (a int constraint n unique, constraint m unique (a))", "create table x (a int constraint n2 unique, constraint n2b primary key (a))", "\\d"],
    ["create table x (a int, unique (a), unique nulls not distinct (a))", "create table y (a int, unique nulls not distinct (a), primary key (a))", "\\d"],
    ["create table t_pkey (a int)", "create table t (a int primary key)", "create table t_a_key (a int)", "create table t2 (a int constraint t primary key)", "create table u (a int constraint u unique)", "create table u (a int constraint v unique, b int constraint v unique)", "create table u (a int constraint v primary key, b int constraint v check (b > 0))", "create table s_a_key (a int)", "create table s (a int unique)", "\\d"],
    ["create table t (a int constraint c check (a > 0), b int constraint c check (b > 0))", "create table t (a int constraint c check (a > 0) constraint c check (a > 0))", "create table t (a int constraint t_a_check check (a > 0) check (a > 1))", "create table u (a int check (a > 1), constraint u_a_check check (a > 0))", "\\d"],
    ["create table t (%s, primary key (%s))" % (", ".join("c%d int" % i for i in range(33)), ", ".join("c%d" % i for i in range(33))), "create table t (%s, primary key (%s))" % (", ".join("c%d int" % i for i in range(32)), ", ".join("c%d" % i for i in range(32))), "\\d"],
    ["create table t (%s)" % ", ".join("c%d int" % i for i in range(1601)), "create table t (%s)" % ", ".join("c%d int" % i for i in range(1600)), "drop table t", "\\d"],
    ["create table t (a int primary key with (fillfactor = 70), b int unique with (fillfactor = 5))", "create table t (a int, unique (a) with (nope = 1))", "create table t (a int primary key with (fillfactor = 70))", "\\d"],
    # checks
    ["create table t (a int, b int check (a > b), c int check (c > 0 and c < 5), check (a > 0), check (a + b > c), check (true), check (b > 0), check (c > 1), check (null))", "\\d"],
    ["create table t (a int check (b > 0))", "create table t (a int check (a))", "create table t (a int check (sum(a) > 0))", "create table t (a int check ((select 1) > 0))", "create table t (a int check (t.a > 0), check (public.t.a > 0))", "create table u (a int check (v.a > 0))", "create table u (a int check (a > 'x'))", "create table u (a int check (nope(a)))", "create table u (a int check ($1))", "create table u (a int check (ctid is null))", "\\d"],
    ["create table t (a int check (a > 0) check (a < 9) check (a <> 5))", "create table u (a int, b int check (a > 0))", "\\d"],
    # defaults
    ["create table t (a int default 1, b text default 'x' || 'y', c timestamptz default now(), d timestamp default current_timestamp, e int default null, f numeric(3,1) default 1.25, g int default '7', h varchar(3) default 'abcdef', k char(3) default 'abcdef', l char default null, m bpchar default null, n bpchar default 5, i bool default true, j text default 5)", "\\d"],
    ["create table t (a int default 'x')", "create table t (a int default b)", "create table t (a int, b int default a)", "create table t (a int default true)", "create table t (a int default 1 default 2)", "create table t (a int default 1.5)", "drop table t", "create table t (a int default (select 1))", "create table t (a int default sum(1))", "create table t (a int default nope())", "create table t (a int default $1)", "create table t (a bool default 1)", "create table t (a timestamp default 'nope')", "\\d"],
    ["create table t (a text default current_user, b name default session_user, c text default user, d text default current_role, e text default current_catalog, f text default current_schema, g text default current_database(), h name[] default current_schemas(true), i varchar(9) default 'x' || current_schema(), j text default version())", "create table u (a text check (a = current_user))", "create table u (a text, b text generated always as (current_user) stored)", "create table u (a int default current_user)", "create table u (a int, b int default current_schemas(1))", "alter table t add k text default current_user, alter a set default current_schema", "\\d"],
    # other expressions
    ["create table t (a int, b int generated always as (a + 1) stored not null, c text, d text generated always as (c) stored)", "alter table t alter b set expression as (a * 2)", "\\d", "alter table t alter column d set expression as ('5')", "alter table t alter d set expression as (coalesce(c, 'x') || a)", "\\d", "alter table t alter a set expression as (5)", "alter table t alter d set expression as (b)", "alter table t alter d set expression as (now())", "alter table t alter b set expression as (c)", "alter table t alter d set expression as (count(*))", "alter table t alter d set expression as ((select 'x'))", "alter table t alter xmin set expression as (1)", "alter table t alter b drop expression, alter d set expression as (upper(c))", "\\d"],
    # other types
    ["create table t (a int primary key, b text default '5' unique check (b <> 'x'), c varchar(5) default 'ab', d numeric(6,2) default 1.5, e timestamptz default now())", "create index i on t (lower(b), c desc) where c > 'a'", "create index j on t (d) with (fillfactor = 50)", "comment on index i is 'mine'", "comment on constraint t_b_check on t is 'a rule'", "\\d", "alter table t alter b type varchar(20), alter c type text, alter d type numeric(8,2)", "\\d", "alter table t alter b type text collate \"C\", alter c type varchar(3) collate \"C\", alter e type date", "\\d", "alter table t alter d type float8, alter a type bigint, alter e type timestamp(2)", "\\d", "alter table t alter b type int using 1", "alter table t drop constraint t_b_check, alter b type int using 1", "drop index i", "alter table t drop constraint t_b_check, alter b type int using 1", "alter table t drop constraint t_b_check, alter b drop default, alter b type int using 1, alter b set default 3", "\\d"],
    ["create table t (id int generated always as identity (maxvalue 100), s serial, b bigserial)", "alter table t alter id type bigint, alter s type bigint, alter b type smallint", "\\d", "alter table t alter id type smallint", "\\d", "alter table t alter id type numeric", "alter table t alter id type text", "alter table t alter id type int, alter id set generated by default set increment 2 set cache 7", "\\d", "alter table t alter s type text", "alter table t alter s type numeric", "\\d"],
    ["create table t (a int, b int generated always as (a + 1) stored, c int generated always as (5) stored, d text generated always as ('7') stored)", "alter table t alter a type bigint", "alter table t alter b type text", "alter table t alter b type numeric(5,1)", "alter table t alter c type text", "alter table t alter d type int", "alter table t alter d type varchar(4)", "\\d"],
    ["create table t (a int primary key, b text unique, c int references t, d text references t (b))", "create table u (a int references t, b text references t (b) not valid, c varchar(9) references t (b))", "alter table t alter a type bigint", "alter table t alter a type numeric", "alter table t alter a type text", "alter table t alter b type int using 1", "alter table t alter b type varchar(9)", "alter table u alter a type bigint", "alter table u alter a type text", "alter table u alter b type char(3)", "\\d"],
    ["create table t (a text default 'x', b text default null, c text default upper('a'), d int default 1 + 2, e varchar(3) default 'abc', f char(3) default 'ab', g date default '2026-01-02', h text default 5, i interval default '1 day', j text default null::text)", "alter table t alter a type varchar(5), alter b type int using 1, alter c type varchar(1), alter d type bigint, alter e type text, alter f type varchar(4), alter g type timestamptz, alter h type varchar(4), alter i type interval hour, alter j type int using 1", "\\d", "alter table t alter d type text, alter g type date, alter i type interval", "\\d", "alter table t alter d type bool using true", "alter table t alter g type int using 5", "alter table t alter a type char(9), alter e type char(9)", "\\d"],
    ["create table t (a int, b int)", "alter table t alter a type serial", "alter table t alter a type int[]", "alter table t alter a type int[] using array[a]", "alter table t alter a type record", "alter table t alter a type public.nope", "alter table t alter a type int using a", "alter table t alter a type int collate \"C\"", "alter table t alter a type text collate nope", "alter table t alter b type numeric(2000)", "alter table t alter b set data type varchar(7) collate \"C\"", "alter table t alter xmin type int", "alter table t alter c type int", "alter table nope alter c type int", "\\d"],
    ["create table t (a int, b text, c text, check (a > 0 and b = 'x' or c in ('a', 'b')), check (length(b) + a > 5), check (b like 'a%'))", "create unique index i on t (b text_pattern_ops, (c || 'z'))", "create index j on t ((coalesce(b, c)) desc nulls last, a) include (c) where b is not null", "\\d", "alter table t alter b type varchar(9)", "\\d", "alter table t alter a type bigint, alter c type varchar(3)", "\\d", "alter table t alter c type char(3)", "\\d", "alter table t alter a type numeric", "\\d"],
    # which mistake comes first
    ["create table t (a int default 'x', b nope)", "create table t (a int check (a), a int)", "create table t (a int check (a), primary key (b))", "create table t (a int default 'x', primary key (b))", "create table t (a int default 'x' check (a))", "create table t (a int check (a) default 'x')", "create table t (a int primary key, b int default 'x', primary key (a))", "create table t (a int null not null, b nope)",
     "create table t (a int check (a), b int constraint c unique constraint c unique)", "create table nope.t (a nope)", "create table t (a nope, b int default 1 default 2)", "create table t (a int check (a)) with (nope = 1)", "create table t (a nope) with (nope = 1)", "create table t (a int, unique (b)) with (nope = 1)", "\\d"],
    ["create table t (a int)", "create table t (a nope)", "create table if not exists t (a nope)", "create table if not exists t (a int, a int)", "create table if not exists t (a int, unique (b))", "create table if not exists t (a int default 1 default 2)", "create table if not exists t (a int null not null)", "create table if not exists t (a int) with (nope = 1)"],
    # options
    ["create table t (a int) with (fillfactor = 70)", "create table u (a int) with (fillfactor = 100, fillfactor = 90)", "create table u (a int) with (fillfactor = 5)", "create table u (a int) with (nope = 1)", "create table u (a int) with (fillfactor = 'x')", "create table u (a int) with (fillfactor)", "create table u (a int) with (nope.fillfactor = 70)", "create table u (a int) with (toast.fillfactor = 70)", "create table u (a int) with (oids = true)", "create table u (a int) with (oids = false)", "create table v (a int) with (fillfactor = '80')", "create table w (a int) with ()", "create table w (a int) with (fillfactor = 101)", "create table w (a int) with (fillfactor = 70.5)", "create table w (a int) without oids", "\\d"],
    # drop table
    ["create table t (a int primary key)", "create table u (a int)", "drop table t, u, v", "\\d", "drop table if exists t, v, nope.x, u", "\\d", "drop table t", "drop table if exists t", "drop table public.t", "drop table nope.t", "drop table if exists a.b.c", "drop table a.b.c", "drop table postgres.public.t"],
    ["create table t (a int primary key)", "drop table t_pkey", "drop table if exists t_pkey", "truncate t_pkey", "truncate t, t_pkey", "drop table t, t", "\\d", "truncate t_pkey", "create table t_pkey (a int)", "\\d", "create table u (a int) ", "drop table u cascade", "drop table u restrict"],
    # finding a table
    ["create table t (a int primary key)", "create schema s", "create table s.u (a int)", "select * from t", "select * from public.t", "select * from postgres.public.t", "select * from u", "select * from s.u", "select * from s.t", "select * from nope.t", "select * from t_pkey", "select * from a.b.c", "select * from pg_catalog.t", "select * from pg_toast.t", "drop table t", "select * from t", "select * from é, t", "create schema postgres", "create table u (a int)", "select * from u", "drop table u", "select * from u"],
    # truncate
    ["create table t (a int)", "create table u (a int)", "truncate t", "truncate table t, u", "truncate t, t", "truncate only t", "truncate t restart identity cascade", "truncate nope", "truncate t, nope", "truncate nope.t", "truncate public.t", "truncate a.b.c", "truncate t continue identity restrict", "\\d"],
    # schemas
    ["create schema s", "create schema s", "create schema if not exists s", "create schema pg_x", "create schema if not exists pg_x", "create schema public", "create schema pg_catalog", "create schema information_schema", "create schema S", 'create schema "S"', "create schema postgres authorization postgres", "create schema authorization postgres", "create schema authorization current_user", "create schema authorization nope", "create schema x authorization nope", "create schema x authorization public", "create schema if not exists authorization session_user", "create schema y authorization current_role", "\\d"],
    ["create schema s", "create table s.t (a int primary key, b int unique)", "create table t (a int primary key)", "create table s.u (a int)", "drop schema s", "drop schema s restrict", "\\d", "drop schema s cascade", "\\d", "drop schema s", "drop schema if exists s", "drop schema if exists s cascade"],
    ["create schema s", "create schema r", "create table s.t (a int)", "drop schema s, r", "\\d", "drop schema s, r, q", "drop schema if exists q, r", "drop schema s cascade", "\\d"],
    ["create schema s", "create schema r", "create table s.t (a int)", "create table r.t (a int)", "create table r.a (a int)", "drop schema s, r", "drop schema s, r cascade", "\\d"],
    ["create schema s", "create schema r", "create table r.t (a int)", "create table s.t (a int)", "create table r.a (a int)", "drop schema r, s", "drop schema s, r", "drop schema r, s cascade", "\\d"],
    ['create schema "S"', 'create table "S"."T t" (a int)', 'create table "S"."select" (a int)', 'create table "S"."1a" (a int)', 'create table "S".b$1 (a int)', 'create table "S".value (a int)', 'create table "S"."a""b" (a int)', 'create table "S".between (a int)', 'drop schema "S"', 'drop schema "S" cascade', "\\d"],
    ["create schema s", *["create table s.t%d (a int)" % i for i in range(103)], "drop schema s", "drop schema s cascade", "\\d"],
    ["drop schema pg_catalog", "drop schema nope", "drop schema public", "create table t (a int)", "drop table public.t", "create table public.t (a int)", "create schema public", "create table t (a int)", "\\d", "drop schema public", "drop schema public cascade", "\\d"],
    ["create schema s", "drop schema s, s", "\\d", "drop schema a, b", "drop schema if exists a, b"],
    ["create schema postgres", "create table t (a int)", "create table public.t (b int)", "\\d", "drop table t", "\\d", "drop table t", "\\d"],
    # transactions
    ["begin", "create table t (a int primary key)", "create schema s", "create table s.t (a int)", "rollback", "\\d", "begin", "create table t (a int primary key)", "drop table t", "create table t (b int)", "commit", "\\d", "begin", "drop table t", "create table t (c int unique)", "truncate t", "commit", "\\d", "begin", "drop table t", "rollback", "\\d"],
    ["create table t (a int)", "begin", "drop table t", "drop table t", "create table u (a int)", "commit", "\\d"],
    # indexes: what they're on
    [T, "create index on nosuch (a)", "create index on s9.t (a)", "create index on t_pkey (a)", "create index on a.b.c (a)", "create index on pg_class (oid)", "create index i on t (a, b desc, c nulls first, n desc nulls last)", "create unique index on t (a) nulls not distinct", "create index on t (a) nulls not distinct", "\\d"],
    [T, "create index on t (z)", "create index on t (a) include (z)", "create index on t (z) include (y)", "create index on t (ctid)", "create index on t (a) include (ctid)", "create index on t (ctid, z)", "create index on t (x)", "create index on t (a) include (x)", "create index on t ((x))", "create index on t (a, a) include (a)", "\\d"],
    [T, "create index on t ((a + 1)) include ((a + 2))", 'create index on t (a) include (b collate "C")', "create index on t (a) include (b text_ops)", "create index on t (a) include (b desc)", "create index on t (a) include (b asc)", "create index on t (a) include (b nulls first)", "create index on t (a) include (b, c)", "\\d"],
    [T, 'create index on t (a collate "C")', 'create index on t (b collate "nope")', 'create index on t (b collate nope."C")', 'create index on t (b collate pg_catalog."C")', 'create index on t ((b || v) collate "C" text_ops desc)', 'create index on t ((a) collate "C")', "\\d", 'create index on t ((b collate "C"))'],
    [T, "create index on t (b nope_ops)", "create index on t (b int4_ops)", "create index on t (a text_ops)", "create index on t (a date_ops)", "create index on t (a int4_ops (x = 1))", "create index on t (b nope.text_ops)", "create index on t (b public.text_ops)", "create index on t (b a.b.text_ops)", "create index on t (x int4_ops)",
     "create index on t (b text_pattern_ops, v varchar_pattern_ops, v varchar_ops, v text_ops, p bpchar_ops, p bpchar_pattern_ops, a pg_catalog.int4_ops, n numeric_ops, s timestamp_ops, o oid_ops)", "create index on t (ch text_ops)", "create index on t (p text_ops)", "\\d"],
    # Ours is refused, so nothing can follow it.
    [T, "create index on t using hash (a)"],
    [T, "create index on t using nope (a)", "create index on t using BTREE (a)", 'create index on t using "BTREE" (a)', "create index on t using nope (z)", "create index on t using nope (a) where sum(a) > 1", "create index on t using nope (a) with (fillfactor = 1)", "\\d"],
    [T, "create index on t ((now()))", "create index on t ((b::timestamptz))", "create index on t ((s::text))", "create index on t ((s::timestamptz))", "create index on t (a) where now() > '2020-01-01'", "create index on t (a) where b::timestamp > '2020-01-01'", "create index on t (a) where s > '2020-01-01'", "create index on t ((s > '2020-01-01'))", "create index on t (z) where now() is null", "create index on t (z, (now()))", "create index on t ((now()), z)", "\\d"],
    [T, "create index on t (a) where a", "create index on t (a) where a = 'x'", "create index on t (a) where (select true)", "create index on t (((select 1)))", "create index on t ((sum(a)))", "create index on t (a) where sum(a) > 1", "create index on t ((a = 1)) where z = 1", "create index on t ((z + 1))", "create index on t ((public.t.a + 1)) where x.a = 1", "create index on t ((public.t.a + 1)) where t.a = 1", "\\d"],
    [T, "create index on t ((1))", "create index on t (('x'))", "create index on t ((null))", "create index on t (($1))", "create index on t (a) where $1", "create index on t ((1 / 0))", "create index on t ((a / 0))", "create index on t (a) where 1 / 0 = 1", "create index on t (a) where true", "create index on t (a) where false", "create index on t (a) where null", "create index on t ((a::numeric(5,2)), (b::varchar(3)))", "create index on t ((s::timestamp(9)))", "\\d"],
    [T, "create index on t (%s) include (a)" % T32, "create index on t (z, %s)" % T32, "create index on t (%s)" % T32, "\\d"],
    # and their names
    [T, "create index t on t (a)", "create index t_pkey on t (a)", "create index if not exists t on t (a)", "create index if not exists t on t (z)", "create index if not exists t on nosuch (a)", "create index if not exists i on t (a)", "create index if not exists i on t (b)", "create table i (a int)", "create table if not exists i (a int)", "select * from i", "drop table i", "truncate i", "\\d"],
    [T, "create index on t ((a + 1), (a + 2), a, b, a, (b || 'x'), (a::text), (case when a > 1 then 2 end), (coalesce(a, 1)), (a is null))", "create index on t (a, (a::text), (a::bigint)) include (b, a)", "create index on t (a)", "create index on t (a)", "create unique index on t (a)", "drop index t_a_idx1", "create index on t (a)", "create index on t ((case a when 1 then b end))", "create index on t ((nullif(a, 1)), (nullif(a, 2)), (greatest(a, 1)))", "\\d"],
    ['create table "Odd One" ("A" int, "é" text)', 'create index on "Odd One" ("A", "é")', 'create index "I" on "Odd One" ((("A")))', "\\d", 'drop index "Odd One_A_é_idx"', "drop index i", "\\d"],
    ["create table abcdefghijabcdefghijabcdefghijabcdefghij (abcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabc int, b int)", *["create index on abcdefghijabcdefghijabcdefghijabcdefghij (%s)" % c for c in ("b", "abcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabc", "abcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabc, abcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabc", "b, b, abcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabc")], "\\d"],
    ["create table t (a int, constraint t_a_idx check (a > 0))", "create index on t (a)", "create schema s", "create table s.t (a int)", "create index on s.t (a)", "create index i on s.t (a)", "create index i on t (a)", "\\d", "drop index i", "drop index i", "drop index s.i", "drop schema s", "drop schema s cascade", "\\d"],
    # options
    [T, *["create index on t (a) with (%s)" % o for o in ("fillfactor = 5", "fillfactor = 50, nope = 1", "toast.fillfactor = 50", "fillfactor = 50, fillfactor = 50", "fillfactor", "fillfactor = 70")], "create index on t (z) with (nope = 1)", "\\d"],
    # dropping them
    [T, "create index i on t (a)", "create index j on t (b)", "drop index nope", "drop index if exists nope", "drop index if exists nope, s9.x, t", "drop index s9.x", "drop index if exists s9.x", "drop index t", "drop table i", "drop index t_pkey", "drop index i, t_pkey", "drop index t_pkey cascade", "drop index if exists t_pkey, i restrict", "\\d",
     "drop index i, j, i", "\\d", "drop index i, a.b.c", "drop index pg_class", "drop index pg_catalog.pg_class", "drop schema i", "drop index i"],
    [T, "begin", "create index i on t (a)", "create index j on t (b)", "drop index i", "create unique index i on t (b)", "\\d", "rollback", "\\d", "begin", "create index i on t (a)", "commit", "truncate t", "\\d", "drop table t", "\\d", "create table i (a int)"],
    # sequences
    ["create sequence s", "create sequence s", "create sequence if not exists s", "create table s (a int)", "create sequence s_as as smallint", "create sequence x increment -3 minvalue -9 maxvalue 7 start 2 cache 4 cycle", "create sequence y as integer increment by 5 no minvalue no maxvalue start with 3 no cycle", "create sequence z as bigint maxvalue 10 minvalue 2", "\\d", "alter sequence x increment 2 no cycle", "alter sequence y as smallint", "alter sequence z as smallint maxvalue 5 restart 3", "alter sequence s no maxvalue owned by none", "\\d", "drop sequence s, x", "drop sequence y, nope", "drop sequence if exists y, nope", "\\d"],
    ["create sequence s start 5 minvalue 6", "create sequence s start 5 maxvalue 4", "create sequence s minvalue 9 maxvalue 8", "create sequence s as smallint minvalue -40000", "create sequence s as nope", "create sequence s as numeric", "create sequence s cache 0", "create sequence s cache -1", "create sequence s increment 0", "create sequence s cycle no cycle", "create sequence s as int as int", "create sequence s start 1 start 2", "create sequence s restart 3", "create sequence nope.s", "create sequence pg_catalog.s", "create sequence a.b.c.d", "create sequence s increment 9223372036854775807", "create sequence q minvalue 9223372036854775808", "create sequence q increment 1.5", "\\d"],
    ["create table t (a serial, b bigserial primary key, c smallserial unique, d serial not null)", "\\d", "drop sequence t_a_seq", "drop sequence t_a_seq cascade", "\\d", "alter sequence t_b_seq owned by none", "alter sequence t_c_seq owned by t.a", "\\d", "drop table t", "\\d"],
    ["create table t_a_seq (x int)", "create sequence t_a_seq1", "create table t (a serial, b int generated always as identity)", "\\d", "create table abcdefghijabcdefghijabcdefghijabcdefghij (abcdefghijabcdefghijabcdefghijabcdefghijabcdefghij serial)", "\\d"],
    ["create table t (a int generated always as identity, b bigint generated by default as identity (start 5 increment 3 cycle maxvalue 100), c smallint generated always as identity (sequence name cc cache 9) primary key)", "\\d", "drop sequence cc", "drop sequence cc cascade", "alter sequence cc owned by none", "alter sequence cc increment 7", "alter sequence cc as bigint", "alter sequence cc as numeric", "\\d", "drop table t", "\\d"],
    ["create table t (a int, b int generated always as (a + 1) stored, c text generated always as ('x' || a) stored, d int generated always as (a) stored not null primary key)", "\\d", "create table u (a int generated always as (1) stored default 2)", "create table u (a int generated always as (1) stored generated always as (2) stored)", "create table u (a int generated always as (random()) stored)", "create table u (a int generated always as (nope) stored)", "create table u (a int, b int generated always as (u.a) stored)", "create table w (a int, b int generated always as (x.a) stored)", "create table w (a bool generated always as (ctid is null) stored)", "create table w (a int, b date generated always as (a) stored)", "create table w (a int, b int generated always as ('x') stored)", "\\d"],
    ["create table t (a int generated always as identity (start 0))", "create table t (a text generated always as identity)", "create table t (a int generated always as identity (as smallint))", "create table t (a int generated always as identity (owned by t.a))", "create table t (a int generated always as identity null)", "create table t (a int null generated always as identity)", "create table t (a serial null)", "create table t (a serial default 1)", "create table t (a int default 1 generated always as identity)", "create table t (a int generated always as identity generated by default as identity)", "create table t (a int generated always as identity not null unique)", "\\d"],
    ["create sequence s", "create table t (a int default nextval('s'), b int default nextval('s') + 1 check (b > 0), c text default 'x')", "drop sequence s", "drop sequence s restrict", "create table u (a int default nextval('nope'))", "create table u (a int default nextval('t'))", "create table u (a int default currval('s'))", "\\d", "drop sequence s cascade", "\\d", "drop table t, u"],
    ["create schema s", "create schema r", "create sequence s.q", "create table r.t (a int default nextval('s.q'), b serial)", "create table s.t (a serial)", "alter sequence s.q owned by r.t.a", "alter sequence s.q owned by s.t.a", "\\d", "drop schema s", "drop schema r", "drop schema s cascade", "\\d", "drop schema r cascade", "\\d"],
    ["create sequence s", "create table t (a int primary key)", "drop table s", "drop sequence t", "drop sequence t_pkey", "drop table if exists s", "alter sequence t restart", "alter sequence t_pkey restart", "truncate s", "alter sequence s owned by t_pkey.a", "alter sequence s owned by s.a", "alter sequence s owned by nope.a", "alter sequence s owned by t.nope", "create table t2 (a int default 1, constraint s unique (a))", "\\d"],
    ["begin", "create sequence s", "create table t (a serial)", "rollback", "\\d", "create table t (a serial)", "begin", "alter sequence t_a_seq increment 5 owned by none", "drop table t", "\\d", "rollback", "\\d", "begin", "drop sequence t_a_seq cascade", "create sequence t_a_seq cycle", "commit", "\\d"],
]

CHOSEN += [
    # columns that come and go
    ["create table t (a int)", "alter table t add b int", "alter table t add column c text collate \"C\", add d varchar(3) null", "alter table t add a int", "alter table t add if not exists a text, add column if not exists e numeric(5,2)", "alter table t add ctid int", "alter table t add f nope", "alter table t add g int, add g int", "alter table t add if not exists ctid int", "\\d"],
    ["create table t (a int, b int, c int, d int)", "alter table t drop b", "\\d", "alter table t drop b", "alter table t drop if exists b, drop column if exists nope", "alter table t add b text", "\\d", "alter table t drop ctid", "alter table t drop a, drop c, drop d, drop b", "\\d", "alter table t add a int", "\\d"],
    ["create table t (a int, b int, c int, unique (a, b), check (a > b), check (c > 0), check (a > 0 or c > 0), unique (c))", "create index i on t (a) where b > 0", "create index on t ((a + c))", "create index on t (c) include (a)", "create index j on t (c)", "alter table t drop a", "\\d", "alter table t drop c", "\\d", "alter table t drop b", "\\d"],
    ["create table t (a int, b int generated always as (a + 1) stored, c int)", "alter table t drop a", "alter table t drop a, drop b", "alter table t drop b, drop a", "\\d", "create table u (a int, b int generated always as (a + 1) stored, c int check (c > b), check (b > 0))", "create index on u (b)", "alter table u drop a cascade", "\\d"],
    ["create table t (a serial, b int, c int)", "alter table t alter b set default nextval('t_a_seq')", "create table u (x int default nextval('t_a_seq'))", "alter table t drop a", "alter table t drop a cascade", "\\d", "create table v (a serial, b int)", "alter table v drop a", "\\d", "create table w (a int generated always as identity, b int)", "alter table w drop a", "\\d"],
    ["create table t (a int unique, b int, c int)", "create table u (x int references t (a), y int)", "alter table t drop a", "alter table t drop constraint t_a_key", "alter table t drop constraint t_a_key cascade", "\\d", "create table v (x int unique, y int references v (x))", "alter table v drop x", "alter table v drop x cascade", "\\d", "drop table t, u, v"],
    ["create table t (a int unique, b int)", "create table u (x int references t (a), y int check (x > y))", "alter table u drop x", "\\d", "alter table t drop a", "\\d"],
    # new names
    ["create table t (a int primary key, b int unique, c int default 1, check (a > 0), check (t.b > public.t.c), d int generated always as (a + b) stored)", "create index on t ((a + c)) where t.c > 0", "alter table t rename to u", "\\d", "alter table u rename a to z", "alter table u rename column b to a", "\\d", "alter table u rename to u", "alter table u rename to t_pkey", "alter table u rename nope to x", "alter table u rename z to a", "alter table u rename ctid to x", "alter table u rename z to ctid", "alter table nope rename to x", "alter table if exists nope rename to x", "alter table if exists nope.x rename to x", "alter table nope.x rename to x", "alter table u rename to t", "\\d"],
    ["create table t (a int primary key, b int constraint x unique, check (a > 0), c int not null)", "alter table t rename constraint x to y", "alter table t rename constraint t_a_check to y", "alter table t rename constraint t_a_check to z", "alter table t rename constraint nope to w", "alter table t rename constraint t_pkey to t", "alter table t rename constraint t_c_not_null to n", "\\d", "alter index y rename to x", "alter index t_pkey rename to p", "alter index x rename to z", "\\d", "alter table x rename to xx", "alter index t rename to tt", "alter index nope rename to q", "alter index if exists nope rename to q", "\\d"],
    ["create table t (a int)", "create index i on t (a)", "create sequence s", "alter index i rename to j", "alter sequence s rename to r", "alter table r rename to s", "alter table j rename to i", "alter sequence t rename to x", "alter sequence i rename to x", "alter sequence s rename to t", "alter index s rename to x", "\\d", "alter table s rename x to y", "alter table i rename a to y", "alter table i rename constraint a to b", "alter table s rename constraint a to b"],
    # defaults and not null
    ["create table t (a int default 1, b int, c int generated always as (a) stored, d int generated always as identity)", "alter table t alter a drop default, alter b set default 5", "\\d", "alter table t alter a drop default", "alter table t alter b set default null", "alter table t alter column b set default 'x'", "alter table t alter b set default a", "alter table t alter c set default 1", "alter table t alter c drop default", "alter table t alter d set default 1", "alter table t alter d drop default", "alter table t alter nope drop default", "alter table t alter ctid set default 1", "alter table t alter b set default 1, alter b set default 2", "\\d"],
    ["create table t (a int not null, b int primary key, c int generated always as identity, d int constraint n not null, e int)", "alter table t alter a drop not null, alter d drop not null, alter e drop not null", "\\d", "alter table t alter b drop not null", "alter table t alter c drop not null", "alter table t alter nope drop not null", "alter table t alter ctid drop not null", "alter table t drop constraint t_b_not_null", "\\d"],
    # identity
    ["create table t (a int not null, b int, c int not null default 1)", "alter table t alter a add generated always as identity", "\\d", "alter table t alter a add generated by default as identity", "alter table t alter b add generated always as identity", "alter table t alter c add generated always as identity", "alter table t alter a set generated by default set increment 5 restart", "\\d", "alter table t alter a set generated always set generated always", "alter table t alter b set generated always", "alter table t alter b drop identity", "alter table t alter b drop identity if exists", "alter table t alter a drop identity", "\\d", "alter table t alter a drop expression", "alter table t alter a drop expression if exists"],
    ["create table t (a int, b int generated always as (a) stored)", "alter table t alter b drop expression", "\\d", "alter table t alter b drop expression", "alter table t alter a drop expression if exists", "alter table t alter nope drop expression if exists", "\\d"],
    # constraints that go
    ["create table t (a int primary key, b int unique, c int not null check (c > 0) references t (b))", "alter table t drop constraint nope", "alter table t drop constraint if exists nope", "alter table t drop constraint t_c_check, drop constraint t_c_fkey, drop constraint t_b_key", "\\d", "alter table t drop constraint t_c_not_null", "\\d", "alter table t drop constraint t_c_not_null, drop constraint t_c_not_null"],
    ["create table t (a int unique)", "create table u (a int references t (a), b int references t (a))", "alter table t drop constraint t_a_key", "drop index t_a_key", "alter table u drop constraint u_a_fkey", "alter table t drop constraint t_a_key cascade", "\\d"],
    # primary keys that come and go
    ["create table t (a int, b int not null, c int constraint n not null, d int unique)", "alter table t add primary key (a, b)", "\\d", "alter table t add primary key (c)", "alter table t drop constraint t_pkey", "\\d", "alter table t add constraint k primary key (c) with (fillfactor = 70)", "\\d", "alter table t drop constraint t_pkey, add primary key (a)", "alter table t drop constraint k, add primary key (d, a), add foreign key (a) references t (d)", "\\d", "alter table t drop a", "alter table t drop d", "alter table t drop d cascade", "\\d", "alter table t add id serial primary key", "\\d", "alter table t rename constraint t_pkey to pk", "alter table t drop id", "\\d", "alter table t add constraint t primary key (b)", "alter table t add constraint n primary key (b)", "alter table t add constraint n_not_null primary key (b)", "\\d"],
    ["create table t (a int, b int, c text)", "create unique index i on t (a, b) with (fillfactor = 60)", "create unique index j on t (c)", "create unique index h on t (a) include (b)", "create unique index g on t (c collate \"C\")", "comment on index i is 'mine'", "create table u (x int, y int, foreign key (y, x) references t (b, a))", "alter table t add constraint k primary key using index i", "\\d", "alter table t add unique using index j, drop constraint k", "alter table t add unique using index j, drop constraint k cascade", "\\d", "alter table t add primary key using index nope", "alter table t add primary key using index g", "alter table t add primary key using index h", "alter table t add constraint j primary key (a)", "alter table t add constraint g primary key (a)", "create table w (a int)", "create unique index wi on w (a)", "alter table t add primary key using index wi", "alter table w add primary key using index wi", "alter table w add primary key using index wi", "alter index wi rename to wj", "\\d", "drop index wj", "alter table w drop constraint wj", "\\d"],
    ["begin", "create table t (a int, b int)", "alter table t add primary key (a)", "savepoint x", "alter table t drop constraint t_pkey, add primary key (b, a)", "\\d", "rollback to x", "\\d", "alter table t alter a drop not null", "rollback to x", "alter table t drop constraint t_pkey, alter a drop not null", "commit", "\\d", "alter table if exists nope add primary key (a)", "create view v as select 1", "alter table t add primary key (a) deferrable", "alter table t add primary key (a, zz)", "alter table t add primary key ()"],
    ["create table t (a int, b int, unique (a), primary key (a), unique (b), constraint x unique (b))", "\\d", "alter table t add constraint x unique (b), add constraint y unique (a)", "\\d", "alter table t drop constraint t_pkey, add primary key (b), add unique (b), add unique (b)", "\\d", "create table u (x int references t (b), y int references t (b))", "alter table t drop constraint x, drop constraint t_b_key", "alter table t drop constraint t_pkey", "\\d"],
    # schemas
    ["create schema s", "create table t (a serial primary key, b int unique, check (public.t.b > 0))", "create index i on t (b)", "alter table t set schema s", "\\d", "alter table s.t set schema s", "alter table s.t set schema nope", "create table i (a int)", "alter table s.t set schema public", "alter index s.i set schema public", "alter sequence s.t_a_seq set schema public", "create sequence q", "alter sequence q set schema s", "\\d", "alter table if exists nope set schema s", "alter table nope set schema s", "alter table s.q set schema public", "alter sequence q set schema s", "\\d"],
    ["create schema s", "create table s.t (a serial, b int check (s.t.b > 0))", "alter schema s rename to r", "\\d", "alter table r.t add c int", "alter schema r rename to public", "alter schema nope rename to x", "alter schema r rename to pg_x", "drop schema r", "drop schema r cascade", "alter schema public rename to p", "create table t (a int)", "\\d", "alter schema p rename to public", "create table t (a int)", "\\d", "alter schema public owner to postgres", "alter schema public owner to nope", "alter schema nope owner to postgres", "alter schema public owner to current_user"],
    # options and owners
    ["create table t (a int primary key) with (fillfactor = 70)", "create index i on t (a) with (fillfactor = 50)", "alter table t set (fillfactor = 80)", "alter index i set (fillfactor = 60)", "alter index t_pkey set (fillfactor = 60)", "\\d", "alter table t reset (fillfactor)", "alter index i reset (fillfactor)", "\\d", "alter table t set (nope = 1)", "alter table t set (fillfactor = 5)", "alter index i set (fillfactor = 5)", "alter table t owner to postgres", "alter table t owner to nope", "alter index i owner to postgres", "alter sequence t owner to postgres"],
    ["create table t (a int)", "create index i on t (a)", "create sequence s", "alter table i add b int", "alter table s add b int", "alter table s drop a", "alter table i alter a set default 1", "alter table pg_class add a int", "alter table pg_class rename to x", "alter table nope add a int", "alter table if exists nope add a int", "alter table if exists nope.x add a int", "alter table nope.x add a int", "alter table a.b.c add a int", "\\d"],
    # several at once
    ["create table t (a int, b int, c int)", "alter table t drop a, add a text, add d int check (d > 0), alter b set default 7", "\\d", "alter table t add x int, drop x", "alter table t drop b, alter b set default 1", "alter table t drop b, drop b", "alter table t rename b to q", "alter table t add e int default 'x', drop a", "\\d", "alter table t alter q drop default, drop q", "\\d"],
    ["begin", "create table t (a int unique, b int)", "alter table t add c int, drop a", "alter table t rename to u", "alter table u rename b to z", "\\d", "commit", "\\d", "begin", "alter table u drop z", "alter table u add z text", "\\d", "rollback", "\\d"],
    # comments
    ["create table t (a int primary key, b serial check (b > 0))", "create index i on t (b)", "create schema s", "comment on table t is 'one'", "comment on column t.a is 'two'", "comment on column public.t.b is 'é'", "comment on constraint t_b_check on t is 'three'", "comment on index i is 'four'", "comment on sequence t_b_seq is 'five'", "comment on schema s is 'six'", "comment on index t_pkey is 'seven'", "\\d", "comment on table t is 'eight'", "comment on column t.a is null", "comment on table t is ''", "\\d", "alter table t drop b", "\\d", "drop schema s", "drop table t", "\\d", "create table t (a int primary key, b int)", "\\d"],
    ["create table t (a int)", "create index i on t (a)", "create sequence s", "comment on table nope is 'x'", "comment on table nope.t is 'x'", "comment on table i is 'x'", "comment on index t is 'x'", "comment on sequence t is 'x'", "comment on column t.nope is 'x'", "comment on column a is 'x'", "comment on column i.a is 'x'", "comment on column s.last_value is 'x'", "comment on constraint nope on t is 'x'", "comment on schema nope is 'x'", "comment on column nope.a is 'x'", "comment on constraint a on nope is 'x'", "comment on table t is null", "\\d"],
    ["create schema s", "create table s.t (a int unique, b serial)", "create index i on s.t (b)", "comment on table s.t is '1'", "comment on index s.i is '2'", "comment on constraint t_a_key on s.t is '3'", "comment on sequence s.t_b_seq is '4'", "comment on column s.t.b is '5'", "comment on schema s is '6'", "comment on index s.t_a_key is '7'", "\\d", "drop index s.i", "alter table s.t drop constraint t_a_key", "alter table s.t rename to u", "\\d", "drop schema s cascade", "\\d"],
]

COLUMNS = ["a", "b", "c", "d"]
TYPES = ["int", "int", "int", "text", "bigint", "numeric(5,2)", "varchar(5)", "bool", "timestamp", "uuid", "char(5)", "bpchar", "nope", "timestamptz(3)", "serial", "bigserial", "smallserial"]
VALUES = ["1", "'1'", "null", "true", "'x'", "1.5", "now()", "a", "'2020-01-01'", "1 + 1", "'t'", "nextval('q')", "nextval('s.q') * 2"]


def name(r, names):
    return r.choice(names)


def condition(r):
    left = r.choice(COLUMNS)
    return r.choice(["%s > 0", "%s is not null", "%s = 'x'", "%s", "%s + 1 > 5", "%s < " + r.choice(COLUMNS), "%s is null or " + r.choice(COLUMNS) + " > 1", "true"]).replace("%s", left)


def label(r):
    return "constraint %s " % r.choice(["x", "y", "t_a_check", "t_pkey", "t", "u_a_key"]) if r.random() < 0.15 else ""


def column(r, used):
    c = r.choice(COLUMNS) if r.random() < 0.05 or len(used) == len(COLUMNS) else r.choice([x for x in COLUMNS if x not in used])
    used.append(c)
    parts = [c, r.choice(TYPES[:12] if r.random() < 0.87 else TYPES)]
    for _ in range(r.choice([0, 0, 0, 1, 1, 2, 3])):
        parts.append(label(r) + r.choice(["not null", "not null", "null", "unique", "primary key", "check (%s)" % condition(r), "default " + r.choice(VALUES), "unique nulls not distinct", "generated always as identity", "generated by default as identity (%s)" % sequence_options(r), "generated always as (%s) stored" % r.choice(["1", "a", "b + 1", "c || 'x'", "a > 1"])]))
    return " ".join(p.replace("constraint x default", "default") if "default" not in p else p[p.index("default"):] for p in parts)


def some(r, used):
    names = used if used and r.random() < 0.95 else COLUMNS
    return ", ".join(r.choice(names) for _ in range(r.choice([1, 1, 2, 2, 3]))) if r.random() < 0.1 else ", ".join(r.sample(names, r.randint(1, len(names))))


def table(r):
    return r.choice(["", "", "", "public.", "s.", "s.", "r."]) + r.choice(["t", "u", "t_pkey", "t_a_key"])


def sequence(r):
    return r.choice(["", "", "", "public.", "s.", "r."]) + r.choice(["q", "q", "t", "t_a_seq", "t_b_seq", "u_a_seq"])


def sequence_options(r):
    kinds = [["increment 2", "increment by -1"], ["maxvalue 50", "no maxvalue"], ["minvalue -5", "no minvalue", "minvalue 2"], ["cycle", "no cycle"], ["start 3", "start with -2"], ["cache 5"]]
    return " ".join(r.choice(k) for k in r.sample(kinds, r.choice([0, 1, 1, 2, 3]))) or "cache 1"


def change_sequence(r):
    k = r.random()
    owner = " owned by " + r.choice(["none", "t.a", "t.b", "u.a", "s.t.a"]) if r.random() < 0.3 else ""
    of = r.choice(["", "", "", " as int", " as smallint", " as bigint"])
    if k < 0.45:
        return "create sequence %s%s%s %s%s" % (r.choice(["", "", "if not exists "]), sequence(r), of, sequence_options(r), owner)
    if k < 0.75:
        return "alter sequence %s%s%s %s%s%s" % (r.choice(["", "", "if exists "]), sequence(r), of, sequence_options(r), owner, r.choice(["", " restart", " restart with 2"]))
    return "drop sequence %s%s%s" % (r.choice(["", "", "if exists "]), ", ".join(sequence(r) for _ in range(r.choice([1, 1, 2]))), r.choice(["", " cascade", " cascade", " restrict"]))


def create_table(r):
    used = []
    items = [column(r, used) for _ in range(r.choice([1, 1, 2, 2, 3, 4]))]
    for _ in range(r.choice([0, 0, 0, 1, 1, 2, 3])):
        item = label(r) + r.choice(["primary key (%s)", "unique (%s)", "unique (%s)", "unique nulls not distinct (%s)"]) % some(r, used) if r.random() < 0.6 else label(r) + r.choice(["check (%s)" % condition(r), "not null " + r.choice(COLUMNS)])
        items.insert(r.randint(0, len(items)) if r.random() < 0.3 else len(items), item)
    return "create table %s%s (%s)" % ("if not exists " if r.random() < 0.15 else "", table(r), ", ".join(items))


def action(r):
    c, maybe, tail = r.choice(COLUMNS), r.choice(["", "", "", "if exists "]), r.choice(["", "", " cascade"])
    k = r.random()
    if k < 0.25:
        return "add %s%s" % (r.choice(["", "", "if not exists "]), column(r, []))
    if k < 0.45:
        return "drop %s%s%s" % (maybe, c, tail)
    if k < 0.55:
        return "drop constraint %s%s%s" % (maybe, r.choice(["t_pkey", "t_a_key", "t_a_check", "t_b_check", "x", "y", "t_%s_not_null" % c, "t_a_b_key"]), tail)
    if k < 0.65:
        return "alter %s set default %s" % (c, r.choice(VALUES))
    if k < 0.8:
        return "alter %s type %s%s%s" % (c, r.choice(TYPES[:12]), r.choice(["", "", "", ' collate "C"']), r.choice(["", "", " using null", " using %s::text" % c, " using 5"]))
    return "alter %s %s" % (c, r.choice(["drop default", "drop not null", "drop not null", "drop identity", "drop identity if exists", "drop expression", "add generated always as identity", "set generated by default"]))


def alter(r):
    k = r.random()
    maybe = "if exists " if r.random() < 0.2 else ""
    if k < 0.6:
        return "alter table %s%s %s" % (maybe, table(r), ", ".join(action(r) for _ in range(r.choice([1, 1, 1, 2, 3]))))
    if k < 0.7:
        return "alter table %s%s rename %s to %s" % (maybe, table(r), r.choice(COLUMNS), r.choice(COLUMNS))
    if k < 0.76:
        return "alter table %s%s rename to %s" % (maybe, table(r), r.choice(["t", "u", "t_pkey"]))
    if k < 0.8:
        return "alter table %s rename constraint %s to %s" % (table(r), r.choice(["t_pkey", "t_a_key", "t_a_check", "x"]), r.choice(["x", "y", "t"]))
    if k < 0.84:
        return "alter table %s%s set schema %s" % (maybe, table(r), r.choice(["s", "r", "public"]))
    if k < 0.88:
        return "alter index %s%s rename to %s" % (maybe, index_name(r), r.choice(["i", "x", "t_pkey"]))
    if k < 0.9:
        return "alter schema %s rename to %s" % (r.choice(["s", "r"]), r.choice(["s", "r", "public"]))
    text = r.choice(["'x'", "'y'", "null"])
    return "comment on %s is %s" % (r.choice(["table " + table(r), "column %s.%s" % (table(r), r.choice(COLUMNS)), "index " + index_name(r), "constraint %s on %s" % (r.choice(["t_pkey", "t_a_check", "t_a_key", "x"]), table(r)), "schema " + r.choice(["s", "r"]), "sequence " + sequence(r)]), text)


def statement(r):
    if r.random() < 0.35:
        return alter(r)
    if r.random() < 0.3:
        return create_index(r) if r.random() < 0.75 else "drop index %s%s" % ("if exists " if r.random() < 0.3 else "", ", ".join(index_name(r) for _ in range(r.choice([1, 1, 2]))))
    kind = r.random()
    if kind < 0.42:
        return create_table(r)
    if kind < 0.55:
        return change_sequence(r)
    maybe = "if exists " if r.random() < 0.3 else ""
    tail = r.choice(["", "", " cascade", " restrict"])
    if kind < 0.7:
        return "drop table %s%s%s" % (maybe, ", ".join(table(r) for _ in range(r.choice([1, 1, 2]))), tail)
    if kind < 0.72:
        return "select * from " + table(r)
    if kind < 0.75:
        return "truncate %s%s" % (", ".join(table(r) for _ in range(r.choice([1, 1, 2]))), tail)
    if kind < 0.85:
        return "create schema %s%s" % ("if not exists " if r.random() < 0.3 else "", r.choice(["s", "s", "postgres", "r"]))
    if kind < 0.9:
        return "drop schema %s%s%s" % (maybe, r.choice(["s", "s", "r", "s, r", "public", "postgres"]), tail)
    return r.choice(["begin", "commit", "rollback", "\\d"])


def index_key(r):
    k = r.choice(COLUMNS) if r.random() < 0.7 else r.choice(["(%s + 1)", "(%s)", "(%s || 'x')", "(%s is null)", "coalesce(%s, 1)", "(%s::text)", "(case when %s then 1 end)"]).replace("%s", r.choice(COLUMNS))
    return k + r.choice(["", "", "", ' collate "C"']) + r.choice(["", "", "", "", " int4_ops", " text_ops"]) + r.choice(["", "", " desc", " asc"]) + r.choice(["", "", " nulls first", " nulls last"])


def create_index(r):
    keys = ", ".join(index_key(r) for _ in range(r.choice([1, 1, 2, 3])))
    return "create %sindex %s%son %s (%s)%s%s%s%s" % (r.choice(["", "", "unique "]), "if not exists i " if r.random() < 0.15 else "", "", table(r), keys, " include (%s)" % r.choice(COLUMNS) if r.random() < 0.15 else "", " nulls not distinct" if r.random() < 0.1 else "",
                                                        " with (fillfactor = 70)" if r.random() < 0.05 else "", " where " + condition(r) if r.random() < 0.25 else "") if r.random() < 0.7 else "create index %s on %s (%s)" % (r.choice(["i", "t", "u", "t_a_idx", "t_pkey"]), table(r), keys)


def index_name(r):
    return r.choice(["", "", "public.", "s."]) + r.choice(["i", "i", "t_a_idx", "t_b_idx", "t_expr_idx", "u_a_idx", "t_pkey", "t"])


def good_table(r, name, others):
    """One that stock takes, with much on its columns."""
    items = []
    for c in COLUMNS:
        k = r.random()
        of = r.choice(["int", "int", "int", "bigint", "text", "numeric(5,2)"])
        extra = r.choice(["", "", "", " not null", " unique", " unique", " default null", " check (%s is not null)" % c, " constraint x%s not null" % c])
        if k < 0.1 and c != "a":
            of, extra = "int", " generated always as (a::int + 1) stored" if c == "b" or r.random() < 0.6 else " generated always as identity"
        elif k < 0.2:
            of, extra = "serial", ""
        elif k < 0.3 and others:
            of, extra = "int", " references %s (%s)" % (r.choice(others), r.choice("abcd"))
        items.append("%s %s%s" % (c, of, extra))
    if r.random() < 0.5:
        items.append("%s (%s)" % (r.choice(["primary key", "unique", "constraint k unique", "constraint k primary key"]), ", ".join(r.sample(COLUMNS, r.choice([1, 1, 2])))))
    if r.random() < 0.5:
        items.append("%scheck (%s is null or %s is not null)" % (r.choice(["", "constraint x "]), *r.sample(COLUMNS, 2)))
    if r.random() < 0.3:
        items.append("foreign key (%s) references %s (%s)" % (r.choice("abcd"), name, r.choice("abcd")))
    return "create table %s (%s)" % (name, ", ".join(items))


def alter_script(r):
    out = ["create schema s"] if r.random() < 0.4 else []
    for name in ("t", "u"):
        for _ in range(3):
            out.append(good_table(r, name, ["t", "u"] if name == "u" else []))
    for _ in range(r.choice([0, 1, 2])):
        keys = r.sample(["a", "b", "c", "d", "(a is null)", "(c is not null and b is null)", "(a::text)"], r.choice([1, 1, 2]))
        out.append("create %sindex %son %s (%s)%s%s" % (r.choice(["", "", "unique "]), r.choice(["", "", "i "]), r.choice("tu"), ", ".join(keys), r.choice(["", "", " include (d)"]), r.choice(["", "", " where b is null", " where c is not null"])))
    for _ in range(r.randint(3, 9)):
        s = alter(r) if r.random() < 0.9 else statement(r)
        out.append(s if r.random() < 0.3 else s.replace("s.t", "t").replace("r.", "").replace("t_pkey", "t"))
        if r.random() < 0.2:
            out.append("\\d")
    return out + ["\\d"]


def random_script(r):
    if r.random() < 0.5:
        return alter_script(r)
    return [statement(r) for _ in range(r.randint(4, 14))] + ["\\d"]


def make(seed, count):
    r = random.Random(seed)
    return CHOSEN + [random_script(r) for _ in range(count)]


SHOW = [
    "select nspname from pg_namespace where nspname !~ '^pg_' and nspname <> 'information_schema' order by nspname collate \"C\"",
    """select n.nspname || '.' || c.relname, coalesce(array_to_string(c.reloptions, ','), ''), coalesce((select string_agg(a.attnum || ':' || a.attname || ':' || format_type(a.atttypid, a.atttypmod)
         || case when a.attnotnull then ':not null' else '' end || case when a.attgenerated <> '' then ':generated' when a.atthasdef then ':default' when a.attisdropped then '' when a.attidentity = 'a' then ':always' when a.attidentity = 'd' then ':by default' else '' end, ' ' order by a.attnum)
       from pg_attribute a where a.attrelid = c.oid and a.attnum > 0), '')
       from pg_class c join pg_namespace n on n.oid = c.relnamespace where c.relkind = 'r' and n.nspname !~ '^pg_' and n.nspname <> 'information_schema' order by n.nspname collate "C", c.relname collate "C" """,
    """select n.nspname || '.' || t.relname, c.conname, c.contype::text, coalesce(array_to_string(c.conkey, ','), ''), coalesce((select i.indnullsnotdistinct from pg_index i where i.indexrelid = c.conindid), false)::text,
         coalesce((select array_to_string(x.reloptions, ',') from pg_class x where x.oid = c.conindid and c.contype in ('p', 'u')), '')
       from pg_constraint c join pg_class t on t.oid = c.conrelid join pg_namespace n on n.oid = t.relnamespace where n.nspname !~ '^pg_' and n.nspname <> 'information_schema' order by n.nspname collate "C", t.relname collate "C", c.conname collate "C" """,
    """select n.nspname || '.' || t.relname, x.relname, i.indisunique::text, i.indnullsnotdistinct::text, coalesce(array_to_string(x.reloptions, ','), ''), i.indkey::text, i.indoption::text, i.indnkeyatts::text,
         (select string_agg(case when o.opcdefault then '' else o.opcname end, ',' order by k) from unnest(i.indclass) with ordinality u (c, k) join pg_opclass o on o.oid = u.c), (i.indpred is not null)::text
       from pg_index i join pg_class x on x.oid = i.indexrelid join pg_class t on t.oid = i.indrelid join pg_namespace n on n.oid = t.relnamespace
       where n.nspname !~ '^pg_' and n.nspname <> 'information_schema' and not exists (select from pg_constraint c where c.conindid = i.indexrelid and c.contype in ('p', 'u')) order by n.nspname collate "C", t.relname collate "C", x.relname collate "C" """,
    """select n.nspname || '.' || c.relname, concat_ws(' ', format_type(s.seqtypid, null), s.seqstart, s.seqincrement, s.seqmin, s.seqmax, s.seqcache, case when s.seqcycle then 'true' else 'false' end),
         coalesce((select t.relname || '.' || a.attname || case when d.deptype = 'i' then ' identity' else '' end from pg_depend d join pg_class t on t.oid = d.refobjid join pg_attribute a on a.attrelid = t.oid and a.attnum = d.refobjsubid
           where d.classid = 'pg_class'::regclass and d.objid = c.oid and d.refclassid = 'pg_class'::regclass and d.deptype in ('a', 'i')), '-')
       from pg_sequence s join pg_class c on c.oid = s.seqrelid join pg_namespace n on n.oid = c.relnamespace order by n.nspname collate "C", c.relname collate "C" """,
    # A new public has none here, and the first one's isn't ours to show.
    """select what, d.objsubid::text, d.description from pg_description d join (
         select 'pg_class'::regclass as class, c.oid as object, n.nspname || '.' || c.relname as what from pg_class c join pg_namespace n on n.oid = c.relnamespace
         union all select 'pg_constraint'::regclass, c.oid, n.nspname || '.' || t.relname || '.' || c.conname from pg_constraint c join pg_class t on t.oid = c.conrelid join pg_namespace n on n.oid = t.relnamespace
         union all select 'pg_namespace'::regclass, oid, nspname from pg_namespace) x on x.class = d.classoid and x.object = d.objoid
       where d.objoid >= 16384 order by what collate "C", d.objsubid, d.description collate "C" """,
]


def show(cur):
    parts = []
    for query, tag in zip(SHOW, ("schema", "table", "constraint", "index", "sequence", "comment")):
        for row in cur.execute(query).fetchall():
            parts.append(tag + " " + " | ".join(row))
    return "\t".join(["state"] + [esc(p) for p in parts])


def ask(scripts):
    import psycopg

    conn = psycopg.connect("host=/var/run/postgresql user=postgres dbname=postgres", autocommit=True)
    said = []
    conn.add_notice_handler(lambda d: said.append("\t".join([d.severity_nonlocalized.lower(), d.sqlstate, esc(d.message_primary or ""), esc(d.message_detail or "")])))
    cur = conn.cursor()
    out = []
    for script in scripts:
        for (schema,) in cur.execute("select nspname from pg_namespace where nspname !~ '^pg_' and nspname <> 'information_schema'").fetchall():
            cur.execute('drop schema "%s" cascade' % schema)
        cur.execute("create schema public")
        for s in script:
            said.clear()
            if s == "\\d" and conn.info.transaction_status.name != "INERROR":
                out.append(show(cur))
                continue
            try:
                cur.execute("select 1" if s == "\\d" else s, prepare=False)
                answer = "ok"
            except psycopg.Error as e:
                d = e.diag
                answer = "\t".join(["err", d.sqlstate, esc(d.message_primary or ""), esc(d.message_detail or ""), esc(d.message_hint or ""), d.statement_position or "0"])
            out.append("\t".join([answer] + said))
        cur.execute("rollback")
    return out


def main():
    what, args = sys.argv[1], sys.argv[2:]
    if what == "make":
        lines = []
        for script in make(int(args[0]), int(args[1])):
            lines += ["---"] + [esc(s) for s in script]
        write(args[2], lines)
        return
    lines = read(args[0])
    statements = [x for x in lines if x != "---"]
    if what == "ask":
        scripts = []
        for x in lines:
            if x == "---":
                scripts.append([])
            else:
                scripts[-1].append(unesc(x))
        write(args[1], ask(scripts))
        return
    stock, ours = read(args[1]), read(args[2])
    assert len(stock) == len(ours) == len(statements), (len(stock), len(ours), len(statements))
    wrong, i, not_yet = 0, 0, 0
    script = []
    skip = False
    for x in lines:
        if x == "---":
            script, skip = [], False
            continue
        script.append(x)
        a, b = stock[i], ours[i]
        i += 1
        if (skip or a == b) and not is_lost(b):
            continue
        # What we can't do yet may differ, and so may everything after it.
        skip = True
        # Stock's own index stops these before its check does.
        if "\t23505\t" in a and "pg_constraint" in a and b.startswith("err\t42710"):
            continue
        # Stock looks for an expression's columns in an index before it says that indexes can't have indexes.
        if a.startswith("err\t42") and script[-1].startswith("create") and ("\tcannot open relation" in b or "\tcannot create index on relation" in b):
            continue
        # We look at each default when the table is made, and at a sequence's owner before the sequence is there.
        if a.startswith("ok") and b.startswith("err\t42809\t") and "is not a sequence" in b and "nextval" in x:
            continue
        if "owned by" in x and a.startswith(("err\t42P01", "err\t42809")) and b.startswith(("err\t42601", "err\t42P01")):
            continue
        # Which action it was, and what other actions said before the one that failed.
        if "\tALTER action " in a and "\tALTER action " in b or script[-1].startswith("alter") and a.startswith("err") and a.split("\t")[:6] == b.split("\t")[:6]:
            continue
        # The second of several mistakes.
        if script[-1].startswith("alter") and a.startswith("err") and b.startswith("err") and (", " in script[-1] or a.startswith("err\t22023")):
            continue
        # A column is looked for in an index too, and may be told with its schema.
        if "comment on column" in script[-1] and a.startswith("err\t42703") and b.startswith(("err\t42809", "err\t42703")):
            continue
        # A constraint is looked for in an index too.
        if "rename constraint" in script[-1] and a.startswith("err\t42704") and b.startswith("err\t42704"):
            continue
        # A mistake without its place.
        if a.startswith("err\t") and b == "\t".join(a.split("\t")[:5] + ["0"]):
            continue
        # Stock doesn't always say where the name is.
        if script[-1].startswith(("alter", "comment")) and a.startswith("err") and a.endswith("\t0") and a.split("\t")[:5] == b.split("\t")[:5]:
            continue
        # The second of two mistakes.
        if a.startswith("err\t42P17") and b.startswith("err\t42804") or a.startswith("err\t42601\tconflicting NULL") and b.startswith("err\t42601"):
            continue
        # Either of a generated column and a check with an unknown column can be told first.
        if a.startswith("err\t42703") and b.startswith("err\t42P17\tgeneration expression is not immutable") and "stored" in script[-1] and "check (" in script[-1]:
            continue
        # The same missing column, which is looked for in USING first or in the table first.
        missing = re.match(r'err\t42703\tcolumn "(\w+)" does not exist', a)
        if missing and " using " in script[-1] and b.startswith(f'err\t42703\tcolumn "{missing[1]}" of relation'):
            continue
        # A thing that's dropped twice in one statement counts as several in stock.
        if a.startswith("err\t2BP01\tcannot drop desired object(s)") and b.startswith("err\t2BP01\tcannot drop ") and a.split("\t")[3:] == b.split("\t")[3:]:
            continue
        if b.startswith("err\t0A000\tnot supported yet"):
            not_yet += 1
            continue
        wrong += 1
        if wrong <= 40:
            print("\n".join(script[-6:]), "\n  stock:", a, "\n  ours: ", b, "\n")
    print("%d statements in %d scripts, %d scripts differ, %d reach what we can't do yet" % (len(statements), lines.count("---"), wrong, not_yet))
    sys.exit(1 if wrong else 0)


main()
