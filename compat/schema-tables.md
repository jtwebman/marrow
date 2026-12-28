# What all the libraries ask the system tables

Made by `scripts/compat/needs.py` from the queries in `compat/*/schema-queries.sql`, which stock Postgres 19 answered. `schema-needs.md` says what that means for the tools in Node and PHP.

## Tables and their columns

| Table | Asked by | Columns |
|---|---|---|
| `pg_catalog.pg_attribute` | diesel, drizzle, efcore, gorm, kysely, laravel, npgsql, pgx, prisma, sqlx, tokio-postgres | `*`, `attcollation`, `attcompression`, `attgenerated`, `atthasdef`, `attidentity`, `attisdropped`, `attname`, `attndims`, `attnotnull`, `attnum`, `attrelid`, `atttypid`, `atttypmod` |
| `pg_catalog.pg_type` | diesel, drizzle, efcore, gorm, kysely, laravel, npgsql, pgx, prisma, sqlx, tokio-postgres | `oid`, `typbasetype`, `typcategory`, `typdelim`, `typelem`, `typinput`, `typlen`, `typname`, `typnamespace`, `typnotnull`, `typoutput`, `typreceive`, `typrelid`, `typtype`, `typtypmod` |
| `pg_catalog.pg_namespace` | diesel, drizzle, efcore, gorm, kysely, laravel, npgsql, pgx, prisma, tokio-postgres | `nspname`, `nspowner`, `oid` |
| `pg_catalog.pg_class` | diesel, drizzle, efcore, gorm, kysely, laravel, npgsql, pgx, prisma | `oid`, `relam`, `relhassubclass`, `relispartition`, `relkind`, `relname`, `relnamespace`, `reloptions`, `relowner`, `relrowsecurity`, `reltype` |
| `pg_catalog.pg_constraint` | diesel, drizzle, efcore, gorm, laravel, prisma | `condeferrable`, `condeferred`, `confdeltype`, `confkey`, `confrelid`, `confupdtype`, `conindid`, `conkey`, `conname`, `connamespace`, `conperiod`, `conrelid`, `contype`, `oid` |
| `pg_catalog.pg_enum` | diesel, drizzle, efcore, prisma, sqlx, tokio-postgres | `*`, `enumlabel`, `enumsortorder`, `enumtypid` |
| `pg_catalog.pg_index` | drizzle, efcore, gorm, laravel, npgsql, prisma | `*`, `indclass`, `indcollation`, `indexprs`, `indexrelid`, `indisexclusion`, `indisprimary`, `indisunique`, `indkey`, `indnkeyatts`, `indnullsnotdistinct`, `indoption`, `indpred`, `indrelid` |
| `information_schema.columns` | diesel, drizzle, gorm, npgsql, prisma | `character_maximum_length`, `character_octet_length`, `character_set_catalog`, `character_set_name`, `character_set_schema`, `collation_catalog`, `column_default`, `column_name`, `data_type`, `datetime_precision`, `domain_name`, `domain_schema`, `generation_expression`, `identity_cycle`, `identity_generation`, `identity_increment`, `identity_maximum`, `identity_minimum`, `identity_start`, `is_generated`, `is_identity`, `is_nullable`, `numeric_precision`, `numeric_precision_radix`, `numeric_scale`, `ordinal_position`, `table_catalog`, `table_name`, `table_schema`, `udt_name`, `udt_schema` |
| `pg_catalog.pg_attrdef` | drizzle, efcore, laravel, npgsql, prisma | `adbin`, `adnum`, `adrelid` |
| `pg_catalog.pg_range` | efcore, npgsql, pgx, sqlx, tokio-postgres | `rngmultitypid`, `rngsubtype`, `rngtypid` |
| `pg_catalog.pg_am` | drizzle, efcore, laravel, prisma | `amname`, `oid` |
| `information_schema.table_constraints` | diesel, drizzle, gorm | `constraint_catalog`, `constraint_name`, `constraint_schema`, `constraint_type`, `table_name`, `table_schema` |
| `information_schema.tables` | diesel, gorm, npgsql | `table_catalog`, `table_name`, `table_schema`, `table_type` |
| `pg_catalog.pg_opclass` | drizzle, efcore, prisma | `oid`, `opcdefault`, `opcname` |
| `pg_catalog.pg_proc` | efcore, npgsql, prisma | `oid`, `prolang`, `proname`, `pronamespace`, `prosrc` |
| `information_schema.constraint_column_usage` | drizzle, gorm | `column_name`, `constraint_catalog`, `constraint_name`, `constraint_schema`, `table_name` |
| `pg_catalog.pg_collation` | efcore, laravel | `collcollate`, `collctype`, `collisdeterministic`, `colllocale`, `collname`, `collnamespace`, `collprovider`, `oid` |
| `pg_catalog.pg_database` | efcore, npgsql | `datcollate`, `datdba`, `datname`, `encoding` |
| `pg_catalog.pg_depend` | efcore, laravel | `*`, `classid`, `deptype`, `objid`, `refobjid`, `refobjsubid` |
| `pg_catalog.pg_description` | efcore, gorm | `description`, `objoid`, `objsubid` |
| `pg_catalog.pg_extension` | efcore, prisma | `extname`, `extnamespace`, `extrelocatable`, `extversion` |
| `pg_catalog.pg_user` | drizzle, npgsql | `usename`, `usesysid` |
| `pg_catalog.pg_views` | laravel, prisma | `definition`, `schemaname`, `viewname` |
| `information_schema.key_column_usage` | diesel | `column_name`, `constraint_name`, `ordinal_position`, `table_name`, `table_schema` |
| `information_schema.sequences` | prisma | `cycle_option`, `increment`, `maximum_value`, `minimum_value`, `sequence_name`, `sequence_schema`, `start_value` |
| `information_schema.views` | npgsql | `check_option`, `is_updatable`, `table_catalog`, `table_name`, `table_schema` |
| `pg_catalog.pg_indexes` | gorm | `indexname`, `schemaname`, `tablename` |
| `pg_catalog.pg_language` | prisma | `lanname`, `oid` |
| `pg_catalog.pg_matviews` | diesel | `matviewname`, `schemaname` |
| `pg_catalog.pg_policies` | drizzle | `cmd`, `permissive`, `policyname`, `qual`, `roles`, `schemaname`, `tablename`, `with_check` |
| `pg_catalog.pg_roles` | drizzle | `rolcreatedb`, `rolcreaterole`, `rolinherit`, `rolname` |
| `pg_catalog.pg_sequence` | efcore | `seqcache`, `seqcycle`, `seqincrement`, `seqmax`, `seqmin`, `seqrelid`, `seqstart`, `seqtypid` |
| `pg_catalog.pg_sequences` | drizzle | `cache_size`, `cycle`, `increment_by`, `max_value`, `min_value`, `schemaname`, `sequencename`, `start_value` |
| `pg_catalog.pg_stat_user_indexes` | drizzle | `indexrelid`, `indexrelname`, `relname`, `schemaname` |
| `pg_catalog.pg_stat_activity` |  |  |

## Functions

| What | Asked by |
|---|---|
| `format_type` | drizzle, efcore, gorm, laravel, npgsql, prisma |
| `pg_get_expr` | drizzle, efcore, laravel, npgsql, prisma |
| `unnest` | diesel, drizzle, laravel, pgx, prisma |
| `col_description` | diesel, kysely, laravel, prisma |
| `current_database` | efcore, gorm, npgsql |
| `obj_description` | diesel, laravel, prisma |
| `version` | efcore, npgsql, prisma |
| `current_schema` | gorm, laravel |
| `generate_subscripts` | drizzle, prisma |
| `pg_advisory_lock` | kysely, prisma |
| `pg_get_constraintdef` | drizzle, prisma |
| `pg_get_serial_sequence` | drizzle, kysely |
| `quote_ident` | diesel, kysely |
| `current_setting` | prisma |
| `format` | laravel |
| `has_schema_privilege` | kysely |
| `pg_advisory_unlock` | kysely |
| `pg_column_is_updatable` | npgsql |
| `pg_encoding_to_char` | npgsql |
| `pg_get_functiondef` | prisma |
| `pg_get_indexdef` | drizzle |
| `pg_indexam_has_property` | efcore |
| `pg_total_relation_size` | laravel |
| `set_config` | kysely |
| `to_regclass` | efcore |
| `to_regtype` | sqlx |

## Aggregates

| What | Asked by |
|---|---|
| `array_agg (.. order by ..)` | diesel, efcore, pgx |
| `count` | efcore, gorm, laravel |
| `array_agg` | sqlx |
| `max` | pgx |
| `string_agg (.. order by ..)` | laravel |

## Casts to

| What | Asked by |
|---|---|
| `regclass` | diesel, drizzle, laravel, npgsql, sqlx |
| `text` | drizzle, efcore, pgx, prisma, sqlx |
| `int4` | diesel, prisma, sqlx |
| `regtype` | drizzle, pgx, sqlx |
| `oid` | pgx, sqlx |
| `regnamespace` | diesel, drizzle |
| `regproc` | laravel, prisma |
| `char` | npgsql |
| `int2` | sqlx |
| `int8` | prisma |
| `regtype[]` | drizzle |
| `text[]` | pgx |

## Operators

| What | Asked by |
|---|---|
| `in` | drizzle, efcore, gorm, kysely, laravel, npgsql, prisma |
| `= any (array)` | diesel, drizzle, gorm, npgsql, prisma |
| `like` | diesel, drizzle, laravel |
| `&` | drizzle, prisma |
| `\|\|` | drizzle, kysely |
| `!~` | kysely |
| `nullif` | sqlx |
| `pg_catalog.=` | tokio-postgres |
| `pg_catalog.>` | tokio-postgres |

## Other SQL

| What | Asked by |
|---|---|
| `inner join` | diesel, drizzle, efcore, gorm, kysely, laravel, npgsql, pgx, prisma, sqlx, tokio-postgres |
| `left join` | diesel, drizzle, efcore, gorm, laravel, npgsql, pgx, prisma, sqlx, tokio-postgres |
| `order by` | diesel, drizzle, efcore, kysely, laravel, npgsql, pgx, prisma, sqlx, tokio-postgres |
| `subquery as a value` | diesel, drizzle, efcore, gorm, laravel, npgsql, sqlx |
| `exists (subquery)` | diesel, drizzle, efcore, laravel, npgsql, prisma |
| `group by` | diesel, drizzle, efcore, laravel, pgx, sqlx |
| `is null` | drizzle, efcore, gorm, laravel, npgsql, sqlx |
| `case` | drizzle, efcore, npgsql, prisma |
| `subquery in from` | efcore, npgsql, prisma, sqlx |
| `coalesce` | drizzle, pgx, sqlx |
| `distinct` | drizzle, pgx, sqlx |
| `join .. using` | drizzle, gorm, pgx |
| `subscript or field of a value` | drizzle, laravel, npgsql |
| `function in from with ordinality` | diesel, laravel |
| `union all` | pgx, sqlx |
| `with` | kysely, prisma |
| `array[..]` | npgsql |
| `do (PL/pgSQL)` | efcore |
| `execute` | sqlx |
| `explain` | sqlx |
| `function in from` | pgx |
| `in (subquery)` | diesel |
| `lateral subquery in from` | drizzle |
| `limit` | diesel |
| `row` | sqlx |
| `several tables in from` | laravel |
| `union` | pgx |
| `values in from` | sqlx |
| `with recursive` | pgx |
