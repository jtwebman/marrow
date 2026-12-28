-- What the tools of npgsql ask about the tables, with the answers of stock Postgres 19 for the blog app.
-- Written by: scripts/compat.sh --schema npgsql

-- ======== connect

-- ---- query 1, simple
SELECT version();

SELECT ns.nspname, t.oid, t.typname, t.typtype, t.typnotnull, t.elemtypoid
FROM (
    -- Arrays have typtype=b - this subquery identifies them by their typreceive and converts their typtype to a
    -- We first do this for the type (innerest-most subquery), and then for its element type
    -- This also returns the array element, range subtype and domain base type as elemtypoid
    SELECT
        typ.oid, typ.typnamespace, typ.typname, typ.typtype, typ.typrelid, typ.typnotnull, typ.relkind,
        elemtyp.oid AS elemtypoid, elemtyp.typname AS elemtypname, elemcls.relkind AS elemrelkind,
        CASE WHEN elemproc.proname='array_recv' THEN 'a' ELSE elemtyp.typtype END AS elemtyptype
        , typ.typcategory
    FROM (
        SELECT typ.oid, typnamespace, typname, typrelid, typnotnull, relkind, typelem AS elemoid,
            CASE WHEN proc.proname='array_recv' THEN 'a' ELSE typ.typtype END AS typtype,
            CASE
                WHEN proc.proname='array_recv' THEN typ.typelem
                WHEN typ.typtype='r' THEN rngsubtype
                WHEN typ.typtype='m' THEN (SELECT rngtypid FROM pg_range WHERE rngmultitypid = typ.oid)
                WHEN typ.typtype='d' THEN typ.typbasetype
            END AS elemtypoid
            , typ.typcategory
        FROM pg_type AS typ
        LEFT JOIN pg_class AS cls ON (cls.oid = typ.typrelid)
        LEFT JOIN pg_proc AS proc ON proc.oid = typ.typreceive
        LEFT JOIN pg_range ON (pg_range.rngtypid = typ.oid)
    ) AS typ
    LEFT JOIN pg_type AS elemtyp ON elemtyp.oid = elemtypoid
    LEFT JOIN pg_class AS elemcls ON (elemcls.oid = elemtyp.typrelid)
    LEFT JOIN pg_proc AS elemproc ON elemproc.oid = elemtyp.typreceive
) AS t
JOIN pg_namespace AS ns ON (ns.oid = typnamespace)
WHERE
    
    (typtype IN ('b', 'r', 'm', 'e', 'd') OR -- Base, range, multirange, enum, domain
    (typtype = 'c' AND relkind='c') OR -- User-defined free-standing composites (not table composites) by default
    (typtype = 'p' AND typname IN ('record', 'void', 'unknown')) OR -- Some special supported pseudo-types
    (typtype = 'a' AND (  -- Array of...
        elemtyptype IN ('b', 'r', 'm', 'e', 'd') OR -- Array of base, range, multirange, enum, domain
        (elemtyptype = 'p' AND elemtypname IN ('record', 'void')) OR -- Arrays of special supported pseudo-types
        (elemtyptype = 'c' AND elemrelkind='c') -- Array of user-defined free-standing composites (not table composites) by default
    )))
ORDER BY CASE
       WHEN typtype IN ('b', 'e', 'p') THEN 0           -- First base types, enums, pseudo-types
       WHEN typtype = 'c' THEN 1                        -- Composites after (fields loaded later in 2nd pass)
       WHEN typtype = 'r' THEN 2                        -- Ranges after
       WHEN typtype = 'm' THEN 3                        -- Multiranges after
       WHEN typtype = 'd' AND elemtyptype <> 'a' THEN 4 -- Domains over non-arrays after
       WHEN typtype = 'a' THEN 5                        -- Arrays after
       WHEN typtype = 'd' AND elemtyptype = 'a' THEN 6  -- Domains over arrays last
END;

-- Load field definitions for (free-standing) composite types
SELECT typ.oid, att.attname, att.atttypid
FROM pg_type AS typ
JOIN pg_namespace AS ns ON (ns.oid = typ.typnamespace)
JOIN pg_class AS cls ON (cls.oid = typ.typrelid)
JOIN pg_attribute AS att ON (att.attrelid = typ.typrelid)
WHERE
  (typ.typtype = 'c' AND cls.relkind='c') AND
  
  attnum > 0 AND     -- Don't load system attributes
  NOT attisdropped
ORDER BY typ.oid, att.attnum;

-- Load enum fields
SELECT typ.oid, enumlabel
FROM pg_enum
JOIN pg_type AS typ ON typ.oid = enumtypid
JOIN pg_namespace AS ns ON ns.oid = typ.typnamespace

ORDER BY oid, enumsortorder;
-- SELECT 1: version
--   PostgreSQL 19.0 (Debian 19.0-2.pgdg13+1) on x86_64-pc-linux-gnu, compiled by gcc (Debian 14.2.0-19) 14.2.0, 64-bit
-- SELECT 176: nspname | oid | typname | typtype | typnotnull | elemtypoid
--   pg_catalog | 16 | bool | b | f | null
--   pg_catalog | 17 | bytea | b | f | null
--   pg_catalog | 18 | char | b | f | null
--   pg_catalog | 19 | name | b | f | null
--   pg_catalog | 20 | int8 | b | f | null
--   pg_catalog | 21 | int2 | b | f | null
--   pg_catalog | 22 | int2vector | b | f | null
--   pg_catalog | 23 | int4 | b | f | null
--   pg_catalog | 24 | regproc | b | f | null
--   pg_catalog | 25 | text | b | f | null
--   pg_catalog | 26 | oid | b | f | null
--   pg_catalog | 27 | tid | b | f | null
--   pg_catalog | 28 | xid | b | f | null
--   pg_catalog | 29 | cid | b | f | null
--   pg_catalog | 30 | oidvector | b | f | null
--   pg_catalog | 114 | json | b | f | null
--   pg_catalog | 142 | xml | b | f | null
--   pg_catalog | 194 | pg_node_tree | b | f | null
--   pg_catalog | 3361 | pg_ndistinct | b | f | null
--   pg_catalog | 3402 | pg_dependencies | b | f | null
--   pg_catalog | 5017 | pg_mcv_list | b | f | null
--   pg_catalog | 5069 | xid8 | b | f | null
--   pg_catalog | 600 | point | b | f | null
--   pg_catalog | 601 | lseg | b | f | null
--   pg_catalog | 602 | path | b | f | null
--   and 151 more
-- SELECT 0: oid | attname | atttypid
-- SELECT 0: oid | enumlabel

-- ======== the columns of an answer

-- ---- query 2, prepared
SELECT
    typ.oid AS typoid, nspname, relname, attname, attrelid, attnum, attnotnull,
    attidentity != '' AS isidentity,
    CASE WHEN typ.typtype = 'd' THEN typ.typtypmod ELSE atttypmod END AS typmod,
    CASE WHEN atthasdef THEN (SELECT pg_get_expr(adbin, cls.oid) FROM pg_attrdef WHERE adrelid = cls.oid AND adnum = attr.attnum) ELSE NULL END AS default,
    ((cls.relkind = ANY (ARRAY['r'::"char", 'p'::"char"]))
        OR ((cls.relkind = ANY (ARRAY['v'::"char", 'f'::"char"]))
        AND pg_column_is_updatable((cls.oid)::regclass, attr.attnum, false)))
        AND attr.attidentity NOT IN ('a')
        AS is_updatable,
    EXISTS (
        SELECT * FROM pg_index
        WHERE pg_index.indrelid = cls.oid AND
            pg_index.indisprimary AND
            attnum = ANY (indkey)
    ) AS isprimarykey,
    EXISTS (
        SELECT * FROM pg_index
        WHERE pg_index.indrelid = cls.oid AND
            pg_index.indisunique AND
            pg_index.indnkeyatts = 1 AND
            attnum = pg_index.indkey[0]
    ) AS isunique
FROM pg_attribute AS attr
JOIN pg_type AS typ ON attr.atttypid = typ.oid
JOIN pg_class AS cls ON cls.oid = attr.attrelid
JOIN pg_namespace AS ns ON ns.oid = cls.relnamespace
WHERE
    atttypid <> 0 AND
    relkind IN ('r', 'v', 'm', 'p') AND
    NOT attisdropped AND
    nspname NOT IN ('pg_catalog', 'information_schema') AND
    attnum > 0 AND
    ((attr.attrelid=16720 AND attr.attnum=1) OR (attr.attrelid=16720 AND attr.attnum=2) OR (attr.attrelid=16720 AND attr.attnum=4))
ORDER BY attnum;
-- SELECT 3: typoid | nspname | relname | attname | attrelid | attnum | attnotnull | isidentity | typmod | default | is_updatable | isprimarykey | isunique
--   23 | public | users | id | 16720 | 1 | True | False | -1 | null | True | True | True
--   1043 | public | users | email | 16720 | 2 | True | False | 204 | null | True | False | True
--   23 | public | users | score | 16720 | 4 | True | False | -1 | 0 | True | False | False

-- ======== an update made from a query

-- ---- query 3, prepared
SELECT
    typ.oid AS typoid, nspname, relname, attname, attrelid, attnum, attnotnull,
    attidentity != '' AS isidentity,
    CASE WHEN typ.typtype = 'd' THEN typ.typtypmod ELSE atttypmod END AS typmod,
    CASE WHEN atthasdef THEN (SELECT pg_get_expr(adbin, cls.oid) FROM pg_attrdef WHERE adrelid = cls.oid AND adnum = attr.attnum) ELSE NULL END AS default,
    ((cls.relkind = ANY (ARRAY['r'::"char", 'p'::"char"]))
        OR ((cls.relkind = ANY (ARRAY['v'::"char", 'f'::"char"]))
        AND pg_column_is_updatable((cls.oid)::regclass, attr.attnum, false)))
        AND attr.attidentity NOT IN ('a')
        AS is_updatable,
    EXISTS (
        SELECT * FROM pg_index
        WHERE pg_index.indrelid = cls.oid AND
            pg_index.indisprimary AND
            attnum = ANY (indkey)
    ) AS isprimarykey,
    EXISTS (
        SELECT * FROM pg_index
        WHERE pg_index.indrelid = cls.oid AND
            pg_index.indisunique AND
            pg_index.indnkeyatts = 1 AND
            attnum = pg_index.indkey[0]
    ) AS isunique
FROM pg_attribute AS attr
JOIN pg_type AS typ ON attr.atttypid = typ.oid
JOIN pg_class AS cls ON cls.oid = attr.attrelid
JOIN pg_namespace AS ns ON ns.oid = cls.relnamespace
WHERE
    atttypid <> 0 AND
    relkind IN ('r', 'v', 'm', 'p') AND
    NOT attisdropped AND
    nspname NOT IN ('pg_catalog', 'information_schema') AND
    attnum > 0 AND
    ((attr.attrelid=16720 AND attr.attnum=1) OR (attr.attrelid=16720 AND attr.attnum=3))
ORDER BY attnum;
-- SELECT 2: typoid | nspname | relname | attname | attrelid | attnum | attnotnull | isidentity | typmod | default | is_updatable | isprimarykey | isunique
--   23 | public | users | id | 16720 | 1 | True | False | -1 | null | True | True | True
--   25 | public | users | name | 16720 | 3 | True | False | -1 | null | True | False | False

-- ======== GetSchema Databases

-- ---- query 4, prepared
SELECT d.datname, u.usename, pg_catalog.pg_encoding_to_char(d.encoding)
FROM pg_catalog.pg_database d
LEFT JOIN pg_catalog.pg_user u ON d.datdba = u.usesysid;
-- SELECT 4: datname | usename | pg_encoding_to_char
--   postgres | postgres | UTF8
--   template1 | postgres | UTF8
--   template0 | postgres | UTF8
--   app | postgres | UTF8

-- ======== GetSchema Tables

-- ---- query 5, prepared
SELECT table_catalog, table_schema, table_name, table_type
FROM information_schema.tables
WHERE
    table_type IN ('BASE TABLE', 'FOREIGN', 'FOREIGN TABLE') AND
    table_schema NOT IN ('pg_catalog', 'information_schema');
-- SELECT 7: table_catalog | table_schema | table_name | table_type
--   app | public | users | BASE TABLE
--   app | public | posts | BASE TABLE
--   app | public | tags | BASE TABLE
--   app | public | post_tags | BASE TABLE
--   app | public | comments | BASE TABLE
--   app | public | samples | BASE TABLE
--   app | public | owned | BASE TABLE

-- ======== GetSchema Columns

-- ---- query 6, prepared
SELECT
    table_catalog,
    table_schema,
    table_name,
    column_name,
    ordinal_position,
    column_default,
    is_nullable,
    CASE WHEN udt_schema is NULL THEN udt_name ELSE format_type(typ.oid, NULL) END,
    character_maximum_length,
    character_octet_length,
    numeric_precision,
    numeric_precision_radix,
    numeric_scale,
    datetime_precision,
    character_set_catalog,
    character_set_schema,
    character_set_name,
    collation_catalog
FROM information_schema.columns
JOIN pg_namespace AS ns ON ns.nspname = udt_schema
JOIN pg_type AS typ ON typnamespace = ns.oid AND typname = udt_name;
-- SELECT 2260: table_catalog | table_schema | table_name | column_name | ordinal_position | column_default | is_nullable | format_type | character_maximum_length | character_octet_length | numeric_precision | numeric_precision_radix | numeric_scale | datetime_precision | character_set_catalog | character_set_schema | character_set_name | collation_catalog
--   app | pg_catalog | pg_proc | oid | 1 | null | NO | oid | null | null | null | null | null | null | null | null | null | null
--   app | pg_catalog | pg_proc | proname | 2 | null | NO | name | null | null | null | null | null | null | null | null | null | app
--   app | pg_catalog | pg_proc | pronamespace | 3 | null | NO | oid | null | null | null | null | null | null | null | null | null | null
--   app | pg_catalog | pg_proc | proowner | 4 | null | NO | oid | null | null | null | null | null | null | null | null | null | null
--   app | pg_catalog | pg_proc | prolang | 5 | null | NO | oid | null | null | null | null | null | null | null | null | null | null
--   app | pg_catalog | pg_proc | procost | 6 | null | NO | real | null | null | 24 | 2 | null | null | null | null | null | null
--   app | pg_catalog | pg_proc | prorows | 7 | null | NO | real | null | null | 24 | 2 | null | null | null | null | null | null
--   app | pg_catalog | pg_proc | provariadic | 8 | null | NO | oid | null | null | null | null | null | null | null | null | null | null
--   app | pg_catalog | pg_proc | prosupport | 9 | null | NO | regproc | null | null | null | null | null | null | null | null | null | null
--   app | pg_catalog | pg_proc | prokind | 10 | null | NO | "char" | null | null | null | null | null | null | null | null | null | null
--   app | pg_catalog | pg_proc | prosecdef | 11 | null | NO | boolean | null | null | null | null | null | null | null | null | null | null
--   app | pg_catalog | pg_proc | proleakproof | 12 | null | NO | boolean | null | null | null | null | null | null | null | null | null | null
--   app | pg_catalog | pg_proc | proisstrict | 13 | null | NO | boolean | null | null | null | null | null | null | null | null | null | null
--   app | pg_catalog | pg_proc | proretset | 14 | null | NO | boolean | null | null | null | null | null | null | null | null | null | null
--   app | pg_catalog | pg_proc | provolatile | 15 | null | NO | "char" | null | null | null | null | null | null | null | null | null | null
--   app | pg_catalog | pg_proc | proparallel | 16 | null | NO | "char" | null | null | null | null | null | null | null | null | null | null
--   app | pg_catalog | pg_proc | pronargs | 17 | null | NO | smallint | null | null | 16 | 2 | 0 | null | null | null | null | null
--   app | pg_catalog | pg_proc | pronargdefaults | 18 | null | NO | smallint | null | null | 16 | 2 | 0 | null | null | null | null | null
--   app | pg_catalog | pg_proc | prorettype | 19 | null | NO | oid | null | null | null | null | null | null | null | null | null | null
--   app | pg_catalog | pg_proc | proargtypes | 20 | null | NO | oidvector | null | null | null | null | null | null | null | null | null | null
--   app | pg_catalog | pg_proc | proallargtypes | 21 | null | YES | oid[] | null | null | null | null | null | null | null | null | null | null
--   app | pg_catalog | pg_proc | proargmodes | 22 | null | YES | "char"[] | null | null | null | null | null | null | null | null | null | null
--   app | pg_catalog | pg_proc | proargnames | 23 | null | YES | text[] | null | null | null | null | null | null | null | null | null | app
--   app | pg_catalog | pg_proc | proargdefaults | 24 | null | YES | pg_node_tree | null | null | null | null | null | null | null | null | null | app
--   app | pg_catalog | pg_proc | protrftypes | 25 | null | YES | oid[] | null | null | null | null | null | null | null | null | null | null
--   and 2235 more

-- ======== GetSchema Views

-- ---- query 7, prepared
SELECT table_catalog, table_schema, table_name, check_option, is_updatable
FROM information_schema.views
WHERE table_schema NOT IN ('pg_catalog', 'information_schema');
-- SELECT 0: table_catalog | table_schema | table_name | check_option | is_updatable

-- ======== GetSchema Users

-- ---- query 8, prepared
SELECT usename, usesysid FROM pg_catalog.pg_user;
-- SELECT 1: usename | usesysid
--   postgres | 10

-- ======== GetSchema Indexes

-- ---- query 9, prepared
SELECT current_database(),
    n.nspname,
    t.relname,
    i.relname,
    ''
FROM
    pg_catalog.pg_class i
    JOIN pg_catalog.pg_index ix ON ix.indexrelid = i.oid
    JOIN pg_catalog.pg_class t ON ix.indrelid = t.oid
    LEFT JOIN pg_catalog.pg_user u ON u.usesysid = i.relowner
    LEFT JOIN pg_catalog.pg_namespace n ON n.oid = i.relnamespace
WHERE
    i.relkind = 'i' AND
    n.nspname NOT IN ('pg_catalog', 'pg_toast') AND
    t.relkind = 'r';
-- SELECT 9: current_database | nspname | relname | relname | ?column?
--   app | public | users | users_pkey | 
--   app | public | users | users_email_key | 
--   app | public | posts | posts_pkey | 
--   app | public | tags | tags_pkey | 
--   app | public | tags | tags_name_key | 
--   app | public | post_tags | post_tags_pkey | 
--   app | public | comments | comments_pkey | 
--   app | public | samples | samples_pkey | 
--   app | public | owned | owned_pkey | 

-- ======== GetSchema IndexColumns

-- ---- query 10, prepared
SELECT
    current_database(),
    t_ns.nspname,
    ix_cls.relname,
    current_database(),
    ix_ns.nspname,
    t.relname,
    a.attname,
    ix_cls.relname
FROM
    pg_class t
    JOIN pg_index ix ON t.oid = ix.indrelid
    JOIN pg_class ix_cls ON ix.indexrelid = ix_cls.oid
    JOIN pg_attribute a ON t.oid = a.attrelid
    LEFT JOIN pg_namespace t_ns ON t.relnamespace = t_ns.oid
    LEFT JOIN pg_namespace ix_ns ON ix_cls.relnamespace = ix_ns.oid
WHERE
    ix_cls.relkind = 'i' AND
    t_ns.nspname NOT IN ('pg_catalog', 'pg_toast') AND
    a.attnum = ANY(ix.indkey) AND
    t.relkind = 'r';
-- SELECT 10: current_database | nspname | relname | current_database | nspname | relname | attname | relname
--   app | public | users_pkey | app | public | users | id | users_pkey
--   app | public | users_email_key | app | public | users | email | users_email_key
--   app | public | posts_pkey | app | public | posts | id | posts_pkey
--   app | public | tags_pkey | app | public | tags | id | tags_pkey
--   app | public | tags_name_key | app | public | tags | name | tags_name_key
--   app | public | post_tags_pkey | app | public | post_tags | post_id | post_tags_pkey
--   app | public | post_tags_pkey | app | public | post_tags | tag_id | post_tags_pkey
--   app | public | comments_pkey | app | public | comments | id | comments_pkey
--   app | public | samples_pkey | app | public | samples | id | samples_pkey
--   app | public | owned_pkey | app | public | owned | id | owned_pkey

-- ======== GetSchema for one table

-- ---- query 11, prepared
SELECT table_catalog, table_schema, table_name, table_type
FROM information_schema.tables
WHERE
    table_type IN ('BASE TABLE', 'FOREIGN', 'FOREIGN TABLE') AND
    table_schema NOT IN ('pg_catalog', 'information_schema') AND table_schema = $1 AND table_name = $2;
-- with ["public", "posts"]
-- SELECT 1: table_catalog | table_schema | table_name | table_type
--   app | public | posts | BASE TABLE

-- ---- query 12, prepared
SELECT
    table_catalog,
    table_schema,
    table_name,
    column_name,
    ordinal_position,
    column_default,
    is_nullable,
    CASE WHEN udt_schema is NULL THEN udt_name ELSE format_type(typ.oid, NULL) END,
    character_maximum_length,
    character_octet_length,
    numeric_precision,
    numeric_precision_radix,
    numeric_scale,
    datetime_precision,
    character_set_catalog,
    character_set_schema,
    character_set_name,
    collation_catalog
FROM information_schema.columns
JOIN pg_namespace AS ns ON ns.nspname = udt_schema
JOIN pg_type AS typ ON typnamespace = ns.oid AND typname = udt_name WHERE table_schema = $1 AND table_name = $2;
-- with ["public", "posts"]
-- SELECT 8: table_catalog | table_schema | table_name | column_name | ordinal_position | column_default | is_nullable | format_type | character_maximum_length | character_octet_length | numeric_precision | numeric_precision_radix | numeric_scale | datetime_precision | character_set_catalog | character_set_schema | character_set_name | collation_catalog
--   app | public | posts | id | 1 | null | NO | integer | null | null | 32 | 2 | 0 | null | null | null | null | null
--   app | public | posts | user_id | 2 | null | NO | integer | null | null | 32 | 2 | 0 | null | null | null | null | null
--   app | public | posts | title | 3 | null | NO | text | null | 1073741824 | null | null | null | null | null | null | null | null
--   app | public | posts | body | 4 | ''::text | NO | text | null | 1073741824 | null | null | null | null | null | null | null | null
--   app | public | posts | views | 5 | 0 | NO | integer | null | null | 32 | 2 | 0 | null | null | null | null | null
--   app | public | posts | published | 6 | false | NO | boolean | null | null | null | null | null | null | null | null | null | null
--   app | public | posts | created_at | 7 | now() | NO | timestamp with time zone | null | null | null | null | null | 6 | null | null | null | null
--   app | public | posts | updated_at | 8 | null | YES | timestamp with time zone | null | null | null | null | null | 6 | null | null | null | null

-- ---- query 13, prepared
SELECT current_database(),
    n.nspname,
    t.relname,
    i.relname,
    ''
FROM
    pg_catalog.pg_class i
    JOIN pg_catalog.pg_index ix ON ix.indexrelid = i.oid
    JOIN pg_catalog.pg_class t ON ix.indrelid = t.oid
    LEFT JOIN pg_catalog.pg_user u ON u.usesysid = i.relowner
    LEFT JOIN pg_catalog.pg_namespace n ON n.oid = i.relnamespace
WHERE
    i.relkind = 'i' AND
    n.nspname NOT IN ('pg_catalog', 'pg_toast') AND
    t.relkind = 'r' AND n.nspname = $1 AND t.relname = $2;
-- with ["public", "users"]
-- SELECT 2: current_database | nspname | relname | relname | ?column?
--   app | public | users | users_pkey | 
--   app | public | users | users_email_key | 

-- ---- query 14, prepared
SELECT
    current_database(),
    t_ns.nspname,
    ix_cls.relname,
    current_database(),
    ix_ns.nspname,
    t.relname,
    a.attname,
    ix_cls.relname
FROM
    pg_class t
    JOIN pg_index ix ON t.oid = ix.indrelid
    JOIN pg_class ix_cls ON ix.indexrelid = ix_cls.oid
    JOIN pg_attribute a ON t.oid = a.attrelid
    LEFT JOIN pg_namespace t_ns ON t.relnamespace = t_ns.oid
    LEFT JOIN pg_namespace ix_ns ON ix_cls.relnamespace = ix_ns.oid
WHERE
    ix_cls.relkind = 'i' AND
    t_ns.nspname NOT IN ('pg_catalog', 'pg_toast') AND
    a.attnum = ANY(ix.indkey) AND
    t.relkind = 'r' AND t_ns.nspname = $1 AND t.relname = $2;
-- with ["public", "users"]
-- SELECT 2: current_database | nspname | relname | current_database | nspname | relname | attname | relname
--   app | public | users_pkey | app | public | users | id | users_pkey
--   app | public | users_email_key | app | public | users | email | users_email_key
