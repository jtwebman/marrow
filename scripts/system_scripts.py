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
    "select exists (select from pg_class where relname = 'plain' and relkind = 'r')", "with k as (select oid, relname from pg_class where relnamespace = 'app'::regnamespace) select relname, conname from k left join pg_constraint on conrelid = k.oid order by 1, 2",
]
# Not deletes and such: stock lets its superuser do that, and is broken afterwards.
CHANGES = ["drop table pg_class", "create index on pg_class (relname)", "truncate pg_class", "select nope from pg_class", "select * from pg_catalog.nope", "select relname from public.pg_class"]
LOOK = f"select relname, relkind from pg_class where {OWN} order by 1, 2"

CHOSEN = [
    MADE + QUESTIONS,
    MADE[:6] + CHANGES,
    # each transaction sees its own tables, and others only once it's committed
    ["create table a (x int)", LOOK, "begin", "create table b (y int primary key)", LOOK, "@2 " + LOOK, "drop table a", LOOK, "@2 " + LOOK, "rollback", LOOK, "begin", "create index ax on a (x)", "commit", "@2 " + LOOK, "begin isolation level repeatable read", LOOK, "@2 create table c (z int)", LOOK, "select attname from pg_attribute where attrelid = 'a'::regclass and attnum > 0", "commit", LOOK, "drop table a, c", LOOK],
]
