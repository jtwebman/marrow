-- What the tools of kysely ask about the tables, with the answers of stock Postgres 19 for the blog app.
-- Written by: scripts/compat.sh --schema kysely

-- ======== migrate up to the first

-- ---- query 1, prepared
select "a"."attname" as "column", "a"."attnotnull" as "not_null", "a"."atthasdef" as "has_default", "c"."relname" as "table", "c"."relkind" as "table_type", "ns"."nspname" as "schema", "typ"."typname" as "type", "dtns"."nspname" as "type_schema", col_description(a.attrelid, a.attnum) as "column_description", pg_get_serial_sequence(quote_ident(ns.nspname) || '.' || quote_ident(c.relname), a.attname) as "auto_incrementing" from "pg_catalog"."pg_attribute" as "a" inner join "pg_catalog"."pg_class" as "c" on "a"."attrelid" = "c"."oid" inner join "pg_catalog"."pg_namespace" as "ns" on "c"."relnamespace" = "ns"."oid" inner join "pg_catalog"."pg_type" as "typ" on "a"."atttypid" = "typ"."oid" inner join "pg_catalog"."pg_namespace" as "dtns" on "typ"."typnamespace" = "dtns"."oid" where "c"."relkind" in ($1, $2, $3, $4) and "ns"."nspname" !~ $5 and "ns"."nspname" != $6 and "ns"."nspname" != $7 and has_schema_privilege(ns.nspname, 'USAGE') and "a"."attnum" >= $8 and "a"."attisdropped" != $9 order by "ns"."nspname", "c"."relname", "a"."attnum";
-- with ["r", "v", "p", "f", "^pg_", "information_schema", "crdb_internal", "0", "true"]
-- SELECT 0: column | not_null | has_default | table | table_type | schema | type | type_schema | column_description | auto_incrementing
-- again: 1

-- ---- query 2, simple
with set_timeout as (
      select set_config('lock_timeout', '3600000', true) as config_val
    )
    select pg_advisory_lock(3853314791062309107)
    from set_timeout;
-- SELECT 1: pg_advisory_lock
--   

-- ---- query 3, simple
select pg_advisory_unlock(3853314791062309107);
-- SELECT 1: pg_advisory_unlock
--   t

-- ======== migrate to the latest
-- again: 1, 1, 2, 3

-- ======== migrate again with nothing to do
-- again: 1, 1, 2, 3

-- ======== list the migrations
-- again: 1

-- ======== introspection.getSchemas

-- ---- query 4, simple
select "nspname" from "pg_catalog"."pg_namespace";
-- SELECT 4: nspname
--   pg_toast
--   pg_catalog
--   public
--   information_schema

-- ======== introspection.getTables

-- ---- query 5, prepared
select "a"."attname" as "column", "a"."attnotnull" as "not_null", "a"."atthasdef" as "has_default", "c"."relname" as "table", "c"."relkind" as "table_type", "ns"."nspname" as "schema", "typ"."typname" as "type", "dtns"."nspname" as "type_schema", col_description(a.attrelid, a.attnum) as "column_description", pg_get_serial_sequence(quote_ident(ns.nspname) || '.' || quote_ident(c.relname), a.attname) as "auto_incrementing" from "pg_catalog"."pg_attribute" as "a" inner join "pg_catalog"."pg_class" as "c" on "a"."attrelid" = "c"."oid" inner join "pg_catalog"."pg_namespace" as "ns" on "c"."relnamespace" = "ns"."oid" inner join "pg_catalog"."pg_type" as "typ" on "a"."atttypid" = "typ"."oid" inner join "pg_catalog"."pg_namespace" as "dtns" on "typ"."typnamespace" = "dtns"."oid" where "c"."relkind" in ($1, $2, $3, $4) and "ns"."nspname" !~ $5 and "ns"."nspname" != $6 and "ns"."nspname" != $7 and has_schema_privilege(ns.nspname, 'USAGE') and "a"."attnum" >= $8 and "a"."attisdropped" != $9 and "c"."relname" != $10 and "c"."relname" != $11 order by "ns"."nspname", "c"."relname", "a"."attnum";
-- with ["r", "v", "p", "f", "^pg_", "information_schema", "crdb_internal", "0", "true", "kysely_migration", "kysely_migration_lock"]
-- SELECT 37: column | not_null | has_default | table | table_type | schema | type | type_schema | column_description | auto_incrementing
--   id | t | f | comments | r | public | int4 | pg_catalog | null | public.comments_id_seq
--   post_id | t | f | comments | r | public | int4 | pg_catalog | null | null
--   user_id | t | f | comments | r | public | int4 | pg_catalog | null | null
--   body | t | f | comments | r | public | text | pg_catalog | null | null
--   created_at | t | t | comments | r | public | timestamptz | pg_catalog | null | null
--   post_id | t | f | post_tags | r | public | int4 | pg_catalog | null | null
--   tag_id | t | f | post_tags | r | public | int4 | pg_catalog | null | null
--   id | t | f | posts | r | public | int4 | pg_catalog | null | public.posts_id_seq
--   user_id | t | f | posts | r | public | int4 | pg_catalog | null | null
--   title | t | f | posts | r | public | text | pg_catalog | null | null
--   body | t | t | posts | r | public | text | pg_catalog | null | null
--   views | t | t | posts | r | public | int4 | pg_catalog | null | null
--   published | t | t | posts | r | public | bool | pg_catalog | null | null
--   created_at | t | t | posts | r | public | timestamptz | pg_catalog | null | null
--   id | t | f | samples | r | public | int4 | pg_catalog | null | null
--   token | f | f | samples | r | public | uuid | pg_catalog | null | null
--   day | f | f | samples | r | public | date | pg_catalog | null | null
--   at | f | f | samples | r | public | timestamptz | pg_catalog | null | null
--   wall | f | f | samples | r | public | timestamp | pg_catalog | null | null
--   price | f | f | samples | r | public | numeric | pg_catalog | null | null
--   ratio | f | f | samples | r | public | float8 | pg_catalog | null | null
--   big | f | f | samples | r | public | int8 | pg_catalog | null | null
--   flag | f | f | samples | r | public | bool | pg_catalog | null | null
--   doc | f | f | samples | r | public | jsonb | pg_catalog | null | null
--   words | f | f | samples | r | public | _text | pg_catalog | null | null
--   and 12 more

-- ======== migrate down
-- again: 1, 1, 2, 3
