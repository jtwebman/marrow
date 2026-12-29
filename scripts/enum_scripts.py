"""Scripts about enums, for scripts/sql_diff.py."""

import re

MOOD = "create type mood as enum ('sad', 'ok', 'happy')"
COLOR = "create type color as enum ('red', 'green', 'blue', 'light blue', 'Red')"
KINDS_OF = ("select typname, typnamespace::regnamespace, typowner::regrole is not null, typlen, typbyval, typtype, typcategory, typispreferred, typisdefined, typdelim, typrelid, typsubscript, typelem::regtype, "
            "typarray::regtype, typinput, typoutput, typreceive, typsend, typmodin, typmodout, typanalyze, typalign, typstorage, typnotnull, typbasetype, typtypmod, typndims, typcollation, typdefaultbin, typdefault, typacl "
            "from pg_type where oid >= 16384 and typtype = 'e' or typelem >= 16384 and typname not in ('_t', '_u', '_w') order by typname")

# What there is of tables, as the system tables tell it.
LEFT = ["select c.oid::regclass::text, attnum, attname, format_type(atttypid, atttypmod), attnotnull, attgenerated, attisdropped, pg_get_expr(adbin, adrelid) from pg_class c join pg_attribute a on attrelid = c.oid left join pg_attrdef on adrelid = c.oid and adnum = attnum where relkind = 'r' and c.oid >= 16384 and attnum > 0 order by 1, 2",
        "select conrelid::regclass::text, conname, pg_get_constraintdef(oid) from pg_constraint where conrelid >= 16384 order by 1, 2", "select indrelid::regclass::text, pg_get_indexdef(indexrelid) from pg_index where indrelid >= 16384 and indrelid::regclass::text not like 'pg_toast%' order by 1, 2",
        "select relname from pg_class where relkind = 'S' order by 1", "select typname from pg_type where typtype = 'e' or typelem >= 16384 and typname not in ('_t', '_u', '_v', '_p', '_c', '_e', '_d', '_w', '_only1') order by 1"]

CHOSEN = [
    # making them
    [MOOD, MOOD, "create type e as enum ()", "create type d as enum ('a', 'b', 'a')", "create type l as enum ('%s')" % ("x" * 63), "create type l2 as enum ('%s')" % ("x" * 64), "create type l3 as enum ('%s')" % ("ä" * 32), "create type b as enum ('')", "select ''::b = ''",
     "create type nope.x as enum ('a')", "create type a.b.c.d as enum ('a')", "create type \"Big One\" as enum ('a')", "select 'a'::\"Big One\", pg_typeof('a'::\"Big One\")", "select 'a'::big", "create schema s", "create type s.mood as enum ('other')", "select 'other'::s.mood, 'ok'::mood, 'ok'::public.mood",
     "select 'ok'::s.mood", "select pg_typeof('other'::s.mood), pg_typeof('ok'::public.mood), pg_typeof(null::s.mood[])", "create type t as enum ('a')", "create table t (a int)", "create sequence t", "create type u as enum ('a', 'b', )", "create type u as enum (a)", "create type u as enum ('a' 'b')",
     "create table w (a int)", "create type w as enum ('a')", "create sequence q", "create type q as enum ('q')", "alter table w rename to t", "create table s.t (a int)", "alter table s.t set schema public", "drop table w, s.t", "create type w as enum ('a')", "create table if not exists w (a int)"],
    [MOOD, "select 'ok'::mood", "select 'nope'::mood", "select 'Ok'::mood", "select ' ok'::mood", "select null::mood", "select mood 'sad'", "select cast('sad' as mood)", "select 'sad'::mood[]", "select '{sad,happy,null}'::mood[]", "select '{sad,nope}'::mood[]", "select 'sad'::nope", "select 'sad'::nope.mood", "select 'sad'::mood(3)", "select 'sad'::_mood", "select '{sad}'::_mood",
     "select array['sad', 'ok']::mood[], array['sad'::mood, 'ok']", "select '{{sad,ok},{happy,null}}'::mood[]", "select ('{sad,ok,happy}'::mood[])[2], ('{sad,ok,happy}'::mood[])[2:3]", "select x from unnest('{sad,ok}'::mood[]) x", "select 'ok'::mood::text || '!', 'ok'::mood::varchar(1), 'ok'::mood::char(4)", "select 'ok'::text::mood", "select 'ok'::varchar::mood", "select 'ok'::char(5)::mood", "select 'ok'::name::mood",
     "select 'ok'::mood::int", "select 1::mood", "select true::mood", "select 'ok'::mood::bytea", "select 'ok' || 'ok'::mood", "select 'ok'::mood || 'ok'::mood", "select 'ok'::mood || 'ok'::text", "select '{sad}'::mood[] || 'ok'::mood, '{sad}'::mood[] || '{ok}'::mood[]", "select '{sad}'::mood[]::text[], array['sad'::text]::mood[]", "select array['no'::text]::mood[]"],
    # comparing
    [MOOD, COLOR, "select 'sad'::mood < 'ok', 'happy'::mood > 'ok'::mood, 'ok'::mood = 'ok', 'ok'::mood <> 'ok', 'ok'::mood <= 'sad', 'ok'::mood >= null", "select 'ok'::mood = 'nope'", "select 'ok'::mood = 'ok'::text", "select 'ok'::mood = 'red'::color", "select 'ok'::mood = 1", "select 'ok'::mood is distinct from 'sad', 'ok'::mood is not distinct from null", "select 'ok'::mood in ('ok', 'sad')", "select 'ok'::mood in ('ok', 'nope')",
     "select 'ok'::mood = any('{sad,ok}')", "select 'ok'::mood = any('{sad,ok}'::text[])", "select 'ok'::mood < all('{happy}'::mood[])", "select 'ok'::mood between 'sad' and 'happy'", "select 'ok'::mood like 'o%'", "select 'ok'::mood::text like 'o%'", "select greatest('ok'::mood, 'sad', 'happy'), least('ok'::mood, null, 'sad'), nullif('ok'::mood, 'ok'), coalesce(null, 'ok'::mood)",
     "select greatest('ok'::mood, 'red'::color)", "select case when true then 'ok'::mood else 'sad' end", "select case when true then 'ok'::mood else 'red'::color end", "select case 'ok'::mood when 'sad' then 1 when 'ok' then 2 end", "select ('ok'::mood, 1) < ('ok', 2)", "select 'sad'::mood collate \"C\"", "select -'sad'::mood", "select 'sad'::mood + 1", "select '{sad}'::mood[] = '{sad}', '{sad}'::mood[] < '{ok}', '{sad,ok}'::mood[] @> '{ok}', '{sad,ok}'::mood[] && '{happy}'",
     "select '{sad}'::mood[] = '{red}'::color[]"],
    # functions
    [MOOD, "select enum_first(null::mood), enum_last('sad'::mood), enum_range(null::mood)", "select enum_range('ok'::mood, 'happy'), enum_range(null, 'ok'::mood), enum_range('ok'::mood, null), enum_range('happy'::mood, 'sad')", "select enum_range('ok'::mood)", "select enum_first(null)", "select enum_first('ok'::text)", "select enum_range(null::mood, null)", "create type e as enum ()", "select enum_first(null::e)", "select enum_range(null::e)", "select enum_last(null::e)",
     "select unnest(enum_range(null::mood))", "select upper('ok'::mood)", "select length('ok'::mood)", "select concat('ok'::mood, 1), format('%s %L %I', 'ok'::mood, 'ok'::mood, 'sad'::mood), quote_literal('ok'::mood), quote_nullable('ok'::mood)", "select to_json('ok'::mood), to_jsonb('{sad,ok}'::mood[]), json_build_object('ok'::mood, 'sad'::mood), jsonb_build_array('ok'::mood)", "select row_to_json(x) from (select 'ok'::mood m) x",
     "select array_position('{sad,ok}'::mood[], 'ok'), array_append('{sad}'::mood[], 'ok'), array_remove('{sad,ok}'::mood[], 'ok'), array_length('{sad,ok}'::mood[], 1), array_to_string('{sad,null}'::mood[], ',', '?')", "select array_sort('{ok,happy,sad}'::mood[])", "select md5('ok'::mood::text)", "select pg_typeof('ok'::mood), pg_typeof('{ok}'::mood[])", "select string_agg('ok'::mood, ',')", "select string_agg('ok'::mood::text, ',')", "select replace('ok'::mood::text, 'o', 'a')", "select sum('ok'::mood)", "select 'ok'::mood::text::json"],
    # in tables
    [MOOD, "create table t (id int primary key, m mood, d mood not null default 'ok', all_of mood[] default '{sad}', check (m <> 'sad'))", "insert into t values (1, 'ok'), (2, 'happy', 'sad', null), (3, null, 'happy', '{ok,happy}')", "select * from t order by id", "insert into t values (4, 'sad')", "insert into t values (4, 'nope')", "insert into t values (4, 'ok'::text)", "insert into t values (4, 'ok'::text::mood) returning m, d", "insert into t values (5, null, null)",
     "insert into t (id, m) select 10 + id, m from t", "insert into t (id, m) select 20, 'ok'", "insert into t (id, m) select 21, x from (values ('ok')) v(x)", "insert into t (id, m) values (22, 'happy'), (23, 'ok')", "select id, m from t order by m desc nulls last, id", "select id from t where m = 'ok' order by id", "select id from t where m > 'ok' order by id", "select id from t where m in ('happy', 'ok') and d = 'ok' order by id",
     "select m, count(*), min(d), max(d) from t group by m order by m", "select distinct m from t order by m", "select max(m), min(m), count(distinct m), array_agg(m order by m, id) from t", "select a.id, b.id from t a join t b on a.m = b.d where a.id < 4 and b.id < 4 order by 1, 2", "update t set m = 'happy' where m = 'ok' returning id, old.m, new.m", "update t set m = d", "update t set m = 'sad' where id = 1", "update t set d = m::text where id = 1", "update t set m = null, d = 'sad' where id = 1 returning *",
     "delete from t where d = 'sad' returning id, d", "select m from t union select d from t order by 1", "select m from t where id = 3 union all select 'ok'", "select m from t union select 'x'::text", "select m::text from t union select 'x' order by 1", "select (select m from t where id = 3), exists (select 1 from t where m = 'happy')", "select id from t where all_of @> '{sad}' order by id", "select id, unnest(all_of) from t where id = 3", "with x as (select 'ok'::mood y) select id from t, x where d = y order by id"],
    # indexes
    [MOOD, "create table t (id int primary key, m mood, u mood unique)", "insert into t select i, case i % 4 when 0 then 'sad' when 1 then 'ok' when 2 then 'happy' end::mood from generate_series(1, 40) i", "create index on t (m)", "create index on t (m desc, id)", "create index on t ((m::text))", "create index p on t (id) where m = 'ok'", "create index on t ((m = 'ok'))", "create index on t (m enum_ops)", "create index on t (m text_ops)", "create index on t (m collate \"C\")",
     "select id from t where m = 'sad' order by id", "select id from t where m > 'sad' order by m, id limit 12", "select m, id from t order by m desc nulls last, id limit 5", "select id from t where m = 'ok' and id < 10 order by id", "select max(m), min(m) from t", "update t set m = 'happy' where m = 'sad'", "select count(*) from t where m = 'happy'", "select count(*) from t where m is null", "insert into t values (100, null, 'ok')", "insert into t values (101, null, 'ok')", "insert into t values (101, null, 'ok') on conflict (u) do nothing",
     "insert into t values (101, 'sad', 'ok') on conflict (u) do update set m = excluded.m returning *", "create unique index on t (m)", "select pg_get_indexdef(indexrelid) from pg_index where indrelid = 't'::regclass order by 1", "delete from t where m = 'happy'", "select count(*) from t"],
    # keys
    [COLOR, "create table p (c color primary key, n int)", "insert into p values ('red', 1), ('blue', 2), ('light blue', 3)", "create table r (id int, c color references p on update cascade on delete set null)", "insert into r values (1, 'red'), (2, 'green')", "insert into r values (1, 'red'), (2, 'blue'), (3, null)", "delete from p where c = 'red'", "update p set c = 'green' where c = 'blue'", "select * from r order by id", "insert into p values ('light blue', 0)", "create table z (c text references p)", "create table z (id int, c color, primary key (id, c))",
     "insert into z values (1, 'red'), (1, 'blue')", "insert into z values (1, 'blue')", "select * from z where (id, c) > (1, 'red')", "select * from p join z using (c)", "select * from p left join r using (c) order by c"],
    # what tables say of them
    [COLOR, "create table t (a color not null default 'light blue', b color[] default array['red'::color], c text default 'red'::color::text, d color generated always as (case when a = 'red' then 'green' else a end) stored, constraint k check (a <> 'Red' and a in ('red', 'light blue')), check (b is null or 'red' = any(b)))",
     "select pg_get_expr(adbin, adrelid) from pg_attrdef where adrelid = 't'::regclass order by adnum", "select conname, pg_get_constraintdef(oid) from pg_constraint where conrelid = 't'::regclass and contype = 'c' order by 1", "insert into t default values returning *", "insert into t (a) values ('Red')", "insert into t (a, b) values ('red', '{green}')", "create index i on t (a) where a > 'red' and a = any('{red,blue}')", "select pg_get_indexdef('i'::regclass)",
     "select attname, attlen, attbyval, attalign, attstorage, format_type(atttypid, atttypmod), attcollation, atthasdef from pg_attribute where attrelid = 't'::regclass and attnum > 0 order by attnum", "set search_path = pg_catalog", "select pg_get_expr(adbin, adrelid) from pg_attrdef where adrelid = 'public.t'::regclass order by adnum", "select pg_get_constraintdef(oid) from pg_constraint where conrelid = 'public.t'::regclass and contype = 'c' order by 1", "select 'public.color'::regtype, format_type('public.color'::regtype, null)", "insert into public.t values ('nope')", "select 'red'::color", "reset search_path"],
    # the system tables
    [MOOD, "create schema s", "create type s.zz as enum ('p')", KINDS_OF, "select enumtypid::regtype, enumsortorder, enumlabel from pg_enum order by 1::text, 2", "select t.typname, e.enumlabel from pg_type t join pg_enum e on t.oid = e.enumtypid where t.typname = 'mood' order by enumsortorder", "select enumlabel from pg_enum where enumtypid = 'mood'::regtype order by enumsortorder", "select count(*) from pg_enum where enumtypid = 0", "select 'mood'::regtype, 'mood[]'::regtype, '_mood'::regtype, 's.zz'::regtype, to_regtype('nope'), to_regtype('s.nope')", "select 'nope'::regtype", "select 'nope.x'::regtype",
     "select pg_type_is_visible('mood'::regtype), pg_type_is_visible('s.zz'::regtype), format_type('mood'::regtype, null), format_type('mood[]'::regtype, -1), format_type(99999999, null), format_type(99999998, null), format_type(99999996, 3), format_type(99999997, null)", "comment on type mood is 'how it is'", "comment on type nope is 'x'", "select obj_description('mood'::regtype, 'pg_type')", "select description from pg_description where objoid = 'mood'::regtype", "comment on type mood is null", "select obj_description('mood'::regtype, 'pg_type')",
     "create table t (a mood, b mood[])", "select classid::regclass, objsubid, refclassid::regclass, refobjid::regtype, deptype from pg_depend where refclassid = 'pg_type'::regclass and refobjid >= 16384 and deptype = 'n' and classid = 'pg_class'::regclass order by 2"],
    # dropping
    [MOOD, "create table t (a mood check (a <> 'ok') default 'sad', b mood[], c text default 'sad'::mood::text)", "create index on t (a) where a = 'sad'", "drop type mood", "drop type t", "drop type _mood", "drop type int4", "drop type nope", "drop type if exists nope", "drop type if exists nope.x, mood", "drop type nope.x", "drop type mood, mood", "alter table t drop column a, drop column b", "drop type mood", "alter table t alter c drop default", "drop type mood", "select 'ok'::mood", "select typname from pg_type where oid >= 16384 and typtype = 'e'", MOOD, "drop type mood restrict",
     "create schema s", "create type s.a as enum ('x')", "create table s.t (x s.a)", "drop schema s", "drop schema s cascade", "select count(*) from pg_enum", "create type a as enum ('1')", "create type b as enum ('2')", "drop type a, b", "drop type a"],
    [MOOD, "create table t (id int, m mood)", "create table u (id int check (id::text <> 'ok'::mood::text))", "drop type mood", "drop table u", "drop type mood", "drop table t", "drop type mood", "create table t (m mood)"],
    # a column is gone, and then its type
    [MOOD, "create table t (id int primary key, a mood, b mood[], c text)", "insert into t values (1, 'ok', '{sad,ok}', 'x'), (2, 'sad', null, 'y'), (3, null, '{}', 'z')", "alter table t drop column a", "select * from t order by id", "update t set c = 'w' where id = 1 returning *", "alter table t drop column b", "drop type mood", "select * from t order by id",
     "update t set id = id + 10 where id < 3 returning *", "insert into t values (3, 'q') on conflict (id) do update set c = t.c || excluded.c returning *", "create index on t (c)", "delete from t where id = 11 returning *", MOOD, "alter table t add a mood", "update t set a = 'happy' where id = 12", "select * from t order by id"],
    # what goes along
    ["create type m as enum ('a', 'b')", "create table p (id int, x m unique, y m[], z text default 'a'::m::text, w int check (w::text <> 'b'::m::text), g int generated always as (case when x = 'a' then 1 else 2 end) stored, n int)",
     "create index i1 on p (n) where x > 'a'", "create index i2 on p (n) where case when n > 0 then 'a'::m else 'b' end < 'b'", "create index i3 on p ((g + 1))", "create table c (id int, x m references p (x), check (x <> 'b'), check (id > 0 or x = 'a'))",
     "create table only1 (x m)", "insert into p (id, x) values (1, 'a'), (2, 'b')", "insert into c values (1, 'a')", "comment on column p.x is 'gone'", "comment on index i2 is 'gone too'", "drop type m", "drop type m restrict", "begin", "drop type m cascade", *LEFT, "rollback", "select * from p order by id", "@2 begin", "@2 select x from p order by id",
     "drop type m cascade", "@2 commit", "@2 select * from p order by id", *LEFT, "insert into p values (3, 'z', 0, 5) returning *", "insert into c values (7) returning *", "select * from only1", "insert into only1 default values", "select count(*) from only1", "alter table only1 add x int", "select * from only1", "create type m as enum ('c')", "alter table c add x m", "insert into c values (8, 'c')", "select * from c order by id",
     "select count(*) from pg_description where description like 'gone%'"],
    ["create schema s", "create type s.k as enum ('a', 'b')", "create table s.t (a s.k, b s.k)", "create table t (a s.k unique, b s.k not null, c s.k[] unique, foreign key (a) references t (a), constraint both_ check (a < b))", "create sequence sq", "create table u (id int default nextval('sq'), l s.k default 'a', o int)",
     "create index on u (o, l)", "create index on u (o) include (l)", "insert into u (o) values (1)", "drop schema s", "drop schema s cascade", *LEFT, "select * from u", "insert into u (o) values (2) returning *"],
    ["create type k1 as enum ('a')", "create type k2 as enum ('b')", "create table v (a k1, b k2, check ('a'::k1::text <> 'b'::k2::text), c int)", "create table w (d int default array_length('{b,b}'::k2[], 1), e k2[], f k1)", "drop type k1, k2", "drop type k2, k1", "drop type k1, k2 cascade", *LEFT, "insert into w default values returning *"],
    # keys that go because of a column that they carry, and sequences that go with one
    ["create type k as enum ('a', 'b')", "create table p (id int, n int, x k, g int generated always as (case when x = 'a' then 1 else 2 end) stored)", "create unique index carries on p (n) include (x)", "create unique index made on p (id, g)", "create table c (a int references p (n), b int, d int, foreign key (b, d) references p (id, g))", "create sequence q owned by p.x",
     "create table e (a int default nextval('q'), b int)", "insert into p values (1, 1, 'a')", "insert into c values (1, 1, 1)", "insert into e values (default, 1)", "drop type k", "drop type k cascade", *LEFT, "insert into c values (5, 5, 5)", "insert into e (b) values (2)", "select * from e order by b", "select nextval('q')", "delete from p", "select * from p"],
    ["create type k as enum ('a', 'b')", "create schema s", "create table s.p (x k unique, y int unique)", "create table c (a k references s.p (x), b int references s.p (y), c k)", "drop schema s", "drop schema s cascade", *LEFT, "insert into c values ('a', 1)", "drop type k cascade", "select * from c"],
    ["create schema s", "create type s.k as enum ('a')", "create table s.p (x s.k unique, y int)", "create table c (a s.k references s.p (x), b int)", "create sequence s.q", "create table d (a int default nextval('s.q'), b s.k)", "alter sequence s.q owned by s.p.y", "drop schema s", "drop schema s cascade", *LEFT, "drop table c, d"],
    [MOOD, "create table t (m mood)", "insert into t values ('ok')", "begin", "drop type mood cascade", "@2 select * from t", "@3 insert into t values ('sad')", "rollback", "@2 commit", "select count(*) from t", "begin", "insert into t values ('happy')", "@2 drop type mood", "@2 drop type mood cascade", "commit", "select count(*) from t", "select * from t limit 1"],
    [MOOD, "create table t (id int, m mood default 'ok')", "create table u (m mood)", "drop type if exists nope, mood cascade", "drop type if exists nope, mood cascade", "alter table t add m int default 3", "select * from t"],
    [MOOD, "create table p (m mood primary key, n int)", "create table c (id int, m mood references p)", "drop type mood", "drop type mood cascade", "select n from p", "select * from c"],
    # a primary key that goes, so that the rows stand in another order
    [MOOD, "create table p (id int, m mood, n int unique, t text, primary key (m, id))", "create index on p (t)", "create index on p (n) include (t)", "create table c (id int primary key, m mood, n int references p (n), foreign key (m, id) references p)", "comment on constraint p_pkey on p is 'gone'", "insert into p select i, case i % 3 when 0 then 'sad' when 1 then 'ok' else 'happy' end::mood, i * 2, repeat('x', 900) || i from generate_series(1, 300) i",
     "insert into c values (1, 'ok', 2), (2, 'happy', null)", "drop type mood", "begin", "drop type mood cascade", "select count(*), sum(id), sum(length(t)) from p", "rollback", "select m, count(*) from p group by m order by m", "drop type mood cascade", *LEFT, "select id, n, length(t) from p where n = 40", "select count(*), sum(id), sum(length(t)) from p", "insert into p values (1, 2, 'x')", "insert into p values (1, 1000, 'x')", "insert into p (n) values (1002)", "select id, n from p where t = 'x'",
     "update p set n = n + 1 where id = 1 returning id, n", "delete from p where id > 200", "select count(*) from p", "select * from c order by id", "alter table p add primary key (n)", *LEFT],
    [MOOD, "create table p (m mood primary key)", "create table u (m mood primary key, l mood[], n int default 5)", "create table c (id int primary key, m mood)", "insert into p values ('ok'), ('sad')", "insert into u values ('happy', '{ok}')", "insert into c values (1, 'ok')", "drop type mood cascade", *LEFT, "select count(*) from p", "select * from u", "select * from c", "insert into u values (default) returning *", "insert into p default values", "select count(*) from p"],
    ["create type k as enum ('a', 'b')", "create type l as enum ('p', 'q')", "create table t (x k primary key, y l, z int)", "create table u (y l primary key, x k)", "insert into t values ('a', 'q', 1), ('b', 'p', 2)", "insert into u values ('q', 'b'), ('p', null)", "begin", "alter table t add w l default 'q'", "drop type k cascade", "select * from t order by z", "savepoint s", "drop type l cascade", "select * from t order by z", "rollback to s", "select * from u order by y", "commit", "select * from t order by z", "drop type l cascade", "select * from t order by z", "select count(*) from u"],
    ["create schema s", "create type s.k as enum ('a', 'b')", "create table t (x s.k primary key, y int)", "create table s.p (id int primary key)", "insert into t values ('b', 1), ('a', 2)", "drop schema s cascade", *LEFT, "select * from t order by y"],
    [MOOD, "create table t (m mood primary key, n int)", "insert into t values ('ok', 1), ('sad', 2)", "@2 begin isolation level repeatable read", "@2 select * from t order by m", "@3 begin", "@3 select n from t where m = 'ok'", "drop type mood cascade", "@3 commit", "@2 select n from t order by n", "@2 commit", "select * from t order by n"],
    [MOOD, "create table t (m mood primary key, n int)", "insert into t values ('ok', 1), ('sad', 2)", "begin", "drop type mood cascade", "@2 insert into t values ('happy', 3)", "insert into t values (4)", "commit", "@2 insert into t values (5)", "select * from t order by n"],
    [MOOD, "create table g (id int, m mood, g int generated always as (case when m = 'ok' then 1 else 2 end) stored, primary key (g))", "insert into g values (1, 'ok')", "drop type mood cascade", "select * from g"],
    ["create type a as enum ('1')", "create type b as enum ('1')", "create table t (x a, y b, z int, check (x::text = y::text), check (z > 0 and y = '1'))", "create index on t (z) where x = '1' and y = '1'", "drop type b cascade", *LEFT, "insert into t values ('1', 0)", "drop type a cascade", *LEFT],
    # what transactions do
    ["begin", MOOD, "create table t (m mood)", "insert into t values ('ok')", "@2 select 'ok'::mood", "select * from t", "savepoint a", "drop table t", "drop type mood", "select 'ok'::mood", "rollback to a", "select m from t where m = 'ok'", "commit", "@2 select * from t", "begin", "drop table t", "drop type mood", "rollback", "select 'ok'::mood, * from t"],
    [MOOD, "create table t (m mood)", "begin", "insert into t values ('ok')", "@2 drop type mood", "@2 begin", "@2 create table u (m mood)", "drop table t", "commit", "drop type mood", "@2 commit", "drop type mood"],
    [MOOD, "begin", "drop type mood", "@2 select 'ok'::mood", "@2 create table t (m mood)", "commit", "@2 select 'ok'::mood"],
    # another one of the same name
    [MOOD, "create table t (m mood)", "insert into t values ('ok')", "select 'ok'::mood < 'sad'", "drop table t", "drop type mood", "create type mood as enum ('ok', 'sad')", "select 'ok'::mood < 'sad'", "create table t (m mood)", "insert into t values ('ok'), ('sad'), ('happy')", "insert into t values ('ok'), ('sad')", "select * from t order by m"],
    # schemas with another name
    [MOOD, "create schema s", "create type s.k as enum ('a', 'b')", "create table t (x s.k default 'a', check (x < 'b'))", "alter schema s rename to z", "select 'a'::s.k", "select 'a'::z.k", "insert into t values (default) returning x, pg_typeof(x)", "insert into t values ('b')", "insert into t values ('c')", "select pg_get_expr(adbin, adrelid) from pg_attrdef where adrelid = 't'::regclass"],
    # changing tables that have them
    [MOOD, "create table t (id int primary key, m text)", "insert into t values (1, 'ok'), (2, 'sad')", "alter table t add n mood", "alter table t add o mood not null default 'happy'", "select * from t order by id", "alter table t alter n set default 'ok'", "insert into t (id) values (3) returning *", "alter table t alter n set default 'nope'", "alter table t add check (o > 'ok')", "insert into t (id, o) values (4, 'ok')", "alter table t rename n to nn", "alter table t drop column o", "select * from t order by id", "alter table t alter nn set not null", "update t set nn = m::mood", "alter table t alter nn set not null",
     "alter table t alter m type mood using m::mood", "alter table t alter m type mood"],
]


LABELS = ["a", "b", "c", "dd", "E", "f g", "h'h", "zz", "Aa", "10", "9", "ä"]

NAMES = "select typname, typtype, typelem::regtype, typarray::regtype, typnamespace::regnamespace from pg_type where oid >= 16384 and (typtype = 'e' or typelem in (select oid from pg_type where typtype = 'e')) order by 1, 5"
LABELS_OF = "select t.typname, e.enumlabel from pg_enum e join pg_type t on t.oid = e.enumtypid order by 1, e.enumsortorder"
SHOWN = "select pg_get_constraintdef(oid) from pg_constraint where contype = 'c' and conrelid <> 0 order by 1"

CHOSEN += [
    # more labels
    ["create type m as enum ('a', 'b', 'c')", "create table t (id int, x m default 'b', z m[], check (x <> 'c'))", "create index on t (x) where x > 'a'", "insert into t values (1, 'a', '{a,b}'), (2, 'b', '{}'), (3, null, null)",
     "alter type m add value 'd'", "alter type m add value 'a0' after 'a'", "alter type m add value 'zz' before 'a'", "alter type m add value 'b2' before 'c'", "alter type m add value 'b1' after 'b'", LABELS_OF,
     "insert into t values (4, 'd', '{zz,b1}'), (5, 'zz', array['a0'::m, 'b2']), (6, 'b1', null)", "select * from t order by x, id", "select x < 'b', x >= 'a0', greatest(x, 'b1') from t order by id", "select enum_range(null::m), enum_range('a0', 'b2'::m), enum_first(null::m), enum_last(null::m)", "select id from t where x > 'a' order by 1", "select max(x), min(x) from t",
     "alter type m add value 'a'", "alter type m add value if not exists 'a'", "alter type m add value if not exists 'a' before 'nope'", "alter type m add value if not exists 'n1'", "alter type m add value 'q' before 'nope'", "alter type m add value 'q' after 'nope'", "alter type m add value 'a' after 'nope'", "alter type m add value ''", "alter type m add value %s" % ("'%s'" % ("x" * 64)), "alter type m add value if not exists '%s'" % ("x" * 64),
     "alter type nope add value 'x'", "alter type nope.nope add value 'x'", "alter type _m add value 'x'", "alter type m[] add value 'x'", "alter type int4 add value 'x'", "alter type int add value 'x'", "alter type t add value 'x'", "alter type if exists m add value 'x'", "alter type m add value x", "alter type m add value 'y' before 'a' after 'b'", "alter type m add value 'y' before", "alter type m drop value 'a'", "alter type m rename", LABELS_OF],
    ["create type m as enum ()", "alter type m add value 'b'", "alter type m add value 'a' before 'b'"] + ["alter type m add value 'x%d' after 'a'" % i for i in range(30)] + ["alter type m add value 'y%d' before 'b'" % i for i in range(30)] + [LABELS_OF, "create table t (x m primary key)", "insert into t select unnest(enum_range(null::m))", "select x from t order by x", "select x from t where x between 'x3' and 'y3' order by x desc"],
    # labels with other names
    ["create type m as enum ('a', 'b', 'c')", "create table t (id int, x m default 'b', y m default 'b'::text::m, z m[] default '{a,b}', check (x <> 'c'), check (x::text <> 'zz'), g bool generated always as (x = 'a') stored)", "create index i on t (x) where x > 'a'", "create index j on t ((x < 'b'), (array[x, 'a']))", "insert into t (id, x) values (1, 'a')", "insert into t (id) values (2)",
     "alter type m rename value 'a' to 'A'", "select * from t order by id", "insert into t (id, x) values (3, 'a')", "insert into t (id, x) values (3, 'A')", "alter type m rename value 'b' to 'B'", "insert into t (id) values (4)", "insert into t (id, y) values (4, null)", "insert into t values (5, 'c', null)", "alter type m rename value 'c' to 'a'", "insert into t values (6, 'a', null)", "insert into t values (6, 'A', 'a')", "select * from t order by id",
     SHOWN, "select pg_get_expr(adbin, adrelid) from pg_attrdef order by adnum", "select pg_get_indexdef('i'::regclass), pg_get_indexdef('j'::regclass)", "select id from t where x > 'A' order by id", "alter table t add check (x < 'a')", "alter table t alter x set default 'A'", "alter table t rename column x to xx", "alter type m rename value 'A' to 'b'", "insert into t (id, y) values (7, 'b')", "insert into t (id, xx, y) values (8, 'a', 'b')", "select * from t order by id", SHOWN,
     "alter type m rename value 'nope' to 'x'", "alter type m rename value 'b' to 'a'", "alter type m rename value 'b' to 'b'", "alter type m rename value 'nope' to 'b'", "alter type m rename value 'b' to '%s'" % ("x" * 64), "alter type int4 rename value 'b' to 'c'", "alter type m rename value b to 'c'", "alter type t rename value 'b' to 'c'", "alter type m rename value 'b' to ''", "select * from t order by id", LABELS_OF],
    # types with other names
    ["create type m as enum ('a', 'b')", "create table t (x m default 'a', z m[] default '{a,b}', check (x <> 'b'::m))", "insert into t default values", "alter type m rename to m2", "select * from t", "select 'a'::m", "select 'a'::m2, pg_typeof(x), pg_typeof(z) from t", "insert into t values ('b')", SHOWN, "alter type m2 rename to t", "alter type m2 rename to _q", NAMES, "alter type _q rename to m2", "create table u (a int)", "alter type m2 rename to u", "alter type m2 rename to m2", "alter type _m2 rename to foo", "alter type t rename to foo", "alter type nope rename to foo", "alter type nope.m rename to foo", "alter type m2 rename to _m2", NAMES, "select null::_m2, null::__m2, null::m2", "alter type _m2 rename to \"%s\"" % ("n" * 63), NAMES, "alter type %s rename to m" % ("n" * 63), NAMES, "create sequence sq", "alter type m rename to sq", "select * from t", "comment on type sq is 'said'", "alter type sq rename to m", "select obj_description('m'::regtype)"],
    ["create type m as enum ('a', 'b')", "create table t (x m default 'a', z m[], check (x <> 'b'::m))", "create schema s", "alter type m set schema s", "select 'a'::m", "select 'a'::s.m", "insert into t values ('a', '{a}'), ('b')", "insert into t values ('a', '{a}')", "select *, pg_typeof(x), pg_typeof(z) from t", SHOWN, NAMES, "alter type s._m set schema s", "alter type s.m set schema s", "alter type s.m set schema nope", "create type m as enum ('other')", "alter type m set schema s", "create table s._x (a int)", "create type _x as enum ()", "alter type _x set schema s", "alter type s._m rename to foo", "alter type t set schema s", "alter type nope set schema s", "set search_path = s, public", "select *, pg_typeof(x) from t", "select 'a'::m", "alter type m rename value 'a' to 'z'", "select * from t", "reset search_path", "drop type m", "drop table t", "drop type m", "drop type m", "drop schema s"],
    # the names of arrays give way
    ["create type w as enum ('a')", "create type _w as enum ('b')", "create type __w as enum ('c')", NAMES, "select null::_w, '{a}'::___w, '{b}'::__w_1", "alter type _w rename to zz", "drop type __w", NAMES, "alter type w rename to w2", NAMES, "create table _w2 (a int)", NAMES, "create type zz3 as enum ()", "alter table _w2 rename to _zz3", NAMES, "create table _zz (a int)", "create type ab as enum ()", "alter type ab rename to _ab", NAMES, "create sequence _w2", "create type q as enum ()", "create sequence _q", NAMES, "create type _q as enum ()", NAMES, "create schema s", "alter type _q set schema s", "alter type q set schema s", NAMES, "drop schema s"],
    # owners
    ["create type m as enum ('a')", "alter type m owner to current_user", "alter type m owner to nobody", "alter type nope owner to nobody", "alter type nope owner to current_user", "alter type _m owner to current_user", "alter table m owner to current_user"],
    # undone with the rest
    ["create type m as enum ('a', 'b')", "create table t (x m default 'a')", "begin", "alter type m rename value 'a' to 'A'", "insert into t default values returning x", "savepoint x", "alter type m rename to n", "alter type n rename value 'b' to 'a'", "insert into t values ('a') returning x", "rollback to x", "select * from t", "select 'b'::m", "rollback", "select 'a'::m", "insert into t default values returning x", "begin", "create type k as enum ('a')", "alter type k add value 'new' before 'a'", "select 'new'::k < 'a'", "commit", "select 'new'::k", LABELS_OF],
]


def falling(r):
    """Tables that use two enums in all sorts of ways, and then one of these goes."""
    out = ["create type k as enum ('a', 'b', 'c')", "create schema s", "create type s.l as enum ('p', 'q')", "create sequence q"]
    tables, made = [], {}
    for name in ["t", "u", "s.v"][:r.randint(1, 3)]:
        columns = [(c, r.choice(["int", "int", "text", "k", "k", "k[]", "s.l", "s.l", "s.l[]"])) for c in "abcdef"[:r.randint(2, 6)]]
        lines, kinds = [], dict(columns)
        ints = [c for c, of in columns if of == "int"]
        for c, of in columns:
            line = "%s %s" % (c, of)
            roll = r.random()
            if roll < 0.35:
                line += " default " + {"int": r.choice(["7", "length('a'::k::text)", "array_length('{p,q}'::s.l[], 1)", "nextval('q')"]), "text": r.choice(["'x'", "'b'::k::text", "'p'::s.l"]), "k": "'b'", "k[]": "'{a,b}'", "s.l": "'q'", "s.l[]": "array['p'::s.l]"}[of]
            elif roll < 0.5 and of == "int":
                other = r.choice([x for x in columns if x[0] != c])
                if other[1] != "text":
                    line += " generated always as (%s) stored" % {"int": "coalesce(%s, 1)", "k": "case when %s = 'a' then 1 else 2 end", "k[]": "array_length(%s, 1)", "s.l": "case when %s < 'q' then 1 else 2 end", "s.l[]": "array_length(%s, 1)"}[other[1]] % other[0]
                    kinds[c] = "made"
            if r.random() < 0.2 and "generated" not in line:
                line += r.choice([" unique", " not null"] + [" primary key"] * (" primary key" not in " ".join(lines)))
            lines.append(line)
        if "generated always as (coalesce" in " ".join(lines):
            lines = [x.split(" generated")[0] for x in lines]
        if "primary key" not in " ".join(lines) and r.random() < 0.3:
            lines.append("primary key (%s)" % ", ".join(r.sample([c for c, _ in columns], r.randint(1, 2))))
        for _ in range(r.randint(0, 2)):
            c, of = r.choice(columns)
            lines.append("check (%s)" % r.choice(["%s is not null or 'a'::k < 'b'" % c, "'p'::s.l::text <> 'x'", "%s is null or %s is null" % (c, r.choice(columns)[0])]))
        out.append("create table %s (%s)" % (name, ", ".join(lines)))
        for _ in range(r.randint(0, 3)):
            c, d = r.choice(columns)[0], r.choice(columns)[0]
            out.append(r.choice(["create index on %s (%s)", "create index on %s (%s) where case when " + d + " is null then 'a'::k else 'b' end < 'b'", "create unique index on %s (%s)" + (" include (%s)" % d if d != c else ""), "create index on %s ((%s is null))", "create index on %s (%s) where " + d + " is not null"]) % (name, c))
        if tables and r.random() < 0.7:
            to, there = r.choice(tables)
            pairs = [(c, d) for c, of in columns for d, other in there if of == other]
            if pairs:
                c, d = r.choice(pairs)
                if r.random() < 0.7:
                    out.append("create unique index on %s (%s)%s" % (to, d, r.choice(["", "", " include (%s)" % r.choice([x for x, _ in there if x != d])])))
                out.append("alter table %s add foreign key (%s) references %s (%s)" % (name, c, to, d))
        tables.append((name, columns))
        made[name] = [c for c in kinds if kinds[c] == "made" and "generated always" in " ".join(lines)]
    if r.random() < 0.3:
        name, columns = r.choice(tables)
        out.append("alter sequence q owned by %s.%s" % (name, r.choice(columns)[0]))
    out += ["insert into %s default values" % name for name, _ in tables]
    for name, columns in tables:
        given = [(c, of) for c, of in columns if c not in made[name]]
        for i in range(3 if given else 0):
            values = [{"int": str(i + 1), "text": "'%d'" % i, "k": "'%s'" % "abc"[i], "k[]": "'{%s}'" % "abc"[i], "s.l": "'%s'" % "pq"[i % 2], "s.l[]": "'{%s,%s}'" % ("pq"[i % 2], "qp"[i // 2])}[of] for _, of in given]
            out.append("insert into %s (%s) values (%s)" % (name, ", ".join(c for c, _ in given), ", ".join(values)))
    drops = ["drop type k", "drop type s.l", "drop type k, s.l", "drop type s.l, k", "drop schema s"]
    out += [r.choice(drops), r.choice(drops) + " cascade", *LEFT]
    out += ["insert into %s default values returning *" % name for name, _ in tables]
    out += ["select * from %s" % name for name, _ in tables]
    return out + [r.choice(drops) + " cascade", *LEFT]


def meets(what, after=()):
    """While one client has row 1 of the table, another waits for it, and the row gets a label that came later."""
    return (["create type m as enum ('a', 'b')", "create table t (id int primary key, x m, z m[], y text)", "insert into t values (1, 'a', '{a}', 'one'), (2, 'b', '{b,null}', 'two')", "begin", "update t set y = 'mine' where id = 1", "@2 " + what, "@3 alter type m add value 'c' before 'a'", "@3 alter type m add value 'd'",
             "update t set x = 'c', z = '{a,c}' where id = 1", "commit"] + list(after) + ["@2 select * from t order by id", "@2 select 'c'::m, 'd'::m", "select * from t order by id"])


CROWDS = [
    # a row that got a label after the statement began
    meets("update t set y = x::text || z::text where id = 1 returning *"),
    meets("update t set y = 'changed' where x = 'a' returning id"),
    meets("update t set y = 'changed' where x <> 'a' returning id"),
    meets("update t set y = u.x::text from t u where u.id = 2 and t.id = 1 returning t.x, t.z[2], u.id, t.y"),
    meets("delete from t where id = 1 returning x, z, greatest(x, z[1])"),
    meets("select x, z, y from t where id = 1 for update"),
    meets("select x::text, x < 'a', array_to_string(z, '+') from t where id = 1 for share"),
    meets("with w as (select * from t where id = 1 for update) select w.*, u.up from w, lateral (select upper(w.x::text) up) u"),
    meets("select (select max(q.x)::text || y from (select t.x) q) from t where id = 1 for update"),
    meets("select id, format('%s', x) from (select * from t where id = 1 for update) s"),
    meets("insert into t values (1, 'b', null, 'new') on conflict (id) do update set y = t.x::text || excluded.x::text returning t.x, t.y, old.z"),
    meets("insert into t values (1, 'b', null, 'new') on conflict (id) do nothing"),
    meets("with p as (update t set y = x::text || z::text where id = 1 returning *) select x, x::text, z, y, x < 'a' from p"),
    meets("with p as (delete from t where id = 1 returning x, z) insert into t select 9, x, z, x::text || z[1]::text from p returning *"),
    meets("with p as (insert into t values (1, 'b') on conflict (id) do update set y = t.x::text returning x, y) update t set y = p.x::text || p.y from p where t.id = 2 returning t.x, t.y"),
    # a new column of the type in rows that were there
    [MOOD, "create table t (id int primary key)", "insert into t values (1), (2)", "alter table t add m mood not null default 'ok', add l mood[] default '{sad,happy}'", "select * from t order by id", "select id from t where m = 'ok' and 'sad' = any (l) order by id",
     "alter type mood rename value 'ok' to 'fine'", "select * from t order by id", "create index on t (m)", "select id from t where m > 'sad' order by id", "update t set m = 'happy' where id = 2", "drop type mood", "drop type mood cascade", "select * from t order by id", "insert into t values (3)", "alter table t add n int default 7", "select * from t order by id"],
    [MOOD, "create table t (id int primary key, n int)", "insert into t values (1, 1), (2, 0)", "alter table t add m mood default (case when random() < 2 then 'happy' else 'sad' end)::mood", "select * from t order by id", "alter table t add o mood generated always as (case when n > 0 then 'ok'::mood else m end) stored", "select * from t order by id",
     "alter type mood add value 'glad' before 'ok'", "alter table t add p mood default 'glad', add q timestamptz default clock_timestamp()", "select id, m, o, p from t order by id", "alter table t drop p", "drop type mood cascade", "select id, n from t order by id"],
    # what goes along with a type while others use its tables
    [MOOD, "create table t (id int primary key, m mood, n int)", "insert into t values (1, 'ok', 5)", "begin", "drop type mood cascade", "@2 insert into t (id, n) values (2, 6)", "@3 select id, n from t", "commit", "@2 select * from t order by id"],
    [MOOD, "create table t (id int primary key, m mood, n int)", "insert into t values (1, 'ok', 5)", "begin", "drop type mood cascade", "@2 insert into t values (2, 'sad', 6)", "commit", "@2 insert into t values (3, 7)", "select * from t order by id"],
    [MOOD, "create table t (id int primary key, m mood)", "insert into t values (1, 'ok')", "begin", "insert into t values (2, 'sad')", "@2 drop type mood cascade", "@3 select 'ok'::mood", "commit", "select * from t order by id", "select 'ok'::mood"],
    [MOOD, "create table t (id int primary key, m mood)", "begin", "drop type mood cascade", "@2 create table u (m mood)", "rollback", "@2 drop type mood cascade", "select * from t", "insert into u default values"],
    [MOOD, "create table p (m mood unique)", "create table c (m mood references p (m), n int)", "begin", "insert into c (n) values (1)", "@2 drop type mood cascade", "@3 insert into p values (null)", "commit", "select * from c", "select count(*) from p"],
    # nobody waits for a new label
    ["create type m as enum ('a', 'b')", "create table t (id int primary key, x m)", "begin", "insert into t values (1, 'a')", "@2 begin isolation level repeatable read", "@2 select * from t", "@3 alter type m add value 'c'", "@3 insert into t values (2, 'c')", "insert into t values (3, 'c') returning *", "@2 select * from t", "@2 insert into t values (4, 'b') returning x", "commit", "@2 commit", "@2 select * from t order by id"],
    # a key that others have, and one that took others along
    ["create type m as enum ('a', 'b')", "create table p (x m primary key)", "create table c (id int primary key, x m references p on delete set null on update cascade, y text, check (x::text <> 'b'))", "insert into p values ('a'), ('b')", "insert into c values (1, 'a')", "begin", "insert into c values (2, 'a')", "@2 delete from p where x = 'a'", "@3 alter type m add value 'c'", "@3 insert into p values ('c')", "commit", "@2 select * from c order by id", "@2 update p set x = 'a' where x = 'c'", "@2 select * from p order by x"],
]


def lit(s):
    return "'" + s.replace("'", "''") + "'"


def script(r):
    """Two enums and a table with both, and all sorts of statements about it."""
    if r.random() < 0.3:
        return falling(r)
    kinds = {"k": r.sample(LABELS, r.randint(1, 7)), "l": r.sample(LABELS, r.randint(1, 4))}
    out = ["create type %s as enum (%s)" % (k, ", ".join(map(lit, v))) for k, v in kinds.items()]
    out.append("create table t (id int primary key, x k%s, y l%s, z k[]%s)" % (
        r.choice(["", " default %s" % lit(kinds["k"][-1]), " not null default %s" % lit(kinds["k"][0])]), r.choice(["", " unique", " check (y is null or y::text <> 'zz')"]), r.choice(["", " default '{}'"])))

    def label(of="k", wrong=0.03):
        return lit(r.choice(LABELS if r.random() < wrong else kinds[of]))

    def value(of="k"):
        return r.choice([label(of), label(of), label(of), "null", "%s::%s" % (label(of), of), "%s::text::%s" % (label(of), of)])

    def array():
        return r.choice(["null", "array[%s]::k[]" % ", ".join(value() for _ in range(r.randint(0, 4))), "enum_range(null::k)", "enum_range(%s::k, %s)" % (label(), value()), "array(select x from t order by id limit 3)"])

    def cond(depth=1):
        op = r.choice(["=", "<", ">", "<=", ">=", "<>", "is distinct from"])
        if depth and r.random() < 0.3:
            return "(%s %s %s)" % (cond(0), r.choice(["and", "or"]), cond(0))
        return r.choice(["x %s %s" % (op, value()), "y %s %s" % (op, value("l")), "x is null", "x in (%s, %s)" % (label(), value()), "x between %s and %s" % (label(), label()), "x = any(z)", "x %s all(%s)" % (r.choice(["=", "<", ">"]), array()),
                         "z @> array[%s]::k[]" % label(), "x::text = y::text", "x::text %s %s" % (op, label()), "x %s (select %s(x) from t)" % (op, r.choice(["min", "max"])), "id %s %d" % (r.choice(["<", ">"]), r.randint(0, 20)), "array_length(z, 1) > 1", "x = z[1]"])

    def one():
        return r.choice(["x", "y", "z", "x::text", "z[1]", "greatest(x, %s)" % label(), "least(x, z[1])", "coalesce(x, %s)" % label(), "nullif(x, %s)" % label(), "enum_range(x, null)", "enum_first(x)", "x < %s" % label(), "case when %s then x else %s end" % (cond(0), label()),
                         "z || x", "array_position(z, x)", "to_jsonb(z)", "pg_typeof(z)", "array_sort(z)", "case x when %s then 1 else 0 end" % label(), "y || '-'", "y::text || '-'"])

    def altered():
        """Another label, or another name for one. Stock doesn't let a transaction use a label that it made itself."""
        of = r.choice("kkkl")
        new = r.choice([x for x in LABELS if x not in kinds[of]] or LABELS)
        if r.random() < 0.5 and kinds[of]:
            old = r.choice(kinds[of])
            said = "alter type %s rename value %s to %s" % (of, lit(old), lit(new))
            if new not in kinds[of]:
                kinds[of] = [new if x == old else x for x in kinds[of]]
            return said
        if is_open:
            return "select 1"
        if new not in kinds[of]:
            kinds[of] = kinds[of] + [new]
        return "alter type %s add value %s%s%s" % (of, r.choice(["", "", "if not exists "]), lit(new), r.choice(["", " before %s", " after %s"]).replace("%s", lit(r.choice(kinds[of][:-1] or LABELS))))

    at = 0
    is_open = False
    for _ in range(r.randint(10, 24)):
        if re.match("begin|commit|rollback", out[-1]):
            is_open = out[-1] == "begin"
        roll = r.random()
        if r.random() < 0.12:
            out.append(altered())
        elif roll < 0.35:
            rows = []
            for _ in range(r.randint(1, 5)):
                at += 1
                rows.append("(%d, %s, %s, %s)" % (at, value(), value("l"), array()))
            out.append("insert into t values %s%s" % (", ".join(rows), r.choice(["", "", " returning id, x, y, z", " on conflict do nothing"])))
        elif roll < 0.45:
            out.append("update t set %s where %s" % (r.choice(["x = %s" % value(), "x = %s, z = %s" % (value(), array()), "z = z || x", "x = z[1]"]), cond()))
        elif roll < 0.5:
            out.append("delete from t where %s and id %% 3 = 0" % cond())
        elif roll < 0.57:
            out.append(r.choice(["create index on t (x)", "create index on t (x desc nulls last, id)", "create index on t (z)", "create index on t (y, x) where x > %s" % label(), "create index on t ((x = %s))" % label(), "create index on t (greatest(x, z[1]))", "drop index if exists t_x_idx"]))
        elif roll < 0.62:
            out.append(r.choice(["begin", "rollback", "commit", "alter table t add check (%s)" % cond(0), "alter table t alter x set default %s" % label(), "alter table t alter x drop default", "drop type k", "drop type l"]))
        else:
            order = r.choice(["id", "x, id", "x desc, id", "y nulls first, id", "z, id", "x::text, id", "greatest(x, %s), id" % label()])
            out.append(r.choice([
                "select id, %s, %s from t where %s order by %s" % (one(), one(), cond(), order),
                "select id, %s from t order by %s limit %d" % (one(), order, r.randint(1, 6)),
                "select x, count(*), min(y), max(z) from t where %s group by x order by x" % cond(),
                "select distinct x, y from t order by x, y",
                "select a.id, b.id from t a join t b on a.x = b.x%s order by 1, 2" % r.choice(["", " and a.id < b.id", " and a.y = b.y"]),
                "select x from t where %s union%s select unnest(z) from t order by 1" % (cond(), r.choice(["", " all"])),
                "select max(x), min(x), count(x), count(distinct x), array_agg(x order by id) from t where %s" % cond(),
                "select id, u from t, unnest(z) u where %s order by 1, 2" % cond(),
                "select pg_get_constraintdef(oid) from pg_constraint where conrelid = 't'::regclass and contype = 'c' order by 1",
            ]))
    if r.random() < 0.3:
        gone = r.choice("xyz")
        out += ["rollback", "alter table t drop column %s" % gone, r.choice(["select 1", "drop type k", "drop type l", "drop type k cascade", "drop type l cascade"]), "update t set id = id + 100 where id % 2 = 1 returning *", "insert into t (id) values (2), (900) on conflict (id) do update set id = t.id + 200 returning *",
                "create index on t (id desc)", "select * from t order by id", "delete from t where id % 3 = 0 returning *", "alter table t add %s int" % gone, "select * from t order by id"]
    return out
