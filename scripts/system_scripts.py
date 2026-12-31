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
    "select indexrelid::regclass, indkey = '1', '1 2' = indkey, indkey <> '2 1', indkey < '1 3', nullif(indkey, '1'), indkey in ('1', '2 1') from pg_index where indexrelid = 'ix'::regclass", "select indkey = '{1}' from pg_index where indexrelid = 'ix'::regclass", "select indkey = '{1}'::int2[] from pg_index where indexrelid = 'ix'::regclass",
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
    "select exists (select from pg_class where relname = 'plain' and relkind = 'r')",
    # the number of the object is what a query finds
    "select relname from pg_class where oid = (select oid from pg_class where relname = 'plain')", "select count(*) from pg_enum where enumtypid = (select oid from pg_type where typname = 'nope')", "select attname from pg_attribute where attnum > 0 and (attrelid = (select 'bare'::regclass) or attrelid = (select oid from pg_class where relname = 'plain')) order by attnum",
    "select attname from pg_attribute where attnum > 0 and attrelid = (select oid from pg_class where relname = 'plain' and relnamespace = (select oid from pg_namespace where nspname = current_schema())) order by attnum", "select c.relname, (select count(*) from pg_attribute a where a.attrelid = (select x.oid from pg_class x where x.relname = c.relname and x.relnamespace = c.relnamespace) and a.attnum > 0) from pg_class c where c.relkind = 'r' and c.relnamespace = 'public'::regnamespace order by 1",
    "select c.relname, a.attname from (values ('plain'), ('nope'), ('bare')) v (n) left join pg_class c on c.relname = v.n left join lateral (select attname from pg_attribute where attnum = 1 and attrelid = (select oid from pg_class where relname = v.n)) a on true order by v.n", "select 1 from pg_class where oid = (select oid from pg_class)", "select 1 from pg_attrdef where adrelid = (select 1 / 0)",
    "with k as (select oid, relname from pg_class where relnamespace = 'app'::regnamespace) select relname, conname from k left join pg_constraint on conrelid = k.oid order by 1, 2",
]
# Not deletes and such: stock lets its superuser do that, and is broken afterwards.
CHANGES = ["drop table pg_class", "create index on pg_class (relname)", "truncate pg_class", "select nope from pg_class", "select * from pg_catalog.nope", "select relname from public.pg_class"]
LOOK = f"select relname, relkind from pg_class where {OWN} order by 1, 2"

# What the system views show. The database's and the owner's names differ from stock's, and so do numbers of objects.
TYPED = """create table every (a smallint, b int, c bigint, d real, e float8, f numeric, g numeric(7), h numeric(9, 4), j varchar, k varchar(9), l char(4), m text, n name, o date, p time, q time(2), s timestamp(0),
    t timestamptz, u interval, ab bytea, ac bool, ad uuid, ae json, af int[], ag varchar(3)[], ah text collate "C", aj oid, ak "char")"""
LINKED = [
    "create table child (x int references t, y varchar(5), z int, w uuid references app.t on delete cascade on update set null, foreign key (y) references t (b) match full on delete restrict on update set default)",
    "create table pair (p int, q int, primary key (q, p), unique (p, q))", "create table other (r int, s int, constraint two foreign key (r, s) references pair (p, q))", "create type mood as enum ('sad', 'ok')", "create table moody (m mood default 'ok', ms mood[])", "select nextval('s')",
]
SHOWN = {
    "pg_indexes": "schemaname, tablename, indexname, tablespace, indexdef", "pg_tables": "schemaname, tablename, tablespace, hasindexes, hasrules, hastriggers, rowsecurity", "pg_sequences": "schemaname, sequencename, data_type, start_value, min_value, max_value, increment_by, cycle, cache_size, last_value",
    "pg_matviews": "schemaname, matviewname", "pg_policies": "schemaname, policyname", "pg_views": "schemaname, viewname, definition", "pg_stat_user_tables": "schemaname, relname, last_vacuum, vacuum_count", "pg_stat_all_indexes": "schemaname, relname, indexrelname, last_idx_scan",
    "information_schema.tables": "table_schema, table_name, table_type, self_referencing_column_name, reference_generation, user_defined_type_name, is_insertable_into, is_typed, commit_action",
    "information_schema.columns": "table_schema, table_name, column_name, ordinal_position, column_default, is_nullable, data_type, character_maximum_length, character_octet_length, numeric_precision, numeric_precision_radix, numeric_scale, datetime_precision, interval_type, interval_precision, "
        "character_set_name, collation_schema, collation_name, domain_name, udt_schema, udt_name, maximum_cardinality, dtd_identifier, is_self_referencing, is_identity, identity_generation, identity_start, identity_increment, identity_maximum, identity_minimum, identity_cycle, is_generated, generation_expression, is_updatable",
    "information_schema.check_constraints": "constraint_schema, constraint_name, check_clause", "information_schema.table_constraints": "constraint_schema, constraint_name, table_schema, table_name, constraint_type, is_deferrable, initially_deferred, enforced, nulls_distinct",
    "information_schema.key_column_usage": "constraint_schema, constraint_name, table_schema, table_name, column_name, ordinal_position, position_in_unique_constraint", "information_schema.constraint_column_usage": "table_schema, table_name, column_name, constraint_schema, constraint_name",
    "information_schema.constraint_table_usage": "table_schema, table_name, constraint_schema, constraint_name", "information_schema.referential_constraints": "constraint_schema, constraint_name, unique_constraint_schema, unique_constraint_name, match_option, update_rule, delete_rule",
    "information_schema.sequences": "sequence_schema, sequence_name, data_type, numeric_precision, numeric_precision_radix, numeric_scale, start_value, minimum_value, maximum_value, increment, cycle_option", "information_schema.schemata": "schema_name, default_character_set_name, sql_path",
    "information_schema.element_types": "object_schema, object_name, object_type, collection_type_identifier, data_type, collation_name, udt_schema, udt_name, dtd_identifier", "information_schema.views": "table_schema, table_name, view_definition", "information_schema.table_privileges": "table_schema, table_name, privilege_type, is_grantable, with_hierarchy",
    "information_schema.column_privileges": "table_schema, table_name, column_name, privilege_type, is_grantable", "information_schema.triggers": "trigger_schema, trigger_name", "information_schema.routines": "routine_schema, routine_name", "information_schema.domains": "domain_schema, domain_name",
}
SEEN = [f"select {names} from {view} where {names.split(', ')[0]} in ('public', 'app') order by {', '.join(str(i + 1) for i in range(len(names.split(', '))))}" for view, names in SHOWN.items()]
VIEWS = [
    "select count(*) from pg_group where groname = 'nope'", "select rolsuper, rolinherit, rolcanlogin, rolconnlimit, rolpassword from pg_roles where rolname = current_user", "select usesuper, passwd, usesysid = (select oid from pg_roles where rolname = current_user) from pg_user where usename = current_user",
    "select catalog_name = current_database() from information_schema.information_schema_catalog_name", "select collation_schema, collation_name, pad_attribute from information_schema.collations where collation_name in ('C', 'default', 'ucs_basic') order by 2",
    # one table, and joined with each other, with tables and with themselves
    "select column_name, data_type from information_schema.columns where table_name = 't' and table_schema = 'public' order by ordinal_position", "select column_name from information_schema.columns where table_schema = current_schema() and table_name = 'nope'",
    "select t.table_name, count(c.column_name) from information_schema.tables t left join information_schema.columns c using (table_schema, table_name) where t.table_schema = 'public' group by 1 order by 1",
    "select tc.constraint_name, k.column_name, u.table_name, u.column_name from information_schema.table_constraints tc join information_schema.key_column_usage k using (constraint_schema, constraint_name) join information_schema.constraint_column_usage u using (constraint_schema, constraint_name) where tc.constraint_type = 'FOREIGN KEY' order by 1, 2, 3, 4",
    "select a.tablename, b.tablename from pg_tables a join pg_tables b on a.tablename < b.tablename where a.schemaname = 'public' and b.schemaname = 'public' order by 1, 2", "select tablename from pg_tables where schemaname = 'app' union select table_name from information_schema.tables where table_schema = 'app' order by 1",
    "select c.relname, (select count(*) from pg_indexes i where i.schemaname = 'public' and i.tablename = c.relname) from pg_class c where c.relnamespace = 'public'::regnamespace and c.relkind = 'r' order by 1", "select exists (select 1 from information_schema.tables where table_schema = 'public' and table_name = 't'), exists (select from pg_tables where tablename = 'nope')",
    "with x as (select * from pg_tables where schemaname = 'public') select tablename from x order by tablename desc limit 2", "with pg_tables as (select 1 as x) select * from pg_tables", "with pg_class as (select 1 as x) select tablename from pg_tables where schemaname = 'app'",
    "select x.* from (select tablename, hasindexes from pg_tables where schemaname = 'app') x", "select t.tablename, i.n from pg_tables t, lateral (select count(*) as n from pg_indexes i where i.tablename = t.tablename) i where t.schemaname = 'public' order by 1",
    # what a client learns of their columns
    "select pg_typeof(table_name), pg_typeof(ordinal_position), pg_typeof(is_nullable) = pg_typeof(table_name), pg_typeof(udt_name) from information_schema.columns limit 1", "select pg_typeof(tablename), pg_typeof(hasindexes) from pg_tables limit 1", "select max(length(table_name)) > 0, min(table_name || '!') is not null from information_schema.tables",
    # what they are, and what can't be done with them
    "select 'pg_tables'::regclass, 'information_schema.columns'::regclass, to_regclass('pg_tables') is null", "select relkind, relnatts, relhasrules, relnamespace::regnamespace from pg_class where oid = 'pg_tables'::regclass", "select attname, format_type(atttypid, atttypmod), attnotnull from pg_attribute where attrelid = 'pg_tables'::regclass order by attnum",
    "select count(*) from pg_class where relkind = 'v' and relname in ('pg_tables', 'pg_roles', 'columns', 'tables', 'pg_views')", "select table_type from information_schema.tables where table_schema = 'information_schema' and table_name = 'tables'",
    "copy pg_tables to stdout", "select tablename from pg_tables for update", "select nope from pg_tables", "select * from information_schema.nope", "select oid from pg_tables",
    "begin", "create table fresh (x int primary key)", "select indexname from pg_indexes where tablename = 'fresh'", "@2 select count(*) from pg_tables where tablename = 'fresh'", "rollback", "select count(*) from pg_tables where tablename = 'fresh'",
]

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
    "create index on pg_am (amname)",
]
ACCESS = [
    "create table t (id int primary key, a text)", "create index ix on t (a desc) include (id)", "create sequence s", "create schema app",
    "select has_table_privilege('t', 'select'), has_table_privilege('T', 'SELECT, insert with grant option'), has_table_privilege('s', 'select'), has_table_privilege('ix', 'update'), has_table_privilege('pg_class', 'select')",
    "select has_table_privilege(99999::oid, 'select'), has_table_privilege(oid, 'delete') from pg_class where relname = 't'", "select has_table_privilege(current_user, 't', 'select'), has_table_privilege('public', 't', 'select'), has_table_privilege(99999::oid, 't', 'select')",
    "select has_table_privilege('nope', 'select')", "select has_table_privilege('t', 'selec')", "select has_table_privilege('t', 'select,')", "select has_table_privilege('t', '')", "select has_table_privilege('nobody', 't', 'select')", "select has_table_privilege(null, 'select')",
    "select nspname, has_schema_privilege(nspname, 'USAGE'), has_schema_privilege(oid, 'create, usage with grant option') from pg_namespace where nspname in ('public', 'app', 'pg_catalog') order by 1", "select has_schema_privilege('public', 'pg_catalog', 'usage'), has_schema_privilege('public', 'app', 'usage'), has_schema_privilege('public', 'public', 'create')",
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

# Who sees what. ann owns it, bob belongs to ann, carl belongs to the group but doesn't inherit, dora does, and eve is nobody.
OWNED = ["create role ann", "create role bob in role ann", "create role team", "create role carl noinherit in role team", "create role dora in role team", "create role eve",
    "grant create on schema public to ann", "create schema app authorization ann", "set session authorization ann",
    "create table t (id serial primary key, a int unique check (a > 0), b text not null)", "create table u (x int constraint ux references t, y int references t (a) on delete cascade, z int)", "create table app.t (id int primary key, a int)",
    "create view v as select id, a from t where b is not null", "create view w as select v.id, u.x from v join u on u.x = v.id", "create view app.v as select a from app.t with check option",
    "create sequence s", "create policy p on t for select to team using (id > 1)", "create policy q on t as restrictive for update to eve, bob using (id > 1) with check (a < 5)", "create policy r on u with check (z < 5)",
    "create type mood as enum ('sad', 'ok')", "create domain pos as int constraint more check (value > 0)", "create domain feeling as mood not null default 'ok'", "create domain app.own as pos[]", "revoke usage on domain pos from public", "revoke usage on type mood from public", "create table d (a pos, b feeling, c app.own, d mood)", "create view dv as select a, b from d"]
SEES = [f"select {what} from information_schema.{view} where {where} order by {by}" for view, what, where, by in (
    ("tables", "table_schema, table_name, table_type, is_insertable_into", "table_schema in ('public', 'app')", "1, 2"),
    ("columns", "table_schema, table_name, column_name, column_default, is_nullable, is_updatable", "table_schema in ('public', 'app')", "1, 2, 3"),
    ("views", "table_schema, table_name, view_definition is null, check_option, is_updatable, is_insertable_into", "table_schema in ('public', 'app')", "1, 2"),
    ("sequences", "sequence_schema, sequence_name", "sequence_schema in ('public', 'app')", "1, 2"),
    ("schemata", "schema_name, schema_owner", "schema_name in ('public', 'app')", "1"),
    ("table_constraints", "table_schema, table_name, constraint_type, count(*)", "table_schema in ('public', 'app') group by 1, 2, 3", "1, 2, 3"),
    ("check_constraints", "constraint_schema, check_clause", "constraint_schema in ('public', 'app')", "1, 2"),
    ("referential_constraints", "constraint_name, unique_constraint_name, delete_rule", "constraint_schema in ('public', 'app')", "1"),
    ("key_column_usage", "constraint_name, table_schema, table_name, column_name, ordinal_position, position_in_unique_constraint", "constraint_schema in ('public', 'app')", "1, 2, 3, 4"),
    ("constraint_column_usage", "constraint_name, table_schema, table_name, column_name", "constraint_schema in ('public', 'app') and constraint_name !~ 'not_null'", "1, 2, 3, 4"),
    ("constraint_table_usage", "constraint_name, table_schema, table_name", "constraint_schema in ('public', 'app')", "1, 2, 3"),
    ("table_privileges", "grantor, grantee, table_schema, table_name, privilege_type, is_grantable, with_hierarchy", "table_schema in ('public', 'app')", "1, 2, 3, 4, 5"),
    ("column_privileges", "grantor, grantee, table_schema, table_name, column_name, privilege_type, is_grantable", "table_schema in ('public', 'app')", "1, 2, 3, 4, 5, 6"),
    ("role_table_grants", "grantor, grantee, table_schema, table_name, privilege_type, is_grantable", "table_schema in ('public', 'app')", "1, 2, 3, 4, 5"),
    ("role_column_grants", "grantor, grantee, table_schema, table_name, column_name, privilege_type", "table_schema in ('public', 'app')", "1, 2, 3, 4, 5, 6"),
    ("view_table_usage", "view_schema, view_name, table_schema, table_name", "view_schema in ('public', 'app')", "1, 2, 3, 4"),
    ("view_column_usage", "view_schema, view_name, table_schema, table_name, column_name", "view_schema in ('public', 'app')", "1, 2, 3, 4, 5"),
    ("domains", "domain_schema, domain_name, data_type, domain_default, udt_schema, udt_name", "domain_schema in ('public', 'app')", "1, 2"),
    ("domain_constraints", "domain_schema, domain_name, constraint_name", "domain_schema in ('public', 'app')", "1, 2, 3"),
    ("domain_udt_usage", "domain_schema, domain_name, udt_schema, udt_name", "domain_schema in ('public', 'app')", "1, 2, 3, 4"),
    ("column_domain_usage", "domain_schema, domain_name, table_schema, table_name, column_name", "table_schema in ('public', 'app')", "1, 2, 3, 4, 5"),
    ("column_udt_usage", "udt_schema, udt_name, table_schema, table_name, column_name", "table_schema in ('public', 'app')", "1, 2, 3, 4, 5"),
    ("applicable_roles", "grantee, role_name, is_grantable", "role_name !~ '^pg_'", "1, 2"),
    ("enabled_roles", "role_name", "role_name !~ '^pg_'", "1"))] + [
    "select schemaname, tablename, policyname, permissive, roles, cmd, qual, with_check from pg_policies order by 1, 2, 3",
    "select schemaname, viewname, viewowner from pg_views where schemaname in ('public', 'app') order by 1, 2",
    "select groname, array(select rolname from pg_roles where oid = any (grolist) order by 1) from pg_group where groname !~ '^pg_' order by 1"]
EVERYONE = [x for who in ("ann", "bob", "carl", "dora", "eve") for x in [f"set session authorization {who}"] + SEES]
GIVEN = ["reset session authorization", "grant select on t to team", "grant insert, delete on u to team with grant option", "grant select (a), update (a, b) on t to eve with grant option", "grant references (x) on u to public", "grant select on v to eve", "grant update on w to public",
    "grant usage on schema app to team", "grant select on app.v to team", "grant usage on sequence s to team", "grant usage on domain pos to team", "grant usage on type mood to eve", "grant ann to dora with admin option"]
TAKEN = ["reset session authorization", "revoke select on t from team", "revoke grant option for insert on u from team", "revoke select (a) on t from eve", "revoke update on w from public", "revoke select on v from eve", "revoke usage on schema app from team",
    "revoke usage on sequence s from team", "revoke usage on domain pos from team", "revoke usage on domain feeling from public", "revoke ann from bob", "revoke trigger, truncate on t from ann"]
LEFT = ["reset session authorization", "revoke all on t from ann", "revoke all on u, v from ann, team, eve, public", "revoke team from dora"]

# The type of each table's and view's rows. That it has no array type is in docs/system-tables.md.
ROWS_OF = "c.relnamespace in (select oid from pg_namespace where nspname in ('public', 'app'))"
ROW_TYPES = [
    f"select c.relname, c.relnamespace::regnamespace, c.relkind, c.reltype > 0, c.reltype::regtype, y.typname, y.typrelid::regclass from pg_class c left join pg_type y on y.oid = c.reltype where {ROWS_OF} order by c.relnamespace::regnamespace::text, 1",
    f"select c.relname, y.typname, y.typnamespace::regnamespace, (select rolname from pg_roles r where r.oid = y.typowner) = current_user, y.typlen, y.typbyval, y.typtype, y.typcategory, y.typispreferred, y.typisdefined, y.typdelim, y.typsubscript, y.typelem, y.typinput, y.typoutput, y.typreceive, y.typsend, y.typmodin, y.typmodout, y.typanalyze, y.typalign, y.typstorage, y.typnotnull, y.typbasetype, y.typtypmod, y.typndims, y.typcollation, y.typdefault, y.typacl is null from pg_type y join pg_class c on c.oid = y.typrelid where {ROWS_OF} order by y.typnamespace::regnamespace::text, 1",
    f"select c.relname, format_type(c.reltype, null), format_type(c.reltype, -1), pg_type_is_visible(c.reltype) from pg_class c where {ROWS_OF} and c.reltype <> 0 order by c.relnamespace::regnamespace::text, 1",
    f"select c.relname, d.classid::regclass, d.objsubid, d.refclassid::regclass, d.refobjsubid, d.deptype from pg_depend d join pg_class c on c.oid = d.refobjid and d.refclassid = 'pg_class'::regclass where d.classid = 'pg_type'::regclass and {ROWS_OF} and (select typtype from pg_type where oid = d.objid) = 'c' order by c.relnamespace::regnamespace::text, 1",
    f"select c.relname, a.attname, a.attnum, a.atttypid::regtype from pg_type y join pg_attribute a on a.attrelid = y.typrelid join pg_class c on c.oid = y.typrelid where {ROWS_OF} and a.attnum > 0 and not a.attisdropped order by c.relnamespace::regnamespace::text, 1, 3",
    "select count(*) - count(distinct oid) from pg_type", "select count(*) from pg_class c left join pg_type y on y.oid = c.reltype and y.typrelid = c.oid and y.typname = c.relname and y.typnamespace = c.relnamespace where c.relkind in ('r', 'v', 'c') and y.oid is null",
    "select count(*) from pg_type y left join pg_class c on c.oid = y.typrelid and c.reltype = y.oid where y.typrelid <> 0 and c.oid is null", "select count(*) from pg_class where relkind in ('i', 'S') and reltype <> 0",
]
BY_NAME = ["select to_regtype('t'), to_regtype('u'), to_regtype('v'), to_regtype('app.t'), to_regtype('app.u'), to_regtype('s'), to_regtype('\"Odd one\"')", "select 't'::regtype", "select 'v'::regtype", "select 'app.u'::regtype", "select 's'::regtype"]
TABLES = [
    "create schema app", "create table t (id int primary key, b text)", "create table app.t (x numeric(5, 2), y date)", "create view v as select id, b as other from t", "create table \"Odd one\" (\"A b\" int)", "create sequence s", "create type mood as enum ('sad')", "create domain pos as int check (value > 0)", "create table bare ()", "insert into t values (1, 'x')",
]
ROW_TYPE_CHANGES = [TABLES + part for part in [
    # what's asked of them
    [*ROW_TYPES, *BY_NAME,
    "select c.relname, c.relkind, c.reltype::regtype, y.typtype, y.typrelid = c.oid, y.typcategory, y.typlen from pg_class c join pg_type y on y.oid = c.reltype where c.relnamespace in ('pg_catalog'::regnamespace, 'information_schema'::regnamespace) and c.relname in ('pg_class', 'pg_type', 'pg_attribute', 'pg_tables', 'tables', 'columns') order by 1",
    "select pg_typeof(t), pg_typeof(t)::oid = (select reltype from pg_class where oid = 't'::regclass), t, pg_typeof(t.id) from t", "select pg_typeof(v), v from v", "select pg_typeof(x) from (select t as x from t) y",
    ],
    # one name for two
    ["create type t as enum ('a')", "create domain t as int", "create type v as enum ('a')", "create table mood (a int)", "create table pos (a int)", "create view mood as select 1 as a", "create type s as enum ('a')", "select typname, typtype from pg_type where typname = 's' order by 1",
    ],
    ["drop type t", "drop type v", "drop type if exists t", "drop type app.t cascade", "alter type t rename to z", "alter type bare set schema app", "alter type t owner to current_user", *ROW_TYPES[:2],
    ],
    # other names
    ["alter table t rename to u", *ROW_TYPES[:2], *BY_NAME, "alter table u rename column b to c", "alter table u add d int", ROW_TYPES[4], "alter table u drop column d", ROW_TYPES[4], "alter view v rename to w", "select to_regtype('v'), to_regtype('w')", "create or replace view w as select id, c as other, 1 as more from u", ROW_TYPES[0], ROW_TYPES[4],
    "alter table u rename to mood", "alter type mood rename to u", "alter type mood rename to t", "select to_regtype('t'), to_regtype('u'), to_regtype('mood')", "alter type t rename to mood",
    ],
    # other schemas and owners
    ["alter table t rename to u", "alter table u set schema app", *ROW_TYPES[:3], *BY_NAME, "alter table app.u set schema public", "alter table app.t set schema public", ROW_TYPES[0], "alter table t set schema app",
    "create role ann", "alter table u owner to ann", ROW_TYPES[1], "select has_type_privilege('ann', 'u', 'usage'), has_type_privilege('u', 'usage'), has_type_privilege('ann', 'app.t', 'usage')", "alter table u owner to current_user",
    ],
    # in transactions
    ["alter table t rename to u", "begin", "create table fresh (a int)", "select to_regtype('fresh') is null, count(*) from pg_type where typname = 'fresh'", "@2 select to_regtype('fresh') is null, count(*) from pg_type where typname = 'fresh'", "savepoint x", "alter table fresh rename to other", "select to_regtype('fresh'), to_regtype('other')", "drop table u cascade", ROW_TYPES[0], "rollback to x", "select to_regtype('fresh'), to_regtype('other'), to_regtype('u')", "@2 " + ROW_TYPES[0], "rollback", "select to_regtype('fresh'), to_regtype('other'), to_regtype('u')", ROW_TYPES[0],
    "begin", "create table fresh (a int)", "commit", "@2 select to_regtype('fresh'), pg_typeof(f) from fresh f right join (select 1) x on true", "truncate fresh", "vacuum fresh", "select to_regtype('fresh')", "alter table fresh alter a type int8", ROW_TYPES[4], "drop table fresh", "@2 select to_regtype('fresh')", "create type fresh as enum ('a')", "select typtype from pg_type where typname = 'fresh'", "create table fresh (a int)",
    ],
    ["drop view v", "drop table t, app.t, \"Odd one\", bare", *ROW_TYPES, "select typname from pg_type where typnamespace = 'app'::regnamespace", "drop schema app cascade", "select typname, typtype from pg_type where typnamespace = 'public'::regnamespace and typname !~ '^_' order by 1"],
]]

# What drivers and tools ask as they connect, and functions that give a list.
KNOWN = "('application_name', 'DateStyle', 'IntervalStyle', 'default_transaction_isolation', 'fsync', 'search_path', 'synchronous_commit', 'transaction_read_only', 'bytea_output', 'standard_conforming_strings')"
LISTS = [
    "create table t (id int, a text, b int[], primary key (id, a))", "insert into t values (1, 'x', '{5,null,7}'), (2, 'y', '{{1,2},{3,4}}'), (3, 'z', null), (4, 'w', '{}')",
    "select * from pg_get_keywords() order by word collate \"C\"", "select count(*), count(distinct word) from pg_catalog.pg_get_keywords()", "select k, k.word, (k).catdesc from pg_get_keywords() k where k.word in ('select', 'over')", "select pg_get_keywords() limit 2",
    "select (pg_get_keywords()).* limit 3", "select * from pg_get_keywords() with ordinality where ordinality < 4", "select a, c from pg_get_keywords() as x (a, b, c) where b = 'R' order by a collate \"C\" limit 5", "select * from pg_get_keywords(1)", "select pg_typeof(catcode), pg_typeof(barelabel), pg_typeof(k) from pg_get_keywords() k limit 1",
    "select * from information_schema._pg_expandarray('{a,b,null}'::text[])", "select id, x, n from t, information_schema._pg_expandarray(b) order by id, n", "select id, information_schema._pg_expandarray(b) from t order by id", "select id, (information_schema._pg_expandarray(b)).n from t order by 1, 2",
    "select id, (e).x, (e).n from (select id, information_schema._pg_expandarray(b) as e from t) q order by 1, 3", "select (information_schema._pg_expandarray(b)).* from t where id = 1", "select id, x from t left join lateral information_schema._pg_expandarray(b) e (x, n) on n > 1 order by 1, 2",
    "select (i.keys).n, a.attname from pg_attribute a join (select indrelid, information_schema._pg_expandarray(indkey) as keys from pg_index where indrelid = 't'::regclass) i on a.attnum = (i.keys).x and a.attrelid = i.indrelid order by 1",
    "select pg_typeof(x), pg_typeof(n) from information_schema._pg_expandarray(array[1.5])", "select * from information_schema._pg_expandarray(null)", "select * from information_schema._pg_expandarray(3)", "select nowhere.lower('A')",
    f"select name, category, short_desc, extra_desc, unit, context, vartype, min_val, max_val, enumvals, pending_restart from pg_settings where name in {KNOWN} order by name collate \"C\"",
    # initdb writes DateStyle in a file. We have none.
    f"select name, sourcefile, sourceline from pg_settings where name in {KNOWN} and name <> 'DateStyle' order by name collate \"C\"",
    "set work_mem = '1GB'", "select setting, unit, source from pg_settings where name = 'work_mem'", "begin", "set local work_mem = 100", "select setting, source from pg_settings where name = 'work_mem'", "rollback", "select setting from pg_settings where name = 'work_mem'", "reset work_mem", "select setting, source from pg_show_all_settings() where name = 'work_mem'",
    "begin transaction read only isolation level repeatable read", "select name, setting from pg_settings where name in ('transaction_deferrable', 'transaction_isolation', 'transaction_read_only') order by 1", "commit", "set my.thing = 'x'", "select count(*) from pg_settings where name = 'my.thing' or name in ('role', 'session_authorization', 'is_superuser')",
    "select set_config('bytea_output', 'hex', false) from pg_show_all_settings() where name = 'bytea_output'", "set client_encoding = '''utf-8'''", "show client_encoding", "set client_encoding = ' U-t_F.8 '", "set client_encoding = 'Unicode'", "show client_encoding", "set client_encoding = 'utf9'",
    "select c.castsource::regtype, c.casttarget::regtype, c.castcontext, c.castmethod, p.proname, pg_get_function_identity_arguments(p.oid) from pg_cast c left join pg_proc p on p.oid = c.castfunc where castsource in (23, 25, 1700) and casttarget in (16, 20, 23, 25, 701, 1700, 1042, 1043, 2205) order by c.oid",
    "select collname, pg_collation_is_visible(oid) from pg_collation where collname in ('default', 'C', 'POSIX', 'de-x-icu') order by 1", "select pg_get_function_result('enum_in'::regproc), pg_get_function_result('array_in'::regproc), pg_get_function_result(1)", "select proname, pg_get_function_result(oid), pg_get_function_arguments(oid) from pg_proc where oid in (select typinput from pg_type where typname in ('bool', 'record', '_int4', 'anyenum', 'cstring', 'any')) order by 1", "select typname, typcategory, typlen, oid::regtype, format_type(oid, null), typarray from pg_type where typtype = 'p' and typname in ('any', 'anyarray', 'anyenum', 'cstring', '_cstring', 'index_am_handler', 'table_am_handler') order by 1", "select 'anyarray'::regtype, '\"any\"'::regtype, 'cstring[]'::regtype::oid, 2276::regtype", "select pg_collation_is_visible(0), pg_collation_is_visible(null), pg_get_function_arguments(0), pg_get_function_identity_arguments('array_in'::regproc)",
    "select schemaname, relname, heap_blks_hit is null, idx_blks_hit is null from pg_statio_user_tables", "select relname, indexrelname from pg_statio_user_indexes", "select count(*) from pg_seclabels", "select pg_stat_get_numscans(0)",
    "select c.tableoid::regclass, d.tableoid::regclass, c.relname from pg_class c left join pg_description d on d.objoid = c.oid where c.relname in ('t', 't_pkey') order by 3", "select tableoid::regclass, tableoid = 't'::regclass, id from t order by id",
    "select a.id, b.tableoid::regclass from t a left join t b on b.id = a.id + 2 order by 1", "select a.tableoid, count(*) > 1 from t a full join t b on b.id = a.id + 2 where a.id is null group by 1", "select tableoid from t a, t b", "select tableoid::regclass, count(*) from t group by tableoid",
    "select (select t.tableoid from pg_class limit 1) = 't'::regclass, id from t order by id", "select x.tableoid from (select 1 as id) x", "select 1 from pg_constraint c join pg_depend d on d.classid = c.tableoid and d.objid = c.oid where false",
]

# What someone without any rights may ask. Stock hides 26 settings from them, and we have none of those.
NOBODY = [
    LISTS[:2] + ["create role ann", "create view v as select id from t", "comment on table t is 'about t'", "alter table t alter a set default 'secret'", "set role ann"] + LISTS[2:] + [
        "show search_path", "select count(*) from pg_settings where name in ('config_file', 'data_directory', 'hba_file', 'shared_preload_libraries')", "select current_setting('work_mem')",
        "set work_mem = '1MB'", "set fsync = off", "select set_config('fsync', 'off', false)", "select castsource::regtype from pg_cast where casttarget = 20 and castsource in (21, 23, 1700) order by 1", "select tableoid::regclass, count(*) from pg_class where relname = 't' group by 1", "select tableoid::regclass from pg_settings limit 1",
        "select count(*) from pg_statio_all_tables where relname = 't'", "select count(*) from pg_seclabels", "select obj_description('t'::regclass)", "select pg_get_expr(adbin, adrelid) from pg_attrdef where adrelid = 't'::regclass",
        "select rolname, rolpassword from pg_roles where rolname = 'ann'", "select rolpassword from pg_authid", "select passwd from pg_shadow", "select usename, passwd from pg_user where usename = 'ann'"],
    ["create role ann", "create table t (id int primary key, a int)", "create table u (id int primary key, a int)", "insert into t values (1, 1), (2, 2)", "insert into u values (1, 1), (3, 3)",
     "create view seen as select tableoid::regclass as home, id from t", "create view own with (security_invoker) as select tableoid::regclass as home, id from t", "grant select on u, seen, own to ann", "grant select (id, a), insert (id, a), update (a) on t to ann", "grant delete on t to ann", "set role ann"] + (ROWS_HOME := [
        "select id from t order by id", "select tableoid > 0 from t", "select t.tableoid::regclass, id from t", "select id from t where tableoid = 't'::regclass order by 1", "select id from t order by tableoid, id", "select count(*) from t group by tableoid", "select count(*) from t having min(tableoid) > 0",
        "select u.id, t.id from u join t using (id)", "select u.tableoid::regclass, t.id from u join t using (id)", "select u.id, t.tableoid::regclass from u join t using (id)", "select u.id from u left join t on t.id = u.id and t.tableoid = 5 order by 1", "select u.id, t.tableoid is null from u left join t using (id) order by 1", "select id from u where exists (select from t where t.tableoid <> u.tableoid) order by 1",
        "select id from u where tableoid = (select tableoid from t limit 1)", "select id, (select t.tableoid::regclass from t where t.id = u.id) from u order by 1", "with w as (select tableoid from t) select 1 from u, w", "with w as (select tableoid from t) select count(*) from w", "select home, id from seen order by id", "select home, id from own order by id", "select id from own order by id", "select tableoid from seen",
        "begin", "insert into t values (7, 7) returning id", "rollback", "begin", "insert into t values (7, 7) returning tableoid::regclass", "rollback", "begin", "insert into t values (1, 7) on conflict (id) do update set a = excluded.a where t.tableoid is not null", "rollback", "begin", "update t set a = 5 where id = 1", "rollback", "begin", "update t set a = 5 where tableoid is not null", "rollback", "begin", "update t set a = 5 returning tableoid::regclass", "rollback",
        "begin", "delete from t where id = 1 returning id", "rollback", "begin", "delete from t where tableoid is null", "rollback", "begin", "delete from t using u where u.id = t.id and u.tableoid is not null", "rollback", "begin", "merge into t using u on t.id = u.id when matched and t.tableoid is not null then delete", "rollback", "begin", "merge into t using u on t.id = u.id when matched then update set a = 9 returning t.tableoid::regclass", "rollback",
        "prepare p as select tableoid::regclass from t limit 1", "execute p", "select x.tableoid from (select * from t) x", "select tableoid::regclass from (t join u using (id))", "select id from t where id in (select id from u where tableoid is null)"])
     + ["reset role", "grant select on t to ann", "set role ann"] + ROWS_HOME[:-3] + ["execute p"] + ROWS_HOME[-2:]
     + ["reset role", "revoke select on t from ann", "alter table u enable row level security", "create policy one on u using (tableoid = 'u'::regclass and id < 3)", "create policy two on u for insert with check (tableoid is not null)", "set role ann", "select id from u", "select id, tableoid::regclass from u",
        "reset role", "drop policy one on u", "create policy one on u using (exists (select from t where t.tableoid is not null and t.id = u.id))", "set role ann", "select id from u", "reset role", "grant select on t to ann", "set role ann", "select id from u"],
]

# Who is connected differs, but not what the views are like. Several joins are what Laravel and pgAdmin ask.
SESSIONS = {
    "pg_stat_activity": "datid datname pid leader_pid usesysid usename application_name client_addr client_hostname client_port backend_start xact_start query_start state_change wait_event_type wait_event state backend_xid backend_xmin query_id query backend_type",
    "pg_stat_gssapi": "pid gss_authenticated principal encrypted credentials_delegated",
    "pg_stat_ssl": "pid ssl version cipher bits client_dn client_serial issuer_dn",
}
WHO = [f"select {', '.join(f'pg_typeof(x.{c})' for c in columns.split())} from (select 1) o left join {view} x on false" for view, columns in SESSIONS.items()] + [
    f"select {columns.replace(' ', ', ')} from {view} where false" for view, columns in SESSIONS.items()] + [
    "select count(*) from pg_stat_activity a join pg_stat_ssl s using (pid) join pg_stat_gssapi g using (pid) where a.pid is null", "select pid from pg_stat_activity where nope", "update pg_stat_activity set pid = 1", "select count(*) > 0 from pg_stat_activity where datname = 'other'",
    "create view who as select usename, state from pg_stat_activity where application_name = 'nobody is called this'", "select * from who", "drop view who"]

CHOSEN = [
    LISTS, WHO,
    *ROW_TYPE_CHANGES,
    SETTINGS, SIZES, ACCESS, *NOBODY,
    OWNED + SEES + EVERYONE + GIVEN + SEES + EVERYONE + TAKEN + EVERYONE + LEFT + EVERYONE,
    MADE + QUESTIONS,
    MADE + [TYPED] + LINKED + SEEN + VIEWS,
    MADE[:6] + CHANGES,
    # a view means its own tables, whatever else has their names
    ["create schema app", "create table app.pg_class (oid int, relname text)", "create table app.pg_tables (x int)", "set search_path to app, pg_catalog", "select count(*) from pg_catalog.pg_tables where schemaname = 'app'", "select count(*) from pg_tables", "with pg_class as (select 1 as x) select count(*) from pg_catalog.pg_tables where schemaname = 'app'"],
    # each transaction sees its own tables, and others only once it's committed
    ["create table a (x int)", LOOK, "begin", "create table b (y int primary key)", LOOK, "@2 " + LOOK, "drop table a", LOOK, "@2 " + LOOK, "rollback", LOOK, "begin", "create index ax on a (x)", "commit", "@2 " + LOOK, "begin isolation level repeatable read", LOOK, "@2 create table c (z int)", LOOK, "select attname from pg_attribute where attrelid = 'a'::regclass and attnum > 0", "commit", LOOK, "drop table a, c", LOOK],
]
