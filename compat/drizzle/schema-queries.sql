-- What the tools of drizzle ask about the tables, with the answers of stock Postgres 19 for the blog app.
-- Written by: scripts/compat.sh --schema drizzle

-- ======== drizzle-kit pull

-- ---- query 1, simple
SELECT 
    n.nspname AS table_schema, 
    c.relname AS table_name, 
    CASE 
        WHEN c.relkind = 'r' THEN 'table'
        WHEN c.relkind = 'v' THEN 'view'
        WHEN c.relkind = 'm' THEN 'materialized_view'
    END AS type,
	c.relrowsecurity AS rls_enabled
FROM 
    pg_catalog.pg_class c
JOIN 
    pg_catalog.pg_namespace n ON n.oid = c.relnamespace
WHERE 
	c.relkind IN ('r', 'v', 'm') 
     AND n.nspname = 'public';
-- SELECT 7: table_schema | table_name | type | rls_enabled
--   public | samples | table | f
--   public | tickets | table | f
--   public | posts | table | f
--   public | comments | table | f
--   public | post_tags | table | f
--   public | tags | table | f
--   public | users | table | f

-- ---- query 2, simple
select s.nspname as table_schema
  from pg_catalog.pg_namespace s
  join pg_catalog.pg_user u on u.usesysid = s.nspowner
  where nspname not in ('information_schema', 'pg_catalog', 'public')
        and nspname not like 'pg_toast%'
        and nspname not like 'pg_temp_%'
  order by table_schema;
-- SELECT 1: table_schema
--   drizzle

-- ---- query 3, simple
select schemaname, sequencename, start_value, min_value, max_value, increment_by, cycle, cache_size from pg_sequences as seq WHERE schemaname = 'public';
-- SELECT 4: schemaname | sequencename | start_value | min_value | max_value | increment_by | cycle | cache_size
--   public | comments_id_seq | 1 | 1 | 2147483647 | 1 | f | 1
--   public | posts_id_seq | 1 | 1 | 2147483647 | 1 | f | 1
--   public | tags_id_seq | 1 | 1 | 2147483647 | 1 | f | 1
--   public | users_id_seq | 1 | 1 | 2147483647 | 1 | f | 1

-- ---- query 4, simple
select n.nspname as enum_schema,
  t.typname as enum_name,
  e.enumlabel as enum_value,
  e.enumsortorder as sort_order
  from pg_type t
  join pg_enum e on t.oid = e.enumtypid
  join pg_catalog.pg_namespace n ON n.oid = t.typnamespace
   WHERE n.nspname = 'public'
  order by enum_schema, enum_name, sort_order;
-- SELECT 2: enum_schema | enum_name | enum_value | sort_order
--   public | ticket_state | open | 1
--   public | ticket_state | closed | 2

-- ---- query 5, simple
SELECT rolname, rolinherit, rolcreatedb, rolcreaterole FROM pg_roles;
-- SELECT 17: rolname | rolinherit | rolcreatedb | rolcreaterole
--   postgres | t | t | t
--   pg_database_owner | t | f | f
--   pg_read_all_data | t | f | f
--   pg_write_all_data | t | f | f
--   pg_monitor | t | f | f
--   pg_read_all_settings | t | f | f
--   pg_read_all_stats | t | f | f
--   pg_stat_scan_tables | t | f | f
--   pg_read_server_files | t | f | f
--   pg_write_server_files | t | f | f
--   pg_execute_server_program | t | f | f
--   pg_signal_backend | t | f | f
--   pg_checkpoint | t | f | f
--   pg_maintain | t | f | f
--   pg_use_reserved_connections | t | f | f
--   pg_create_subscription | t | f | f
--   pg_signal_autovacuum_worker | t | f | f

-- ---- query 6, simple
SELECT schemaname, tablename, policyname as name, permissive as "as", roles as to, cmd as for, qual as using, with_check as "withCheck" FROM pg_policies WHERE schemaname = 'public';
-- SELECT 0: schemaname | tablename | name | as | to | for | using | withCheck

-- ---- query 7, simple
SELECT 
    a.attrelid::regclass::text AS table_name,  -- Table, view, or materialized view name
    a.attname AS column_name,   -- Column name
    CASE 
        WHEN NOT a.attisdropped THEN 
            CASE 
                WHEN a.attnotnull THEN 'NO'
                ELSE 'YES'
            END 
        ELSE NULL 
    END AS is_nullable,  -- NULL or NOT NULL constraint
    a.attndims AS array_dimensions,  -- Array dimensions
    CASE 
        WHEN a.atttypid = ANY ('{int,int8,int2}'::regtype[]) 
        AND EXISTS (
            SELECT FROM pg_attrdef ad
            WHERE ad.adrelid = a.attrelid 
            AND ad.adnum = a.attnum 
            AND pg_get_expr(ad.adbin, ad.adrelid) = 'nextval(''' 
                || pg_get_serial_sequence(a.attrelid::regclass::text, a.attname)::regclass || '''::regclass)'
        )
        THEN CASE a.atttypid
            WHEN 'int'::regtype THEN 'serial'
            WHEN 'int8'::regtype THEN 'bigserial'
            WHEN 'int2'::regtype THEN 'smallserial'
        END
        ELSE format_type(a.atttypid, a.atttypmod)
    END AS data_type,  -- Column data type
--    ns.nspname AS type_schema,  -- Schema name
    pg_get_serial_sequence('"public"."samples"', a.attname)::regclass AS seq_name,  -- Serial sequence (if any)
    c.column_default,  -- Column default value
    c.data_type AS additional_dt,  -- Data type from information_schema
    c.udt_name AS enum_name,  -- Enum type (if applicable)
    c.is_generated,  -- Is it a generated column?
    c.generation_expression,  -- Generation expression (if generated)
    c.is_identity,  -- Is it an identity column?
    c.identity_generation,  -- Identity generation strategy (ALWAYS or BY DEFAULT)
    c.identity_start,  -- Start value of identity column
    c.identity_increment,  -- Increment for identity column
    c.identity_maximum,  -- Maximum value for identity column
    c.identity_minimum,  -- Minimum value for identity column
    c.identity_cycle,  -- Does the identity column cycle?
    enum_ns.nspname AS type_schema  -- Schema of the enum type
FROM 
    pg_attribute a
JOIN 
    pg_class cls ON cls.oid = a.attrelid  -- Join pg_class to get table/view/materialized view info
JOIN 
    pg_namespace ns ON ns.oid = cls.relnamespace  -- Join namespace to get schema info
LEFT JOIN 
    information_schema.columns c ON c.column_name = a.attname 
        AND c.table_schema = ns.nspname 
        AND c.table_name = cls.relname  -- Match schema and table/view name
LEFT JOIN 
    pg_type enum_t ON enum_t.oid = a.atttypid  -- Join to get the type info
LEFT JOIN 
    pg_namespace enum_ns ON enum_ns.oid = enum_t.typnamespace  -- Join to get the enum schema
WHERE 
    a.attnum > 0  -- Valid column numbers only
    AND NOT a.attisdropped  -- Skip dropped columns
    AND cls.relkind IN ('r', 'v', 'm')  -- Include regular tables ('r'), views ('v'), and materialized views ('m')
    AND ns.nspname = 'public'  -- Filter by schema
    AND cls.relname = 'samples'  -- Filter by table name
ORDER BY 
    a.attnum;  -- Order by column number;
-- SELECT 12: table_name | column_name | is_nullable | array_dimensions | data_type | seq_name | column_default | additional_dt | enum_name | is_generated | generation_expression | is_identity | identity_generation | identity_start | identity_increment | identity_maximum | identity_minimum | identity_cycle | type_schema
--   samples | id | NO | 0 | integer | null | null | integer | int4 | NEVER | null | NO | null | null | null | null | null | NO | pg_catalog
--   samples | token | YES | 0 | uuid | null | null | uuid | uuid | NEVER | null | NO | null | null | null | null | null | NO | pg_catalog
--   samples | day | YES | 0 | date | null | null | date | date | NEVER | null | NO | null | null | null | null | null | NO | pg_catalog
--   samples | at | YES | 0 | timestamp with time zone | null | null | timestamp with time zone | timestamptz | NEVER | null | NO | null | null | null | null | null | NO | pg_catalog
--   samples | wall | YES | 0 | timestamp without time zone | null | null | timestamp without time zone | timestamp | NEVER | null | NO | null | null | null | null | null | NO | pg_catalog
--   samples | price | YES | 0 | numeric(10,2) | null | null | numeric | numeric | NEVER | null | NO | null | null | null | null | null | NO | pg_catalog
--   samples | ratio | YES | 0 | double precision | null | null | double precision | float8 | NEVER | null | NO | null | null | null | null | null | NO | pg_catalog
--   samples | big | YES | 0 | bigint | null | null | bigint | int8 | NEVER | null | NO | null | null | null | null | null | NO | pg_catalog
--   samples | flag | YES | 0 | boolean | null | null | boolean | bool | NEVER | null | NO | null | null | null | null | null | NO | pg_catalog
--   samples | doc | YES | 0 | jsonb | null | null | jsonb | jsonb | NEVER | null | NO | null | null | null | null | null | NO | pg_catalog
--   samples | words | YES | 1 | text[] | null | null | ARRAY | _text | NEVER | null | NO | null | null | null | null | null | NO | pg_catalog
--   samples | numbers | YES | 1 | integer[] | null | null | ARRAY | _int4 | NEVER | null | NO | null | null | null | null | null | NO | pg_catalog

-- ---- query 8: query 7 with '"public"."tickets"' for '"public"."samples"', 'tickets' for 'samples'
-- SELECT 3: table_name | column_name | is_nullable | array_dimensions | data_type | seq_name | column_default | additional_dt | enum_name | is_generated | generation_expression | is_identity | identity_generation | identity_start | identity_increment | identity_maximum | identity_minimum | identity_cycle | type_schema
--   tickets | id | NO | 0 | integer | null | null | integer | int4 | NEVER | null | NO | null | null | null | null | null | NO | pg_catalog
--   tickets | title | NO | 0 | text | null | null | text | text | NEVER | null | NO | null | null | null | null | null | NO | pg_catalog
--   tickets | state | NO | 0 | ticket_state | null | 'open'::ticket_state | USER-DEFINED | ticket_state | NEVER | null | NO | null | null | null | null | null | NO | public

-- ---- query 9: query 7 with '"public"."posts"' for '"public"."samples"', 'posts' for 'samples'
-- SELECT 7: table_name | column_name | is_nullable | array_dimensions | data_type | seq_name | column_default | additional_dt | enum_name | is_generated | generation_expression | is_identity | identity_generation | identity_start | identity_increment | identity_maximum | identity_minimum | identity_cycle | type_schema
--   posts | id | NO | 0 | serial | posts_id_seq | nextval('posts_id_seq'::regclass) | integer | int4 | NEVER | null | NO | null | null | null | null | null | NO | pg_catalog
--   posts | user_id | NO | 0 | integer | null | null | integer | int4 | NEVER | null | NO | null | null | null | null | null | NO | pg_catalog
--   posts | title | NO | 0 | text | null | null | text | text | NEVER | null | NO | null | null | null | null | null | NO | pg_catalog
--   posts | body | NO | 0 | text | null | ''::text | text | text | NEVER | null | NO | null | null | null | null | null | NO | pg_catalog
--   posts | views | NO | 0 | integer | null | 0 | integer | int4 | NEVER | null | NO | null | null | null | null | null | NO | pg_catalog
--   posts | published | NO | 0 | boolean | null | false | boolean | bool | NEVER | null | NO | null | null | null | null | null | NO | pg_catalog
--   posts | created_at | NO | 0 | timestamp with time zone | null | now() | timestamp with time zone | timestamptz | NEVER | null | NO | null | null | null | null | null | NO | pg_catalog

-- ---- query 10: query 7 with '"public"."comments"' for '"public"."samples"', 'comments' for 'samples'
-- SELECT 5: table_name | column_name | is_nullable | array_dimensions | data_type | seq_name | column_default | additional_dt | enum_name | is_generated | generation_expression | is_identity | identity_generation | identity_start | identity_increment | identity_maximum | identity_minimum | identity_cycle | type_schema
--   comments | id | NO | 0 | serial | comments_id_seq | nextval('comments_id_seq'::regclass) | integer | int4 | NEVER | null | NO | null | null | null | null | null | NO | pg_catalog
--   comments | post_id | NO | 0 | integer | null | null | integer | int4 | NEVER | null | NO | null | null | null | null | null | NO | pg_catalog
--   comments | user_id | NO | 0 | integer | null | null | integer | int4 | NEVER | null | NO | null | null | null | null | null | NO | pg_catalog
--   comments | body | NO | 0 | text | null | null | text | text | NEVER | null | NO | null | null | null | null | null | NO | pg_catalog
--   comments | created_at | NO | 0 | timestamp with time zone | null | now() | timestamp with time zone | timestamptz | NEVER | null | NO | null | null | null | null | null | NO | pg_catalog

-- ---- query 11: query 7 with '"public"."post_tags"' for '"public"."samples"', 'post_tags' for 'samples'
-- SELECT 2: table_name | column_name | is_nullable | array_dimensions | data_type | seq_name | column_default | additional_dt | enum_name | is_generated | generation_expression | is_identity | identity_generation | identity_start | identity_increment | identity_maximum | identity_minimum | identity_cycle | type_schema
--   post_tags | post_id | NO | 0 | integer | null | null | integer | int4 | NEVER | null | NO | null | null | null | null | null | NO | pg_catalog
--   post_tags | tag_id | NO | 0 | integer | null | null | integer | int4 | NEVER | null | NO | null | null | null | null | null | NO | pg_catalog

-- ---- query 12: query 7 with '"public"."tags"' for '"public"."samples"', 'tags' for 'samples'
-- SELECT 2: table_name | column_name | is_nullable | array_dimensions | data_type | seq_name | column_default | additional_dt | enum_name | is_generated | generation_expression | is_identity | identity_generation | identity_start | identity_increment | identity_maximum | identity_minimum | identity_cycle | type_schema
--   tags | id | NO | 0 | serial | tags_id_seq | nextval('tags_id_seq'::regclass) | integer | int4 | NEVER | null | NO | null | null | null | null | null | NO | pg_catalog
--   tags | name | NO | 0 | text | null | null | text | text | NEVER | null | NO | null | null | null | null | null | NO | pg_catalog

-- ---- query 13: query 7 with '"public"."users"' for '"public"."samples"', 'users' for 'samples'
-- SELECT 6: table_name | column_name | is_nullable | array_dimensions | data_type | seq_name | column_default | additional_dt | enum_name | is_generated | generation_expression | is_identity | identity_generation | identity_start | identity_increment | identity_maximum | identity_minimum | identity_cycle | type_schema
--   users | id | NO | 0 | serial | users_id_seq | nextval('users_id_seq'::regclass) | integer | int4 | NEVER | null | NO | null | null | null | null | null | NO | pg_catalog
--   users | email | NO | 0 | character varying(200) | null | null | character varying | varchar | NEVER | null | NO | null | null | null | null | null | NO | pg_catalog
--   users | name | NO | 0 | text | null | null | text | text | NEVER | null | NO | null | null | null | null | null | NO | pg_catalog
--   users | score | NO | 0 | integer | null | 0 | integer | int4 | NEVER | null | NO | null | null | null | null | null | NO | pg_catalog
--   users | created_at | NO | 0 | timestamp with time zone | null | now() | timestamp with time zone | timestamptz | NEVER | null | NO | null | null | null | null | null | NO | pg_catalog
--   users | bio | YES | 0 | text | null | null | text | text | NEVER | null | NO | null | null | null | null | null | NO | pg_catalog

-- ---- query 14, simple
SELECT c.column_name, c.data_type, constraint_type, constraint_name, constraint_schema
      FROM information_schema.table_constraints tc
      JOIN information_schema.constraint_column_usage AS ccu USING (constraint_schema, constraint_name)
      JOIN information_schema.columns AS c ON c.table_schema = tc.constraint_schema
        AND tc.table_name = c.table_name AND ccu.column_name = c.column_name
      WHERE tc.table_name = 'samples' and constraint_schema = 'public';
-- SELECT 2: column_name | data_type | constraint_type | constraint_name | constraint_schema
--   id | integer | CHECK | samples_id_not_null | public
--   id | integer | PRIMARY KEY | samples_pkey | public

-- ---- query 15: query 14 with 'tickets' for 'samples'
-- SELECT 4: column_name | data_type | constraint_type | constraint_name | constraint_schema
--   id | integer | CHECK | tickets_id_not_null | public
--   title | text | CHECK | tickets_title_not_null | public
--   state | USER-DEFINED | CHECK | tickets_state_not_null | public
--   id | integer | PRIMARY KEY | tickets_pkey | public

-- ---- query 16: query 14 with 'posts' for 'samples'
-- SELECT 9: column_name | data_type | constraint_type | constraint_name | constraint_schema
--   id | integer | CHECK | posts_id_not_null | public
--   user_id | integer | CHECK | posts_user_id_not_null | public
--   title | text | CHECK | posts_title_not_null | public
--   body | text | CHECK | posts_body_not_null | public
--   views | integer | CHECK | posts_views_not_null | public
--   published | boolean | CHECK | posts_published_not_null | public
--   created_at | timestamp with time zone | CHECK | posts_created_at_not_null | public
--   id | integer | PRIMARY KEY | posts_pkey | public
--   id | integer | FOREIGN KEY | posts_user_id_users_id_fk | public

-- ---- query 17: query 14 with 'comments' for 'samples'
-- SELECT 8: column_name | data_type | constraint_type | constraint_name | constraint_schema
--   id | integer | CHECK | comments_id_not_null | public
--   post_id | integer | CHECK | comments_post_id_not_null | public
--   user_id | integer | CHECK | comments_user_id_not_null | public
--   body | text | CHECK | comments_body_not_null | public
--   created_at | timestamp with time zone | CHECK | comments_created_at_not_null | public
--   id | integer | PRIMARY KEY | comments_pkey | public
--   id | integer | FOREIGN KEY | comments_post_id_posts_id_fk | public
--   id | integer | FOREIGN KEY | comments_user_id_users_id_fk | public

-- ---- query 18: query 14 with 'post_tags' for 'samples'
-- SELECT 4: column_name | data_type | constraint_type | constraint_name | constraint_schema
--   post_id | integer | CHECK | post_tags_post_id_not_null | public
--   tag_id | integer | CHECK | post_tags_tag_id_not_null | public
--   tag_id | integer | PRIMARY KEY | post_tags_post_id_tag_id_pk | public
--   post_id | integer | PRIMARY KEY | post_tags_post_id_tag_id_pk | public

-- ---- query 19: query 14 with 'tags' for 'samples'
-- SELECT 4: column_name | data_type | constraint_type | constraint_name | constraint_schema
--   id | integer | CHECK | tags_id_not_null | public
--   name | text | CHECK | tags_name_not_null | public
--   id | integer | PRIMARY KEY | tags_pkey | public
--   name | text | UNIQUE | tags_name_unique | public

-- ---- query 20: query 14 with 'users' for 'samples'
-- SELECT 7: column_name | data_type | constraint_type | constraint_name | constraint_schema
--   id | integer | CHECK | users_id_not_null | public
--   email | character varying | CHECK | users_email_not_null | public
--   name | text | CHECK | users_name_not_null | public
--   score | integer | CHECK | users_score_not_null | public
--   created_at | timestamp with time zone | CHECK | users_created_at_not_null | public
--   id | integer | PRIMARY KEY | users_pkey | public
--   email | character varying | UNIQUE | users_email_unique | public

-- ---- query 21, simple
SELECT 
						tc.constraint_name,
						tc.constraint_type,
						pg_get_constraintdef(con.oid) AS constraint_definition
					FROM 
						information_schema.table_constraints AS tc
						JOIN pg_constraint AS con 
							ON tc.constraint_name = con.conname
							AND con.conrelid = (
								SELECT oid 
								FROM pg_class 
								WHERE relname = tc.table_name 
								AND relnamespace = (
									SELECT oid 
									FROM pg_namespace 
									WHERE nspname = tc.constraint_schema
								)
							)
					WHERE 
						tc.table_name = 'samples'
						AND tc.constraint_schema = 'public'
						AND tc.constraint_type = 'CHECK'
						AND con.contype = 'c';
-- SELECT 0: constraint_name | constraint_type | constraint_definition

-- ---- query 22: query 21 with 'tickets' for 'samples'
-- SELECT 0: constraint_name | constraint_type | constraint_definition

-- ---- query 23: query 21 with 'posts' for 'samples'
-- SELECT 0: constraint_name | constraint_type | constraint_definition

-- ---- query 24: query 21 with 'comments' for 'samples'
-- SELECT 0: constraint_name | constraint_type | constraint_definition

-- ---- query 25: query 21 with 'post_tags' for 'samples'
-- SELECT 0: constraint_name | constraint_type | constraint_definition

-- ---- query 26: query 21 with 'tags' for 'samples'
-- SELECT 0: constraint_name | constraint_type | constraint_definition

-- ---- query 27: query 21 with 'users' for 'samples'
-- SELECT 0: constraint_name | constraint_type | constraint_definition

-- ---- query 28, simple
SELECT
            con.contype AS constraint_type,
            nsp.nspname AS constraint_schema,
            con.conname AS constraint_name,
            rel.relname AS table_name,
            att.attname AS column_name,
            fnsp.nspname AS foreign_table_schema,
            frel.relname AS foreign_table_name,
            fatt.attname AS foreign_column_name,
            CASE con.confupdtype
              WHEN 'a' THEN 'NO ACTION'
              WHEN 'r' THEN 'RESTRICT'
              WHEN 'n' THEN 'SET NULL'
              WHEN 'c' THEN 'CASCADE'
              WHEN 'd' THEN 'SET DEFAULT'
            END AS update_rule,
            CASE con.confdeltype
              WHEN 'a' THEN 'NO ACTION'
              WHEN 'r' THEN 'RESTRICT'
              WHEN 'n' THEN 'SET NULL'
              WHEN 'c' THEN 'CASCADE'
              WHEN 'd' THEN 'SET DEFAULT'
            END AS delete_rule
          FROM
            pg_catalog.pg_constraint con
            JOIN pg_catalog.pg_class rel ON rel.oid = con.conrelid
            JOIN pg_catalog.pg_namespace nsp ON nsp.oid = con.connamespace
            LEFT JOIN pg_catalog.pg_attribute att ON att.attnum = ANY (con.conkey)
              AND att.attrelid = con.conrelid
            LEFT JOIN pg_catalog.pg_class frel ON frel.oid = con.confrelid
            LEFT JOIN pg_catalog.pg_namespace fnsp ON fnsp.oid = frel.relnamespace
            LEFT JOIN pg_catalog.pg_attribute fatt ON fatt.attnum = ANY (con.confkey)
              AND fatt.attrelid = con.confrelid
          WHERE
            nsp.nspname = 'public'
            AND rel.relname = 'samples'
            AND con.contype IN ('f');
-- SELECT 0: constraint_type | constraint_schema | constraint_name | table_name | column_name | foreign_table_schema | foreign_table_name | foreign_column_name | update_rule | delete_rule

-- ---- query 29: query 28 with 'tickets' for 'samples'
-- SELECT 0: constraint_type | constraint_schema | constraint_name | table_name | column_name | foreign_table_schema | foreign_table_name | foreign_column_name | update_rule | delete_rule

-- ---- query 30: query 28 with 'posts' for 'samples'
-- SELECT 1: constraint_type | constraint_schema | constraint_name | table_name | column_name | foreign_table_schema | foreign_table_name | foreign_column_name | update_rule | delete_rule
--   f | public | posts_user_id_users_id_fk | posts | user_id | public | users | id | NO ACTION | CASCADE

-- ---- query 31: query 28 with 'comments' for 'samples'
-- SELECT 2: constraint_type | constraint_schema | constraint_name | table_name | column_name | foreign_table_schema | foreign_table_name | foreign_column_name | update_rule | delete_rule
--   f | public | comments_post_id_posts_id_fk | comments | post_id | public | posts | id | NO ACTION | CASCADE
--   f | public | comments_user_id_users_id_fk | comments | user_id | public | users | id | NO ACTION | NO ACTION

-- ---- query 32: query 28 with 'post_tags' for 'samples'
-- SELECT 2: constraint_type | constraint_schema | constraint_name | table_name | column_name | foreign_table_schema | foreign_table_name | foreign_column_name | update_rule | delete_rule
--   f | public | post_tags_post_id_posts_id_fk | post_tags | post_id | public | posts | id | NO ACTION | CASCADE
--   f | public | post_tags_tag_id_tags_id_fk | post_tags | tag_id | public | tags | id | NO ACTION | CASCADE

-- ---- query 33: query 28 with 'tags' for 'samples'
-- SELECT 0: constraint_type | constraint_schema | constraint_name | table_name | column_name | foreign_table_schema | foreign_table_name | foreign_column_name | update_rule | delete_rule

-- ---- query 34: query 28 with 'users' for 'samples'
-- SELECT 0: constraint_type | constraint_schema | constraint_name | table_name | column_name | foreign_table_schema | foreign_table_name | foreign_column_name | update_rule | delete_rule

-- ---- query 35, simple
SELECT  DISTINCT ON (t.relname, ic.relname, k.i) t.relname as table_name, ic.relname AS indexname,
        k.i AS index_order,
        i.indisunique as is_unique,
        am.amname as method,
        ic.reloptions as with,
        coalesce(a.attname, pg_get_indexdef(i.indexrelid, k.i, false)) AS column_name,
          CASE
        WHEN pg_get_expr(i.indexprs, i.indrelid) IS NOT NULL THEN 1
        ELSE 0
    END AS is_expression,
        i.indoption[k.i-1] & 1 = 1 AS descending,
        i.indoption[k.i-1] & 2 = 2 AS nulls_first,
        pg_get_expr(
                              i.indpred,
                              i.indrelid
                          ) as where,
         opc.opcname
      FROM pg_class t
          LEFT JOIN pg_index i ON t.oid = i.indrelid
          LEFT JOIN pg_class ic ON ic.oid = i.indexrelid
		  CROSS JOIN LATERAL (SELECT unnest(i.indkey), generate_subscripts(i.indkey, 1) + 1) AS k(attnum, i)
          LEFT JOIN pg_attribute AS a
            ON i.indrelid = a.attrelid AND k.attnum = a.attnum
          JOIN pg_namespace c on c.oid = t.relnamespace
        LEFT JOIN pg_am AS am ON ic.relam = am.oid
        JOIN pg_opclass opc ON opc.oid = ANY(i.indclass)
      WHERE
      c.nspname = 'public' AND
      t.relname = 'samples';
-- SELECT 1: table_name | indexname | index_order | is_unique | method | with | column_name | is_expression | descending | nulls_first | where | opcname
--   samples | samples_pkey | 1 | t | btree | null | id | 0 | f | f | null | int4_ops

-- ---- query 36: query 35 with 'tickets' for 'samples'
-- SELECT 1: table_name | indexname | index_order | is_unique | method | with | column_name | is_expression | descending | nulls_first | where | opcname
--   tickets | tickets_pkey | 1 | t | btree | null | id | 0 | f | f | null | int4_ops

-- ---- query 37: query 35 with 'posts' for 'samples'
-- SELECT 2: table_name | indexname | index_order | is_unique | method | with | column_name | is_expression | descending | nulls_first | where | opcname
--   posts | posts_pkey | 1 | t | btree | null | id | 0 | f | f | null | int4_ops
--   posts | posts_user_id | 1 | f | btree | null | user_id | 0 | f | f | null | int4_ops

-- ---- query 38: query 35 with 'comments' for 'samples'
-- SELECT 1: table_name | indexname | index_order | is_unique | method | with | column_name | is_expression | descending | nulls_first | where | opcname
--   comments | comments_pkey | 1 | t | btree | null | id | 0 | f | f | null | int4_ops

-- ---- query 39, prepared
SELECT conname AS primary_key
            FROM   pg_constraint join pg_class on (pg_class.oid = conrelid)
            WHERE  contype = 'p' 
            AND    connamespace = $1::regnamespace  
            AND    pg_class.relname = $2;
-- with ["public", "post_tags"]
-- SELECT 1: primary_key
--   post_tags_post_id_tag_id_pk

-- ---- query 40: query 35 with 'tags' for 'samples'
-- SELECT 2: table_name | indexname | index_order | is_unique | method | with | column_name | is_expression | descending | nulls_first | where | opcname
--   tags | tags_name_unique | 1 | t | btree | null | name | 0 | f | f | null | text_ops
--   tags | tags_pkey | 1 | t | btree | null | id | 0 | f | f | null | int4_ops

-- ---- query 41: query 35 with 'users' for 'samples'
-- SELECT 3: table_name | indexname | index_order | is_unique | method | with | column_name | is_expression | descending | nulls_first | where | opcname
--   users | users_email_unique | 1 | t | btree | null | email | 0 | f | f | null | text_ops
--   users | users_name | 1 | f | btree | null | name | 0 | f | f | null | text_ops
--   users | users_pkey | 1 | t | btree | null | id | 0 | f | f | null | int4_ops

-- ---- query 42, simple
SELECT
          idx.indexrelname AS index_name,
          idx.relname AS table_name,
          schemaname,
          CASE WHEN con.conname IS NOT NULL THEN 1 ELSE 0 END AS generated_by_constraint
        FROM
          pg_stat_user_indexes idx
        LEFT JOIN
          pg_constraint con ON con.conindid = idx.indexrelid
        WHERE idx.relname = 'samples' and schemaname = 'public'
        group by index_name, table_name,schemaname, generated_by_constraint;
-- SELECT 1: index_name | table_name | schemaname | generated_by_constraint
--   samples_pkey | samples | public | 1

-- ---- query 43: query 42 with 'tickets' for 'samples'
-- SELECT 1: index_name | table_name | schemaname | generated_by_constraint
--   tickets_pkey | tickets | public | 1

-- ---- query 44: query 42 with 'posts' for 'samples'
-- SELECT 2: index_name | table_name | schemaname | generated_by_constraint
--   posts_pkey | posts | public | 1
--   posts_user_id | posts | public | 0

-- ---- query 45: query 42 with 'comments' for 'samples'
-- SELECT 1: index_name | table_name | schemaname | generated_by_constraint
--   comments_pkey | comments | public | 1
-- again: 39

-- ---- query 46: query 42 with 'tags' for 'samples'
-- SELECT 2: index_name | table_name | schemaname | generated_by_constraint
--   tags_name_unique | tags | public | 1
--   tags_pkey | tags | public | 1

-- ---- query 47: query 42 with 'users' for 'samples'
-- SELECT 3: index_name | table_name | schemaname | generated_by_constraint
--   users_email_unique | users | public | 1
--   users_name | users | public | 0
--   users_pkey | users | public | 1

-- ---- query 48: query 35 with 'post_tags' for 'samples'
-- SELECT 2: table_name | indexname | index_order | is_unique | method | with | column_name | is_expression | descending | nulls_first | where | opcname
--   post_tags | post_tags_post_id_tag_id_pk | 1 | t | btree | null | post_id | 0 | f | f | null | int4_ops
--   post_tags | post_tags_post_id_tag_id_pk | 2 | t | btree | null | tag_id | 0 | f | f | null | int4_ops

-- ---- query 49: query 42 with 'post_tags' for 'samples'
-- SELECT 1: index_name | table_name | schemaname | generated_by_constraint
--   post_tags_post_id_tag_id_pk | post_tags | public | 1

-- ======== drizzle-kit push, nothing to do
-- again: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 39, 46, 47, 48, 49

-- ======== drizzle-kit push, into an empty database
-- again: 1, 2, 3, 4, 5, 6

-- ======== drizzle-kit push, a new column
-- again: 1, 2, 3, 4, 5, 6, 13, 11, 7, 8, 12, 9, 10, 20, 18, 14, 15, 19, 16, 17, 27, 25, 21, 22, 26, 23, 24, 34, 32, 28, 29, 33, 30, 31, 41, 39, 35, 36, 40, 37, 38, 47, 39, 42, 43, 46, 44, 45, 48, 49
