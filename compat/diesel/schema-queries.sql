-- What the tools of diesel ask about the tables, with the answers of stock Postgres 19 for the blog app.
-- Written by: scripts/compat.sh --schema diesel

-- ======== migrate

-- ---- query 1, prepared
SELECT "information_schema"."tables"."table_name", "information_schema"."tables"."table_type" FROM "information_schema"."tables" WHERE ((("information_schema"."tables"."table_schema" = $1) AND ("information_schema"."tables"."table_name" NOT LIKE $2)) AND ("information_schema"."tables"."table_type" = ANY($3)));
-- with ["public", "\\_\\_%", "{BASE TABLE,VIEW}"]
-- SELECT 7: table_name | table_type
--   users | BASE TABLE
--   posts | BASE TABLE
--   post_tags | BASE TABLE
--   tags | BASE TABLE
--   comments | BASE TABLE
--   samples | BASE TABLE
--   tickets | BASE TABLE

-- ---- query 2, prepared
SELECT "pg_matviews"."matviewname" FROM "pg_matviews" WHERE ("pg_matviews"."schemaname" = $1);
-- with ["public"]
-- SELECT 0: matviewname

-- ---- query 3, prepared
SELECT
   sch.nspname                                   AS "self_schema",
   tbl.relname                                   AS "self_table",
   ARRAY_AGG(col.attname ORDER BY u.attposition) AS "self_columns",
   f_sch.nspname                                 AS "foreign_schema",
   f_tbl.relname                                 AS "foreign_table",
   ARRAY_AGG(f_col.attname ORDER BY f_u.attposition) AS "foreign_columns"
FROM pg_constraint c
       LEFT JOIN LATERAL UNNEST(c.conkey) WITH ORDINALITY AS u(attnum, attposition) ON TRUE
       LEFT JOIN LATERAL UNNEST(c.confkey) WITH ORDINALITY AS f_u(attnum, attposition) ON f_u.attposition = u.attposition
       JOIN pg_class tbl ON tbl.oid = c.conrelid
       JOIN pg_namespace sch ON sch.oid = tbl.relnamespace
       LEFT JOIN pg_attribute col ON (col.attrelid = tbl.oid AND col.attnum = u.attnum)
       LEFT JOIN pg_class f_tbl ON f_tbl.oid = c.confrelid
       LEFT JOIN pg_namespace f_sch ON f_sch.oid = f_tbl.relnamespace
       LEFT JOIN pg_attribute f_col ON (f_col.attrelid = f_tbl.oid AND f_col.attnum = f_u.attnum)
WHERE (sch.nspname = $1 OR f_sch.nspname = $1) and c.contype = 'f'
GROUP BY "self_schema", "self_table", "foreign_schema", "foreign_table"
ORDER BY "self_schema", "self_table";
-- with ["public"]
-- SELECT 5: self_schema | self_table | self_columns | foreign_schema | foreign_table | foreign_columns
--   public | comments | {post_id} | public | posts | {id}
--   public | comments | {user_id} | public | users | {id}
--   public | post_tags | {post_id} | public | posts | {id}
--   public | post_tags | {tag_id} | public | tags | {id}
--   public | posts | {user_id} | public | users | {id}

-- ---- query 4, prepared
SELECT "information_schema"."key_column_usage"."column_name" FROM "information_schema"."key_column_usage" WHERE ((("information_schema"."key_column_usage"."constraint_name" = ANY(SELECT "information_schema"."table_constraints"."constraint_name" FROM "information_schema"."table_constraints" WHERE ("information_schema"."table_constraints"."constraint_type" = $1))) AND ("information_schema"."key_column_usage"."table_name" = $2)) AND ("information_schema"."key_column_usage"."table_schema" = $3)) ORDER BY "information_schema"."key_column_usage"."ordinal_position";
-- with ["PRIMARY KEY", "posts", "public"]
-- SELECT 1: column_name
--   id

-- query 4 with ["PRIMARY KEY", "users", "public"]
-- SELECT 1: column_name
--   id

-- query 4 with ["PRIMARY KEY", "tags", "public"]
-- SELECT 1: column_name
--   id

-- query 4 with ["PRIMARY KEY", "comments", "public"]
-- SELECT 1: column_name
--   id

-- ---- query 5, prepared
SELECT "information_schema"."columns"."column_name", "information_schema"."columns"."udt_name", "information_schema"."columns"."udt_schema", (SELECT "pg_type"."oid" FROM ("pg_type" INNER JOIN "pg_namespace" ON ("pg_type"."typnamespace" = "pg_namespace"."oid")) WHERE (("pg_type"."typname" = "information_schema"."columns"."udt_name") AND ("pg_namespace"."nspname" = "information_schema"."columns"."udt_schema")) LIMIT $1), "information_schema"."columns"."domain_name", "information_schema"."columns"."domain_schema", (SELECT "pg_type"."oid" FROM ("pg_type" INNER JOIN "pg_namespace" ON ("pg_type"."typnamespace" = "pg_namespace"."oid")) WHERE (("pg_type"."typname" = "information_schema"."columns"."domain_name") AND ("pg_namespace"."nspname" = "information_schema"."columns"."domain_schema")) LIMIT $2), "information_schema"."columns"."is_nullable", "information_schema"."columns"."character_maximum_length", col_description(quote_ident($3)::regclass, "information_schema"."columns"."ordinal_position") FROM "information_schema"."columns" WHERE (("information_schema"."columns"."table_name" = $4) AND ("information_schema"."columns"."table_schema" = $5)) ORDER BY "information_schema"."columns"."ordinal_position";
-- with ["1", "1", "comments", "comments", "public"]
-- SELECT 6: column_name | udt_name | udt_schema | oid | domain_name | domain_schema | oid | is_nullable | character_maximum_length | col_description
--   id | int4 | pg_catalog | 23 | null | null | null | NO | null | null
--   post_id | int4 | pg_catalog | 23 | null | null | null | NO | null | null
--   user_id | int4 | pg_catalog | 23 | null | null | null | NO | null | null
--   body | text | pg_catalog | 25 | null | null | null | NO | null | null
--   created_at | timestamptz | pg_catalog | 1184 | null | null | null | NO | null | null
--   updated_at | timestamptz | pg_catalog | 1184 | null | null | null | YES | null | null

-- query 4 with ["PRIMARY KEY", "post_tags", "public"]
-- SELECT 2: column_name
--   post_id
--   tag_id

-- query 5 with ["1", "1", "post_tags", "post_tags", "public"]
-- SELECT 2: column_name | udt_name | udt_schema | oid | domain_name | domain_schema | oid | is_nullable | character_maximum_length | col_description
--   post_id | int4 | pg_catalog | 23 | null | null | null | NO | null | null
--   tag_id | int4 | pg_catalog | 23 | null | null | null | NO | null | null

-- query 5 with ["1", "1", "posts", "posts", "public"]
-- SELECT 8: column_name | udt_name | udt_schema | oid | domain_name | domain_schema | oid | is_nullable | character_maximum_length | col_description
--   id | int4 | pg_catalog | 23 | null | null | null | NO | null | null
--   user_id | int4 | pg_catalog | 23 | null | null | null | NO | null | null
--   title | text | pg_catalog | 25 | null | null | null | NO | null | null
--   body | text | pg_catalog | 25 | null | null | null | NO | null | null
--   views | int4 | pg_catalog | 23 | null | null | null | NO | null | null
--   published | bool | pg_catalog | 16 | null | null | null | NO | null | null
--   created_at | timestamptz | pg_catalog | 1184 | null | null | null | NO | null | null
--   updated_at | timestamptz | pg_catalog | 1184 | null | null | null | YES | null | null

-- query 4 with ["PRIMARY KEY", "samples", "public"]
-- SELECT 1: column_name
--   id

-- query 5 with ["1", "1", "samples", "samples", "public"]
-- SELECT 12: column_name | udt_name | udt_schema | oid | domain_name | domain_schema | oid | is_nullable | character_maximum_length | col_description
--   id | int4 | pg_catalog | 23 | null | null | null | NO | null | null
--   token | uuid | pg_catalog | 2950 | null | null | null | YES | null | null
--   day | date | pg_catalog | 1082 | null | null | null | YES | null | null
--   at | timestamptz | pg_catalog | 1184 | null | null | null | YES | null | null
--   wall | timestamp | pg_catalog | 1114 | null | null | null | YES | null | null
--   price | numeric | pg_catalog | 1700 | null | null | null | YES | null | null
--   ratio | float8 | pg_catalog | 701 | null | null | null | YES | null | null
--   big | int8 | pg_catalog | 20 | null | null | null | YES | null | null
--   flag | bool | pg_catalog | 16 | null | null | null | YES | null | null
--   doc | jsonb | pg_catalog | 3802 | null | null | null | YES | null | null
--   words | _text | pg_catalog | 1009 | null | null | null | YES | null | null
--   numbers | _int4 | pg_catalog | 1007 | null | null | null | YES | null | null

-- query 5 with ["1", "1", "tags", "tags", "public"]
-- SELECT 2: column_name | udt_name | udt_schema | oid | domain_name | domain_schema | oid | is_nullable | character_maximum_length | col_description
--   id | int4 | pg_catalog | 23 | null | null | null | NO | null | null
--   name | text | pg_catalog | 25 | null | null | null | NO | null | null

-- query 4 with ["PRIMARY KEY", "tickets", "public"]
-- SELECT 1: column_name
--   id

-- query 5 with ["1", "1", "tickets", "tickets", "public"]
-- SELECT 3: column_name | udt_name | udt_schema | oid | domain_name | domain_schema | oid | is_nullable | character_maximum_length | col_description
--   id | int4 | pg_catalog | 23 | null | null | null | NO | null | null
--   title | text | pg_catalog | 25 | null | null | null | NO | null | null
--   state | ticket_state | public | 16603 | null | null | null | NO | null | null

-- query 5 with ["1", "1", "users", "users", "public"]
-- SELECT 6: column_name | udt_name | udt_schema | oid | domain_name | domain_schema | oid | is_nullable | character_maximum_length | col_description
--   id | int4 | pg_catalog | 23 | null | null | null | NO | null | null
--   email | varchar | pg_catalog | 1043 | null | null | null | NO | 200 | null
--   name | text | pg_catalog | 25 | null | null | null | NO | null | null
--   score | int4 | pg_catalog | 23 | null | null | null | NO | null | null
--   created_at | timestamptz | pg_catalog | 1184 | null | null | null | NO | null | null
--   updated_at | timestamptz | pg_catalog | 1184 | null | null | null | YES | null | null

-- ---- query 6, prepared
SELECT CAST("pg_enum"."enumsortorder" AS int4), "pg_enum"."enumlabel" FROM "pg_enum" WHERE ("pg_enum"."enumtypid" = (SELECT "pg_type"."oid" FROM "pg_type" WHERE (("pg_type"."typname" = $1) AND ("pg_type"."typnamespace" = quote_ident($2)::regnamespace)) LIMIT $3)) ORDER BY "pg_enum"."enumsortorder";
-- with ["ticket_state", "public", "1"]
-- SELECT 2: enumsortorder | enumlabel
--   1 | open
--   2 | closed

-- ======== change a table
-- query 1 again, with ["public", "\\_\\_%", "{BASE TABLE,VIEW}"]
-- query 2 again, with ["public"]
-- query 3 again, with ["public"]
-- query 4 again, with ["PRIMARY KEY", "posts", "public"]
-- query 4 again, with ["PRIMARY KEY", "users", "public"]
-- query 4 again, with ["PRIMARY KEY", "tags", "public"]
-- query 4 again, with ["PRIMARY KEY", "comments", "public"]
-- query 5 again, with ["1", "1", "comments", "comments", "public"]
-- query 4 again, with ["PRIMARY KEY", "post_tags", "public"]
-- query 5 again, with ["1", "1", "post_tags", "post_tags", "public"]
-- query 5 again, with ["1", "1", "posts", "posts", "public"]
-- query 4 again, with ["PRIMARY KEY", "samples", "public"]
-- query 5 again, with ["1", "1", "samples", "samples", "public"]
-- query 5 again, with ["1", "1", "tags", "tags", "public"]
-- query 4 again, with ["PRIMARY KEY", "tickets", "public"]
-- query 5 again, with ["1", "1", "tickets", "tickets", "public"]
-- query 5 again, with ["1", "1", "users", "users", "public"]
-- query 6 again, with ["ticket_state", "public", "1"]

-- ======== migration run again
-- query 1 again, with ["public", "\\_\\_%", "{BASE TABLE,VIEW}"]
-- query 2 again, with ["public"]
-- query 3 again, with ["public"]
-- query 4 again, with ["PRIMARY KEY", "posts", "public"]
-- query 4 again, with ["PRIMARY KEY", "users", "public"]
-- query 4 again, with ["PRIMARY KEY", "tags", "public"]
-- query 4 again, with ["PRIMARY KEY", "comments", "public"]
-- query 5 again, with ["1", "1", "comments", "comments", "public"]
-- query 4 again, with ["PRIMARY KEY", "post_tags", "public"]
-- query 5 again, with ["1", "1", "post_tags", "post_tags", "public"]
-- query 5 again, with ["1", "1", "posts", "posts", "public"]
-- query 4 again, with ["PRIMARY KEY", "samples", "public"]
-- query 5 again, with ["1", "1", "samples", "samples", "public"]
-- query 5 again, with ["1", "1", "tags", "tags", "public"]
-- query 4 again, with ["PRIMARY KEY", "tickets", "public"]
-- query 5 again, with ["1", "1", "tickets", "tickets", "public"]
-- query 5 again, with ["1", "1", "users", "users", "public"]
-- query 6 again, with ["ticket_state", "public", "1"]

-- ======== migration redo
-- query 1 again, with ["public", "\\_\\_%", "{BASE TABLE,VIEW}"]
-- query 2 again, with ["public"]
-- query 3 again, with ["public"]
-- query 4 again, with ["PRIMARY KEY", "posts", "public"]
-- query 4 again, with ["PRIMARY KEY", "users", "public"]
-- query 4 again, with ["PRIMARY KEY", "tags", "public"]
-- query 4 again, with ["PRIMARY KEY", "comments", "public"]
-- query 5 again, with ["1", "1", "comments", "comments", "public"]
-- query 4 again, with ["PRIMARY KEY", "post_tags", "public"]
-- query 5 again, with ["1", "1", "post_tags", "post_tags", "public"]
-- query 5 again, with ["1", "1", "posts", "posts", "public"]
-- query 4 again, with ["PRIMARY KEY", "samples", "public"]
-- query 5 again, with ["1", "1", "samples", "samples", "public"]
-- query 5 again, with ["1", "1", "tags", "tags", "public"]
-- query 4 again, with ["PRIMARY KEY", "tickets", "public"]
-- query 5 again, with ["1", "1", "tickets", "tickets", "public"]
-- query 5 again, with ["1", "1", "users", "users", "public"]
-- query 6 again, with ["ticket_state", "public", "1"]

-- ======== print-schema
-- query 1 again, with ["public", "\\_\\_%", "{BASE TABLE,VIEW}"]
-- query 2 again, with ["public"]
-- query 3 again, with ["public"]
-- query 4 again, with ["PRIMARY KEY", "posts", "public"]
-- query 4 again, with ["PRIMARY KEY", "users", "public"]
-- query 4 again, with ["PRIMARY KEY", "tags", "public"]
-- query 4 again, with ["PRIMARY KEY", "comments", "public"]
-- query 5 again, with ["1", "1", "comments", "comments", "public"]
-- query 4 again, with ["PRIMARY KEY", "post_tags", "public"]
-- query 5 again, with ["1", "1", "post_tags", "post_tags", "public"]
-- query 5 again, with ["1", "1", "posts", "posts", "public"]
-- query 4 again, with ["PRIMARY KEY", "samples", "public"]
-- query 5 again, with ["1", "1", "samples", "samples", "public"]
-- query 5 again, with ["1", "1", "tags", "tags", "public"]
-- query 4 again, with ["PRIMARY KEY", "tickets", "public"]
-- query 5 again, with ["1", "1", "tickets", "tickets", "public"]
-- query 5 again, with ["1", "1", "users", "users", "public"]
-- query 6 again, with ["ticket_state", "public", "1"]

-- ======== print-schema with everything
-- query 1 again, with ["public", "\\_\\_%", "{BASE TABLE,VIEW}"]
-- query 2 again, with ["public"]
-- query 3 again, with ["public"]
-- query 4 again, with ["PRIMARY KEY", "posts", "public"]
-- query 4 again, with ["PRIMARY KEY", "users", "public"]
-- query 4 again, with ["PRIMARY KEY", "tags", "public"]
-- query 4 again, with ["PRIMARY KEY", "comments", "public"]

-- ---- query 7, prepared
SELECT obj_description(quote_ident($1)::regclass, $2);
-- with ["comments", "pg_class"]
-- SELECT 1: obj_description
--   null

-- ---- query 8, prepared
SELECT "information_schema"."columns"."column_name", "information_schema"."columns"."udt_name", "information_schema"."columns"."udt_schema", (SELECT "pg_type"."oid" FROM ("pg_type" INNER JOIN "pg_namespace" ON ("pg_type"."typnamespace" = "pg_namespace"."oid")) WHERE (("pg_type"."typname" = "information_schema"."columns"."udt_name") AND ("pg_namespace"."nspname" = "information_schema"."columns"."udt_schema")) LIMIT $1), "information_schema"."columns"."domain_name", "information_schema"."columns"."domain_schema", (SELECT "pg_type"."oid" FROM ("pg_type" INNER JOIN "pg_namespace" ON ("pg_type"."typnamespace" = "pg_namespace"."oid")) WHERE (("pg_type"."typname" = "information_schema"."columns"."domain_name") AND ("pg_namespace"."nspname" = "information_schema"."columns"."domain_schema")) LIMIT $2), "information_schema"."columns"."is_nullable", "information_schema"."columns"."character_maximum_length", col_description(quote_ident($3)::regclass, "information_schema"."columns"."ordinal_position") FROM "information_schema"."columns" WHERE (("information_schema"."columns"."table_name" = $4) AND ("information_schema"."columns"."table_schema" = $5)) ORDER BY "information_schema"."columns"."column_name";
-- with ["1", "1", "comments", "comments", "public"]
-- SELECT 6: column_name | udt_name | udt_schema | oid | domain_name | domain_schema | oid | is_nullable | character_maximum_length | col_description
--   body | text | pg_catalog | 25 | null | null | null | NO | null | null
--   created_at | timestamptz | pg_catalog | 1184 | null | null | null | NO | null | null
--   id | int4 | pg_catalog | 23 | null | null | null | NO | null | null
--   post_id | int4 | pg_catalog | 23 | null | null | null | NO | null | null
--   updated_at | timestamptz | pg_catalog | 1184 | null | null | null | YES | null | null
--   user_id | int4 | pg_catalog | 23 | null | null | null | NO | null | null
-- query 4 again, with ["PRIMARY KEY", "post_tags", "public"]

-- query 7 with ["post_tags", "pg_class"]
-- SELECT 1: obj_description
--   null

-- query 8 with ["1", "1", "post_tags", "post_tags", "public"]
-- SELECT 2: column_name | udt_name | udt_schema | oid | domain_name | domain_schema | oid | is_nullable | character_maximum_length | col_description
--   post_id | int4 | pg_catalog | 23 | null | null | null | NO | null | null
--   tag_id | int4 | pg_catalog | 23 | null | null | null | NO | null | null

-- query 7 with ["posts", "pg_class"]
-- SELECT 1: obj_description
--   null

-- query 8 with ["1", "1", "posts", "posts", "public"]
-- SELECT 8: column_name | udt_name | udt_schema | oid | domain_name | domain_schema | oid | is_nullable | character_maximum_length | col_description
--   body | text | pg_catalog | 25 | null | null | null | NO | null | null
--   created_at | timestamptz | pg_catalog | 1184 | null | null | null | NO | null | null
--   id | int4 | pg_catalog | 23 | null | null | null | NO | null | null
--   published | bool | pg_catalog | 16 | null | null | null | NO | null | null
--   title | text | pg_catalog | 25 | null | null | null | NO | null | null
--   updated_at | timestamptz | pg_catalog | 1184 | null | null | null | YES | null | null
--   user_id | int4 | pg_catalog | 23 | null | null | null | NO | null | null
--   views | int4 | pg_catalog | 23 | null | null | null | NO | null | null
-- query 4 again, with ["PRIMARY KEY", "samples", "public"]

-- query 7 with ["samples", "pg_class"]
-- SELECT 1: obj_description
--   null

-- query 8 with ["1", "1", "samples", "samples", "public"]
-- SELECT 12: column_name | udt_name | udt_schema | oid | domain_name | domain_schema | oid | is_nullable | character_maximum_length | col_description
--   at | timestamptz | pg_catalog | 1184 | null | null | null | YES | null | null
--   big | int8 | pg_catalog | 20 | null | null | null | YES | null | null
--   day | date | pg_catalog | 1082 | null | null | null | YES | null | null
--   doc | jsonb | pg_catalog | 3802 | null | null | null | YES | null | null
--   flag | bool | pg_catalog | 16 | null | null | null | YES | null | null
--   id | int4 | pg_catalog | 23 | null | null | null | NO | null | null
--   numbers | _int4 | pg_catalog | 1007 | null | null | null | YES | null | null
--   price | numeric | pg_catalog | 1700 | null | null | null | YES | null | null
--   ratio | float8 | pg_catalog | 701 | null | null | null | YES | null | null
--   token | uuid | pg_catalog | 2950 | null | null | null | YES | null | null
--   wall | timestamp | pg_catalog | 1114 | null | null | null | YES | null | null
--   words | _text | pg_catalog | 1009 | null | null | null | YES | null | null

-- query 7 with ["tags", "pg_class"]
-- SELECT 1: obj_description
--   null

-- query 8 with ["1", "1", "tags", "tags", "public"]
-- SELECT 2: column_name | udt_name | udt_schema | oid | domain_name | domain_schema | oid | is_nullable | character_maximum_length | col_description
--   id | int4 | pg_catalog | 23 | null | null | null | NO | null | null
--   name | text | pg_catalog | 25 | null | null | null | NO | null | null
-- query 4 again, with ["PRIMARY KEY", "tickets", "public"]

-- query 7 with ["tickets", "pg_class"]
-- SELECT 1: obj_description
--   null

-- query 8 with ["1", "1", "tickets", "tickets", "public"]
-- SELECT 3: column_name | udt_name | udt_schema | oid | domain_name | domain_schema | oid | is_nullable | character_maximum_length | col_description
--   id | int4 | pg_catalog | 23 | null | null | null | NO | null | null
--   state | ticket_state | public | 16727 | null | null | null | NO | null | null
--   title | text | pg_catalog | 25 | null | null | null | NO | null | null

-- query 7 with ["users", "pg_class"]
-- SELECT 1: obj_description
--   null

-- query 8 with ["1", "1", "users", "users", "public"]
-- SELECT 7: column_name | udt_name | udt_schema | oid | domain_name | domain_schema | oid | is_nullable | character_maximum_length | col_description
--   bio | text | pg_catalog | 25 | null | null | null | YES | null | null
--   created_at | timestamptz | pg_catalog | 1184 | null | null | null | NO | null | null
--   email | varchar | pg_catalog | 1043 | null | null | null | NO | 200 | null
--   id | int4 | pg_catalog | 23 | null | null | null | NO | null | null
--   name | text | pg_catalog | 25 | null | null | null | NO | null | null
--   score | int4 | pg_catalog | 23 | null | null | null | NO | null | null
--   updated_at | timestamptz | pg_catalog | 1184 | null | null | null | YES | null | null
-- query 6 again, with ["ticket_state", "public", "1"]

-- ---- query 9, prepared
SELECT obj_description("pg_type"."oid", $1) FROM "pg_type" WHERE (("pg_type"."typname" = $2) AND ("pg_type"."typnamespace" = quote_ident($3)::regnamespace));
-- with ["pg_type", "ticket_state", "public"]
-- SELECT 1: obj_description
--   null

-- ======== migration generate from the schema
-- query 3 again, with ["public"]
-- query 1 again, with ["public", "\\_\\_%", "{BASE TABLE,VIEW}"]
-- query 2 again, with ["public"]
-- query 4 again, with ["PRIMARY KEY", "comments", "public"]
-- query 5 again, with ["1", "1", "comments", "comments", "public"]
-- query 4 again, with ["PRIMARY KEY", "post_tags", "public"]
-- query 5 again, with ["1", "1", "post_tags", "post_tags", "public"]
-- query 4 again, with ["PRIMARY KEY", "posts", "public"]
-- query 5 again, with ["1", "1", "posts", "posts", "public"]
-- query 4 again, with ["PRIMARY KEY", "samples", "public"]
-- query 5 again, with ["1", "1", "samples", "samples", "public"]
-- query 4 again, with ["PRIMARY KEY", "tags", "public"]
-- query 5 again, with ["1", "1", "tags", "tags", "public"]
-- query 4 again, with ["PRIMARY KEY", "tickets", "public"]
-- query 5 again, with ["1", "1", "tickets", "tickets", "public"]
-- query 4 again, with ["PRIMARY KEY", "users", "public"]
-- query 5 again, with ["1", "1", "users", "users", "public"]
-- query 6 again, with ["ticket_state", "public", "1"]

-- ======== setup of a new project

-- ---- query 10, prepared
SELECT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = '__diesel_schema_migrations');
-- SELECT 1: exists
--   True
