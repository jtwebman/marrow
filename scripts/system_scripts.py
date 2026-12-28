"""Scripts that ask the system tables about tables, indexes, constraints and sequences, for sql_diff.py. Object numbers
differ from stock's, so names stand for them."""

MADE = [
    "create table t (id serial primary key, a text not null default 'x', b varchar(5) unique, c int generated always as (id * 2) stored, d bigint generated always as identity, e int[], n numeric(10, 2), \"Odd one\" timestamptz(3) default now(), constraint ck check (id > 0), constraint two check (id > d), unique (a, b))",
    "create index ix on t (lower(a), b desc) include (d) where id > 5", "create unique index iy on t (b nulls first) nulls not distinct", "create index iz on t (a text_pattern_ops, n desc nulls last)", "create index expr on t ((id + 1), (id + 2), lower(b), lower(a))",
    "create table bare ()", "create table plain (x int, y char(3) collate \"C\", z \"char\") with (fillfactor = 70)", "create sequence s as smallint increment 3 cycle", "create schema app", "create table app.t (id uuid primary key, j jsonb not null)", "create sequence app.own owned by app.t.id",
]
OWN = "relnamespace in ('public'::regnamespace, 'app'::regnamespace)"

QUESTIONS = [
    f"select relnamespace::regnamespace, relname, relkind, relnatts, relchecks, relhasindex, relpersistence, relreplident, relispopulated, relispartition, reloptions, relam, relhasrules, relhastriggers, relrowsecurity from pg_class where {OWN} order by relnamespace::regnamespace::text, 2, 3",
    "select n.nspname, c.relname from pg_class c join pg_namespace n on n.oid = c.relnamespace where c.relkind = 'r' and n.nspname not in ('pg_catalog', 'information_schema') order by 1, 2",
    f"select relkind, count(*) from pg_class where {OWN} group by relkind order by relkind",
    "select count(*) from pg_class where oid = 't'::regclass", "select relname from pg_class where oid = 'ix'::regclass", "select relname from pg_class where oid = 's'::regclass", "select relname from pg_class where oid = 1259", "select relname from pg_class where oid = 0", "select relname from pg_class where oid = null", "select relname from pg_class where oid = -1::int8",
    "select relname from pg_class where oid = 't'::regclass and relkind = 'i'", "select relname from pg_class where oid in ('t'::regclass, 'ix'::regclass) order by 1", "select relname from pg_class where oid = 't'::regclass or relname = 's' order by 1", "select relname from pg_class where oid = 't'::regclass and oid = 's'::regclass",
    "select attname, atttypid::regtype, attlen, attnum, atttypmod, attndims, attbyval, attalign, attstorage, attnotnull, atthasdef, attidentity, attgenerated, attisdropped, attislocal, attinhcount, attcollation::int from pg_attribute where attrelid = 't'::regclass and attnum > 0 order by attnum",
    "select attname, format_type(atttypid, atttypmod) from pg_attribute where attrelid = 'plain'::regclass and attnum > 0 order by attnum",
    "select c.relname, a.attname, a.attnum, a.atttypid::regtype, a.atttypmod, a.attcollation::int from pg_attribute a join pg_class c on c.oid = a.attrelid where c.relkind in ('i', 'S') and a.attnum > 0 and c.relnamespace in ('public'::regnamespace, 'app'::regnamespace) order by 1, 3, a.atttypid::regtype::text",
    "select attname from pg_attribute where attrelid = 'pg_namespace'::regclass and attnum > 0 order by attnum", "select count(*) from pg_attribute where attrelid = 'bare'::regclass and attnum > 0", "select attname from pg_attribute where attrelid = 'app.t'::regclass and attnum = 2",
    "select indexrelid::regclass, indrelid::regclass, indnatts, indnkeyatts, indisunique, indnullsnotdistinct, indisprimary, indisexclusion, indimmediate, indisclustered, indisvalid, indisready, indislive, indisreplident, indkey, indcollation, indclass, indoption, indexprs is null, indpred is null from pg_index where indrelid in ('t'::regclass, 'app.t'::regclass) order by indexrelid::regclass::text",
    "select indexrelid::regclass from pg_index where indexrelid = 'ix'::regclass", "select indexrelid::regclass from pg_index where indrelid = 'plain'::regclass", "select indkey[0], indkey[1], indkey[2], indoption[1] from pg_index where indexrelid = 'ix'::regclass",
    "select i.relname, a.attname, o.opcname from pg_index x join pg_class i on i.oid = x.indexrelid join pg_attribute a on a.attrelid = x.indrelid and a.attnum = any (x.indkey) join pg_opclass o on o.oid = x.indclass[0] where x.indrelid = 't'::regclass order by 1, 2",
    "select conname, contype, condeferrable, condeferred, convalidated, conenforced, conrelid::regclass, contypid::int, conindid::regclass, conparentid::int, confrelid::int, conislocal, coninhcount, connoinherit, conkey, confkey, conbin is null from pg_constraint where conrelid = 't'::regclass order by 1",
    "select n.nspname, r.relname, c.conname from pg_constraint c join pg_namespace n on n.oid = c.connamespace join pg_class r on r.oid = c.conrelid where n.nspname in ('public', 'app') order by 1, 2, 3", "select contype, count(*) from pg_constraint where conrelid <> 0 and connamespace <> 11 and connamespace::regnamespace::text <> 'information_schema' group by 1 order by 1",
    "select a.attname, d.adnum from pg_attrdef d join pg_attribute a on a.attrelid = d.adrelid and a.attnum = d.adnum where d.adrelid = 't'::regclass order by 2",
    "select seqrelid::regclass, seqtypid::regtype, seqstart, seqincrement, seqmax, seqmin, seqcache, seqcycle from pg_sequence order by seqrelid::regclass::text", "select seqincrement from pg_sequence where seqrelid = 's'::regclass", "select seqincrement from pg_sequence where seqrelid = 't'::regclass",
    "select nspname from pg_namespace where nspname !~~ 'pg_t%' order by 1", "select datname = current_database(), datcollate, encoding, datallowconn, datistemplate from pg_database where datname = current_database()",
    "select rolsuper, rolcanlogin, rolconnlimit from pg_authid where rolname = current_user", "select collname, oid::int, collprovider, collisdeterministic from pg_collation where oid < 1000 order by 2",
    "select oid::int, typname, typnamespace::regnamespace, typlen, typtype, typcategory, typelem::int, typarray::int, typcollation::int, typbasetype::int, typinput, typdelim from pg_type where oid in (16, 20, 21, 23, 25, 700, 701, 1000, 1007, 1009, 1042, 1043, 1082, 1114, 1184, 1700, 2205, 2950, 3802) order by 1",
    "select oid::int, amname, amtype from pg_am where amname in ('heap', 'btree') order by 1", "select opcname from pg_opclass where opcdefault and opcintype = 23 and opcmethod = 403", "select count(*) from pg_enum", "select count(*) from pg_inherits", "select count(*) from pg_trigger", "select count(*) from pg_policy", "select count(*) from pg_foreign_table",
    "select refobjsubid, deptype, refobjid::regclass from pg_depend where classid = 'pg_class'::regclass and objid = 't_id_seq'::regclass and refclassid = 'pg_class'::regclass", "select refobjsubid, deptype from pg_depend where objid = 't_d_seq'::regclass and refobjid = 't'::regclass", "select objid::regclass from pg_depend where refobjid = 'app.t'::regclass and classid = 1259 and deptype = 'a'",
    "select c.relname, (select count(*) from pg_attribute a where a.attrelid = c.oid and a.attnum > 0) from pg_class c where c.relkind = 'r' and c.relnamespace = 'public'::regnamespace order by 1", "select c.relname, x.attname from pg_class c, lateral (select a.attname from pg_attribute a where a.attrelid = c.oid and a.attnum > 0 order by a.attnum desc limit 1) x where c.relkind = 'r' and c.relnamespace = 'public'::regnamespace order by 1",
    "select conname, pg_get_constraintdef(oid) from pg_constraint where conrelid in ('t'::regclass, 'app.t'::regclass) order by 1, 2", "select indexrelid::regclass, pg_get_indexdef(indexrelid) from pg_index where indrelid in ('t'::regclass, 'app.t'::regclass) order by indexrelid::regclass::text", "select n, pg_get_indexdef('ix'::regclass, n, false), pg_get_indexdef('t_pkey'::regclass, n, false) from (values (-1), (0), (1), (2), (3), (4)) v (n)",
    "select pg_get_indexdef(0), pg_get_indexdef('t'::regclass), pg_get_constraintdef(0), pg_get_constraintdef('ix'::regclass), pg_get_indexdef(null), pg_get_functiondef(0)", "select a.attname, pg_get_expr(d.adbin, d.adrelid) from pg_attrdef d join pg_attribute a on a.attrelid = d.adrelid and a.attnum = d.adnum where d.adrelid = 't'::regclass order by 1", "select conname, pg_get_expr(conbin, conrelid) from pg_constraint where contype = 'c' and conrelid = 't'::regclass order by 1",
    "select indexrelid::regclass, pg_get_expr(indexprs, indrelid), pg_get_expr(indpred, indrelid) from pg_index where indexrelid in ('ix'::regclass, 'expr'::regclass, 'iy'::regclass) order by indexrelid::regclass::text", "select col_description('t'::regclass, 1), obj_description('t'::regclass), obj_description('t'::regclass, 'pg_class')",
    "select exists (select from pg_class where relname = 'plain' and relkind = 'r')", "with k as (select oid, relname from pg_class where relnamespace = 'app'::regnamespace) select relname, conname from k left join pg_constraint on conrelid = k.oid order by 1, 2",
]
# Not deletes and such: stock lets its superuser do that, and is broken afterwards.
CHANGES = ["drop table pg_class", "create index on pg_class (relname)", "truncate pg_class", "select nope from pg_class", "select * from pg_catalog.nope", "select relname from public.pg_class"]
LOOK = f"select relname, relkind from pg_class where {OWN} order by 1, 2"

SETTINGS = [
    "select set_config('app.x', '1', false), current_setting('app.x')", "select current_setting('app.x', true), set_config('app.x', '2', false), current_setting('app.x')", "show app.x",
    "select set_config('app.x', i::text, false), current_setting('app.x') from generate_series(1, 3) i", "select set_config('app.y', '1', true)", "select current_setting('app.y', true)",
    "begin", "select set_config('app.y', '1', true)", "select current_setting('app.y')", "savepoint a", "select set_config('app.y', '2', false), set_config('app.z', '5', true)", "select current_setting('app.y'), current_setting('app.z')",
    "rollback to a", "show app.y", "select current_setting('app.z', true)", "commit", "show app.y", "begin", "select set_config('app.x', 'gone', false)", "rollback", "show app.x",
    "select set_config('app.x', 'kept', false), 1 / (x - 1) from (values (1)) v (x)", "show app.x",
    "select set_config(null, '1', false)", "select set_config('app.x', null, false)", "select set_config('app.x', '3', null)", "select set_config('nope', '1', false)", "select set_config('App.Foo', '1', false), current_setting('app.foo')",
    "select set_config('search_path', 'public, \"A b\"', false)", "show search_path", "select set_config('search_path', 'a,,b', false)", "select set_config('search_path', '\"a', false)", "select set_config('search_path', 'a b', false)",
    "select set_config('search_path', ' a , \"b\"\"c\" ', false)", "select set_config('search_path', 'a,', false)", "create schema app", "select set_config('search_path', 'app', false)", "create table t (x int)", "select 't'::regclass, 'app.t'::regclass",
    "select set_config('search_path', '', false)", "select current_schema()", "select 'app.t'::regclass", "select set_config('search_path', null, false)", "select 'app.t'::regclass",
    "select set_config('server_version', '1', false)", "select set_config('transaction_read_only', 'on', false)", "select set_config('role', 'none', false)", "select set_config('datestyle', 'x', false)",
    "select current_setting(n) from (values ('app.x'), ('search_path')) v (n)", "select current_setting(n, true) from (values ('app.x'), ('nope.nope')) v (n)", "select current_setting(n) from (values ('nope.nope')) v (n)",
]
SIZES = [
    "create table t (id int primary key, a text)", "create index ix on t (a desc nulls last) include (id)", "create index iy on t (a)", "create sequence s", "insert into t select i, repeat('x', 90) from generate_series(1, 2000) i",
    "select pg_relation_size('t') > 0, pg_table_size('t') >= pg_relation_size('t'), pg_total_relation_size('t') = pg_table_size('t') + pg_indexes_size('t'), pg_relation_size('ix') > 0",
    "select pg_relation_size(99999), pg_table_size(99999), pg_indexes_size(99999), pg_total_relation_size(99999), pg_relation_size(99999, 'fsm')", "select pg_relation_size('t', 'main') = pg_relation_size('t'), pg_relation_size('t', 'init')",
    "select pg_relation_size('t', 'foo')", "select pg_relation_size('nope')", "select pg_indexes_size('ix')", "select relname, pg_total_relation_size(oid) > 0 from pg_class where relname in ('t', 'ix') order by 1",
    "select pg_database_size(current_database()) > 100000", "select pg_database_size('nope')", "select pg_database_size(99999::oid)", "select pg_size_pretty(pg_database_size(datname)) like '%B' from pg_database where datname = current_database()",
    "select x, pg_size_pretty(x), pg_size_pretty(-x), pg_size_pretty(x::numeric) from (values (0::bigint), (1), (10239), (10240), (10751), (10752), (20479), (20480), (20969472), (20971520), (1e12::bigint), (9223372036854775807)) v (x)",
    "select pg_size_pretty(x) from (values (0.3), (10240.5), (1e30), (-20971519.9), ('NaN'::numeric), ('inf'), ('-inf'), (null)) v (x)",
    "select x, pg_size_bytes(x) from (values ('1 kB'), ('1.5MB'), (' 3e2 '), ('-1 tb'), ('2PB'), ('7 bytes'), ('7 b'), ('.5 gb'), ('1.4'), ('5.'), ('1e2kb'), ('+1E-1 gb')) v (x)",
] + [f"select pg_size_bytes('{x}')" for x in ["1 xb", "x", "1e", "1 kb x", "", ".", "-", "9000 PB", "1 EB", "1ee", "1 e2"]] + [
    "copy pg_am (oid, amname) to stdout", "copy (select 1) to stdout", "copy pg_class (relkind) from stdin",
]
ACCESS = [
    "create table t (id int primary key, a text)", "create index ix on t (a desc) include (id)", "create sequence s", "create schema app",
    "select has_table_privilege('t', 'select'), has_table_privilege('T', 'SELECT, insert with grant option'), has_table_privilege('s', 'select'), has_table_privilege('ix', 'update'), has_table_privilege('pg_class', 'select')",
    "select has_table_privilege(99999::oid, 'select'), has_table_privilege(oid, 'delete') from pg_class where relname = 't'", "select has_table_privilege(current_user, 't', 'select'), has_table_privilege('public', 't', 'select'), has_table_privilege(99999::oid, 't', 'select')",
    "select has_table_privilege('nope', 'select')", "select has_table_privilege('t', 'selec')", "select has_table_privilege('t', 'select,')", "select has_table_privilege('t', '')", "select has_table_privilege('nobody', 't', 'select')", "select has_table_privilege(null, 'select')",
    "select nspname, has_schema_privilege(nspname, 'USAGE'), has_schema_privilege(oid, 'create, usage with grant option') from pg_namespace where nspname in ('public', 'app', 'pg_catalog') order by 1", "select has_schema_privilege('public', 'public', 'usage'), has_schema_privilege('public', 'app', 'usage'), has_schema_privilege('public', 'public', 'create')",
    "select has_schema_privilege('nope', 'usage')", "select has_schema_privilege('public', 'select')", "select has_database_privilege(current_database(), x) from (values ('connect'), ('temp'), ('TEMPORARY'), ('create')) v (x)", "select has_database_privilege('nope', 'connect')",
    "select has_sequence_privilege('s', 'usage'), has_sequence_privilege(99999::oid, 'usage')", "select has_sequence_privilege('t', 'usage')", "select has_sequence_privilege('t'::regclass, 'usage')", "select has_sequence_privilege('nope', 'usage')",
    "select has_column_privilege('t', 'a', 'select'), has_column_privilege('t', 1::int2, 'update'), has_column_privilege('t', 9::int2, 'select'), has_column_privilege('t', 0::int2, 'select'), has_column_privilege(99999::oid, 'a', 'select')", "select has_column_privilege('t', 'zz', 'select')",
    "select has_column_privilege('t', 'a', 'delete')", "select has_any_column_privilege('t', 'select, insert')", "select has_type_privilege('int4', 'usage'), has_type_privilege('public', 'text', 'usage')", "select has_type_privilege('nope', 'usage')", "select has_function_privilege('now'::regproc, 'execute')",
    "select pg_has_role(current_user, 'usage'), pg_has_role(current_user, current_user, 'member')", "select pg_has_role('nope', 'usage')", "select pg_has_role(current_user, 'foo')", "select pg_has_role(10, 'usage with admin option')", "select row_security_active('t'), row_security_active('t'::regclass)", "select row_security_active('nope')",
    "select k, p, pg_indexam_has_property(k, p) from (values (403::oid), (405), (783), (2742), (3580), (4000), (2), (99)) a (k), unnest(array['can_order', 'can_unique', 'can_multi_col', 'can_exclude', 'can_include', 'CAN_ORDER', 'foo', 'asc']) p order by 1, 2",
    "select p, pg_index_has_property('ix', p), pg_index_has_property('t', p), pg_index_has_property('t_pkey', p) from unnest(array['clusterable', 'index_scan', 'bitmap_scan', 'backward_scan', 'can_order', 'asc']) p",
    "select p, c, pg_index_column_has_property('ix', c, p), pg_index_column_has_property('t_pkey', c, p) from unnest(array['asc', 'desc', 'nulls_first', 'nulls_last', 'orderable', 'distance_orderable', 'returnable', 'search_array', 'search_nulls', 'foo']) p, generate_series(-1, 3) c order by 1, 2",
    "select pg_backend_pid() > 0, pg_postmaster_start_time() < now(), pg_conf_load_time() <= now(), txid_current_if_assigned()", "begin", "select txid_current() = txid_current()", "select txid_current_if_assigned() = txid_current()", "commit",
]

CHOSEN = [
    SETTINGS, SIZES, ACCESS,
    MADE + QUESTIONS,
    MADE[:6] + CHANGES,
    # each transaction sees its own tables, and others only once it's committed
    ["create table a (x int)", LOOK, "begin", "create table b (y int primary key)", LOOK, "@2 " + LOOK, "drop table a", LOOK, "@2 " + LOOK, "rollback", LOOK, "begin", "create index ax on a (x)", "commit", "@2 " + LOOK, "begin isolation level repeatable read", LOOK, "@2 create table c (z int)", LOOK, "select attname from pg_attribute where attrelid = 'a'::regclass and attnum > 0", "commit", LOOK, "drop table a, c", LOOK],
]
