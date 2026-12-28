# What the libraries ask the system tables

Made by `scripts/compat/needs.py` from the queries in `compat/*/schema-queries.sql`, which stock Postgres 19 answered.

## Tables and their columns

| Table | Asked by | Columns |
|---|---|---|
| `pg_catalog.pg_attribute` | diesel, efcore, gorm, npgsql, pgx, sqlx, tokio-postgres | `*`, `attcollation`, `attcompression`, `attgenerated`, `atthasdef`, `attidentity`, `attisdropped`, `attname`, `attnotnull`, `attnum`, `attrelid`, `atttypid`, `atttypmod` |
| `pg_catalog.pg_type` | diesel, efcore, gorm, npgsql, pgx, sqlx, tokio-postgres | `oid`, `typbasetype`, `typcategory`, `typdelim`, `typelem`, `typlen`, `typname`, `typnamespace`, `typnotnull`, `typreceive`, `typrelid`, `typtype`, `typtypmod` |
| `pg_catalog.pg_namespace` | diesel, efcore, gorm, npgsql, pgx, tokio-postgres | `nspname`, `oid` |
| `pg_catalog.pg_class` | diesel, efcore, gorm, npgsql, pgx | `oid`, `relam`, `relkind`, `relname`, `relnamespace`, `reloptions`, `relowner`, `reltype` |
| `pg_catalog.pg_range` | efcore, npgsql, pgx, sqlx, tokio-postgres | `rngmultitypid`, `rngsubtype`, `rngtypid` |
| `pg_catalog.pg_enum` | diesel, efcore, sqlx, tokio-postgres | `*`, `enumlabel`, `enumsortorder`, `enumtypid` |
| `information_schema.columns` | diesel, gorm, npgsql | `character_maximum_length`, `character_octet_length`, `character_set_catalog`, `character_set_name`, `character_set_schema`, `collation_catalog`, `column_default`, `column_name`, `datetime_precision`, `domain_name`, `domain_schema`, `identity_increment`, `is_nullable`, `numeric_precision`, `numeric_precision_radix`, `numeric_scale`, `ordinal_position`, `table_catalog`, `table_name`, `table_schema`, `udt_name`, `udt_schema` |
| `information_schema.tables` | diesel, gorm, npgsql | `table_catalog`, `table_name`, `table_schema`, `table_type` |
| `pg_catalog.pg_constraint` | diesel, efcore, gorm | `confdeltype`, `confkey`, `confrelid`, `conindid`, `conkey`, `conname`, `conperiod`, `conrelid`, `contype`, `oid` |
| `pg_catalog.pg_index` | efcore, gorm, npgsql | `*`, `indclass`, `indcollation`, `indexprs`, `indexrelid`, `indisprimary`, `indisunique`, `indkey`, `indnkeyatts`, `indnullsnotdistinct`, `indoption`, `indpred`, `indrelid` |
| `information_schema.table_constraints` | diesel, gorm | `constraint_catalog`, `constraint_name`, `constraint_schema`, `constraint_type`, `table_name`, `table_schema` |
| `pg_catalog.pg_attrdef` | efcore, npgsql | `adbin`, `adnum`, `adrelid` |
| `pg_catalog.pg_database` | efcore, npgsql | `datcollate`, `datdba`, `datname`, `encoding` |
| `pg_catalog.pg_description` | efcore, gorm | `description`, `objoid`, `objsubid` |
| `pg_catalog.pg_proc` | efcore, npgsql | `oid`, `proname` |
| `information_schema.constraint_column_usage` | gorm | `column_name`, `constraint_catalog`, `constraint_name`, `constraint_schema`, `table_name` |
| `information_schema.key_column_usage` | diesel | `column_name`, `constraint_name`, `ordinal_position`, `table_name`, `table_schema` |
| `information_schema.views` | npgsql | `check_option`, `is_updatable`, `table_catalog`, `table_name`, `table_schema` |
| `pg_catalog.pg_am` | efcore | `amname`, `oid` |
| `pg_catalog.pg_collation` | efcore | `collcollate`, `collctype`, `collisdeterministic`, `colllocale`, `collname`, `collnamespace`, `collprovider`, `oid` |
| `pg_catalog.pg_depend` | efcore | `*`, `classid`, `deptype`, `objid`, `refobjid`, `refobjsubid` |
| `pg_catalog.pg_extension` | efcore | `extname`, `extnamespace`, `extversion` |
| `pg_catalog.pg_indexes` | gorm | `indexname`, `schemaname`, `tablename` |
| `pg_catalog.pg_matviews` | diesel | `matviewname`, `schemaname` |
| `pg_catalog.pg_opclass` | efcore | `oid`, `opcdefault`, `opcname` |
| `pg_catalog.pg_sequence` | efcore | `seqcache`, `seqcycle`, `seqincrement`, `seqmax`, `seqmin`, `seqrelid`, `seqstart`, `seqtypid` |
| `pg_catalog.pg_user` | npgsql | `usename`, `usesysid` |

## Functions

| What | Asked by |
|---|---|
| `current_database` | efcore, gorm, npgsql |
| `format_type` | efcore, gorm, npgsql |
| `pg_get_expr` | efcore, npgsql |
| `unnest` | diesel, pgx |
| `version` | efcore, npgsql |
| `col_description` | diesel |
| `current_schema` | gorm |
| `obj_description` | diesel |
| `pg_column_is_updatable` | npgsql |
| `pg_encoding_to_char` | npgsql |
| `pg_indexam_has_property` | efcore |
| `quote_ident` | diesel |
| `to_regclass` | efcore |
| `to_regtype` | sqlx |

## Aggregates

| What | Asked by |
|---|---|
| `array_agg (.. order by ..)` | diesel, efcore, pgx |
| `count` | efcore, gorm |
| `array_agg` | sqlx |
| `max` | pgx |

## Casts to

| What | Asked by |
|---|---|
| `regclass` | diesel, npgsql, sqlx |
| `text` | efcore, pgx, sqlx |
| `int4` | diesel, sqlx |
| `oid` | pgx, sqlx |
| `regtype` | pgx, sqlx |
| `char` | npgsql |
| `int2` | sqlx |
| `regnamespace` | diesel |
| `text[]` | pgx |

## Operators

| What | Asked by |
|---|---|
| `= any (array)` | diesel, gorm, npgsql |
| `in` | efcore, gorm, npgsql |
| `like` | diesel |
| `nullif` | sqlx |
| `pg_catalog.=` | tokio-postgres |
| `pg_catalog.>` | tokio-postgres |

## Other SQL

| What | Asked by |
|---|---|
| `inner join` | diesel, efcore, gorm, npgsql, pgx, sqlx, tokio-postgres |
| `left join` | diesel, efcore, gorm, npgsql, pgx, sqlx, tokio-postgres |
| `order by` | diesel, efcore, npgsql, pgx, sqlx, tokio-postgres |
| `subquery as a value` | diesel, efcore, gorm, npgsql, sqlx |
| `group by` | diesel, efcore, pgx, sqlx |
| `is null` | efcore, gorm, npgsql, sqlx |
| `exists (subquery)` | diesel, efcore, npgsql |
| `subquery in from` | efcore, npgsql, sqlx |
| `case` | efcore, npgsql |
| `coalesce` | pgx, sqlx |
| `distinct` | pgx, sqlx |
| `join .. using` | gorm, pgx |
| `union all` | pgx, sqlx |
| `array[..]` | npgsql |
| `do (PL/pgSQL)` | efcore |
| `execute` | sqlx |
| `explain` | sqlx |
| `function in from` | pgx |
| `function in from with ordinality` | diesel |
| `in (subquery)` | diesel |
| `limit` | diesel |
| `row` | sqlx |
| `subscript or field of a value` | npgsql |
| `union` | pgx |
| `values in from` | sqlx |
| `with recursive` | pgx |
