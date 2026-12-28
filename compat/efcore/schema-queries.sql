-- What the tools of efcore ask about the tables, with the answers of stock Postgres 19 for the blog app.
-- Written by: scripts/compat.sh --schema efcore

-- ======== migrate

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

-- ---- query 2, prepared
SELECT pg_catalog.to_regclass('"__EFMigrationsHistory"') IS NOT NULL;
-- SELECT 1: ?column?
--   False

-- ---- query 3, prepared
DO $EFHistory$
BEGIN
    IF pg_catalog.to_regclass('"__EFMigrationsHistory"') IS NULL THEN
        BEGIN
            CREATE TABLE IF NOT EXISTS "__EFMigrationsHistory" (
    migration_id character varying(150) NOT NULL,
    product_version character varying(32) NOT NULL,
    CONSTRAINT pk___ef_migrations_history PRIMARY KEY (migration_id)
);
        EXCEPTION WHEN duplicate_schema OR duplicate_table OR duplicate_object OR unique_violation THEN
            NULL;
        END;
        PERFORM 1 FROM pg_catalog.pg_class LIMIT 1;
    END IF;
END $EFHistory$;
-- DO: 

-- ======== change a table
-- query 1 again, with []
-- query 2 again, with []
-- query 3 again, with []

-- ======== migrate again
-- query 1 again, with []
-- query 2 again, with []
-- query 3 again, with []

-- ======== migrations list
-- query 1 again, with []
-- query 2 again, with []

-- ======== dbcontext scaffold
-- query 1 again, with []

-- ---- query 4, prepared
SELECT version();
-- SELECT 1: version
--   PostgreSQL 19.0 (Debian 19.0-2.pgdg13+1) on x86_64-pc-linux-gnu, compiled by gcc (Debian 14.2.0-19) 14.2.0, 64-bit

-- ---- query 5, prepared
SELECT datcollate
FROM pg_database
WHERE datname=current_database() AND datcollate <> (SELECT datcollate FROM pg_database WHERE datname='template1');
-- SELECT 0: datcollate

-- ---- query 6, prepared
SELECT
  nspname,
  typname,
  array_agg(enumlabel ORDER BY enumsortorder) AS labels
FROM pg_enum
JOIN pg_type ON pg_type.oid = enumtypid
JOIN pg_namespace ON pg_namespace.oid = pg_type.typnamespace
GROUP BY nspname, typname;
-- SELECT 1: nspname | typname | labels
--   public | ticket_state | {closed,open}

-- ---- query 7, prepared
SELECT
    nspname, relname, relkind, description,
    reloptions
FROM pg_class AS cls
JOIN pg_namespace AS ns ON ns.oid = cls.relnamespace
LEFT OUTER JOIN pg_description AS des ON des.objoid = cls.oid AND des.objsubid=0
WHERE
  cls.relkind IN ('r', 'v', 'm', 'f') AND
  ns.nspname NOT IN ('pg_catalog', 'information_schema') AND
  cls.relname <> '__EFMigrationsHistory' AND
  -- Exclude tables which are members of PG extensions
  NOT EXISTS (
    SELECT 1 FROM pg_depend WHERE
      classid=(
        SELECT cls.oid
        FROM pg_class AS cls
        JOIN pg_namespace AS ns ON ns.oid = cls.relnamespace
        WHERE relname='pg_class' AND ns.nspname='pg_catalog'
      ) AND
      objid=cls.oid AND
      deptype IN ('e', 'x')
  );
-- SELECT 7: nspname | relname | relkind | description | reloptions
--   public | samples | r | null | null
--   public | tags | r | null | null
--   public | post_tags | r | null | null
--   public | users | r | null | null
--   public | tickets | r | null | null
--   public | posts | r | null | null
--   public | comments | r | null | null

-- ---- query 8, prepared
SELECT
  nspname,
  cls.relname,
  typ.typname,
  basetyp.typname AS basetypname,
  attname,
  description,
  collname,
  (SELECT nspname FROM pg_namespace WHERE oid = coll.collnamespace) AS collschema,
  attisdropped,
  attidentity::text,
  attgenerated::text,
  attcompression::text,
  format_type(typ.oid, atttypmod) AS formatted_typname,
  format_type(basetyp.oid, typ.typtypmod) AS formatted_basetypname,
  CASE
    WHEN pg_proc.proname = 'array_recv' THEN 'a'
    ELSE typ.typtype
  END AS typtype,
  CASE WHEN pg_proc.proname='array_recv' THEN elemtyp.typname END AS elemtypname,
  NOT (attnotnull OR typ.typnotnull) AS nullable,
  CASE
    WHEN atthasdef THEN (SELECT pg_get_expr(adbin, cls.oid) FROM pg_attrdef WHERE adrelid = cls.oid AND adnum = attr.attnum)
  END AS default,

  -- Sequence options for identity columns
  format_type(seqtypid, 0) AS seqtype, seqstart, seqmin, seqmax, seqincrement, seqcycle, seqcache

FROM pg_class AS cls
JOIN pg_namespace AS ns ON ns.oid = cls.relnamespace
LEFT JOIN pg_attribute AS attr ON attrelid = cls.oid
LEFT JOIN pg_type AS typ ON attr.atttypid = typ.oid
LEFT JOIN pg_proc ON pg_proc.oid = typ.typreceive
LEFT JOIN pg_type AS elemtyp ON (elemtyp.oid = typ.typelem)
LEFT JOIN pg_type AS basetyp ON (basetyp.oid = typ.typbasetype)
LEFT JOIN pg_description AS des ON des.objoid = cls.oid AND des.objsubid = attnum
LEFT JOIN pg_collation as coll ON coll.oid = attr.attcollation
-- Bring in identity sequences the depend on this column
LEFT JOIN pg_depend AS dep ON dep.refobjid = cls.oid AND dep.refobjsubid = attr.attnum AND dep.deptype = 'i'
LEFT JOIN pg_sequence AS seq ON seq.seqrelid = dep.objid
WHERE
  cls.relkind IN ('r', 'v', 'm', 'f') AND
  nspname NOT IN ('pg_catalog', 'information_schema') AND
  attnum > 0 AND
  cls.relname <> '__EFMigrationsHistory' AND
  -- Exclude tables which are members of PG extensions
  NOT EXISTS (
    SELECT 1 FROM pg_depend WHERE
      classid=(
        SELECT cls.oid
        FROM pg_class AS cls
        JOIN pg_namespace AS ns ON ns.oid = cls.relnamespace
        WHERE relname='pg_class' AND ns.nspname='pg_catalog'
      ) AND
      objid=cls.oid AND
      deptype IN ('e', 'x')
  )
  
ORDER BY attnum;
-- SELECT 40: nspname | relname | typname | basetypname | attname | description | collname | collschema | attisdropped | attidentity | attgenerated | attcompression | formatted_typname | formatted_basetypname | typtype | elemtypname | nullable | default | seqtype | seqstart | seqmin | seqmax | seqincrement | seqcycle | seqcache
--   public | samples | int4 | null | id | null | null | null | False |  |  |  | integer | null | b | null | False | null | null | null | null | null | null | null | null
--   public | tags | int4 | null | id | null | null | null | False | d |  |  | integer | null | b | null | False | null | integer | 1 | 1 | 2147483647 | 1 | False | 1
--   public | tickets | int4 | null | id | null | null | null | False |  |  |  | integer | null | b | null | False | null | null | null | null | null | null | null | null
--   public | users | int4 | null | id | null | null | null | False | d |  |  | integer | null | b | null | False | null | integer | 1 | 1 | 2147483647 | 1 | False | 1
--   public | posts | int4 | null | id | null | null | null | False | d |  |  | integer | null | b | null | False | null | integer | 1 | 1 | 2147483647 | 1 | False | 1
--   public | comments | int4 | null | id | null | null | null | False | d |  |  | integer | null | b | null | False | null | integer | 1 | 1 | 2147483647 | 1 | False | 1
--   public | post_tags | int4 | null | post_id | null | null | null | False |  |  |  | integer | null | b | null | False | null | null | null | null | null | null | null | null
--   public | samples | uuid | null | token | null | null | null | False |  |  |  | uuid | null | b | null | True | null | null | null | null | null | null | null | null
--   public | tags | text | null | name | null | default | pg_catalog | False |  |  |  | text | null | b | null | False | null | null | null | null | null | null | null | null
--   public | tickets | text | null | title | null | default | pg_catalog | False |  |  |  | text | null | b | null | False | null | null | null | null | null | null | null | null
--   public | users | varchar | null | email | null | default | pg_catalog | False |  |  |  | character varying(200) | null | b | null | False | null | null | null | null | null | null | null | null
--   public | posts | int4 | null | user_id | null | null | null | False |  |  |  | integer | null | b | null | False | null | null | null | null | null | null | null | null
--   public | comments | int4 | null | post_id | null | null | null | False |  |  |  | integer | null | b | null | False | null | null | null | null | null | null | null | null
--   public | post_tags | int4 | null | tag_id | null | null | null | False |  |  |  | integer | null | b | null | False | null | null | null | null | null | null | null | null
--   public | samples | date | null | day | null | null | null | False |  |  |  | date | null | b | null | True | null | null | null | null | null | null | null | null
--   public | tickets | ticket_state | null | state | null | null | null | False |  |  |  | ticket_state | null | e | null | False | null | null | null | null | null | null | null | null
--   public | users | text | null | name | null | default | pg_catalog | False |  |  |  | text | null | b | null | False | null | null | null | null | null | null | null | null
--   public | posts | text | null | title | null | default | pg_catalog | False |  |  |  | text | null | b | null | False | null | null | null | null | null | null | null | null
--   public | comments | int4 | null | user_id | null | null | null | False |  |  |  | integer | null | b | null | False | null | null | null | null | null | null | null | null
--   public | samples | timestamptz | null | at | null | null | null | False |  |  |  | timestamp with time zone | null | b | null | True | null | null | null | null | null | null | null | null
--   public | users | int4 | null | score | null | null | null | False |  |  |  | integer | null | b | null | False | 0 | null | null | null | null | null | null | null
--   public | posts | text | null | body | null | default | pg_catalog | False |  |  |  | text | null | b | null | False | null | null | null | null | null | null | null | null
--   public | comments | text | null | body | null | default | pg_catalog | False |  |  |  | text | null | b | null | False | null | null | null | null | null | null | null | null
--   public | samples | timestamp | null | wall | null | null | null | False |  |  |  | timestamp without time zone | null | b | null | True | null | null | null | null | null | null | null | null
--   public | users | timestamptz | null | created_at | null | null | null | False |  |  |  | timestamp with time zone | null | b | null | False | now() | null | null | null | null | null | null | null
--   and 15 more

-- ---- query 9, prepared
SELECT
  ns.nspname,
  cls.relname,
  conname,
  contype::text,
  conkey,
  conindid,
  frnns.nspname AS fr_nspname,
  frncls.relname AS fr_relname,
  confkey,
  confdeltype::text,
  con.conperiod
FROM pg_class AS cls
JOIN pg_namespace AS ns ON ns.oid = cls.relnamespace
JOIN pg_constraint as con ON con.conrelid = cls.oid
LEFT OUTER JOIN pg_class AS frncls ON frncls.oid = con.confrelid
LEFT OUTER JOIN pg_namespace as frnns ON frnns.oid = frncls.relnamespace
WHERE
  cls.relkind = 'r' AND
  ns.nspname NOT IN ('pg_catalog', 'information_schema') AND
  con.contype IN ('p', 'f', 'u') AND
  cls.relname <> '__EFMigrationsHistory' AND
  -- Exclude tables which are members of PG extensions
  NOT EXISTS (
    SELECT 1 FROM pg_depend WHERE
      classid=(
        SELECT cls.oid
        FROM pg_class AS cls
        JOIN pg_namespace AS ns ON ns.oid = cls.relnamespace
        WHERE relname='pg_class' AND ns.nspname='pg_catalog'
      ) AND
      objid=cls.oid AND
      deptype IN ('e', 'x')
  );
-- SELECT 12: nspname | relname | conname | contype | conkey | conindid | fr_nspname | fr_relname | confkey | confdeltype | conperiod
--   public | samples | pk_samples | p | {1} | 16843 | null | null | null |  | False
--   public | tags | pk_tags | p | {1} | 16853 | null | null | null |  | False
--   public | tickets | pk_tickets | p | {1} | 16863 | null | null | null |  | False
--   public | users | pk_users | p | {1} | 16878 | null | null | null |  | False
--   public | posts | pk_posts | p | {1} | 16895 | null | null | null |  | False
--   public | posts | fk_posts_users_user_id | f | {2} | 16878 | public | users | {1} | c | False
--   public | comments | pk_comments | p | {1} | 16914 | null | null | null |  | False
--   public | comments | fk_comments_posts_post_id | f | {2} | 16895 | public | posts | {1} | c | False
--   public | comments | fk_comments_users_user_id | f | {3} | 16878 | public | users | {1} | c | False
--   public | post_tags | pk_post_tags | p | {1,2} | 16931 | null | null | null |  | False
--   public | post_tags | fk_post_tags_posts_post_id | f | {1} | 16895 | public | posts | {1} | c | False
--   public | post_tags | fk_post_tags_tags_tag_id | f | {2} | 16853 | public | tags | {1} | c | False

-- ---- query 10, prepared
SELECT oid, opcname, opcdefault FROM pg_opclass;
-- SELECT 179: oid | opcname | opcdefault
--   10000 | array_ops | True
--   10001 | array_ops | True
--   10002 | bit_ops | True
--   10003 | bool_ops | True
--   10004 | bpchar_ops | True
--   10005 | bpchar_ops | True
--   10006 | bytea_ops | True
--   10007 | char_ops | True
--   10008 | char_ops | True
--   10009 | cidr_ops | False
--   10010 | cidr_ops | False
--   3122 | date_ops | True
--   10011 | date_ops | True
--   10012 | float4_ops | True
--   10013 | float4_ops | True
--   3123 | float8_ops | True
--   10014 | float8_ops | True
--   10015 | inet_ops | True
--   10016 | inet_ops | True
--   10017 | inet_ops | True
--   10018 | inet_ops | True
--   1979 | int2_ops | True
--   10019 | int2_ops | True
--   1978 | int4_ops | True
--   10020 | int4_ops | True
--   and 154 more

-- ---- query 11, prepared
SELECT coll.oid, collname, nspname FROM pg_collation coll JOIN pg_namespace ns ON ns.oid = coll.collnamespace;
-- SELECT 880: oid | collname | nspname
--   100 | default | pg_catalog
--   950 | C | pg_catalog
--   951 | POSIX | pg_catalog
--   962 | ucs_basic | pg_catalog
--   811 | pg_c_utf8 | pg_catalog
--   6411 | pg_unicode_fast | pg_catalog
--   963 | unicode | pg_catalog
--   12396 | C.utf8 | pg_catalog
--   12397 | en_US.utf8 | pg_catalog
--   12398 | en_US | pg_catalog
--   12399 | und-x-icu | pg_catalog
--   12400 | af-x-icu | pg_catalog
--   12401 | af-NA-x-icu | pg_catalog
--   12402 | af-ZA-x-icu | pg_catalog
--   12403 | agq-x-icu | pg_catalog
--   12404 | agq-CM-x-icu | pg_catalog
--   12405 | ak-x-icu | pg_catalog
--   12406 | ak-GH-x-icu | pg_catalog
--   12407 | am-x-icu | pg_catalog
--   12408 | am-ET-x-icu | pg_catalog
--   12409 | ar-x-icu | pg_catalog
--   12410 | ar-001-x-icu | pg_catalog
--   12411 | ar-AE-x-icu | pg_catalog
--   12412 | ar-BH-x-icu | pg_catalog
--   12413 | ar-DJ-x-icu | pg_catalog
--   and 855 more

-- ---- query 12, prepared
SELECT
  idxcls.oid AS idx_oid,
  nspname,
  cls.relname AS cls_relname,
  idxcls.relname AS idx_relname,
  indisunique,
  indnullsnotdistinct,
  indnkeyatts,
  pg_indexam_has_property(am.oid, 'can_order') as amcanorder,
  indkey,
  amname,
  indclass,
  indoption,
  indcollation,
  idxcls.reloptions AS idx_reloptions,
  CASE
    WHEN indexprs IS NULL THEN NULL
    ELSE pg_get_expr(indexprs, cls.oid)
  END AS exprs,
  CASE
    WHEN indpred IS NULL THEN NULL
    ELSE pg_get_expr(indpred, cls.oid)
  END AS pred
FROM pg_class AS cls
JOIN pg_namespace AS ns ON ns.oid = cls.relnamespace
JOIN pg_index AS idx ON indrelid = cls.oid
JOIN pg_class AS idxcls ON idxcls.oid = indexrelid
JOIN pg_am AS am ON am.oid = idxcls.relam
WHERE
  cls.relkind = 'r' AND
  nspname NOT IN ('pg_catalog', 'information_schema') AND
  NOT indisprimary AND
  cls.relname <> '__EFMigrationsHistory' AND
  -- Exclude tables which are members of PG extensions
  NOT EXISTS (
    SELECT 1 FROM pg_depend WHERE
      classid=(
        SELECT cls.oid
        FROM pg_class AS cls
        JOIN pg_namespace AS ns ON ns.oid = cls.relnamespace
        WHERE relname='pg_class' AND ns.nspname='pg_catalog'
      ) AND
      objid=cls.oid AND
      deptype IN ('e', 'x')
  );
-- SELECT 7: idx_oid | nspname | cls_relname | idx_relname | indisunique | indnullsnotdistinct | indnkeyatts | amcanorder | indkey | amname | indclass | indoption | indcollation | idx_reloptions | exprs | pred
--   16943 | public | comments | ix_comments_post_id | False | False | 1 | True | {2} | btree | {1978} | {0} | {0} | null | null | null
--   16944 | public | comments | ix_comments_user_id | False | False | 1 | True | {3} | btree | {1978} | {0} | {0} | null | null | null
--   16945 | public | post_tags | ix_post_tags_tag_id | False | False | 1 | True | {2} | btree | {1978} | {0} | {0} | null | null | null
--   16946 | public | posts | ix_posts_user_id | False | False | 1 | True | {2} | btree | {1978} | {0} | {0} | null | null | null
--   16947 | public | tags | ix_tags_name | True | False | 1 | True | {2} | btree | {3126} | {0} | {100} | null | null | null
--   16948 | public | users | ix_users_email | True | False | 1 | True | {2} | btree | {3126} | {0} | {100} | null | null | null
--   16949 | public | users | ix_users_name | False | False | 1 | True | {3} | btree | {3126} | {0} | {100} | null | null | null

-- ---- query 13, prepared
SELECT nspname, relname, typname, seqstart, seqincrement, seqmax, seqmin, seqcache, seqcycle
FROM pg_sequence
JOIN pg_class AS cls ON cls.oid=seqrelid
JOIN pg_namespace AS ns ON ns.oid = cls.relnamespace
JOIN pg_type AS typ ON typ.oid = seqtypid
/* Filter out owned serial and identity sequences */
WHERE NOT EXISTS (SELECT * FROM pg_depend AS dep WHERE dep.objid = cls.oid AND dep.deptype IN ('i', 'I', 'a'));
-- SELECT 0: nspname | relname | typname | seqstart | seqincrement | seqmax | seqmin | seqcache | seqcycle

-- ---- query 14, prepared
SELECT ns.nspname, extname, extversion
FROM pg_extension
JOIN pg_namespace ns ON ns.oid=extnamespace;
-- SELECT 1: nspname | extname | extversion
--   pg_catalog | plpgsql | 1.0

-- ---- query 15, prepared
SELECT
    nspname, collname, collprovider, collcollate, collctype,
    colllocale,
    collisdeterministic
FROM pg_collation coll
    JOIN pg_namespace ns ON ns.oid=coll.collnamespace
WHERE
    nspname NOT IN ('pg_catalog', 'information_schema');
-- SELECT 0: nspname | collname | collprovider | collcollate | collctype | colllocale | collisdeterministic

-- ======== from the program
-- query 1 again, with []
-- query 2 again, with []
-- query 3 again, with []

-- ======== back to the first
-- query 1 again, with []
-- query 2 again, with []
-- query 3 again, with []

-- ======== made without migrations
-- query 1 again, with []

-- ---- query 16, prepared
SELECT CASE WHEN COUNT(*) = 0 THEN FALSE ELSE TRUE END
FROM pg_class AS cls
JOIN pg_namespace AS ns ON ns.oid = cls.relnamespace
WHERE
        cls.relkind IN ('r', 'v', 'm', 'f', 'p') AND
        ns.nspname NOT IN ('pg_catalog', 'information_schema') AND
        -- Exclude tables which are members of PG extensions
        NOT EXISTS (
            SELECT 1 FROM pg_depend WHERE
                classid=(
                    SELECT cls.oid
                    FROM pg_class AS cls
                             JOIN pg_namespace AS ns ON ns.oid = cls.relnamespace
                    WHERE relname='pg_class' AND ns.nspname='pg_catalog'
                ) AND
                objid=cls.oid AND
                deptype IN ('e', 'x')
        );
-- SELECT 1: case
--   True
