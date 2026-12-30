"""Scripts about domains, for scripts/sql_diff.py."""

CHOSEN = [
    *[[
        "create sequence s",
        "create domain d as text %s constraint good check (value <> 'bad')" % rule,
        "create table t (id int primary key, a text, b d generated always as (a) stored)",
        "create view v as select id, a from t",
        "insert into t values (0, 'old')",
        *[q for x in ("null", "'bad'", "'x'") for way in (
            "insert into t values (1, @)", "insert into t (a, id) values ('m', 2), (@, 1)", "insert into t select n, @ from generate_series(1, 2) n", "insert into t values (1, @, default)",
            "insert into t values (0, 'm') on conflict (id) do update set a = @", "merge into t using (values (0), (1)) s (i) on id = i when matched then update set a = @ when not matched then insert (id, a) values (i, @)",
            "update t set a = @, b = default", "insert into v values (1, @)", "update v set a = @",
        ) for q in (way.replace("@", x), "select * from t order by id", "delete from t where id > 0", "update t set a = 'old'")],
        "insert into t default values",
        "alter table t add e d generated always as (a || '!') stored",
        "insert into t values (3, 'z')",
        "insert into t values (4, null)",
        "select * from t order by id",
        "select nextval('s')",
    ] for rule in ("not null", "check (value is not null)", "default nextval('s')::text not null", "default 'bad' not null")],
    [
        "create domain pos as int check (value > 0)",
        "create domain nn as int not null",
        "create domain plain as int",
        "create domain df as int default 5 check (value < 100)",
        "create domain em as text check (value like '%@%') default 'x@y'",
        "create domain ov as pos check (value < 1000)",
        "create table t (id int primary key, a int, b text, c varchar(10), d pos, e numeric(8,2))",
        "insert into t values (1, 5, '7', 'q@w', 3, 1.5), (2, null, null, null, null, null), (3, 8, '9', 'e@r', 4, 2)",
        "alter table t alter a type pos",
        "alter table t alter a type nn",
        "alter table t alter a type plain",
        "alter table t alter a type df",
        "insert into t (id) values (4)",
        "select * from t order by id",
        "alter table t alter b type pos",
        "alter table t alter b type pos using b::int",
        "alter table t alter b type pos using b::int - 100",
        "alter table t alter c type em",
        "alter table t alter c type em using c::em",
        "alter table t alter c type em using 'nope'",
        "alter table t alter d type ov",
        "alter table t alter d type int",
        "alter table t alter d type pos using null",
        "alter table t alter e type pos",
        "alter table t alter e type pos using -e",
        "select * from t order by id",
        "insert into t (id, a) values (5, 200)",
        "insert into t (id, a) values (5, 20)",
        "insert into t (id, b) values (6, -3)",
        "select id, a, b, c, d, e from t where id > 4",
        "select attname, format_type(atttypid, atttypmod), atttypid::regtype from pg_attribute where attrelid = 't'::regclass and attnum > 0 order by attnum",
        "alter table t alter a type int, alter a type pos",
        "alter table t alter a type pos, alter a type int",
        "drop domain df",
        "drop domain pos",
        "drop domain ov",
    ],
    [
        "create domain pos as int check (value > 0)",
        "create domain df as int default 5 check (value < 100)",
        "create table t (id int primary key, a int default 7, b text default '12', c pos default 3, d df default null, e int default null, s serial, chk int check (chk > 2), u int unique, g int generated always as (a + 1) stored)",
        "insert into t (id, chk, u) values (1, 5, 10), (2, 6, 20)",
        "alter table t alter a type pos",
        "alter table t alter chk type pos",
        "alter table t alter u type pos",
        "alter table t alter g type pos",
        "alter table t alter g type pos using 1",
        "alter table t alter b type pos using b::int",
        "alter table t alter b drop default, alter b type pos using b::int",
        "alter table t alter c type df",
        "alter table t alter c type text",
        "alter table t alter d type int",
        "alter table t alter d type df",
        "alter table t alter e type df",
        "alter table t alter s type pos",
        "insert into t (id, chk, u) values (3, 7, 30)",
        "insert into t (id, chk, u) values (4, 1, 30)",
        "insert into t (id, chk, u) values (4, 9, 30)",
        "insert into t (id, chk, u) values (4, 9, -1)",
        "select * from t order by id",
        "select attname, format_type(atttypid, atttypmod), (select pg_get_expr(adbin, adrelid) from pg_attrdef where adrelid = attrelid and adnum = attnum) from pg_attribute where attrelid = 't'::regclass and attnum > 0 order by attnum",
        "select conname, pg_get_constraintdef(oid) from pg_constraint where conrelid = 't'::regclass order by conname",
        "select indexrelid::regclass, pg_get_indexdef(indexrelid) from pg_index where indrelid = 't'::regclass order by 1",
    ],
    [
        "create domain pos as int check (value > 0)",
        "create domain idt as text check (length(value) < 5)",
        'create domain c_text as text collate "C"',
        "create table i (id int generated always as identity, k text, n int)",
        "insert into i (k, n) values ('a', 1), ('bcd', -2)",
        "alter table i alter id type pos",
        "alter table i alter id type bigint",
        "create index ik on i (k)",
        "create index iu on i (upper(k)) where k > 'a'",
        "alter table i alter k type idt",
        "alter table i alter k type c_text",
        'alter table i alter k type c_text collate "POSIX"',
        "select pg_get_indexdef('iu'::regclass), pg_get_indexdef('ik'::regclass)",
        "select k from i where k > 'a'",
        "alter table i alter n type pos",
        "alter table i alter n type pos[] using array[n]",
        "alter table i alter n type pos[] using array[abs(n)]",
        "select * from i order by id",
        "update i set n = '{0}'",
        "update i set n = array[3, 4]",
        "alter table i alter n type int[]",
        "alter table i alter n type pos[]",
        "alter table i alter n type int using n[1]",
        "select * from i order by id",
        "alter table i add constraint big check (n < 100)",
        "alter table i alter n type pos",
        "insert into i (k, n) values ('zz', 100)",
        "insert into i (k, n) values ('zz', 0)",
        "insert into i (k, n) values ('zzzzzzzz', 1)",
    ],
    [
        "create type mood as enum ('sad', 'ok', 'happy')",
        "create domain gm as mood check (value <> 'sad')",
        "create domain vc as varchar(3)",
        "create domain nums as numeric(6,2)",
        "create table m (id int, t text, v text, n text)",
        "insert into m values (1, 'ok', 'abc', '1.234'), (2, 'happy', 'defg', '5')",
        "alter table m alter t type gm",
        "alter table m alter t type gm using t::gm",
        "alter table m alter t type gm using t::mood",
        "alter table m alter t set default 'happy'",
        "alter table m alter v type vc",
        "alter table m alter v type vc using v::vc",
        "alter table m alter n type nums using n::numeric",
        "insert into m (id) values (3)",
        "select * from m order by id",
        "alter table m alter t type mood",
        "alter table m alter t type text",
        "alter table m alter t type gm using t::gm",
        "select * from m order by id",
        "insert into m values (4, 'sad', 'a', 1)",
        "insert into m values (4, 'ok', 'abcd', 1)",
        "alter type mood rename value 'happy' to 'glad'",
        "alter table m alter t type text",
        "select * from m order by id",
        "drop type mood",
        "drop type mood cascade",
        "select attname, format_type(atttypid, atttypmod) from pg_attribute where attrelid = 'm'::regclass and attnum > 0 order by attnum",
    ],
    [
        "create domain pos as int check (value > 0)",
        "create domain key as int",
        "create table p (id int primary key, x int)",
        "create table f (id int, pid int references p, y int unique)",
        "insert into p values (1, 1), (2, 2)",
        "insert into f values (1, 1, 5), (2, 2, 6)",
        "alter table f alter pid type key",
        "alter table f alter pid type pos",
        "alter table p alter id type pos",
        "alter table p alter id type key",
        "alter table p alter id type key using -id",
        "insert into f values (3, 3, 7)",
        "alter table f alter y type pos using y - 5",
        "alter table f alter y type pos using 1",
        "begin",
        "alter table f alter y type pos",
        "insert into f values (3, 1, 0)",
        "rollback",
        "select * from f order by id",
        "alter table f alter y type nosuch",
        'alter table f alter y type pos collate "C"',
    ],
    [
        "create domain df as int default 5 check (value < 100)",
        "create domain vd as varchar(5) default 'z'",
        "create table t (a varchar(10) default null, b int default (null), c int default null::int, d df default null, e vd default null, f numeric(5,2) default null, g int default null)",
        "select attname, atthasdef, (select pg_get_expr(adbin, adrelid) from pg_attrdef where adrelid = attrelid and adnum = attnum) from pg_attribute where attrelid = 't'::regclass and attnum > 0 order by attnum",
        "alter table t alter a type text, alter b type bigint, alter c type text, alter d type int, alter e type text, alter f type int",
        "select attname, atthasdef, (select pg_get_expr(adbin, adrelid) from pg_attrdef where adrelid = attrelid and adnum = attnum) from pg_attribute where attrelid = 't'::regclass and attnum > 0 order by attnum",
        "alter table t alter a type vd, alter b type df, alter c type vd, alter d type df, alter e type vd, alter f type df, alter g type df",
        "insert into t default values",
        "select * from t",
    ],
    [
        "create domain pos as int check (value > 0)",
        "create domain nn as int not null",
        "create domain em as text check (value like '%@%')",
        "create domain vc as varchar(3)",
        "create domain ar as int[] check (value[1] > 0)",
        "create domain js as jsonb check (jsonb_typeof(value) = 'object')",
        "create domain ov as pos check (value < 100)",
        "create type mood as enum ('sad', 'ok')",
        "create domain gm as mood check (value <> 'sad')",
        'select * from json_to_record(\'{"a": 5, "b": "7"}\') as x(a pos, b pos)',
        'select * from json_to_record(\'{"a": -5, "b": "7"}\') as x(a pos, b pos)',
        'select b from json_to_record(\'{"a": -5, "b": "7"}\') as x(a pos, b pos)',
        'select 1 from json_to_record(\'{"a": -5, "b": "7"}\') as x(a pos, b pos)',
        'select * from json_to_record(\'{"b": "7"}\') as x(a pos, b ov)',
        'select * from json_to_record(\'{"b": "7"}\') as x(a nn, b ov)',
        'select * from json_to_record(\'{"a": null}\') as x(a nn)',
        'select * from json_to_record(\'{"a": 1}\') as x(a nn)',
        'select * from json_to_record(\'{"a": 100}\') as x(a ov)',
        'select * from json_to_record(\'{"a": 0}\') as x(a ov)',
        'select * from jsonb_to_recordset(\'[{"a": 1, "e": "x@y"}, {"a": 2}, {"a": 3, "e": "q"}]\') as x(a pos, e em)',
        'select * from jsonb_to_recordset(\'[{"a": 1, "e": "x@y"}, {"a": 2}]\') as x(a pos, e em)',
        'select * from json_to_record(\'{"a": [1, 2], "b": [1, -2]}\') as x(a pos[])',
        'select * from json_to_record(\'{"a": [1, 2], "b": [1, -2]}\') as x(b pos[])',
        'select * from json_to_record(\'{"a": [[1], [2]], "b": [1, null]}\') as x(a pos[], b nn[])',
        'select * from json_to_record(\'{"a": [1, 2], "b": [-1, 2]}\') as x(a ar)',
        'select * from json_to_record(\'{"a": [1, 2], "b": [-1, 2]}\') as x(b ar)',
        'select * from json_to_record(\'{"a": "{3,4}"}\') as x(a ar)',
        'select * from json_to_record(\'{"a": {"k": 1}, "b": [1]}\') as x(a js)',
        'select * from json_to_record(\'{"a": {"k": 1}, "b": [1]}\') as x(b js)',
        'select * from json_to_record(\'{"a": "ok", "b": "sad"}\') as x(a gm)',
        'select * from json_to_record(\'{"a": "ok", "b": "sad"}\') as x(b gm)',
        'select * from json_to_record(\'{"a": "abcd"}\') as x(a vc)',
        'select * from json_to_record(\'{"a": "abc"}\') as x(a vc)',
        'select pg_typeof(a), a + 1 from json_to_record(\'{"a": 5}\') as x(a pos)',
        'select a::ov from json_to_record(\'{"a": 500}\') as x(a pos)',
        'select * from rows from (json_to_record(\'{"a": 1}\') as (a pos), json_to_recordset(\'[{"b":1},{"b":2}]\') as (b nn)) as x(p, q)',
        'select * from rows from (json_to_recordset(\'[{"b":1},{"b":2}]\') as (b text, c pos), json_to_recordset(\'[{"b":1},{"b":-2}]\') as (b pos)) as x(p, q)',
        "create table t (id int, a pos, b nn, c gm default 'ok')",
        'select * from json_populate_record(null::t, \'{"id": 1, "a": 3, "b": 4, "c": "ok"}\')',
        'select * from json_populate_record(null::t, \'{"id": 1, "a": 3}\')',
        'select * from json_populate_record(null::t, \'{"id": 1, "a": -3, "b": 1}\')',
        'select * from json_populate_recordset(null::t, \'[{"id": 1, "b": 1}, {"id": 2, "b": 2, "c": "sad"}]\')',
        'insert into t select * from jsonb_populate_recordset(null::t, \'[{"id": 1, "b": 1}, {"id": 2, "b": 2, "c": "ok"}]\')',
        "select * from t",
        "select g, x.* from generate_series(1, 3) g, json_to_record(json_build_object('a', g - 1)) as x(a pos)",
        "select g, x.* from generate_series(1, 3) g, json_to_record(json_build_object('a', g)) as x(a pos)",
        "select g, x.* from generate_series(1, 3) g left join json_to_record(null) as x(a pos, b int) on true",
        "select g, x.* from generate_series(1, 3) g left join json_to_record(null) as x(a nn, b int) on true",
        "select * from json_to_record(null) as x(a nn)",
        "select * from json_to_recordset(null) as x(a nn)",
        'select * from json_to_record(\'{"a": 1}\') as x(a nosuch)',
        'select * from json_to_record(\'{"a": 1}\') as x(a pos collate "C")',
        'select a < \'B\' from json_to_record(\'{"a": "a@"}\') as x(a em collate "C")',
    ],
    [
        "create domain d as int check (value <> 13)",
        "create table t(id int primary key, a int)",
        "create index on t ((a::d))",
        "create index on t (id) where a::d > 0",
        "insert into t values (1, 20), (2, 30), (3, 5), (4, 40), (5, 60)",
        "alter domain d add constraint c check (value < 10)",
        "delete from t where id = 1",
        "update t set id = 12 where id = 2",
        "update t set a = 7 where id = 4",
        "insert into t values (5, 50)",
        "insert into t values (6, 6)",
        "update t set a = 45 where id = 3",
        "select * from t order by id",
        "alter domain d drop constraint c",
        "update t set id = 12 where id = 2",
        "select id from t where a::d = 30",
        "select id from t where a::d = 20",
        "select id from t where a::d > 0 order by id",
        "delete from t",
    ],
    [
        "create domain w as date check (value < now())",
        "create table h(a date, b w generated always as (a) stored)",
        "create table j(a date, b w generated always as (now()::date) stored)",
        "create table j2(a date, b w generated always as (current_date) stored)",
        "create table j3(a date, b w[] generated always as (array[current_date]) stored)",
        "create table j4(a date, b w[] generated always as (array[a]) stored)",
        "create index on h ((a::w))",
        "create index on h ((current_date::w))",
        "create index on h (a) where a::w > '2000-01-01'",
        "insert into h values ('2020-01-01'), (null)",
        "insert into h values ('9999-01-01')",
    ],
    [
        "create domain d as int check (value <> 13)",
        "create table k(a int check (a::d > 0), b int)",
        "insert into k values (1, 1), (50, 2)",
        "alter domain d add constraint c check (value < 10) not valid",
        "update k set b = 3 where a = 50",
        "update k set b = 3 where a = 1",
        "delete from k where a = 50",
        "alter table k add c int default 5",
        "select * from k",
    ],
    [
        "create domain low as int check (value < 10)",
        "create domain full as int not null",
        "create domain word as text check (length(value) < 4)",
        "create table p(a int primary key, w text unique)",
        "create table c1(id int, a low references p on update cascade on delete cascade)",
        "insert into p values (1, 'a'), (2, 'bb'), (3, 'ccc'), (4, 'd')",
        "insert into c1 values (1, 1)",
        "update p set a = 20 where a = 1",
        "update p set a = 7 where a = 1",
        "select * from c1",
        "create table c2(id int, a full references p on update set null on delete set null)",
        "insert into c2 values (1, 2)",
        "delete from p where a = 2",
        "update p set a = 22 where a = 2",
        "create table c3(id int, a low default 50 references p on update set default on delete set default)",
        "insert into c3 values (1, 3)",
        "delete from p where a = 3",
        "update p set a = 33 where a = 3",
        "create table c4(id int, w word references p(w) on update cascade)",
        "insert into c4 values (1, 'd')",
        "update p set w = 'long' where a = 4",
        "update p set w = 'x' where a = 4",
        "select * from c4",
        "create domain dd as int default 1 check (value > 0)",
        "create table c5(id int, a dd references p on delete set default)",
        "insert into p values (1, 'q'), (9, 'z')",
        "insert into c5 values (1, 9)",
        "delete from p where a = 9",
        "select * from c5",
        "alter table c5 add b dd, add c low default 50",
        "alter table c5 add b dd, add c low default 5",
        "select * from c5",
        "alter table c5 add d full",
        "alter table c5 alter b set default 0",
        "insert into c5(id) values (2)",
        "insert into c5(id, b) values (2, default)",
        "create table s(id serial, n int generated always as identity, x low generated always as (id * 5) stored)",
        "insert into s default values",
        "insert into s default values",
        "create table k(a low, b word, primary key (a, b))",
        "insert into k values (1, 'a'), (2, 'b')",
        "insert into k values (1, 'a') on conflict (a, b) do update set b = 'abcd'",
        "insert into k values (1, 'a') on conflict (a, b) do update set b = excluded.b || 'c' returning *",
        "update k set (a, b) = (select 11, 'x')",
        "update k set (a, b) = (select a + 1, 'x') where a = 2 returning a, pg_typeof(a)",
        "update k set a = k2.a + 8 from k k2 where k.a = 1 and k2.a = 3",
        "with n as (insert into k values (5, 'e') returning a) select a, pg_typeof(a) from n",
        "insert into k select a + 1, b from k returning *",
        "insert into k select a, 'f' from c1",
        "insert into k (b, a) select b, 9 from k where a = 2 returning *",
    ],
    [
        "create domain pos as int check (value > 0)",
        "create domain em as text not null",
        "create domain small as pos constraint lt check (value < 10) default 3",
        'create domain word as varchar(5) collate "C" default \'ab\' check (value = lower(value))',
        "create domain ps as pos[]",
        "create domain nope1 as nope",
        "create domain a1 as int primary key",
        "create domain a1 as int unique",
        "create domain a1 as int references t",
        "create domain a1 as int generated always as identity",
        "create domain a1 as int generated always as (1) stored",
        "create domain a1 as int check (value > 0) deferrable",
        "create domain a1 as int not null not null",
        "create domain a1 as int not null null",
        "create domain a1 as int null not null",
        "create domain a1 as int null null",
        "create domain a2 as int default 1 default 2",
        "create domain a2 as int constraint x default 5",
        "create domain a3 as int constraint dd check (value > 0) constraint dd check (value > 1)",
        "create domain a3 as int check ((select 1) = 1)",
        "create domain a3 as int check (sum(value) = 1)",
        'create domain a3 as int collate "C"',
        'create domain a3 as pos collate "C"',
        "create domain a3 as int check (value + 1)",
        "create domain a3 as int check (x > 0)",
        "create domain a3 as int default true",
        "create domain a3 as int default (select 1)",
        "create domain a3 as int default value",
        "create domain pos as int",
        "create table g(a int)",
        "create domain g as int",
        "create domain nos.h as int",
        "create domain h as int check (value > 1 and value < 5) check (value <> 3)",
        "create table t(a pos, b em default 'x', c small, d word, e ps, f pos[])",
        "insert into t(a) values (1)",
        "insert into t values (0)",
        "insert into t values (1, null)",
        "insert into t(b) values (null)",
        "insert into t(c) values (10)",
        "insert into t(c) values (0)",
        "insert into t(d) values ('ABC')",
        "insert into t(d) values ('abcdef')",
        "insert into t(e) values ('{1,0}')",
        "insert into t(e) values ('{1,2}')",
        "insert into t(f) values (array[1,0])",
        "insert into t(f) values ('{1,-1}')",
        "select * from t",
        "update t set a = 0",
        "update t set a = 5, c = null, f[1] = 0",
        "update t set a = 5, c = null, f[2] = 7",
        "select a + 1, a, f, f[2], pg_typeof(f[2]), pg_typeof(a), pg_typeof(f), pg_typeof(a + 1) from t",
        "select 5::pos, (-5)::pos",
        "select 5::small, '7'::small, 7::small::int",
        "select 11::small",
        "select 'abc'::word, 'abcdefgh'::word, 'ABC'::word",
        "select null::em",
        "select 'x'::em, coalesce(null::text, 'y')::em",
    ],
    [
        "create domain pos as int check (value > 0)",
        "create domain small as pos check (value < 10)",
        "create type mood as enum ('sad', 'ok')",
        "create domain dm as mood default 'ok' check (value <> 'sad')",
        "create sequence sq",
        "create domain num as int default nextval('sq') not null",
        "create domain ps as pos[]",
        "create domain lst as small[] check (cardinality(value) > 1)",
        "create table t(id int, p pos, s small, arr pos[], q ps, l lst, n num, m dm)",
        "insert into t values (1, 1, 1, '{1}', '{1}', '{1,2}')",
        "insert into t(id, l) values (1, '{1}')",
        "insert into t(id, l) values (1, '{1,2,33}')",
        "select * from t",
        "alter domain pos set default 5",
        "alter domain pos set default true",
        "alter domain pos drop default",
        "alter domain pos drop default",
        "alter domain pos set not null",
        "alter domain dm set not null",
        "alter domain dm set not null",
        "alter domain dm drop not null",
        "alter domain dm add constraint c1 check (value is not null)",
        "alter domain dm add check (value < 'zzz')",
        "alter domain dm add constraint c1 check (value is not null)",
        "alter domain dm add not null",
        "alter domain dm add not null",
        "alter domain dm drop constraint nope",
        "alter domain dm drop constraint if exists nope",
        "alter domain dm drop constraint c1",
        "alter domain dm drop constraint dm_not_null",
        "alter domain dm validate constraint nope",
        "alter domain small add constraint big check (value > 5)",
        "alter table t drop column l",
        "alter domain small add constraint big check (value > 5)",
        "alter domain small add constraint big check (value > 5) not valid",
        "alter domain small validate constraint big",
        "insert into t(s) values (4)",
        "update t set s = 7",
        "alter domain small validate constraint big",
        "alter domain small validate constraint big",
        "alter domain small rename constraint big to large",
        "alter domain small rename constraint big to large",
        "alter domain small rename constraint large to small_check",
        "alter domain small rename to little",
        "insert into t(s) values (4)",
        "alter domain pos rename to mood",
        "alter domain mood rename to m",
        "alter domain pos[] rename to m",
        "alter domain int4 rename to m",
        "alter domain nope rename to m",
        "alter type little rename to less",
        "alter type less add value 'x'",
        "create schema other",
        "alter domain less set schema other",
        "insert into t(s) values (4)",
        "insert into t(s) values (0)",
        "alter domain other.less owner to postgres",
        "drop domain mood",
        "drop domain nope",
        "drop domain if exists nope",
        "drop domain pos",
        "drop type pos",
        "drop domain pos restrict",
        "drop type mood",
        "drop sequence sq",
        "drop sequence sq cascade",
        "drop type mood cascade",
        "drop domain pos cascade",
        "select * from t",
        "drop schema other cascade",
    ],
    [
        "create domain pos as int check (value > 0)",
        "create domain p2 as int check (value::pos < 10) check (value > 1)",
        "create table t(a p2)",
        "insert into t values (0)",
        "drop domain pos",
        "drop domain pos cascade",
        "insert into t values (0)",
        "insert into t values (30)",
        "comment on domain p2 is 'hello'",
        "comment on constraint p2_check1 on domain p2 is 'more'",
        "comment on constraint nope on domain p2 is 'more'",
        "comment on domain nope is 'x'",
        "select obj_description(oid, 'pg_type') from pg_type where typname = 'p2'",
        "select obj_description(oid, 'pg_constraint'), conname from pg_constraint where conname like 'p2%'",
    ],
    [
        "create domain em as text not null",
        "create table t(a int)",
        "alter table t add column b em",
        "alter table t add column c em default 'x'",
        "insert into t values (1, 'a')",
        "alter table t add column d em",
        "alter table t add column d em default 'y'",
        "create domain e2 as em default 'zz'",
        "alter table t add column e e2",
        "select * from t",
        "insert into t default values",
        "insert into t(b, d) values ('q', default)",
        "insert into t(b, d, e) values ('q', 'w', default)",
        "insert into t(b, d, e) values ('q', 'w', null)",
        "alter table t alter column e set default null",
        "insert into t(b, d) values ('q', 'w')",
        "alter table t alter column e set default 5",
        "alter table t alter column e drop default",
        "insert into t(b, d) values ('q', 'w')",
        "select * from t",
    ],
    [
        "create type mood as enum ('sad', 'ok')",
        "create domain pos as int constraint c1 check (value > 0) not null",
        "create domain small as pos check (value < 10) not valid",
        "create sequence sq",
        "create domain num as int default nextval('sq') + 1",
        'create domain word as varchar(5) collate "C" default \'ab\' check (value = lower(value) and length(value) > 1)',
        "create domain dm as mood default 'ok' check (value <> 'sad')",
        "create domain lst as small[] check (cardinality(value) > 1) default array[1,2]",
        "create domain ts as timestamptz default now() check (value > '2020-01-01')",
        "create domain d3 as small default null",
        "create domain ints as int8[] default '{1}'",
        "create table t(p pos, s small[], n num default 3, w word default null, m dm default 'ok', l lst, ts ts, i ints, p2 pos default null)",
        "select typname, typlen, typbyval, typtype, typcategory, typispreferred, typisdefined, typdelim, typrelid, typsubscript, typinput, typoutput, typreceive, typsend, typmodin, typmodout, typanalyze, typalign, typstorage, typnotnull, typtypmod, typndims, typcollation, typdefault from pg_type t join pg_namespace n on n.oid = typnamespace where nspname = 'public' and typtype <> 'c' and typname <> '_t' order by typname",
        "select t.typname, format_type(t.typbasetype, t.typtypmod), t.typinput::oid, t.typreceive::oid from pg_type t where typtype = 'd' and typnamespace = 'public'::regnamespace order by 1",
        "select t.typname, e.typname from pg_type t join pg_type e on e.oid = t.typelem where t.typcategory = 'A' and t.typnamespace = 'public'::regnamespace order by 1",
        "select attname, atttypid::regtype, attlen, attnum, atttypmod, attndims, attbyval, attalign, attstorage, attnotnull, atthasdef, attcollation from pg_attribute where attrelid = 't'::regclass and attnum > 0 order by attnum",
        "select adnum, pg_get_expr(adbin, adrelid) from pg_attrdef where adrelid = 't'::regclass order by 1",
        "select t.typname, d.refclassid::regclass, d.deptype, d.refobjsubid from pg_depend d join pg_type t on t.oid = d.objid where d.classid = 'pg_type'::regclass and t.typnamespace = 'public'::regnamespace and t.typtype <> 'c' and t.typname not in ('_t', 'd3', 'dm') order by 1, 2, 3",
        "select c.conname, d.deptype, d.refobjid::regtype from pg_depend d join pg_constraint c on c.oid = d.objid where d.refclassid = 'pg_type'::regclass and d.deptype = 'a' and c.connamespace = 'public'::regnamespace order by 1",
        "select d.objsubid, d.refobjid::regtype, d.deptype from pg_depend d where d.classid = 'pg_class'::regclass and d.objid = 't'::regclass and d.refclassid = 'pg_type'::regclass order by 1",
        "select pg_typeof(p), pg_typeof(s), pg_typeof(s[1]), pg_typeof(l), pg_typeof(l[1]) from t",
        "insert into t(p) values (1)",
    ],
    [
        "create domain pos as int check (value > 0)",
        "create domain em as text not null",
        "create table t(a int, p pos)",
        "insert into t values (1, 1), (2, 2), (3, null)",
        "prepare q(pos) as select $1, pg_typeof($1), $1 + 1",
        "execute q(1)",
        "execute q(0)",
        "execute q('x')",
        "execute q(null)",
        "prepare q2 as select * from t where p = $1",
        "execute q2(1)",
        "prepare q3 as insert into t values ($1, $2) returning *",
        "execute q3(5, 6)",
        "execute q3(5, 0)",
        "prepare q4 as select $1::pos",
        "execute q4(0)",
        "execute q4(1)",
        "alter domain pos add check (value < 100)",
        "execute q(200)",
        "execute q3(1, 200)",
        "execute q4(200)",
        "select p from t where p in (1, 2) order by p desc",
        "select p, count(*) from t group by p order by 1",
        "select max(p), pg_typeof(max(p)), pg_typeof(array_agg(p)), pg_typeof(coalesce(p, 1::pos)) from t group by p order by 1",
        "select t1.p, t2.p from t t1 left join t t2 on t1.p = t2.p + 1 order by 1, 2",
        "select case when p = 1 then 0::pos else p end from t",
        "select array_agg(p) from t",
        "select p::text, p::numeric, p::text::pos from t order by a",
        "select '5'::text::pos, 5.4::pos, 5.6::numeric::pos, '0'::text::pos",
        "select '{1,2}'::pos[], array[1,2]::pos[], array[1,2]::pos[] || 5, (array[1,2]::pos[])[1]",
        "select array[1,0]::pos[]",
        "select '{1,null}'::em[]",
        "select array['a',null]::em[]",
        "select array[null]::em[]",
        "select greatest(1::pos, 2::pos), nullif(1::pos, 2), least(1::pos, 0)",
        "select 1::pos union select 1 union all select 3::pos",
        "select pg_typeof(x) from (select 1::pos union select 1::pos) as s(x)",
        "select pg_typeof(x) from (select 1::pos union select 1) as s(x)",
        "with w(x) as (select 5::pos) select x, pg_typeof(x) from w",
        "select x, pg_typeof(x) from unnest(array[1,2]::pos[]) x",
        "select x, pg_typeof(x) from unnest('{1,2}'::pos[]) with ordinality u(x, y)",
        "select x from generate_series(1::pos, 3) x",
        "update t set p = p - 1",
        "update t set p = p - 1 where p > 1 returning *",
        "insert into t select 7, 0",
        "insert into t select 7, p from t where p > 3 returning p",
        "insert into t(p) values (3) on conflict do nothing",
        "delete from t where p = 3::pos returning a, p",
        "select * from t order by a, p",
        "create table g(a int, b pos generated always as (a * 2) stored)",
        "insert into g values (1), (2)",
        "insert into g values (-1)",
        "update g set a = -a",
        "select * from g",
        "create table k(p pos primary key, e em unique)",
        "insert into k values (1, 'x')",
        "insert into k values (1, 'y')",
        "insert into k values (2, 'x')",
        "insert into k values (2, 'y')",
        "insert into k values (2, 'z') on conflict (p) do update set p = 0",
        "insert into k values (2, 'z') on conflict (p) do update set p = 9 returning *",
        "create table r(p pos references k, q int references k)",
        "insert into r values (1, 9)",
        "insert into r values (3)",
        "select * from k where p = 1",
        "create index on k ((p + 1))",
        "create table w(p pos check (p < 50) check (p::text::pos > 1), e em default 'q')",
        "insert into w values (1)",
        "insert into w values (60)",
        "insert into w values (5)",
        "select pg_get_constraintdef(oid) from pg_constraint where conrelid = 'w'::regclass",
    ],
    [
        "create domain pos as int check (value > 0)",
        "create domain word as varchar(5)",
        "create domain num as numeric(5,2)",
        "create table t(a int, s text, p pos, n numeric, i interval, check (s::pos > 1), check (p::text::pos::int > 1), check (n::pos > 1), check (a::pos::numeric > 1), check (s::word = 'a'), check (a::num > 1), check ('5'::pos > a), check (5::pos > a), check (s::int::pos > 1), check (s::varchar::word > 'a'))",
        "select pg_get_constraintdef(oid) from pg_constraint where conrelid = 't'::regclass order by oid",
        "create table u(p pos check (p > 1), q pos[] check (q[1] > 1), r pos default '5', x word default 'abc', y word default 'abc'::text, z word check (z = 'a'))",
        "select pg_get_constraintdef(oid) from pg_constraint where conrelid = 'u'::regclass order by oid",
        "select adnum, pg_get_expr(adbin, adrelid) from pg_attrdef where adrelid = 'u'::regclass order by 1",
    ],
    [
        "create type mood as enum ('sad', 'ok')",
        "create domain dm as mood default 'ok' check (value <> 'sad')",
        "create domain dates as date default '2020-01-01' check (value > '2019-12-31')",
        "create table t(a dm default 'ok', d dates default 'today')",
        "alter type mood rename value 'ok' to 'fine'",
        "insert into t default values",
        "select a from t",
        "alter type mood rename value 'sad' to 'ok'",
        "insert into t values ('ok')",
        "insert into t values ('fine')",
        "alter type mood add value 'new' before 'fine'",
        "insert into t values ('new')",
    ],
]

# What views, policies and MERGE do with columns of domains.
VIEWED = "select c.relname, a.attname, format_type(a.atttypid, a.atttypmod) from pg_attribute a join pg_class c on c.oid = a.attrelid where c.relkind = 'v' and c.relnamespace = 'public'::regnamespace and a.attnum > 0 order by 1, a.attnum"
LEANING = """select c.relname, d.refclassid::regclass, case d.refclassid when 'pg_class'::regclass then d.refobjid::regclass::text when 'pg_type'::regclass then d.refobjid::regtype::text end, d.refobjsubid, d.deptype
from pg_depend d join pg_rewrite r on r.oid = d.objid and d.classid = 'pg_rewrite'::regclass join pg_class c on c.oid = r.ev_class where r.rulename = '_RETURN' and c.oid >= 16384 order by 1, 2, 3, 4, 5"""
KEPT = """select c.relname, d.refobjid::regtype::text, d.refobjsubid, d.deptype from pg_depend d join pg_class c on c.oid = d.objid and d.classid = 'pg_class'::regclass
where d.refclassid = 'pg_type'::regclass and c.relkind = 'v' and c.relnamespace = 'public'::regnamespace order by 1, d.refobjid::regtype::text"""
DECLARED = "select table_name, column_name, data_type, domain_schema, domain_name, udt_name from information_schema.columns where table_schema = 'public' order by table_name, ordinal_position"
KNOWN = [
    "select domain_schema, domain_name, data_type, character_maximum_length, numeric_precision, numeric_scale, domain_default, udt_schema, udt_name, dtd_identifier from information_schema.domains where domain_schema = 'public' order by 2",
    "select constraint_name, domain_name, is_deferrable, initially_deferred from information_schema.domain_constraints where domain_schema = 'public' order by 1, 2",
    "select constraint_name, check_clause from information_schema.check_constraints where constraint_schema = 'public' order by 1, 2",
    "select domain_name, table_name, column_name from information_schema.column_domain_usage where domain_schema = 'public' order by 1, 2, 3",
    "select udt_name, table_name, column_name from information_schema.column_udt_usage where udt_schema = 'public' order by 1, 2, 3",
    "select domain_name, udt_schema, udt_name from information_schema.domain_udt_usage where domain_schema = 'public' order by 1",
    "select typname, typtype, typcategory, typbasetype::regtype, typtypmod, typnotnull, typdefault, typndims, typarray::regtype from pg_type where typnamespace = 'public'::regnamespace and typtype in ('d', 'e') order by 1",
]
POS = [
    "create domain pos as int check (value > 0)", "create domain small as pos default 3 check (value < 100)", "create domain word as varchar(5) not null check (value <> 'bad')",
    "create table t (id int primary key, a pos, b small, c word default 'w', d pos[])", "insert into t values (1, 10, 20, 'one', '{1,2}'), (2, 30, 40, 'two', null), (3, null, null, 'three', '{}')",
]
CHOSEN += [
    # what columns of views are
    POS + [
        "create view v as select * from t", "create view w (x, y) as select a + 1, coalesce(a, 5) from t", "create view u as select a::small as m, 5::pos as n, d[1] as o, array[a] as p, null::word as q from t where id < 2", "create view n as select a, b from v union select b, a from v",
        "create view m as select max(a) as a, min(c) as c, count(*) from t", "create view k as select a from t union all select 1", "create view s as select case when id = 1 then a end as a, case when id = 1 then a else 7 end as b, (select a from t where id = 1) as c from t", VIEWED, KEPT, LEANING, DECLARED, *KNOWN,
        "select pg_typeof(a), pg_typeof(b), pg_typeof(d) from v where id = 1", "select pg_typeof(x), pg_typeof(y) from w limit 1", "select pg_typeof(m), pg_typeof(n), pg_typeof(o), pg_typeof(p) from u", "select * from u", "select * from v order by id", "select * from n order by 1, 2", "select pg_typeof(a) from n limit 1", "select * from s",
        "select pg_typeof(first_value(a) over (order by id)), pg_typeof(lag(a, 1, 5) over (order by id)), pg_typeof(max(a) over ()), pg_typeof(array_agg(a) over ()), pg_typeof(nth_value(d, 1) over ()) from v limit 1", "select pg_typeof((x).a), pg_typeof((x).d), (x).a from (select v as x from v) z order by 3", "select pg_typeof((r).f1) from (select row(5::pos) as r) q",
        "create or replace view v as select id, a::int as a, b, c, d from t", "create or replace view v as select id, a::small as a, b, c, d from t", "create or replace view v as select *, a::small as e from t", VIEWED,
        "alter domain small rename to little", "select * from u", "create schema s", "alter domain little set schema s", "select * from u", VIEWED,
    ],
    # changing rows through them
    POS + [
        "create view v as select id, a, b, c from t where a > 5 or a is null", "create view w as select id, a as x, c from v where id < 50 with check option", "create view z as select id, a as x, c from v where id < 50 with local check option", "insert into v (id, a, c) values (10, 11, 'ten') returning *", "insert into v values (11, 0, 1, 'x')", "insert into v values (11, 7, 0, 'x')",
        "insert into v values (11, 7, 200, 'x')", "insert into v values (11, 7, 2, null)", "insert into v values (11, 7, 2, 'bad')", "insert into v values (11, 7, 2, 'toolong')", "insert into v (id) values (12) returning id, a, b, c", "insert into v (id, a, b) values (13, default, default) returning *",
        "insert into w values (14, 6, 'x') returning *", "insert into w values (15, 3, 'x')", "insert into w values (15, 0, 'x')", "insert into w values (60, 0, 'x')", "insert into w values (60, 9, 'bad')", "insert into w values (60, 9, null)", "insert into w values (60, 9, 'x')", "insert into z values (16, 3, 'x')", "insert into z values (70, 3, 'x')", "insert into z values (70, -3, 'x')",
        "update v set a = 0 where id = 1", "update v set a = a - 100", "update v set c = null where id = 1", "update v set b = default, a = default where id = 10 returning *", "update w set x = 0 where id = 1", "update w set x = 2 where id = 1", "update w set x = x - 20 where id = 2", "update w set id = 90 where id = 2", "update z set x = 2 where id = 1", "update w set c = 'bad'", "select * from t order by id",
        "alter view v alter column a set default 50", "insert into v (id, c) values (20, 'v') returning *", "alter view v alter column a set default 0", "insert into v (id, c) values (21, 'v') returning *", "alter view v alter column a drop default", "alter view v alter column c set default 'bad'", "insert into v (id) values (22)", "insert into v (id, a, c) values (1, 5, 'x') on conflict (id) do update set a = excluded.a - 5",
        "insert into v (id, a, c) values (1, 9, 'x') on conflict (id) do update set a = excluded.a + 5, c = 'up' returning *", "insert into w (id, x, c) values (2, 1, 'x') on conflict (id) do update set x = 1", "delete from v where a = 14::pos returning *", "select * from t order by id",
    ],
    # the default of a domain counts as the view's own
    POS + [
        "create table g (id int, b small default 50, c int)", "create view v as select * from g", "create view w as select id, b + 1 as x, c::small as y from g", "create view x as select id, b::int as b from g", "insert into g (id) values (1) returning *", "insert into v (id) values (2) returning *", "insert into v values (3, default) returning *", "update v set b = default where id = 1 returning *", "insert into x (id) values (4) returning *",
        "insert into w (id) values (5)", "alter view v alter b set default 9", "insert into v (id) values (6) returning *", "alter view v alter b drop default", "merge into v using (values (7)) s (i) on id = i when not matched then insert (id) values (i) returning *", "alter domain small drop default", "insert into v (id) values (8) returning *", "insert into w (id) values (9) returning *",
    ],
    # what goes, and what's said of it
    POS + [
        "create view v as select a from t", "create view w as select id, b from t where a > 5", "create view x as select 5::pos as p", "create view y as select id from t where d[1]::int > 0", "create view z as select * from x", "create view o as select id from t where a::small > 3", "create view e as select 5::pos::int as p", KEPT, LEANING,
        "drop domain pos", "drop domain small", "drop domain word", "drop domain small cascade", "select relname from pg_class where relkind = 'v' and relnamespace = 'public'::regnamespace order by 1", "drop domain pos cascade", "select relname from pg_class where relkind = 'v' and relnamespace = 'public'::regnamespace order by 1", "select * from t order by id",
        "create view last as select c from t", "drop table t", "drop domain word cascade", "select * from last", "select * from t order by id",
    ],
    [
        "create domain base as int", "create domain two as base", "create domain three as two", "create table t (id int, a two, b base, c three)", "create view va as select a from t", "create view vb as select b from t", "create view vc as select c, a from t", "create view vn as select 1::three as n", "create view vi as select c from vc", KEPT, LEANING,
        "drop domain base", "drop domain two", "drop domain three", "alter table t drop c", "alter table t alter a type int", "alter table t alter c type two", "drop schema public", "drop domain two cascade", "select * from t", "select relname from pg_class where relkind = 'v' and relnamespace = 'public'::regnamespace order by 1", "drop view vb", "drop domain base", "drop domain base cascade", "select * from t",
    ],
    # a type that only the defaults of a view's columns name
    [
        "create type e as enum ('a', 'b')", "create domain d as e", "create table t (id int, a text, b e)", "create view w1 as select id, a from t", "create view w2 as select * from w1", "create view w3 as select id, b from t", "create view w4 as select id, a, ('a'::e)::text as c from t", "create view w5 as select id, a from w4",
        "alter view w1 alter a set default ('b'::e)::text", "create or replace view w1 as select id, a from t where id > 0", "alter view w2 alter a set default ('b'::d)::text", "create or replace view w2 as select * from w1 where id > 0", "alter view w4 alter a set default ('b'::e)::text", "alter view w5 alter a set default ('b'::e)::text", "drop type e", "drop domain d", "drop domain d cascade", "insert into w2 (id) values (1)", "begin", "drop type e cascade", "rollback",
        "insert into w1 (id) values (2)", "drop type e cascade", "insert into w1 (id) values (3)", "select * from t order by id", "select relname from pg_class where relkind = 'v' and relnamespace = 'public'::regnamespace order by 1", "select count(*) from pg_attrdef",
        "create schema s", "create type s.x as enum ('q')", "alter view w1 alter a set default ('q'::s.x)::text", "insert into w1 (id) values (4) returning *", "drop schema s cascade", "insert into w1 (id) values (5) returning *",
    ],
    # rules of a domain that views read
    POS + [
        "create view v as select a, b from t", "alter domain pos add constraint less check (value < 25)", "alter domain pos add constraint less check (value < 35)", "insert into v values (36)", "alter domain pos add check ((select 1) = 1)", "alter domain pos drop constraint less", "insert into t values (4, 36)", "select a from v where a > 35",
        "alter domain pos set default 9", "insert into v (b) values (5)", "alter table t alter id drop not null", "alter domain pos set not null", "update t set a = 1 where a is null", "alter domain pos set not null", "select * from v order by 1, 2", "alter type pos rename to positive", "select pg_typeof(a) from v limit 1",
        "create sequence s", "create domain num as int default nextval('s')", "create table g (n num, k int)", "create view gv as select n, k from g", "insert into gv (k) values (1), (2) returning *", "insert into gv values (default, 3) returning *", "drop sequence s", "drop sequence s cascade", "select relname from pg_class where relkind = 'v' and relnamespace = 'public'::regnamespace order by 1",
    ],
    # which types somebody may name in a view or a policy, and MERGE and views under policies
    POS + [
        "create role ann", "create role bob", "grant create, usage on schema public to ann, bob", "revoke usage on type pos, small, word from public", "grant select, insert, update, delete on t to ann", "alter table t enable row level security", "create policy sees on t for all to ann using (a::int > 5 or a is null) with check (a < 50)", "set role ann",
        "create view mine as select a from t", "create view mine as select id from t where a > 5", "create view named as select 5::pos::int as x", "create table own (a int)", "create policy p on own using (a::pos > 5)", "create policy p on own using (a > 5)", "alter policy p on own using (a > 5::small)", "reset role", "grant usage on type pos to ann", "set role ann", "create view again as select a from t",
        "create policy q on own using (a::pos > 5)", "alter policy p on own using (a > 5::small)", "insert into t values (30, 60, 1, 'x')", "insert into t values (30, 0, 1, 'x')", "insert into t values (30, 60, 1, 'bad')", "insert into t values (30, 40, 1, 'x') returning *", "insert into t values (31, 3, 1, 'x')", "select id, a from again, (select 1 as id) o",
        "merge into t using (values (1, 0), (2, 45), (40, 41)) s (i, n) on t.id = s.i when matched then update set a = s.n when not matched then insert (id, a, c) values (s.i, s.n, 'new')", "merge into t using (values (1, 60), (2, 45)) s (i, n) on t.id = s.i when matched then update set a = s.n", "merge into t using (values (41, 60)) s (i, n) on t.id = s.i when not matched then insert (id, a, c) values (s.i, s.n, 'new')",
        "merge into t using (values (41, 0)) s (i, n) on t.id = s.i when not matched then insert (id, a, c) values (s.i, s.n, 'new')", "merge into t using (values (41, 42)) s (i, n) on t.id = s.i when not matched then insert (id, a, c) values (s.i, s.n, null)", "merge into t using (values (41, 42)) s (i, n) on t.id = s.i when not matched then insert (id, a) values (s.i, s.n) returning merge_action(), t.*",
        "merge into t using (values (1, 9), (2, 45), (40, 44)) s (i, n) on t.id = s.i when matched and a > 20 then update set a = s.n, c = 'upd' when matched then delete returning merge_action(), old.a, new.a, pg_typeof(new.a)", "select * from t order by id", "reset role", "select * from t order by id",
        "create view tv as select id, a, c from t where a < 45 with check option", "merge into tv using (values (2, 44), (50, 46)) s (i, n) on tv.id = s.i when matched then update set a = s.n when not matched then insert values (s.i, s.n, 'x')", "merge into tv using (values (2, 0)) s (i, n) on tv.id = s.i when matched then update set a = s.n",
        "merge into tv using (values (50, 0)) s (i, n) on tv.id = s.i when not matched then insert values (s.i, s.n, 'x')", "merge into tv using (values (50, 9)) s (i, n) on tv.id = s.i when not matched then insert values (s.i, s.n, 'x') returning *", "drop owned by ann, bob cascade", "drop role ann, bob",
    ],
]

CROWDS = [
    [
        "create domain pos as int check (value > 0)",
        "begin",
        "alter domain pos add constraint c2 check (value < 10)",
        "create table t(p pos)",
        "insert into t values (5)",
        "savepoint a",
        "alter domain pos drop constraint c2",
        "insert into t values (50)",
        "rollback to a",
        "insert into t values (50)",
        "rollback to a",
        "insert into t values (6)",
        "commit",
        "select * from t",
        "@1 begin",
        "@1 insert into t values (7)",
        "@2 alter domain pos add constraint c3 check (value < 7)",
        "@1 commit",
        "@1 insert into t values (8)",
        "@1 select count(*) from t",
    ],
    [
        "create domain pos as int check (value > 0)",
        "create table t(p pos)",
        "@1 begin",
        "@1 alter domain pos add constraint c3 check (value < 7)",
        "@2 insert into t values (8)",
        "@1 commit",
        "@2 insert into t values (8)",
        "@1 begin isolation level repeatable read",
        "@1 select * from t",
        "@2 alter domain pos add constraint c4 check (value < 5)",
        "@1 insert into t values (6)",
        "@1 rollback",
        "@2 drop domain pos cascade",
        "@1 begin",
        "@1 create domain q as int",
        "@2 create domain q as int",
        "@1 commit",
        "@1 begin",
        "@1 create table u(q q)",
        "@2 drop domain q",
        "@1 commit",
        "@2 drop domain q",
    ],
]


# The rules that a domain can have, by what it's over. `%s` is VALUE, or whatever has its type.
RULES = {
    "int": ["%s > 0", "%s <> 5", "%s < 40 or %s is null", "%s % 7 <> 3", "abs(%s) < 100", "%s between -5 and 60", "%s in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 20)", "%s is not null"],
    "text": ["%s <> ''", "length(%s) < 4", "%s = lower(%s)", "%s > 'a'", "%s like 'a%' or length(%s) > 1", "%s is not null", "%s ~ '^[a-z]*$'"],
    "varchar(4)": ["%s <> 'abc'", "length(%s) > 1", "%s::text < 'x'"],
    "numeric(4,1)": ["%s > 0", "%s <> 1.5", "%s * 2 < 50", "%s::int <> 3"],
    "date": ["%s > '2020-01-01'", "%s < '2026-05-05'", "extract(year from %s) <> 2024"],
    "int[]": ["cardinality(%s) < 4", "%s[1] > 0", "%s <> '{1}'", "2 <> all (%s)"],
}
WORTH = {
    "int": ["0", "1", "2", "5", "7", "10", "41", "-3", "'4'", "'x'", "null"], "text": ["''", "'a'", "'ab'", "'ABC'", "'abcdef'", "'b'", "null"], "varchar(4)": ["'abc'", "'a'", "'abcde'", "'abcd   '", "'xy'", "null"],
    "numeric(4,1)": ["0", "1.5", "1.46", "3.04", "24.96", "99999", "'2.25'", "null"], "date": ["'2020-01-01'", "'2024-02-29'", "'2026-05-05'", "'2025-01-31'", "'2025-02-30'", "null"],
    "int[]": ["'{}'", "'{1}'", "'{1,2}'", "'{3,null}'", "array[0,5]", "array[1,2,3,4]", "'{3,4}'", "null"],
}
MORE = {"int": ["%s + 1", "-%s", "%s * 10", "%s - 3"], "text": ["%s || 'x'", "upper(%s)", "substr(%s, 2)"], "varchar(4)": ["%s || 'q'", "left(%s, 2)"], "numeric(4,1)": ["%s / 2", "%s + 0.06", "-%s"], "date": ["%s + 1", "%s - 400"], "int[]": ["%s || 5", "%s[2:]", "array_remove(%s, 1)"]}
DEFAULTS = "select attname, pg_get_expr(adbin, adrelid) from pg_attrdef join pg_attribute on attrelid = adrelid and attnum = adnum where adrelid = 't'::regclass order by attnum"
SHOWN = ["select conname, contype, convalidated, contypid::regtype, pg_get_constraintdef(oid) from pg_constraint where contypid <> 0 and connamespace = 'public'::regnamespace order by contypid::regtype::text, 1",
         "select typname, format_type(typbasetype, typtypmod), typdefault, typnotnull from pg_type where typtype = 'd' and typnamespace = 'public'::regnamespace order by 1",
         "select attname, format_type(atttypid, atttypmod), attisdropped from pg_attribute where attrelid = 't'::regclass and attnum > 0 order by attnum"]


def renamed(r):
    """Labels in definitions, through domains and arrays, while they get other names."""
    labels = ["a", "b", "c", "d"]
    out = ["create type m as enum ('a', 'b', 'c', 'd')", "create domain m1 as m", "create domain m2 as m1", "create domain m3 as m2 default '%s'" % r.choice(labels), "create domain m4 as m3", "create domain m5 as m1 check (value::m <> '%s')" % r.choice(labels)]
    if r.random() < 0.3:
        out.append("alter domain m3 drop default")
    kinds = ["m", "m1", "m2", "m3", "m4", "m5"]
    k, l = r.choice(kinds), r.choice(kinds[:3])
    lab = lambda: r.choice(labels)
    out.append("create table t (id int primary key, x %s%s, l %s[]%s, y bool%s)" % (k, r.choice(["", " default '%s'" % lab()]), l, r.choice(["", " default '{%s}'" % lab(), " check (l <> '{%s}')" % lab()]), r.choice(["", " generated always as (l = '{%s}') stored" % lab()])))
    has_view = False

    def rename():
        i = r.randrange(4)
        new = r.choice([n for n in ["a", "b", "c", "d", "e", "f"] if n not in labels])
        old, labels[i] = labels[i], new
        return "alter type m rename value '%s' to '%s'" % (old, new)

    def swap():
        i, j = r.sample(range(4), 2)
        new = r.choice([n for n in ["a", "b", "c", "d", "e", "f"] if n not in labels])
        said = ["alter type m rename value '%s' to '%s'" % (labels[i], new), "alter type m rename value '%s' to '%s'" % (labels[j], labels[i])]
        labels[j], labels[i] = labels[i], new
        return said

    n = 0
    for _ in range(r.randint(5, 12)):
        what = r.random()
        n += 1
        if what < 0.3:
            out += swap() if r.random() < 0.6 else [rename()]
        elif what < 0.55:
            out.append("insert into t (id%s) values (%d%s)" % r.choice([("", n, ""), (", x", n, ", '%s'" % lab()), (", l", n, ", '{%s}'" % lab()), (", x, l", n, ", '%s', '{%s,%s}'" % (lab(), lab(), lab()))]))
        elif what < 0.85:
            made = ["alter table t alter x set default '%s'" % lab(), "alter table t alter l set default '{%s}'" % lab(), "alter table t alter x drop default", "alter table t add check (l <> '{%s}')" % lab(), "alter table t add check (x::m <> '%s') not valid" % lab(),
                    "create unique index on t ((array_position(l, '%s'))) where l <> '{%s}'" % (lab(), lab()), "create index on t (id) where x::m = '%s'" % lab(), "alter domain m1 set default '%s'" % lab(), "alter domain m5 add check (value::m <> '%s') not valid" % lab()]
            if has_view:
                made += ["alter view v alter x set default '%s'" % lab()] * 3
            else:
                made += ["create view v as select id, x, l from t where l <> '{%s}' or l is null" % lab(), "create view v as select id, x, l from t where x::m <> '%s' or x is null" % lab()]
            out.append(r.choice(made))
            has_view = has_view or out[-1].startswith("create view")
        elif has_view:
            out.append(r.choice(["select * from v order by id", "insert into v (id) values (%d)" % (n + 50)]))
        else:
            out.append("select id from t where l = '{%s}' or x::m = '%s' order by id" % (lab(), lab()))
    out += ["insert into t (id) values (91)", "insert into t (id, x, l) values (92, '%s', '{%s}')" % (lab(), lab())]
    if has_view:
        out += ["insert into v (id) values (93)", "select * from v order by id"]
    return out + ["select * from t order by id", "select conname, pg_get_constraintdef(oid) from pg_constraint where conrelid = 't'::regclass order by 1", "select indexdef from pg_indexes where tablename = 't' order by indexname", DEFAULTS.replace(" where ", " where attname <> 'l' and ")]


def retyped(r):
    """Arrays of domains with checks and indexes, whose columns then get other types."""
    many = r.random() < 0.6
    out = ["create domain num as int%s" % r.choice(["", " check (value > 0)"]), "create domain num2 as num%s" % r.choice(["", " check (value < 1000)"]),
           "create type mood as enum ('x', 'it', 'us')", "create domain felt as mood", "create domain felt2 as felt", "create domain word as varchar(5)", "create domain nums as num[]"]
    columns = {"n": r.choice(["num", "num2"]), "o": r.choice(["num", "num2"]), "f": r.choice(["felt", "felt2"]), "w": "word"}
    out.append("create table t (id int primary key, %s, l nums, one num)" % ", ".join("%s %s[]" % x for x in columns.items()))
    items = {"n": ["1", "2", "5", "9", "20"], "o": ["1", "2", "5", "9", "20"], "f": ["x", "it", "us"], "w": ["a", "bc", "it"]}
    rows = lambda c, k=2: "'{%s}'" % ",".join(r.choice(items[c]) for _ in range(r.randint(1, k)))

    def one():
        c = r.choice(list(columns))
        d, x = columns[c], "'%s'%s::%s" % (r.choice(items[c]), "::varchar" if c == "w" else "", columns[c])
        return r.choice([
            "cardinality(%s) < 3" % c, "cardinality(%s) <> 1" % c, "%s <> %s" % (c, rows(c)), "array_to_string(%s, ',') <> '%s'" % (c, r.choice(items[c])), "%s <> %s" % (c, c),
            "array_position(%s, %s) is null" % (c, x), "array_append(%s, %s) <> %s" % (c, x, rows(c)), "coalesce(%s, %s) <> %s" % (c, rows(c), rows(c)), "%s || %s <> %s" % (c, c, rows(c)), "%s[1]%s <> '%s'" % (c, "::mood" if c == "f" else "", r.choice(items[c])),
            "%s::text <> %s" % (c, rows(c)), "array_length(%s, 1) < 3" % c, "%s @> %s" % (c, rows(c, 1)), "%s is distinct from %s" % (c, rows(c)), "case when id = 2 then %s else %s end <> %s" % (c, rows(c), rows(c)),
            "cardinality(l) < 3", "one <> 5", "n::int[] <> %s" % rows("n"), "%s <> all (n)" % r.choice(items["n"])])

    for i in range(r.randint(1, 4)):
        out.append("alter table t add constraint c%d check (%s)%s" % (i, one(), r.choice(["", "", " not valid"])))
    for i in range(r.randint(0, 2)):
        c = r.choice(list(columns))
        out.append(r.choice(["create index i%d on t ((array_length(%s, 1)))" % (i, c), "create unique index i%d on t (id) where %s" % (i, one().replace("::text <>", "::text[] <>")), "create index i%d on t (%s)" % (i, c), "create unique index i%d on t ((array_cat(%s, %s)))" % (i, c, c)]))
    ids = iter(range(1, 99))
    row = lambda x: "insert into t values (%d, %s, %s, %s, %s, %s, %s)" % (next(ids), *[r.choice([rows(c), rows(c), x.get(c, "null")]) for c in "nofw"], r.choice(["null", "'{1,2}'"]), r.choice(["null", "5", "6"]))
    out += [row({}) for _ in range(r.randint(0, 3))]
    if r.random() < 0.4:
        out.append(r.choice(["alter domain num rename to number", "alter type mood rename to moods", "alter domain felt rename to feeling", "create schema s; alter domain word set schema s"]))
        out = [x for y in out for x in y.split("; ")]
    shown = ["select conname, convalidated, pg_get_constraintdef(oid) from pg_constraint where conrelid = 't'::regclass order by 1", "select indexdef from pg_indexes where tablename = 't' order by indexname"]
    out += shown
    to = {"n": ["numeric[]", "bigint[]", "text[]"], "o": ["numeric[]", "bigint[]"], "f": ["text[]"], "w": ["text[]"], "l": ["numeric[]"], "one": ["numeric"], "id": ["bigint"]}
    for _ in range(r.randint(1, 4) if many else 1):
        c = r.choice(list(to))
        out.append("alter table t alter %s type %s" % (c, r.choice(to[c])) + (" using %s" % r.choice(["array[5]", "'{1,2,3}'"]) if c in "no" and r.random() < 0.1 else ""))
    out += shown
    wide = {"n": "'{5.4}'", "o": "'{5.4,1e10}'", "f": "'{other}'", "w": "'{longer than}'"}
    out += [row(wide) for _ in range(r.randint(2, 6))]
    return out + ["select * from t order by id", "select id from t where %s order by id" % one()]


# What a domain is over, with literals that it takes. Some have more digits, letters or spaces than it keeps.
FITTED = {
    "numeric(4,1)": ["1.3", "1.25", "1.3499", "2", "9.04", "-0.04", "100.55"], "varchar(3)": ["ab", "ab ", "ab     ", "abc", "abc  ", ""],
    "char(4)": ["ab", "ab  ", "abcd", "abcd  ", ""], "time(0)": ["10:00:01", "10:00:01.4", "10:00:01.6", "23:59:59.2"],
    "timestamp(0)": ["2024-02-29 10:00:01", "2024-02-29 10:00:01.4", "2024-02-29 10:00:00.9"], "int": ["1", "2", " 3 "], "numeric": ["1.3", "1.25", "1.250"],
}


def beside(r):
    """Literals and parameters without a type, beside arrays of domains that have a length or a precision."""
    of = r.choice(list(FITTED))
    out = ["create domain d1 as %s" % of, "create domain d2 as d1" + r.choice(["", " check (value is not null)"]), "create domain ds as d%d[]" % r.randint(1, 2)]
    columns = {"a": "d1[]", "b": "d2[]", "l": "ds", "p": "%s[]" % of.split("(")[0], "one": "d1"}
    one = lambda: r.choice(FITTED[of])
    quoted = lambda x: '"%s"' % x
    items = lambda: "{%s}" % ",".join(quoted(one()) for _ in range(r.choice([0, 1, 1, 1, 2, 3])))
    many = lambda: "'%s'" % items()
    out.append("create table t (id int primary key, %s)" % ", ".join("%s %s" % x for x in columns.items()))
    for i in range(1, 5):
        x = r.choice([many(), many(), "null"])
        out.append("insert into t values (%d, %s, %s, %s, %s, '%s')" % (i, x, r.choice([x, many()]), r.choice([x, many()]), x, one()))
    col = lambda: r.choice(["a", "b", "l"])

    def value(text, deep=0):
        """An array of a domain, made of a column and `text`."""
        c = col() if deep or r.random() < 0.5 else value(many(), 1)
        return r.choice([c, "coalesce(%s, %s)" % (c, text), "coalesce(null, %s, %s)" % (text, c), "(%s || %s)" % (c, text), "(%s || %s)" % (text, c), "nullif(%s, %s)" % (c, text), "greatest(%s, %s)" % (c, text), "least(%s, %s)" % (text, c),
                         "case when id %% 2 = 0 then %s else %s end" % (c, text), "array_cat(%s, %s)" % (c, text), "array_append(%s, '%s')" % (c, one()), "array_remove(%s, '%s')" % (c, one()), "array_replace(%s, '%s', '%s')" % (c, one(), one()), "array_prepend('%s', %s)" % (one(), c)])

    def cond(text):
        c = value(text) if r.random() < 0.4 else col()
        return r.choice(["%s %s %s" % (c, r.choice(["=", "<>", "<", "<=", ">", ">=", "@>", "<@", "&&", "is distinct from", "is not distinct from"]), text), "%s %s %s" % (text, r.choice(["=", "<>", "<", "@>", "&&"]), c),
                         "%s in (%s, %s)" % (c, text, many()), "%s not in (%s, %s)" % (c, text, many()), "%s between %s and %s" % (c, text, many()), "(%s, id) = (%s, 1)" % (c, text), "case %s when %s then true else false end" % (c, text),
                         "array_position(%s, '%s') = 1" % (col(), one()), "one = '%s'" % one(), "p = %s" % text, "'%s' = any (%s)" % (one(), col())])

    names = iter(range(1, 99))
    for _ in range(r.randint(8, 16)):
        k, text = r.random(), many()
        if k < 0.3:
            out.append("select id, %s from t order by id" % cond(text))
        elif k < 0.55:
            x = value(text)
            out.append("select id, %s, pg_typeof(%s) from t order by id" % (x, x))
        elif k < 0.65:
            out.append("select id from t where %s order by id" % cond(text))
        elif k < 0.72:
            out.append("select %s::text from t union %s select %s order by 1" % (col(), r.choice(["", "all"]), text) if r.random() < 0.3 else "select y, pg_typeof(y) from (select %s as y from t union %s select %s) q order by 1" % (col(), r.choice(["", "all"]), text))
        elif k < 0.85:
            n, c = next(names), col()
            out += ["prepare q%d as select id, %s from t order by id" % (n, r.choice(["%s = $1", "%s <> $1", "%s || $1", "coalesce(%s, $1)", "%s in ($1, '{}')", "%s @> $1", "array_append(%s, $1)"]) % c)]
            text = "'%s'" % one() if "append" in out[-1] else text
            out += ["execute q%d (%s)" % (n, text)] * r.randint(1, 2)
        elif k < 0.93:
            n, of_view = next(names), r.random() < 0.5
            x = "create view v%d as select id, %s as x from t" % (n, cond(text)) if of_view else "alter table t add constraint k%d check (%s or id < 5)" % (n, cond(text))
            out += [x] + (["select * from v%d order by id" % n] if of_view else ["select pg_get_constraintdef(oid) from pg_constraint where conname = 'k%d'" % n, "insert into t values (%d, %s, %s, %s, null, null)" % (10 + n, text, text, text)])
        else:
            out.append(r.choice(["insert into t (id, a, b) select id + 100, %s, %s from t where id < 4 returning *", "update t set a = %s, b = %s where id = 2 returning id, a, b"]) % (value(text), value(many())))
    return out


def script(r):
    """A few domains, one over another, a table with columns of them, and all sorts of statements about it."""
    if r.random() < 0.15:
        return renamed(r)
    if r.random() < 0.15:
        return retyped(r)
    if r.random() < 0.15:
        return beside(r)
    over = {}
    out = []

    def rule(d, of="VALUE"):
        return "check (%s)" % r.choice(RULES[over[d]]).replace("%s", of)

    def create(d):
        lower = [x for x in over if x != d]
        under = r.choice(lower) if lower and r.random() < 0.45 else r.choice(list(RULES))
        over[d] = over.get(under, under)
        said = "create domain %s as %s" % (d, under)
        if r.random() < 0.35:
            said += " default " + r.choice(WORTH[over[d]][:-1])
        for i in range(r.choice([0, 1, 1, 2])):
            said += " " + r.choice(["", "", "constraint r%d " % i]) + rule(d)
        return said + r.choice(["", "", "", " not null"])

    for d in ("a", "b", "c")[:r.randint(2, 3)]:
        out.append(create(d))
    columns = {"xyzw"[i]: (d, "") for i, d in enumerate(over)}
    if r.random() < 0.5:
        columns["w"] = (r.choice([d for d in over if over[d] != "int[]"] or ["a"]), "[]")
    if over[columns.get("w", ("a", ""))[0]] == "int[]":
        columns.pop("w", None)
    made = [(d, c) for c, (e, many) in columns.items() if not many for d in over if over[d] == over[e]]
    gen = ", g %s generated always as (%s) stored" % r.choice(made) if made and r.random() < 0.35 else ""
    out.append("create table t (id int primary key, %s%s)" % (", ".join("%s %s%s%s" % (c, d, many, r.choice(["", "", "", " not null", " default null", " default " + r.choice(WORTH[over[d]]) if not many else ""])) for c, (d, many) in columns.items()), gen))

    def value(c=None, d=None):
        d, many = columns[c] if c else (d, "")
        one = lambda: r.choice(WORTH[over[d]])
        if many and r.random() < 0.3:
            return r.choice(["%s", "%s::{0}[]", "(%s::text)::{0}[]"]).replace("{0}", d) % braced(d)
        if many:
            return r.choice(["null", "array[%s]::%s[]" % (", ".join(one() for _ in range(r.randint(1, 3))), d), "array[%s::%s]" % (one(), d), "'{}'"])
        return r.choice([one()] * 4 + ["%s::%s" % (one(), d)] + ["default"] * (c is not None))

    def braced(d):
        """A text that's read as an array of what a domain is over."""
        each = [x[1:-1] if x[0] == "'" else x for x in (r.choice(WORTH[over[d]]) for _ in range(r.randint(0, 3)))]
        return "'{%s}'" % ",".join(x if x == "null" else '"%s"' % x for x in each)

    def read():
        """Texts, literals and parameters cast to a domain, to an array of it and to an array of what it's over."""
        d = r.choice([x for x in over if over[x] != "int[]"] or ["a"])
        if over[d] == "int[]":
            return ["select %s::%s" % (r.choice(WORTH["int[]"]), d)]
        many = r.random() < 0.7
        x = braced(d) if many else r.choice(WORTH[over[d]])
        to = r.choice([d, d, d, over[d]]) + ("[]" if many else "")
        if r.random() < 0.5:
            return ["select %s" % r.choice(["%s::%s", "(%s::text)::%s", "cast(%s as %s)", "(%s::varchar)::%s"]) % (x, to)]
        name = "c%d" % r.randint(1, 10 ** 6)
        if many and r.random() < 0.3:
            # It keeps the domain's rules below a name of its own.
            return ["create domain %s as %s[]" % (name, d), *["select %s" % q % (x, name) for q in ("%s::%s", "(%s::text)::%s")], "prepare %s as select $1::%s" % (name, name), "execute %s(%s)" % (name, x), "drop domain %s" % name]
        if r.random() < 0.4:
            # Beside its own cast, before it or after it, and again once the plan is made anew.
            pair = ["$1", "$1::%s" % to]
            r.shuffle(pair)
            how = r.choice(["coalesce(%s, %s)", "nullif(%s, %s)", "greatest(%s, %s)", "case when 1 < 2 then %s else %s end", "%s = %s", "%s, %s", "%s is null or %s is null"]) % tuple(pair)
            return ["create table %s (n int)" % name, "insert into %s values (1)" % name, "prepare %s as select %s, n = $2 from %s" % (name, how, name), "execute %s(%s, 1)" % (name, x), "alter table %s alter n type bigint" % name, "execute %s(%s, 1)" % (name, x), "execute %s(null, 1)" % name, "deallocate %s" % name, "drop table %s" % name]
        how = r.choice(["$1::%s", "$1::%s, $1::%s" % (to.replace("%", "%%"), "%s"), "array[$1]::%s[]" if not many else "$1::%s", "($1::text)::%s"]) % to
        return ["prepare %s as select %s" % (name, how), "execute %s(%s)" % (name, x)]

    def fixed(c):
        for _ in range(9):
            x = value(c)
            if x != "default":
                return x
        return "null"

    def cond():
        c = r.choice(list(columns))
        d, many = columns[c]
        if many:
            return r.choice(["%s is null" % c, "cardinality(%s) > 1" % c, "%s[1] is not null" % c])
        return r.choice(["%s is not null" % c, "%s = %s" % (c, r.choice(WORTH[over[d]][:3])), "%s < %s::%s" % (c, r.choice(WORTH[over[d]][:3]), over[d]), r.choice(RULES[over[d]]).replace("%s", c), "id % 2 = 0", "id < 8"])

    def one():
        c = r.choice(list(columns))
        d, many = columns[c]
        if many:
            return r.choice([c, "%s[1]" % c, "pg_typeof(%s)" % c, "pg_typeof(%s[1])" % c, "cardinality(%s)" % c, "%s::text" % c])
        other = r.choice(list(over))
        return r.choice([c, "%s::%s" % (c, over[d]), "pg_typeof(%s)" % c, "%s::text" % c, r.choice(MORE[over[d]]).replace("%s", c), "coalesce(%s, %s)" % (c, r.choice(WORTH[over[d]][:3])), "case when id < 5 then %s end" % c, "(%s)::%s" % (r.choice(MORE[over[d]]).replace("%s", c), d),
                         "to_jsonb(%s)" % c] + (["%s::%s" % (c, other)] if over[other] == over[d] else []))

    def change():
        d = r.choice(list(over))
        return "alter domain %s %s" % (d, r.choice(["set not null", "drop not null", "set default %s" % r.choice(WORTH[over[d]][:-1]), "drop default", "add %s" % rule(d), "add constraint n%d %s" % (r.randint(1, 2), rule(d)), "add constraint n%d %s not valid" % (r.randint(1, 2), rule(d)),
                                                    "validate constraint n%d" % r.randint(1, 2), "drop constraint n%d" % r.randint(1, 2), "drop constraint if exists %s_check" % d, "drop constraint r0", "rename constraint n1 to n2"]))

    def retype():
        """Another domain for a column, or what one is over, or something else."""
        c = r.choice(list(columns))
        d, many = columns[c]
        k = r.random()
        if k < 0.2:
            to = r.choice(["text", "int", over[d], over[d]]) + many
            how = r.choice(["", "", " using null::text::%s" % to, " using %s::%s" % (c, to)])
            back = "" if r.random() < 0.6 else " using %s::text::%s" % (c, over[d] + many)
            return ["alter table t alter %s type %s%s" % (c, to, how), "select id, %s, pg_typeof(%s) from t order by id" % (c, c), "insert into t (id) values (%d)" % r.randint(1000, 9999), "alter table t alter %s type %s%s%s" % (c, d, many, back)]
        e = r.choice([x for x in over if over[x] == over[d]] * 3 + ([] if many else list(over)))
        using = r.choice(["", "", " using %s" % c, " using %s::%s%s" % (c, e, many)])
        if over[e] != over[d]:
            using = r.choice(["", " using %s" % r.choice(WORTH[over[e]]), " using %s::text::%s" % (c, over[e]), " using case when id %% 2 = 0 then %s::%s end" % (r.choice(WORTH[over[e]]), over[e])])
        more = "" if many or r.random() < 0.7 else r.choice([", alter %s set default %s" % (c, r.choice(WORTH[over[e]])), ", alter %s drop default" % c, ", alter %s set not null" % c, ", alter %s drop not null" % c, ", add check (%s)" % r.choice(RULES[over[e]]).replace("%s", c)])
        if using != "" or over[e] == over[d]:
            columns[c] = (e, many)
        return ["alter table t alter %s type %s%s%s%s" % (c, e, many, using, more)] + r.choice([[], ["insert into t (id) values (%d) returning *" % r.randint(1000, 9999)], [DEFAULTS]])

    def records():
        """Documents whose values are those of domains."""
        def worth(d, many):
            x = r.choice(WORTH[over[d]])
            if many:
                return "[%s]" % ", ".join(worth(d, "") for _ in range(r.randint(0, 3)))
            if x.startswith("array"):
                return x[5:]
            return '"%s"' % x[1:-1] if x[0] == "'" else x
        document = lambda which: "{%s}" % ", ".join('"%s": %s' % (c, worth(*which[c])) for c in which if r.random() < 0.8)
        of = columns if r.random() < 0.4 else {n: (r.choice(list(over)), "") for n in "jkl"[:r.randint(1, 3)]}
        for n in of:
            if of is not columns and over[of[n][0]] != "int[]" and r.random() < 0.3:
                of[n] = (of[n][0], "[]")
        kind = r.choice(["json", "jsonb"])
        many = r.random() < 0.4
        text = "'[%s]'" % ", ".join(document(of) for _ in range(r.randint(0, 3))) if many else "'%s'" % document(of)
        what = r.choice(["*", "*", "count(*)", "x.%s" % r.choice(list(of))])
        if of is columns:
            return "select %s from %s_populate_record%s(null::t, %s) x" % (what, kind, "set" if many else "", text)
        return "select %s from %s_to_record%s(%s) as x(%s)" % (what, kind, "set" if many else "", text, ", ".join("%s %s%s" % (n, *of[n]) for n in of))

    shown = r.sample(list(columns), r.randint(1, len(columns))) if r.random() < 0.4 else []

    def through():
        """Something with the view."""
        c = r.choice(shown)
        many = columns[c][1]
        i = r.randint(at + 1, at + 40)
        return r.choice(["insert into vw (id, %s) values (%d, %s)%s" % (c, i, value(c), r.choice(["", " returning *"])), "update vw set %s = %s where id < %d" % (c, value(c), r.randint(2, 9)), "update vw set id = id + 100 where %s is null" % c, "select * from vw order by id", "select e, pg_typeof(e) from vw order by id",
                         "select id, pg_typeof(%s) from vw order by id" % c, "delete from vw where %s returning *" % ("%s is null" % c if many else "%s = %s" % (c, r.choice(WORTH[over[columns[c][0]]][:3]))),
                         "merge into vw using (values (%d), (%d)) s (i) on vw.id = s.i when matched then update set %s = %s when not matched then insert (id, %s) values (s.i, %s)" % (max(at, 1), i, c, value(c), c, value(c)), "create or replace view vw as select id, %s, %s as e from t" % (", ".join(shown), one())])

    at = 0
    if shown:
        out.append("create view vw as select id, %s, %s as e from t%s" % (", ".join(shown), one(), r.choice(["", " where " + cond(), " where %s with check option" % cond()])))
    for _ in range(r.randint(12, 26)):
        if shown and r.random() < 0.2:
            out.append(through())
            continue
        if r.random() < 0.12:
            out += retype()
            continue
        if r.random() < 0.06:
            out.append(records())
            continue
        if r.random() < 0.08:
            out += read()
            continue
        roll = r.random()
        if roll < 0.2:
            out.append(change())
        elif roll < 0.5:
            some = r.sample(list(columns), r.randint(1, len(columns)))
            rows = []
            for _ in range(r.choice([1, 1, 1, 2])):
                at += 1
                rows.append("(%d, %s)" % (at, ", ".join(value(c) for c in some)))
            out.append("insert into t (id, %s) values %s%s" % (", ".join(some), ", ".join(rows), r.choice(["", "", " returning *", " on conflict (id) do nothing"])))
        elif roll < 0.62:
            c = r.choice(list(columns))
            d, many = columns[c]
            out.append("update t set %s = %s where id = %d%s" % (c, value(c) if many or r.random() < 0.5 else r.choice(MORE[over[d]]).replace("%s", c), r.randint(1, max(at, 1)), r.choice(["", " returning *"])))
        elif roll < 0.66:
            c = r.choice(list(columns))
            out.append(r.choice(["create index on t (%s)" % c, "delete from t where id %% 5 = %d" % r.randint(0, 4), "alter table t alter %s set default %s" % (c, fixed(c)), "alter table t alter %s drop default" % c, "alter table t add check (%s)" % cond(), "begin", "commit", "rollback"]))
        elif roll < 0.72:
            d = r.choice([x for x in over])
            out.append(r.choice(["alter table t add v %s" % d, "alter table t add v %s default %s" % (d, r.choice(WORTH[over[d]])), "alter table t drop v"]))
        elif roll < 0.76:
            out += SHOWN[r.randint(0, 2):][:1]
        elif roll < 0.8:
            d = r.choice(list(over))
            out += ["prepare p%d (%s) as insert into t (id, %s) values (%d, $1) returning *" % (at, d, next((c for c in columns if columns[c][0] == d), "x"), 100 + at), "execute p%d(%s)" % (at, r.choice(WORTH[over[d]]))]
            at += 1
        else:
            out.append(r.choice(["select id, %s, %s from t where %s order by id" % (one(), one(), cond()), "select id, %s from t order by id" % one(), "select %s, count(*) from t group by 1 order by 1" % r.choice(list(columns)), "select %s" % ", ".join("%s::%s" % (r.choice(WORTH[over[d]]), d) for d in over),
                                 "select a.id, b.id from t a join t b on a.x = b.x order by 1, 2", "select distinct y, pg_typeof(y) from t order by y", "select id, x from t union all select id + 1000, x from t order by 1",
                                 "select q.id, q.v from (select id, %s as v from t where %s) q where q.id < 9 order by 1" % (one(), cond()), "select t.id, q.v from t left join (select id, %s as v from t) q on q.id = t.id + 1 order by 1" % r.choice(list(columns)),
                                 "select id from t where exists (select from t u where u.id = t.id and (%s) is not null) order by 1" % one()]))
    out += ["rollback", *SHOWN, "select * from t order by id"]
    if r.random() < 0.4:
        d = r.choice(list(over))
        out += ["drop domain %s" % d, "drop domain %s cascade" % d, *SHOWN, "insert into t (id) values (500) returning *", "select * from t order by id"]
    return out
