"""Scripts about domains, for scripts/sql_diff.py."""

CHOSEN = [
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
SHOWN = ["select conname, contype, convalidated, contypid::regtype, pg_get_constraintdef(oid) from pg_constraint where contypid <> 0 and connamespace = 'public'::regnamespace order by contypid::regtype::text, 1",
         "select typname, format_type(typbasetype, typtypmod), typdefault, typnotnull from pg_type where typtype = 'd' and typnamespace = 'public'::regnamespace order by 1",
         "select attname, format_type(atttypid, atttypmod), attisdropped from pg_attribute where attrelid = 't'::regclass and attnum > 0 order by attnum"]


def script(r):
    """A few domains, one over another, a table with columns of them, and all sorts of statements about it."""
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
    out.append("create table t (id int primary key, %s)" % ", ".join("%s %s%s%s" % (c, d, many, r.choice(["", "", "", " not null", " default null", " default " + r.choice(WORTH[over[d]]) if not many else ""])) for c, (d, many) in columns.items()))

    def value(c=None, d=None):
        d, many = columns[c] if c else (d, "")
        one = lambda: r.choice(WORTH[over[d]])
        if many:
            return r.choice(["null", "array[%s]::%s[]" % (", ".join(one() for _ in range(r.randint(1, 3))), d), "array[%s::%s]" % (one(), d), "'{}'"])
        return r.choice([one()] * 4 + ["%s::%s" % (one(), d)] + ["default"] * (c is not None))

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

    at = 0
    for _ in range(r.randint(12, 26)):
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
                                 "select a.id, b.id from t a join t b on a.x = b.x order by 1, 2", "select distinct y, pg_typeof(y) from t order by y", "select id, x from t union all select id + 1000, x from t order by 1"]))
    out += ["rollback", *SHOWN, "select * from t order by id"]
    if r.random() < 0.4:
        d = r.choice(list(over))
        out += ["drop domain %s" % d, "drop domain %s cascade" % d, *SHOWN, "insert into t (id) values (500) returning *", "select * from t order by id"]
    return out
