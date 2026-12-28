# What the tools ask about tables

What drizzle-kit 0.31.11, Prisma 7.10.1, Laravel 13.49.0 and Kysely 0.29.10 need from the system tables. The whole queries, with stock's answers for the blog app, are in `*/schema-queries.sql`; query numbers below are from there. `scripts/compat.sh --schema NAME` writes them again.

## In the order of what it would make work

1. **Ordinary migrations hardly ask anything.**
   - `drizzle-kit migrate`: nothing. It needs `CREATE SCHEMA IF NOT EXISTS`, `serial` and the migration's own SQL.
   - `artisan migrate`, `Schema::hasTable` (Laravel 1): `EXISTS (SELECT ..)` as an output, `pg_class` and `pg_namespace`, `current_schema()`.
   - `prisma migrate deploy` and `status` (Prisma 1 to 4): `version()`, `current_setting('server_version_num')::integer`, `EXISTS (SELECT ..)`, `pg_class` joined with `pg_namespace`, `nspname = ANY ($1)` where `$1` is a `name[]` sent as binary, `pg_advisory_lock`.
   - Kysely's `Migrator` (Kysely 1 to 3): one join of five tables with `col_description`, `pg_get_serial_sequence`, `quote_ident`, `has_schema_privilege`, `!~`; `WITH`, `set_config`, `pg_advisory_lock` and `pg_advisory_unlock`. It asks before every migration, also when there's nothing to do.
2. **Laravel's `Schema::getTables`, `getColumns`, `getIndexes`, `getForeignKeys`, `hasColumn`, `migrate:fresh`, `db:show`** (Laravel 2 to 18): subqueries, `GROUP BY` with `string_agg(.. ORDER BY ..)`, `JOIN LATERAL unnest(..) WITH ORDINALITY`.
3. **`drizzle-kit push` and `pull`** (Drizzle 1 to 49). An empty database needs only 1 to 6. With tables also `information_schema`, `DISTINCT ON`, `CROSS JOIN LATERAL`, `GROUP BY` on names of outputs, `int2vector` subscripts, and views such as `pg_stat_user_indexes`.
4. **`prisma db push`, `db pull` and `migrate dev`** (Prisma 5 to 16): subqueries in `FROM`, `WITH`, `unnest` and `generate_subscripts` as outputs. `migrate dev` also makes a second database and drops it: `CREATE DATABASE`, `DROP DATABASE IF EXISTS .. WITH (FORCE)`. A file is one database in Marrow, so that needs a decision. Prisma can be given a `shadowDatabaseUrl` instead, which could be a second server.

## Tables and columns

d is Drizzle, k Kysely, l Laravel, p Prisma.

| Table | Columns |
|---|---|
| `pg_class` | `oid` dklp, `relname` dklp, `relnamespace` dklp, `relkind` dklp, `relam` dlp, `reloptions` dp, `relrowsecurity` dp, `relhassubclass` p, `relispartition` p, `reltype` p |
| `pg_namespace` | `oid` dklp, `nspname` dklp, `nspowner` d |
| `pg_attribute` | `attrelid` dklp, `attname` dklp, `attnum` dklp, `atttypid` dklp, `atttypmod` dlp, `attnotnull` dkl, `attisdropped` dk, `atthasdef` k, `attndims` d, `attcollation` l, `attgenerated` l |
| `pg_attrdef` | `adrelid` dlp, `adnum` dlp, `adbin` dlp |
| `pg_type` | `oid` dklp, `typname` dklp, `typnamespace` dklp, `typtype` lp, `typinput` lp, `typoutput` l, `typcategory` l, `typrelid` l, `typelem` l |
| `pg_index` | `indrelid` dlp, `indexrelid` dlp, `indkey` dlp, `indisunique` dlp, `indisprimary` lp, `indclass` dp, `indoption` dp, `indpred` dp, `indexprs` d, `indisexclusion` p |
| `pg_constraint` | `oid` dp, `conname` dlp, `contype` dlp, `conrelid` dlp, `conkey` dlp, `confrelid` dlp, `confkey` dlp, `confupdtype` dlp, `confdeltype` dlp, `conindid` dp, `connamespace` d, `condeferrable` p, `condeferred` p |
| `pg_am` | `oid` dlp, `amname` dlp |
| `pg_opclass` | `oid` dp, `opcname` dp, `opcdefault` p |
| `pg_enum` | `enumtypid` dp, `enumlabel` dp, `enumsortorder` dp |
| `pg_collation` | `oid` l, `collcollate` l |
| `pg_depend` | `objid` l, `deptype` l (to leave out what belongs to extensions, so it may be empty) |
| `pg_views` | `schemaname` lp, `viewname` lp, `definition` lp |
| `pg_sequences` | `schemaname`, `sequencename`, `start_value`, `min_value`, `max_value`, `increment_by`, `cycle`, `cache_size`, all d |
| `pg_proc`, `pg_language` | `oid`, `proname`, `pronamespace`, `prolang`, `prosrc`; `oid`, `lanname`, all p (only functions in the app's schema: none) |
| `pg_extension` | `extname`, `extversion`, `extrelocatable`, `extnamespace`, all p |
| `pg_user`, `pg_roles`, `pg_policies` | `usesysid`; `rolname`, `rolinherit`, `rolcreatedb`, `rolcreaterole`; `schemaname`, `tablename`, `policyname`, `permissive`, `roles`, `cmd`, `qual`, `with_check`, all d |
| `pg_stat_user_indexes` | `indexrelid`, `indexrelname`, `relname`, `schemaname`, all d |
| `pg_stat_activity` | only `count(*)`, l |
| `information_schema.columns` | `table_schema` dp, `table_name` dp, `column_name` dp, `data_type` dp, `udt_name` dp, `is_identity` dp, `is_nullable` p, `ordinal_position` p, `udt_schema` p, `character_maximum_length` p, `numeric_precision` p, `numeric_precision_radix` p, `numeric_scale` p, `datetime_precision` p, `column_default` d, `is_generated` d, `generation_expression` d, and `identity_generation`, `identity_start`, `identity_increment`, `identity_maximum`, `identity_minimum`, `identity_cycle` d |
| `information_schema.table_constraints` | `table_name`, `constraint_name`, `constraint_type`, `constraint_schema`, all d |
| `information_schema.constraint_column_usage` | `constraint_schema`, `constraint_name`, `column_name`, all d |
| `information_schema.sequences` | `sequence_schema`, `sequence_name`, `start_value`, `minimum_value`, `maximum_value`, `increment`, `cycle_option`, all p |

## Functions

- **About tables:** `format_type` dlp, `pg_get_expr` dlp, `pg_get_constraintdef` dp, `pg_get_indexdef(oid, column, pretty)` d, `pg_get_serial_sequence` dk, `col_description` klp, `obj_description(oid, name)` lp, `has_schema_privilege(name, text)` k, `pg_total_relation_size` l, `pg_get_functiondef` p (never reached without functions).
- **Others** (we have `version()`, `current_setting` and `current_schema()`): `version()` p, `current_setting` p, `current_schema()` l, `set_config` k, `quote_ident` k, `format('%I.%I')` l, `pg_advisory_lock` kp, `pg_advisory_unlock` k, `string_agg(.. ORDER BY ..)` l, `unnest` dlp, `generate_subscripts` dp.

## Casts and SQL

- **Casts:** oid to `regclass` and on to `text` d, text to `regclass` dl, `regtype` d, `'{int,int8,int2}'::regtype[]` d, `$1::regnamespace` d, `typinput::regproc::text` p, `'array_in'::regproc` l.
- **Subqueries:** `EXISTS` dlp, one value in an output or a condition dl, nested and correlated d, in `FROM` p, `WITH` kp.
- **Functions that give rows:** `CROSS JOIN LATERAL (SELECT unnest(..), generate_subscripts(..))` d, `JOIN LATERAL unnest(..) WITH ORDINALITY AS x(a, b)` l, two of them side by side among the outputs dp.
- **Grouping:** `GROUP BY` l, by the names of outputs d, `DISTINCT ON` d.
- **Joins:** `JOIN .. USING` d, `LEFT JOIN` with `= ANY (array column)` in its condition d, `LEFT JOIN` on more than one column dp, with a comma l.
- **Arrays:** `= ANY (int2vector or oidvector)`, `indoption[k.i-1] & 1`, `confkey[conseq.ord]`.
- **Others:** `CASE x WHEN ..` dp, `NOT LIKE 'pg\_%'` l, `!~` k, a missing `FROM` name for the `SELECT` inside `EXISTS (SELECT FROM ..)` d.

## Changes to tables that the same tools send

`CREATE SCHEMA IF NOT EXISTS`, `CREATE TYPE .. AS ENUM`, `serial`, `bigserial`, `GENERATED BY DEFAULT AS IDENTITY`, `CREATE [UNIQUE] INDEX [.. USING btree]`, and `ALTER TABLE` with `ADD CONSTRAINT .. FOREIGN KEY .. ON DELETE .. ON UPDATE ..`, `ADD CONSTRAINT .. UNIQUE`, `ADD PRIMARY KEY`, `ADD COLUMN`, `DROP COLUMN` and `DROP CONSTRAINT`. All three ORMs with their own schema language (Drizzle, Laravel, Prisma) add foreign keys with `ALTER TABLE` after making the tables, Prisma makes unique keys with `CREATE UNIQUE INDEX`, and Laravel adds even primary and unique keys with `ALTER TABLE`. `migrate reset` and `migrate:fresh` need `DROP SCHEMA public CASCADE` (Prisma) and `DROP TABLE .. CASCADE` with several names (Laravel).
