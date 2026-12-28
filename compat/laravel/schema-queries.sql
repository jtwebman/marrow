-- What the tools of laravel ask about the tables, with the answers of stock Postgres 19 for the blog app.
-- Written by: scripts/compat.sh --schema laravel

-- ======== artisan migrate, the first

-- ---- query 1, prepared
select exists (select 1 from pg_class c, pg_namespace n where n.nspname = current_schema() and c.relname = 'migrations' and c.relkind in ('r', 'p') and n.oid = c.relnamespace);
-- SELECT 1: exists
--   f
-- again: 1, 1

-- ======== artisan migrate, one more
-- again: 1, 1

-- ======== artisan migrate, nothing to do
-- again: 1, 1

-- ======== artisan migrate:status
-- again: 1

-- ======== artisan db:show

-- ---- query 2, prepared
select count(*) as "Value" from pg_stat_activity;
-- SELECT 1: Value
--   8

-- ---- query 3, prepared
select c.relname as name, n.nspname as schema, pg_total_relation_size(c.oid) as size, obj_description(c.oid, 'pg_class') as comment from pg_class c, pg_namespace n where c.relkind in ('r', 'p') and n.oid = c.relnamespace and not exists (select 1 from pg_depend d where d.objid = c.oid and d.deptype = 'e') and n.nspname <> 'information_schema' and n.nspname not like 'pg\_%' order by n.nspname, c.relname;
-- SELECT 8: name | schema | size | comment
--   comments | public | 16384 | null
--   migrations | public | 24576 | null
--   post_tags | public | 8192 | null
--   posts | public | 24576 | null
--   samples | public | 16384 | null
--   tags | public | 24576 | null
--   tickets | public | 16384 | null
--   users | public | 32768 | null

-- ---- query 4, prepared
select viewname as name, schemaname as schema, definition from pg_views where not exists (select 1 from pg_depend d where d.objid = format('%I.%I', schemaname, viewname)::regclass and d.deptype = 'e') and schemaname <> 'information_schema' and schemaname not like 'pg\_%' order by schemaname, viewname;
-- SELECT 0: name | schema | definition

-- ---- query 5, prepared
select t.typname as name, n.nspname as schema, t.typtype as type, t.typcategory as category, ((t.typinput = 'array_in'::regproc and t.typoutput = 'array_out'::regproc) or t.typtype = 'm') as implicit from pg_type t join pg_namespace n on n.oid = t.typnamespace left join pg_class c on c.oid = t.typrelid left join pg_type el on el.oid = t.typelem left join pg_class ce on ce.oid = el.typrelid where ((t.typrelid = 0 and (ce.relkind = 'c' or ce.relkind is null)) or c.relkind = 'c') and not exists (select 1 from pg_depend d where d.objid in (t.oid, t.typelem) and d.deptype = 'e') and n.nspname <> 'information_schema' and n.nspname not like 'pg\_%';
-- SELECT 0: name | schema | type | category | implicit

-- ======== artisan db:table
-- again: 3

-- ---- query 6, prepared
select a.attname as name, t.typname as type_name, format_type(a.atttypid, a.atttypmod) as type, (select tc.collcollate from pg_catalog.pg_collation tc where tc.oid = a.attcollation) as collation, not a.attnotnull as nullable, (select pg_get_expr(adbin, adrelid) from pg_attrdef where c.oid = pg_attrdef.adrelid and pg_attrdef.adnum = a.attnum) as default, a.attgenerated as generated, col_description(c.oid, a.attnum) as comment from pg_attribute a, pg_class c, pg_type t, pg_namespace n where c.relname = 'posts' and n.nspname = 'public' and a.attnum > 0 and a.attrelid = c.oid and a.atttypid = t.oid and n.oid = c.relnamespace order by a.attnum;
-- SELECT 8: name | type_name | type | collation | nullable | default | generated | comment
--   id | int8 | bigint | null | f | nextval('posts_id_seq'::regclass) |  | null
--   user_id | int8 | bigint | null | f | null |  | null
--   title | text | text | null | f | null |  | null
--   body | text | text | null | f | ''::text |  | null
--   views | int4 | integer | null | f | 0 |  | null
--   published | bool | boolean | null | f | false |  | null
--   created_at | timestamptz | timestamp(0) with time zone | null | t | null |  | null
--   updated_at | timestamptz | timestamp(0) with time zone | null | t | null |  | null

-- ---- query 7, prepared
select ic.relname as name, string_agg(a.attname, ',' order by indseq.ord) as columns, am.amname as "type", i.indisunique as "unique", i.indisprimary as "primary" from pg_index i join pg_class tc on tc.oid = i.indrelid join pg_namespace tn on tn.oid = tc.relnamespace join pg_class ic on ic.oid = i.indexrelid join pg_am am on am.oid = ic.relam join lateral unnest(i.indkey) with ordinality as indseq(num, ord) on true left join pg_attribute a on a.attrelid = i.indrelid and a.attnum = indseq.num where tc.relname = 'posts' and tn.nspname = 'public' group by ic.relname, am.amname, i.indisunique, i.indisprimary;
-- SELECT 2: name | columns | type | unique | primary
--   posts_pkey | id | btree | t | t
--   posts_user_id_index | user_id | btree | f | f

-- ---- query 8, prepared
select c.conname as name, string_agg(la.attname, ',' order by conseq.ord) as columns, fn.nspname as foreign_schema, fc.relname as foreign_table, string_agg(fa.attname, ',' order by conseq.ord) as foreign_columns, c.confupdtype as on_update, c.confdeltype as on_delete from pg_constraint c join pg_class tc on c.conrelid = tc.oid join pg_namespace tn on tn.oid = tc.relnamespace join pg_class fc on c.confrelid = fc.oid join pg_namespace fn on fn.oid = fc.relnamespace join lateral unnest(c.conkey) with ordinality as conseq(num, ord) on true join pg_attribute la on la.attrelid = c.conrelid and la.attnum = conseq.num join pg_attribute fa on fa.attrelid = c.confrelid and fa.attnum = c.confkey[conseq.ord] where c.contype = 'f' and tc.relname = 'posts' and tn.nspname = 'public' group by c.conname, fn.nspname, fc.relname, c.confupdtype, c.confdeltype;
-- SELECT 1: name | columns | foreign_schema | foreign_table | foreign_columns | on_update | on_delete
--   posts_user_id_foreign | user_id | public | users | id | a | c

-- ======== Schema::hasTable

-- ---- query 9: query 1 with 'users' for 'migrations'
-- SELECT 1: exists
--   t

-- ---- query 10: query 1 with 'nope' for 'migrations'
-- SELECT 1: exists
--   f

-- ======== Schema::hasColumn

-- ---- query 11, prepared
select a.attname as name, t.typname as type_name, format_type(a.atttypid, a.atttypmod) as type, (select tc.collcollate from pg_catalog.pg_collation tc where tc.oid = a.attcollation) as collation, not a.attnotnull as nullable, (select pg_get_expr(adbin, adrelid) from pg_attrdef where c.oid = pg_attrdef.adrelid and pg_attrdef.adnum = a.attnum) as default, a.attgenerated as generated, col_description(c.oid, a.attnum) as comment from pg_attribute a, pg_class c, pg_type t, pg_namespace n where c.relname = 'users' and n.nspname = current_schema() and a.attnum > 0 and a.attrelid = c.oid and a.atttypid = t.oid and n.oid = c.relnamespace order by a.attnum;
-- SELECT 7: name | type_name | type | collation | nullable | default | generated | comment
--   id | int8 | bigint | null | f | nextval('users_id_seq'::regclass) |  | null
--   email | varchar | character varying(200) | null | f | null |  | null
--   name | text | text | null | f | null |  | null
--   score | int4 | integer | null | f | 0 |  | null
--   created_at | timestamptz | timestamp(0) with time zone | null | t | null |  | null
--   updated_at | timestamptz | timestamp(0) with time zone | null | t | null |  | null
--   bio | text | text | null | t | null |  | null

-- ======== Schema::getTables
-- again: 3

-- ======== Schema::getTableListing
-- again: 3

-- ======== Schema::getViews
-- again: 4

-- ======== Schema::getColumns

-- ---- query 12: query 11 with 'posts' for 'users'
-- SELECT 8: name | type_name | type | collation | nullable | default | generated | comment
--   id | int8 | bigint | null | f | nextval('posts_id_seq'::regclass) |  | null
--   user_id | int8 | bigint | null | f | null |  | null
--   title | text | text | null | f | null |  | null
--   body | text | text | null | f | ''::text |  | null
--   views | int4 | integer | null | f | 0 |  | null
--   published | bool | boolean | null | f | false |  | null
--   created_at | timestamptz | timestamp(0) with time zone | null | t | null |  | null
--   updated_at | timestamptz | timestamp(0) with time zone | null | t | null |  | null

-- ======== Schema::getIndexes

-- ---- query 13, prepared
select ic.relname as name, string_agg(a.attname, ',' order by indseq.ord) as columns, am.amname as "type", i.indisunique as "unique", i.indisprimary as "primary" from pg_index i join pg_class tc on tc.oid = i.indrelid join pg_namespace tn on tn.oid = tc.relnamespace join pg_class ic on ic.oid = i.indexrelid join pg_am am on am.oid = ic.relam join lateral unnest(i.indkey) with ordinality as indseq(num, ord) on true left join pg_attribute a on a.attrelid = i.indrelid and a.attnum = indseq.num where tc.relname = 'posts' and tn.nspname = current_schema() group by ic.relname, am.amname, i.indisunique, i.indisprimary;
-- SELECT 2: name | columns | type | unique | primary
--   posts_pkey | id | btree | t | t
--   posts_user_id_index | user_id | btree | f | f

-- ======== Schema::getForeignKeys

-- ---- query 14, prepared
select c.conname as name, string_agg(la.attname, ',' order by conseq.ord) as columns, fn.nspname as foreign_schema, fc.relname as foreign_table, string_agg(fa.attname, ',' order by conseq.ord) as foreign_columns, c.confupdtype as on_update, c.confdeltype as on_delete from pg_constraint c join pg_class tc on c.conrelid = tc.oid join pg_namespace tn on tn.oid = tc.relnamespace join pg_class fc on c.confrelid = fc.oid join pg_namespace fn on fn.oid = fc.relnamespace join lateral unnest(c.conkey) with ordinality as conseq(num, ord) on true join pg_attribute la on la.attrelid = c.conrelid and la.attnum = conseq.num join pg_attribute fa on fa.attrelid = c.confrelid and fa.attnum = c.confkey[conseq.ord] where c.contype = 'f' and tc.relname = 'posts' and tn.nspname = current_schema() group by c.conname, fn.nspname, fc.relname, c.confupdtype, c.confdeltype;
-- SELECT 1: name | columns | foreign_schema | foreign_table | foreign_columns | on_update | on_delete
--   posts_user_id_foreign | user_id | public | users | id | a | c

-- ======== Schema::getTypes
-- again: 5

-- ======== Schema::getSchemas

-- ---- query 15, prepared
select nspname as name, nspname = current_schema() as "default" from pg_namespace where nspname <> 'information_schema' and nspname not like 'pg\_%' order by nspname;
-- SELECT 1: name | default
--   public | t

-- ======== artisan migrate:fresh
-- again: 1

-- ---- query 16, prepared
select c.relname as name, n.nspname as schema, pg_total_relation_size(c.oid) as size, obj_description(c.oid, 'pg_class') as comment from pg_class c, pg_namespace n where c.relkind in ('r', 'p') and n.oid = c.relnamespace and not exists (select 1 from pg_depend d where d.objid = c.oid and d.deptype = 'e') and n.nspname in ('public') order by n.nspname, c.relname;
-- SELECT 8: name | schema | size | comment
--   comments | public | 16384 | null
--   migrations | public | 24576 | null
--   post_tags | public | 8192 | null
--   posts | public | 24576 | null
--   samples | public | 16384 | null
--   tags | public | 24576 | null
--   tickets | public | 16384 | null
--   users | public | 24576 | null
-- again: 1, 1, 1

-- ======== artisan migrate:refresh
-- again: 1, 1, 1

-- ======== artisan db:wipe

-- ---- query 17, prepared
select viewname as name, schemaname as schema, definition from pg_views where not exists (select 1 from pg_depend d where d.objid = format('%I.%I', schemaname, viewname)::regclass and d.deptype = 'e') and schemaname in ('public') order by schemaname, viewname;
-- SELECT 0: name | schema | definition
-- again: 16

-- ---- query 18, prepared
select t.typname as name, n.nspname as schema, t.typtype as type, t.typcategory as category, ((t.typinput = 'array_in'::regproc and t.typoutput = 'array_out'::regproc) or t.typtype = 'm') as implicit from pg_type t join pg_namespace n on n.oid = t.typnamespace left join pg_class c on c.oid = t.typrelid left join pg_type el on el.oid = t.typelem left join pg_class ce on ce.oid = el.typrelid where ((t.typrelid = 0 and (ce.relkind = 'c' or ce.relkind is null)) or c.relkind = 'c') and not exists (select 1 from pg_depend d where d.objid in (t.oid, t.typelem) and d.deptype = 'e') and n.nspname in ('public');
-- SELECT 0: name | schema | type | category | implicit
