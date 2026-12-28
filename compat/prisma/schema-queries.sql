-- What the tools of prisma ask about the tables, with the answers of stock Postgres 19 for the blog app.
-- Written by: scripts/compat.sh --schema prisma

-- ======== prisma migrate deploy

-- ---- query 1, prepared
SELECT version();
-- SELECT 1: version
--   PostgreSQL 19.0 (Debian 19.0-2.pgdg13+1) on x86_64-pc-linux-gnu, compiled by gcc (Debian 14.2.0-19) 14.2.0, 64-bit

-- ---- query 2, prepared
SELECT EXISTS(SELECT 1 FROM pg_namespace WHERE nspname = $1), version(), current_setting('server_version_num')::integer as numeric_version;
-- with ["public"]
-- SELECT 1: exists | version | numeric_version
--   True | PostgreSQL 19.0 (Debian 19.0-2.pgdg13+1) on x86_64-pc-linux-gnu, compiled by gcc (Debian 14.2.0-19) 14.2.0, 64-bit | 190000
-- again: 1, 2

-- ---- query 3, simple
SELECT pg_advisory_lock(72707369);
-- SELECT 1: pg_advisory_lock
--   

-- ---- query 4, prepared
SELECT tbl.relname AS table_name, namespace.nspname AS table_namespace
                FROM pg_class AS tbl
                INNER JOIN pg_namespace AS namespace ON namespace.oid = tbl.relnamespace
                WHERE tbl.relkind = 'r' AND namespace.nspname = ANY ( $1 );
-- with ["{public}"]
-- SELECT 0: table_name | table_namespace

-- ======== prisma migrate deploy, one more
-- again: 1, 2, 1, 2, 3, 4

-- ======== prisma migrate deploy, nothing to do
-- again: 1, 2, 1, 2, 3, 4

-- ======== prisma migrate status
-- again: 1, 2, 1, 2

-- ======== prisma migrate dev, nothing to do
-- again: 1, 2, 1, 2, 1, 2

-- ---- query 5, prepared
SELECT namespace.nspname as namespace_name
FROM pg_namespace as namespace
WHERE namespace.nspname = ANY ( $1 )
ORDER BY namespace_name;
-- with ["{public}"]
-- SELECT 1: namespace_name
--   public

-- ---- query 6, prepared
SELECT
  tbl.relname AS table_name,
  namespace.nspname as namespace,
  (tbl.relhassubclass and tbl.relkind = 'p') as is_partition,
  (tbl.relhassubclass and tbl.relkind = 'r') as has_subclass,
  tbl.relrowsecurity as has_row_level_security,
  reloptions,
  obj_description(tbl.oid, 'pg_class') as description
FROM pg_class AS tbl
INNER JOIN pg_namespace AS namespace ON namespace.oid = tbl.relnamespace
WHERE
  ( -- (relkind = 'r' and relispartition = 't') matches partition table "duplicates"
    (tbl.relkind = 'r' AND tbl.relispartition = 'f')
      OR -- when it's a partition
    tbl.relkind = 'p'
  )
  AND namespace.nspname = ANY ( $1 )
ORDER BY namespace, table_name;
-- with ["{public}"]
-- SELECT 7: table_name | namespace | is_partition | has_subclass | has_row_level_security | reloptions | description
--   comments | public | False | False | False | null | null
--   post_tags | public | False | False | False | null | null
--   posts | public | False | False | False | null | null
--   samples | public | False | False | False | null | null
--   tags | public | False | False | False | null | null
--   tickets | public | False | False | False | null | null
--   users | public | False | False | False | null | null

-- ---- query 7, prepared
SELECT
    schemainfo.nspname AS namespace,
    tableinfo.relname AS table_name,
	constr.conname AS constraint_name,
	constr.contype AS constraint_type,
	pg_get_constraintdef(constr.oid) AS constraint_definition,
	constr.condeferrable AS is_deferrable,
	constr.condeferred AS is_deferred
FROM pg_constraint constr
JOIN pg_class AS tableinfo
	ON tableinfo.oid = constr.conrelid
JOIN pg_namespace AS schemainfo
	ON schemainfo.oid = tableinfo.relnamespace
WHERE schemainfo.nspname = ANY ( $1 )
	AND contype NOT IN ('p', 'u', 'f')
ORDER BY namespace, table_name, constr.contype, constraint_name;
-- with ["{public}"]
-- SELECT 25: namespace | table_name | constraint_name | constraint_type | constraint_definition | is_deferrable | is_deferred
--   public | comments | comments_body_not_null | n | NOT NULL body | False | False
--   public | comments | comments_created_at_not_null | n | NOT NULL created_at | False | False
--   public | comments | comments_id_not_null | n | NOT NULL id | False | False
--   public | comments | comments_post_id_not_null | n | NOT NULL post_id | False | False
--   public | comments | comments_user_id_not_null | n | NOT NULL user_id | False | False
--   public | post_tags | post_tags_post_id_not_null | n | NOT NULL post_id | False | False
--   public | post_tags | post_tags_tag_id_not_null | n | NOT NULL tag_id | False | False
--   public | posts | posts_body_not_null | n | NOT NULL body | False | False
--   public | posts | posts_created_at_not_null | n | NOT NULL created_at | False | False
--   public | posts | posts_id_not_null | n | NOT NULL id | False | False
--   public | posts | posts_published_not_null | n | NOT NULL published | False | False
--   public | posts | posts_title_not_null | n | NOT NULL title | False | False
--   public | posts | posts_user_id_not_null | n | NOT NULL user_id | False | False
--   public | posts | posts_views_not_null | n | NOT NULL views | False | False
--   public | samples | samples_id_not_null | n | NOT NULL id | False | False
--   public | tags | tags_id_not_null | n | NOT NULL id | False | False
--   public | tags | tags_name_not_null | n | NOT NULL name | False | False
--   public | tickets | tickets_id_not_null | n | NOT NULL id | False | False
--   public | tickets | tickets_state_not_null | n | NOT NULL state | False | False
--   public | tickets | tickets_title_not_null | n | NOT NULL title | False | False
--   public | users | users_created_at_not_null | n | NOT NULL created_at | False | False
--   public | users | users_email_not_null | n | NOT NULL email | False | False
--   public | users | users_id_not_null | n | NOT NULL id | False | False
--   public | users | users_name_not_null | n | NOT NULL name | False | False
--   public | users | users_score_not_null | n | NOT NULL score | False | False

-- ---- query 8, prepared
SELECT
    views.viewname AS view_name,
    views.definition AS view_sql,
    views.schemaname AS namespace,
    obj_description(class.oid, 'pg_class') AS description
FROM pg_catalog.pg_views views
INNER JOIN pg_catalog.pg_namespace ns ON views.schemaname = ns.nspname
INNER JOIN pg_catalog.pg_class class ON class.relnamespace = ns.oid AND class.relname = views.viewname
WHERE schemaname = ANY ( $1 );
-- with ["{public}"]
-- SELECT 0: view_name | view_sql | namespace | description

-- ---- query 9, prepared
SELECT
                t.typname AS name,
                e.enumlabel AS value,
                n.nspname AS namespace,
                obj_description(t.oid, 'pg_type') AS description
            FROM pg_type t
            JOIN pg_enum e ON t.oid = e.enumtypid
            JOIN pg_catalog.pg_namespace n ON n.oid = t.typnamespace
            WHERE n.nspname = ANY ( $1 )
            ORDER BY e.enumsortorder;
-- with ["{public}"]
-- SELECT 2: name | value | namespace | description
--   ticket_state | open | public | null
--   ticket_state | closed | public | null

-- ---- query 10, prepared
SELECT
                t.typname AS name,
                n.nspname AS namespace
            FROM pg_type t
            JOIN pg_catalog.pg_namespace n ON n.oid = t.typnamespace
            WHERE n.nspname = ANY ( $1 )
              AND t.typtype = 'b' -- only base types
              AND t.typinput::regproc::text <> 'array_in' -- exclude array types;
-- with ["{public}"]
-- SELECT 0: name | namespace

-- ---- query 11, prepared
SELECT
                oid.namespace,
                info.table_name,
                info.column_name,
                format_type(att.atttypid, att.atttypmod) as formatted_type,
                info.numeric_precision,
                info.numeric_scale,
                info.numeric_precision_radix,
                info.datetime_precision,
                info.data_type,
                info.udt_schema as type_schema_name,
                info.udt_name as full_data_type,
                pg_get_expr(attdef.adbin, attdef.adrelid) AS column_default,
                info.is_nullable,
                info.is_identity,
                info.character_maximum_length,
                col_description(att.attrelid, ordinal_position) AS description
            FROM information_schema.columns info
            JOIN pg_attribute att ON att.attname = info.column_name
            JOIN (
                 SELECT pg_class.oid, relname, pg_namespace.nspname as namespace
                 FROM pg_class
                 JOIN pg_namespace on pg_namespace.oid = pg_class.relnamespace
                 AND pg_namespace.nspname = ANY ( $1 )
                 WHERE reltype > 0
                ) as oid on oid.oid = att.attrelid
                  AND relname = info.table_name
                  AND namespace = info.table_schema
            LEFT OUTER JOIN pg_attrdef attdef ON attdef.adrelid = att.attrelid AND attdef.adnum = att.attnum AND table_schema = namespace
            WHERE table_schema = ANY ( $1 ) 
            ORDER BY namespace, table_name, ordinal_position;
-- with ["{public}"]
-- SELECT 37: namespace | table_name | column_name | formatted_type | numeric_precision | numeric_scale | numeric_precision_radix | datetime_precision | data_type | type_schema_name | full_data_type | column_default | is_nullable | is_identity | character_maximum_length | description
--   public | comments | id | integer | 32 | 0 | 2 | null | integer | pg_catalog | int4 | nextval('comments_id_seq'::regclass) | NO | NO | null | null
--   public | comments | post_id | integer | 32 | 0 | 2 | null | integer | pg_catalog | int4 | null | NO | NO | null | null
--   public | comments | user_id | integer | 32 | 0 | 2 | null | integer | pg_catalog | int4 | null | NO | NO | null | null
--   public | comments | body | text | null | null | null | null | text | pg_catalog | text | null | NO | NO | null | null
--   public | comments | created_at | timestamp(6) with time zone | null | null | null | 6 | timestamp with time zone | pg_catalog | timestamptz | CURRENT_TIMESTAMP | NO | NO | null | null
--   public | post_tags | post_id | integer | 32 | 0 | 2 | null | integer | pg_catalog | int4 | null | NO | NO | null | null
--   public | post_tags | tag_id | integer | 32 | 0 | 2 | null | integer | pg_catalog | int4 | null | NO | NO | null | null
--   public | posts | id | integer | 32 | 0 | 2 | null | integer | pg_catalog | int4 | nextval('posts_id_seq'::regclass) | NO | NO | null | null
--   public | posts | user_id | integer | 32 | 0 | 2 | null | integer | pg_catalog | int4 | null | NO | NO | null | null
--   public | posts | title | text | null | null | null | null | text | pg_catalog | text | null | NO | NO | null | null
--   public | posts | body | text | null | null | null | null | text | pg_catalog | text | ''::text | NO | NO | null | null
--   public | posts | views | integer | 32 | 0 | 2 | null | integer | pg_catalog | int4 | 0 | NO | NO | null | null
--   public | posts | published | boolean | null | null | null | null | boolean | pg_catalog | bool | false | NO | NO | null | null
--   public | posts | created_at | timestamp(6) with time zone | null | null | null | 6 | timestamp with time zone | pg_catalog | timestamptz | CURRENT_TIMESTAMP | NO | NO | null | null
--   public | samples | id | integer | 32 | 0 | 2 | null | integer | pg_catalog | int4 | null | NO | NO | null | null
--   public | samples | token | uuid | null | null | null | null | uuid | pg_catalog | uuid | null | YES | NO | null | null
--   public | samples | day | date | null | null | null | 0 | date | pg_catalog | date | null | YES | NO | null | null
--   public | samples | at | timestamp(6) with time zone | null | null | null | 6 | timestamp with time zone | pg_catalog | timestamptz | null | YES | NO | null | null
--   public | samples | wall | timestamp(6) without time zone | null | null | null | 6 | timestamp without time zone | pg_catalog | timestamp | null | YES | NO | null | null
--   public | samples | price | numeric(10,2) | 10 | 2 | 10 | null | numeric | pg_catalog | numeric | null | YES | NO | null | null
--   public | samples | ratio | double precision | 53 | null | 2 | null | double precision | pg_catalog | float8 | null | YES | NO | null | null
--   public | samples | big | bigint | 64 | 0 | 2 | null | bigint | pg_catalog | int8 | null | YES | NO | null | null
--   public | samples | flag | boolean | null | null | null | null | boolean | pg_catalog | bool | null | YES | NO | null | null
--   public | samples | doc | jsonb | null | null | null | null | jsonb | pg_catalog | jsonb | null | YES | NO | null | null
--   public | samples | words | text[] | null | null | null | null | ARRAY | pg_catalog | _text | null | YES | NO | null | null
--   and 12 more

-- ---- query 12, prepared
SELECT
                con.oid         AS "con_id",
                att2.attname    AS "child_column",
                cl.relname      AS "parent_table",
                att.attname     AS "parent_column",
                con.confdeltype,
                con.confupdtype,
                rel_ns.nspname  AS "referenced_schema_name",
                conname         AS constraint_name,
                child,
                parent,
                table_name,
                namespace,
                condeferrable,
                condeferred
            FROM (SELECT
                        ns.nspname AS "namespace",
                        unnest(con1.conkey)                AS "parent",
                        unnest(con1.confkey)                AS "child",
                        cl.relname                          AS table_name,
                        ns.nspname                          AS schema_name,
                        generate_subscripts(con1.conkey, 1) AS colidx,
                        con1.oid,
                        con1.confrelid,
                        con1.conrelid,
                        con1.conname,
                        con1.confdeltype,
                        con1.confupdtype,
                        con1.condeferrable                  AS condeferrable,
                        con1.condeferred                    AS condeferred
                FROM pg_class cl
                        join pg_constraint con1 on con1.conrelid = cl.oid
                        join pg_namespace ns on cl.relnamespace = ns.oid
                WHERE
                    ns.nspname = ANY ( $1 )
                    and con1.contype = 'f'
                ORDER BY colidx
                ) con
                    JOIN pg_attribute att on att.attrelid = con.confrelid and att.attnum = con.child
                    JOIN pg_class cl on cl.oid = con.confrelid
                    JOIN pg_attribute att2 on att2.attrelid = con.conrelid and att2.attnum = con.parent
                    JOIN pg_class rel_cl on con.confrelid = rel_cl.oid
                    JOIN pg_namespace rel_ns on rel_cl.relnamespace = rel_ns.oid
            ORDER BY namespace, table_name, constraint_name, con_id, con.colidx;
-- with ["{public}"]
-- SELECT 5: con_id | child_column | parent_table | parent_column | confdeltype | confupdtype | referenced_schema_name | constraint_name | child | parent | table_name | namespace | condeferrable | condeferred
--   16635 | post_id | posts | id | c | c | public | comments_post_id_fkey | 1 | 2 | comments | public | False | False
--   16640 | user_id | users | id | r | c | public | comments_user_id_fkey | 1 | 3 | comments | public | False | False
--   16625 | post_id | posts | id | c | c | public | post_tags_post_id_fkey | 1 | 1 | post_tags | public | False | False
--   16630 | tag_id | tags | id | c | c | public | post_tags_tag_id_fkey | 1 | 2 | post_tags | public | False | False
--   16620 | user_id | users | id | c | c | public | posts_user_id_fkey | 1 | 2 | posts | public | False | False

-- ---- query 13, prepared
WITH rawindex AS (
    SELECT
        indrelid, 
        indexrelid,
        indisunique,
        indisprimary,
        indpred,
        unnest(indkey) AS indkeyid,
        generate_subscripts(indkey, 1) AS indkeyidx,
        unnest(indclass) AS indclass,
        unnest(indoption) AS indoption
    FROM pg_index -- https://www.postgresql.org/docs/current/catalog-pg-index.html
    WHERE
        NOT indisexclusion -- filter out exclusion constraints
)
SELECT
    schemainfo.nspname AS namespace,
    indexinfo.relname AS index_name,
    tableinfo.relname AS table_name,
    columninfo.attname AS column_name,
    rawindex.indisunique AS is_unique,
    rawindex.indisprimary AS is_primary_key,
    rawindex.indkeyidx AS column_index,
    opclass.opcname AS opclass,
    opclass.opcdefault AS opcdefault,
    indexaccess.amname AS index_algo,
    CASE rawindex.indoption & 1
        WHEN 1 THEN 'DESC'
        ELSE 'ASC' END
        AS column_order,
    CASE rawindex.indoption & 2
        WHEN 2 THEN true
        ELSE false END
        AS nulls_first,
    pc.condeferrable AS condeferrable,
    pc.condeferred AS condeferred,
    pg_get_expr(rawindex.indpred, rawindex.indrelid) AS predicate
FROM
    rawindex
    INNER JOIN pg_class AS tableinfo ON tableinfo.oid = rawindex.indrelid
    INNER JOIN pg_class AS indexinfo ON indexinfo.oid = rawindex.indexrelid
    INNER JOIN pg_namespace AS schemainfo ON schemainfo.oid = tableinfo.relnamespace
    LEFT JOIN pg_attribute AS columninfo
        ON columninfo.attrelid = tableinfo.oid AND columninfo.attnum = rawindex.indkeyid
    INNER JOIN pg_am AS indexaccess ON indexaccess.oid = indexinfo.relam
    LEFT JOIN pg_opclass AS opclass -- left join because crdb has no opclasses
        ON opclass.oid = rawindex.indclass
    LEFT JOIN pg_constraint pc ON rawindex.indexrelid = pc.conindid AND pc.contype <> 'f'
WHERE schemainfo.nspname = ANY ( $1 )
ORDER BY namespace, table_name, index_name, column_index;
-- with ["{public}"]
-- SELECT 12: namespace | index_name | table_name | column_name | is_unique | is_primary_key | column_index | opclass | opcdefault | index_algo | column_order | nulls_first | condeferrable | condeferred | predicate
--   public | comments_pkey | comments | id | True | True | 0 | int4_ops | True | btree | ASC | False | False | False | null
--   public | post_tags_pkey | post_tags | post_id | True | True | 0 | int4_ops | True | btree | ASC | False | False | False | null
--   public | post_tags_pkey | post_tags | tag_id | True | True | 1 | int4_ops | True | btree | ASC | False | False | False | null
--   public | posts_pkey | posts | id | True | True | 0 | int4_ops | True | btree | ASC | False | False | False | null
--   public | posts_user_id_idx | posts | user_id | False | False | 0 | int4_ops | True | btree | ASC | False | null | null | null
--   public | samples_pkey | samples | id | True | True | 0 | int4_ops | True | btree | ASC | False | False | False | null
--   public | tags_name_key | tags | name | True | False | 0 | text_ops | True | btree | ASC | False | null | null | null
--   public | tags_pkey | tags | id | True | True | 0 | int4_ops | True | btree | ASC | False | False | False | null
--   public | tickets_pkey | tickets | id | True | True | 0 | int4_ops | True | btree | ASC | False | False | False | null
--   public | users_email_key | users | email | True | False | 0 | text_ops | True | btree | ASC | False | null | null | null
--   public | users_name_idx | users | name | False | False | 0 | text_ops | True | btree | ASC | False | null | null | null
--   public | users_pkey | users | id | True | True | 0 | int4_ops | True | btree | ASC | False | False | False | null

-- ---- query 14, prepared
SELECT p.proname AS name, n.nspname as namespace,
                CASE WHEN l.lanname = 'internal' THEN p.prosrc
                     ELSE pg_get_functiondef(p.oid)
                     END as definition
            FROM pg_proc p
            LEFT JOIN pg_namespace n ON p.pronamespace = n.oid
            LEFT JOIN pg_language l ON p.prolang = l.oid
            WHERE n.nspname = ANY ( $1 );
-- with ["{public}"]
-- SELECT 0: name | namespace | definition

-- ---- query 15, prepared
SELECT
    ext.extname AS extension_name,
    ext.extversion AS extension_version,
    ext.extrelocatable AS extension_relocatable,
    pn.nspname AS extension_schema
FROM pg_extension ext
INNER JOIN pg_namespace pn ON ext.extnamespace = pn.oid
ORDER BY ext.extname ASC;
-- SELECT 1: extension_name | extension_version | extension_relocatable | extension_schema
--   plpgsql | 1.0 | False | pg_catalog

-- ---- query 16, prepared
SELECT
                  sequence_name,
                  sequence_schema AS namespace,
                  start_value::INT8,
                  minimum_value::INT8 AS min_value,
                  maximum_value::INT8 AS max_value,
                  increment::INT8 AS increment_by,
                  (CASE cycle_option WHEN 'yes' THEN TRUE ELSE FALSE END) AS cycle,
                  0::INT8 AS cache_size
              FROM information_schema.sequences
              WHERE sequence_schema = ANY ( $1 )
              ORDER BY sequence_name;
-- with ["{public}"]
-- SELECT 4: sequence_name | namespace | start_value | min_value | max_value | increment_by | cycle | cache_size
--   comments_id_seq | public | 1 | 1 | 2147483647 | 1 | False | 0
--   posts_id_seq | public | 1 | 1 | 2147483647 | 1 | False | 0
--   tags_id_seq | public | 1 | 1 | 2147483647 | 1 | False | 0
--   users_id_seq | public | 1 | 1 | 2147483647 | 1 | False | 0
-- again: 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 1, 2, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 3, 4, 3, 4

-- ======== prisma db pull
-- again: 1, 2, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16

-- ======== prisma db push, nothing to do
-- again: 1, 2, 1, 2, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16

-- ======== prisma migrate reset
-- again: 1, 2, 1, 2, 3, 4

-- ======== prisma db push, forced
-- again: 1, 2, 1, 2, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16

-- ======== prisma db push, a new column
-- again: 1, 2, 1, 2, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16
