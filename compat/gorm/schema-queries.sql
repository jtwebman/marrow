-- What the tools of gorm ask about the tables, with the answers of stock Postgres 19 for the blog app.
-- Written by: scripts/compat.sh --schema gorm

-- ======== migrate

-- ---- query 1, prepared
SELECT count(*) FROM information_schema.tables WHERE table_schema = CURRENT_SCHEMA() AND table_name = $1 AND table_type = $2;
-- with ["users", "BASE TABLE"]
-- SELECT 1: count
--   0

-- query 1 with ["posts", "BASE TABLE"]
-- SELECT 1: count
--   0

-- query 1 with ["tags", "BASE TABLE"]
-- SELECT 1: count
--   0

-- query 1 with ["post_tags", "BASE TABLE"]
-- SELECT 1: count
--   0

-- query 1 with ["comments", "BASE TABLE"]
-- SELECT 1: count
--   0

-- query 1 with ["samples", "BASE TABLE"]
-- SELECT 1: count
--   0

-- query 1 with ["tickets", "BASE TABLE"]
-- SELECT 1: count
--   0

-- ======== change a table
-- query 1 again, with ["users", "BASE TABLE"]

-- ---- query 2, prepared
SELECT CURRENT_DATABASE();
-- SELECT 1: current_database
--   app

-- ---- query 3, prepared
SELECT c.column_name, c.is_nullable = 'YES', c.udt_name, c.character_maximum_length, c.numeric_precision, c.numeric_precision_radix, c.numeric_scale, c.datetime_precision, 8 * typlen, c.column_default, pd.description, c.identity_increment FROM information_schema.columns AS c JOIN pg_type AS pgt ON c.udt_name = pgt.typname LEFT JOIN pg_catalog.pg_description as pd ON pd.objsubid = c.ordinal_position AND pd.objoid = (SELECT oid FROM pg_catalog.pg_class WHERE relname = c.table_name AND relnamespace = (SELECT oid FROM pg_catalog.pg_namespace WHERE nspname = c.table_schema)) where table_catalog = $1 AND table_schema = CURRENT_SCHEMA() AND table_name = $2;
-- with ["app", "users"]
-- SELECT 6: column_name | ?column? | udt_name | character_maximum_length | numeric_precision | numeric_precision_radix | numeric_scale | datetime_precision | ?column? | column_default | description | identity_increment
--   id | False | int8 | null | 64 | 2 | 0 | null | 64 | nextval('users_id_seq'::regclass) | null | null
--   email | False | varchar | 200 | null | null | null | null | -8 | null | null | null
--   name | False | text | null | null | null | null | null | -8 | null | null | null
--   score | False | int8 | null | 64 | 2 | 0 | null | 64 | 0 | null | null
--   created_at | False | timestamptz | null | null | null | null | 6 | 64 | now() | null | null
--   updated_at | True | timestamptz | null | null | null | null | 6 | 64 | null | null | null

-- ---- query 4, prepared
SELECT constraint_name FROM information_schema.table_constraints tc JOIN information_schema.constraint_column_usage AS ccu USING (constraint_schema, constraint_catalog, table_name, constraint_name) JOIN information_schema.columns AS c ON c.table_schema = tc.constraint_schema AND tc.table_name = c.table_name AND ccu.column_name = c.column_name WHERE constraint_type IN ('PRIMARY KEY', 'UNIQUE') AND c.table_catalog = $1 AND c.table_schema = CURRENT_SCHEMA() AND c.table_name = $2 AND constraint_type = $3;
-- with ["app", "users", "UNIQUE"]
-- SELECT 0: constraint_name

-- ---- query 5, prepared
SELECT c.column_name, constraint_name, constraint_type FROM information_schema.table_constraints tc JOIN information_schema.constraint_column_usage AS ccu USING (constraint_schema, constraint_catalog, table_name, constraint_name) JOIN information_schema.columns AS c ON c.table_schema = tc.constraint_schema AND tc.table_name = c.table_name AND ccu.column_name = c.column_name WHERE constraint_type IN ('PRIMARY KEY', 'UNIQUE') AND c.table_catalog = $1 AND c.table_schema = CURRENT_SCHEMA() AND c.table_name = $2;
-- with ["app", "users"]
-- SELECT 1: column_name | constraint_name | constraint_type
--   id | users_pkey | PRIMARY KEY

-- ---- query 6, prepared
SELECT a.attname as column_name, format_type(a.atttypid, a.atttypmod) AS data_type	FROM pg_attribute a JOIN pg_class b ON a.attrelid = b.oid AND relnamespace = (SELECT oid FROM pg_catalog.pg_namespace WHERE nspname = CURRENT_SCHEMA())	WHERE a.attnum > 0	AND NOT a.attisdropped	AND b.relname = $1;
-- with ["users"]
-- SELECT 6: column_name | data_type
--   id | bigint
--   email | character varying(200)
--   name | text
--   score | bigint
--   created_at | timestamp with time zone
--   updated_at | timestamp with time zone

-- ---- query 7, prepared
SELECT description FROM pg_catalog.pg_description WHERE objsubid = (SELECT ordinal_position FROM information_schema.columns WHERE table_schema = CURRENT_SCHEMA() AND table_name = $1 AND column_name = $2) AND objoid = (SELECT oid FROM pg_catalog.pg_class WHERE relname = $3 AND relnamespace = (SELECT oid FROM pg_catalog.pg_namespace WHERE nspname = CURRENT_SCHEMA()));
-- with ["users", "id", "users"]
-- SELECT 0: description

-- query 7 with ["users", "email", "users"]
-- SELECT 0: description

-- query 7 with ["users", "name", "users"]
-- SELECT 0: description

-- query 7 with ["users", "score", "users"]
-- SELECT 0: description

-- query 7 with ["users", "created_at", "users"]
-- SELECT 0: description

-- query 7 with ["users", "updated_at", "users"]
-- SELECT 0: description

-- ---- query 8, prepared
SELECT count(*) FROM pg_indexes WHERE tablename = $1 AND indexname = $2 AND schemaname = CURRENT_SCHEMA();
-- with ["users", "idx_users_email"]
-- SELECT 1: count
--   1

-- query 8 with ["users", "idx_users_name"]
-- SELECT 1: count
--   0

-- ======== migrate again
-- query 1 again, with ["users", "BASE TABLE"]
-- query 2 again, with []
-- query 3 again, with ["app", "users"]
-- query 4 again, with ["app", "users", "UNIQUE"]
-- query 5 again, with ["app", "users"]
-- query 6 again, with ["users"]
-- query 7 again, with ["users", "id", "users"]
-- query 7 again, with ["users", "email", "users"]
-- query 7 again, with ["users", "name", "users"]
-- query 7 again, with ["users", "score", "users"]

-- query 7 with ["users", "bio", "users"]
-- SELECT 0: description
-- query 7 again, with ["users", "created_at", "users"]
-- query 7 again, with ["users", "updated_at", "users"]
-- query 8 again, with ["users", "idx_users_email"]
-- query 8 again, with ["users", "idx_users_name"]
-- query 1 again, with ["posts", "BASE TABLE"]

-- query 3 with ["app", "posts"]
-- SELECT 8: column_name | ?column? | udt_name | character_maximum_length | numeric_precision | numeric_precision_radix | numeric_scale | datetime_precision | ?column? | column_default | description | identity_increment
--   id | False | int8 | null | 64 | 2 | 0 | null | 64 | nextval('posts_id_seq'::regclass) | null | null
--   user_id | False | int8 | null | 64 | 2 | 0 | null | 64 | null | null | null
--   title | False | text | null | null | null | null | null | -8 | null | null | null
--   body | False | text | null | null | null | null | null | -8 | ''::text | null | null
--   views | False | int8 | null | 64 | 2 | 0 | null | 64 | 0 | null | null
--   published | False | bool | null | null | null | null | null | 8 | false | null | null
--   created_at | False | timestamptz | null | null | null | null | 6 | 64 | now() | null | null
--   updated_at | True | timestamptz | null | null | null | null | 6 | 64 | null | null | null

-- query 4 with ["app", "posts", "UNIQUE"]
-- SELECT 0: constraint_name

-- query 5 with ["app", "posts"]
-- SELECT 1: column_name | constraint_name | constraint_type
--   id | posts_pkey | PRIMARY KEY

-- query 6 with ["posts"]
-- SELECT 8: column_name | data_type
--   id | bigint
--   user_id | bigint
--   title | text
--   body | text
--   views | bigint
--   published | boolean
--   created_at | timestamp with time zone
--   updated_at | timestamp with time zone

-- query 7 with ["posts", "id", "posts"]
-- SELECT 0: description

-- query 7 with ["posts", "user_id", "posts"]
-- SELECT 0: description

-- query 7 with ["posts", "title", "posts"]
-- SELECT 0: description

-- query 7 with ["posts", "body", "posts"]
-- SELECT 0: description

-- query 7 with ["posts", "views", "posts"]
-- SELECT 0: description

-- query 7 with ["posts", "published", "posts"]
-- SELECT 0: description

-- query 7 with ["posts", "created_at", "posts"]
-- SELECT 0: description

-- query 7 with ["posts", "updated_at", "posts"]
-- SELECT 0: description

-- ---- query 9, prepared
SELECT count(*) FROM INFORMATION_SCHEMA.table_constraints WHERE table_schema = CURRENT_SCHEMA() AND table_name = $1 AND constraint_name = $2;
-- with ["posts", "fk_users_posts"]
-- SELECT 1: count
--   1

-- query 9 with ["posts", "views_are_counted"]
-- SELECT 1: count
--   1

-- query 8 with ["posts", "idx_posts_user_id"]
-- SELECT 1: count
--   1
-- query 1 again, with ["tags", "BASE TABLE"]

-- query 3 with ["app", "tags"]
-- SELECT 2: column_name | ?column? | udt_name | character_maximum_length | numeric_precision | numeric_precision_radix | numeric_scale | datetime_precision | ?column? | column_default | description | identity_increment
--   id | False | int8 | null | 64 | 2 | 0 | null | 64 | nextval('tags_id_seq'::regclass) | null | null
--   name | False | text | null | null | null | null | null | -8 | null | null | null

-- query 4 with ["app", "tags", "UNIQUE"]
-- SELECT 1: constraint_name
--   uni_tags_name

-- query 5 with ["app", "tags"]
-- SELECT 2: column_name | constraint_name | constraint_type
--   id | tags_pkey | PRIMARY KEY
--   name | uni_tags_name | UNIQUE

-- query 6 with ["tags"]
-- SELECT 2: column_name | data_type
--   id | bigint
--   name | text

-- query 7 with ["tags", "id", "tags"]
-- SELECT 0: description

-- query 7 with ["tags", "name", "tags"]
-- SELECT 0: description
-- query 1 again, with ["post_tags", "BASE TABLE"]

-- query 3 with ["app", "post_tags"]
-- SELECT 2: column_name | ?column? | udt_name | character_maximum_length | numeric_precision | numeric_precision_radix | numeric_scale | datetime_precision | ?column? | column_default | description | identity_increment
--   post_id | False | int8 | null | 64 | 2 | 0 | null | 64 | null | null | null
--   tag_id | False | int8 | null | 64 | 2 | 0 | null | 64 | null | null | null

-- query 4 with ["app", "post_tags", "UNIQUE"]
-- SELECT 0: constraint_name

-- query 5 with ["app", "post_tags"]
-- SELECT 2: column_name | constraint_name | constraint_type
--   post_id | post_tags_pkey | PRIMARY KEY
--   tag_id | post_tags_pkey | PRIMARY KEY

-- query 6 with ["post_tags"]
-- SELECT 2: column_name | data_type
--   post_id | bigint
--   tag_id | bigint

-- query 7 with ["post_tags", "post_id", "post_tags"]
-- SELECT 0: description

-- query 7 with ["post_tags", "tag_id", "post_tags"]
-- SELECT 0: description

-- query 9 with ["post_tags", "fk_post_tags_post"]
-- SELECT 1: count
--   1

-- query 9 with ["post_tags", "fk_post_tags_tag"]
-- SELECT 1: count
--   1
-- query 1 again, with ["comments", "BASE TABLE"]

-- query 3 with ["app", "comments"]
-- SELECT 6: column_name | ?column? | udt_name | character_maximum_length | numeric_precision | numeric_precision_radix | numeric_scale | datetime_precision | ?column? | column_default | description | identity_increment
--   id | False | int8 | null | 64 | 2 | 0 | null | 64 | nextval('comments_id_seq'::regclass) | null | null
--   post_id | False | int8 | null | 64 | 2 | 0 | null | 64 | null | null | null
--   user_id | False | int8 | null | 64 | 2 | 0 | null | 64 | null | null | null
--   body | False | text | null | null | null | null | null | -8 | null | null | null
--   created_at | False | timestamptz | null | null | null | null | 6 | 64 | now() | null | null
--   updated_at | True | timestamptz | null | null | null | null | 6 | 64 | null | null | null

-- query 4 with ["app", "comments", "UNIQUE"]
-- SELECT 0: constraint_name

-- query 5 with ["app", "comments"]
-- SELECT 1: column_name | constraint_name | constraint_type
--   id | comments_pkey | PRIMARY KEY

-- query 6 with ["comments"]
-- SELECT 6: column_name | data_type
--   id | bigint
--   post_id | bigint
--   user_id | bigint
--   body | text
--   created_at | timestamp with time zone
--   updated_at | timestamp with time zone

-- query 7 with ["comments", "id", "comments"]
-- SELECT 0: description

-- query 7 with ["comments", "post_id", "comments"]
-- SELECT 0: description

-- query 7 with ["comments", "user_id", "comments"]
-- SELECT 0: description

-- query 7 with ["comments", "body", "comments"]
-- SELECT 0: description

-- query 7 with ["comments", "created_at", "comments"]
-- SELECT 0: description

-- query 7 with ["comments", "updated_at", "comments"]
-- SELECT 0: description

-- query 9 with ["comments", "fk_comments_user"]
-- SELECT 1: count
--   1

-- query 9 with ["comments", "fk_posts_comments"]
-- SELECT 1: count
--   1
-- query 1 again, with ["samples", "BASE TABLE"]

-- query 3 with ["app", "samples"]
-- SELECT 12: column_name | ?column? | udt_name | character_maximum_length | numeric_precision | numeric_precision_radix | numeric_scale | datetime_precision | ?column? | column_default | description | identity_increment
--   id | False | int8 | null | 64 | 2 | 0 | null | 64 | null | null | null
--   token | True | uuid | null | null | null | null | null | 128 | null | null | null
--   day | True | date | null | null | null | null | 0 | 32 | null | null | null
--   at | True | timestamptz | null | null | null | null | 6 | 64 | null | null | null
--   wall | True | timestamp | null | null | null | null | 6 | 64 | null | null | null
--   price | True | numeric | null | 10 | 10 | 2 | null | -8 | null | null | null
--   ratio | True | numeric | null | null | 10 | null | null | -8 | null | null | null
--   big | True | int8 | null | 64 | 2 | 0 | null | 64 | null | null | null
--   flag | True | bool | null | null | null | null | null | 8 | null | null | null
--   doc | True | jsonb | null | null | null | null | null | -8 | null | null | null
--   words | True | _text | null | null | null | null | null | -8 | null | null | null
--   numbers | True | _int4 | null | null | null | null | null | -8 | null | null | null

-- query 4 with ["app", "samples", "UNIQUE"]
-- SELECT 0: constraint_name

-- query 5 with ["app", "samples"]
-- SELECT 1: column_name | constraint_name | constraint_type
--   id | samples_pkey | PRIMARY KEY

-- query 6 with ["samples"]
-- SELECT 12: column_name | data_type
--   id | bigint
--   token | uuid
--   day | date
--   at | timestamp with time zone
--   wall | timestamp without time zone
--   price | numeric(10,2)
--   ratio | numeric
--   big | bigint
--   flag | boolean
--   doc | jsonb
--   words | text[]
--   numbers | integer[]

-- query 7 with ["samples", "id", "samples"]
-- SELECT 0: description

-- query 7 with ["samples", "token", "samples"]
-- SELECT 0: description

-- query 7 with ["samples", "day", "samples"]
-- SELECT 0: description

-- query 7 with ["samples", "at", "samples"]
-- SELECT 0: description

-- query 7 with ["samples", "wall", "samples"]
-- SELECT 0: description

-- query 7 with ["samples", "price", "samples"]
-- SELECT 0: description

-- query 7 with ["samples", "ratio", "samples"]
-- SELECT 0: description

-- query 7 with ["samples", "big", "samples"]
-- SELECT 0: description

-- query 7 with ["samples", "flag", "samples"]
-- SELECT 0: description

-- query 7 with ["samples", "doc", "samples"]
-- SELECT 0: description

-- query 7 with ["samples", "words", "samples"]
-- SELECT 0: description

-- query 7 with ["samples", "numbers", "samples"]
-- SELECT 0: description
-- query 1 again, with ["tickets", "BASE TABLE"]

-- query 3 with ["app", "tickets"]
-- SELECT 3: column_name | ?column? | udt_name | character_maximum_length | numeric_precision | numeric_precision_radix | numeric_scale | datetime_precision | ?column? | column_default | description | identity_increment
--   id | False | int8 | null | 64 | 2 | 0 | null | 64 | null | null | null
--   title | False | text | null | null | null | null | null | -8 | null | null | null
--   state | False | ticket_state | null | null | null | null | null | 32 | 'open'::ticket_state | null | null

-- query 4 with ["app", "tickets", "UNIQUE"]
-- SELECT 0: constraint_name

-- query 5 with ["app", "tickets"]
-- SELECT 1: column_name | constraint_name | constraint_type
--   id | tickets_pkey | PRIMARY KEY

-- query 6 with ["tickets"]
-- SELECT 3: column_name | data_type
--   id | bigint
--   title | text
--   state | ticket_state

-- query 7 with ["tickets", "id", "tickets"]
-- SELECT 0: description

-- query 7 with ["tickets", "title", "tickets"]
-- SELECT 0: description

-- query 7 with ["tickets", "state", "tickets"]
-- SELECT 0: description

-- ======== migrator: is it there
-- query 2 again, with []
-- query 1 again, with ["posts", "BASE TABLE"]

-- query 1 with ["nope", "BASE TABLE"]
-- SELECT 1: count
--   0

-- ---- query 10, prepared
SELECT count(*) FROM INFORMATION_SCHEMA.columns WHERE table_schema = CURRENT_SCHEMA() AND table_name = $1 AND column_name = $2;
-- with ["posts", "title"]
-- SELECT 1: count
--   1
-- query 8 again, with ["posts", "idx_posts_user_id"]
-- query 9 again, with ["posts", "views_are_counted"]

-- ======== migrator: tables

-- ---- query 11, prepared
SELECT table_name FROM information_schema.tables WHERE table_schema = CURRENT_SCHEMA() AND table_type = $1;
-- with ["BASE TABLE"]
-- SELECT 7: table_name
--   posts
--   post_tags
--   tags
--   tickets
--   comments
--   samples
--   users

-- ======== migrator: columns
-- query 2 again, with []
-- query 3 again, with ["app", "posts"]
-- query 4 again, with ["app", "posts", "UNIQUE"]
-- query 5 again, with ["app", "posts"]
-- query 6 again, with ["posts"]

-- ======== migrator: indexes

-- ---- query 12, prepared
SELECT
	ct.relname AS table_name,
	ci.relname AS index_name,
	i.indisunique AS non_unique,
	i.indisprimary AS primary,
	a.attname AS column_name
FROM
	pg_index i
	LEFT JOIN pg_class ct ON ct.oid = i.indrelid
	LEFT JOIN pg_class ci ON ci.oid = i.indexrelid
	LEFT JOIN pg_attribute a ON a.attrelid = ct.oid
	LEFT JOIN pg_constraint con ON con.conindid = i.indexrelid
WHERE
	a.attnum = ANY(i.indkey)
	AND con.oid IS NULL
	AND ct.relkind = 'r'
	AND ct.relname = $1
 AND ct.relnamespace = (SELECT oid FROM pg_namespace WHERE nspname = CURRENT_SCHEMA());
-- with ["posts"]
-- SELECT 1: table_name | index_name | non_unique | primary | column_name
--   posts | idx_posts_user_id | False | False | user_id

-- ======== migrator: changes
-- query 2 again, with []
-- query 3 again, with ["app", "posts"]
-- query 4 again, with ["app", "posts", "UNIQUE"]
-- query 5 again, with ["app", "posts"]
-- query 6 again, with ["posts"]
