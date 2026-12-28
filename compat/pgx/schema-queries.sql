-- What the tools of pgx ask about the tables, with the answers of stock Postgres 19 for the blog app.
-- Written by: scripts/compat.sh --schema pgx

-- ======== load one type

-- ---- query 1, prepared
select $1::text::regtype::oid;
-- with ["ticket_state"]
-- SELECT 1: oid
--   16691

-- ---- query 2, prepared
select typtype::text, typbasetype from pg_type where oid=$1;
-- with ["16691"]
-- SELECT 1: typtype | typbasetype
--   e | 0

-- query 1 with ["_ticket_state"]
-- SELECT 1: oid
--   16690

-- query 2 with ["16690"]
-- SELECT 1: typtype | typbasetype
--   b | 0

-- ---- query 3, prepared
select typelem, typdelim::text from pg_type where oid=$1;
-- with ["16690"]
-- SELECT 1: typelem | typdelim
--   16691 | ,

-- query 1 with ["place"]
-- SELECT 1: oid
--   16697

-- query 2 with ["16697"]
-- SELECT 1: typtype | typbasetype
--   c | 0

-- ---- query 4, prepared
select typrelid from pg_type where oid=$1;
-- with ["16697"]
-- SELECT 1: typrelid
--   16695

-- ---- query 5, prepared
select attname, atttypid
from pg_attribute
where attrelid=$1
	and not attisdropped
	and attnum > 0
order by attnum;
-- with ["16695"]
-- SELECT 2: attname | atttypid
--   street | 25
--   number | 23

-- query 1 with ["positive"]
-- SELECT 1: oid
--   16699

-- query 2 with ["16699"]
-- SELECT 1: typtype | typbasetype
--   d | 23

-- query 1 with ["stretch"]
-- SELECT 1: oid
--   16704

-- query 2 with ["16704"]
-- SELECT 1: typtype | typbasetype
--   r | 0

-- ---- query 6, prepared
select rngsubtype from pg_range where rngtypid=$1;
-- with ["16704"]
-- SELECT 1: rngsubtype
--   701

-- ======== load several types

-- ---- query 7, prepared
WITH RECURSIVE
-- resolve the names as SQL type names, like LoadType does. An unknown name is an error.
selected_types(oid) AS (
    SELECT name::regtype::oid
    FROM unnest($1::text[]) AS name
),
-- this builds a parent/child mapping of objects, allowing us to know
-- all the child (ie: dependent) types that a parent (type) requires
-- As can be seen, there are 3 ways this can occur (the last of which
-- is due to being a composite class, where the composite fields are children)
-- Without MATERIALIZED the catalog may be scanned again for every level of nesting.
pc(parent, child) AS MATERIALIZED (
    -- typtype = 'b' AND typelem != 0 is not sufficient to identify an array type: some
    -- scalar types (box, point, line, lseg, name, ...) also set typelem to describe their
    -- internal C representation. typcategory = 'A' is the reliable "is an array" signal.
    SELECT parent.oid, parent.typelem
    FROM pg_type parent
    WHERE parent.typtype = 'b' AND parent.typelem != 0 AND parent.typcategory = 'A'
UNION ALL
    SELECT parent.oid, parent.typbasetype
    FROM pg_type parent
    WHERE parent.typtypmod = -1 AND parent.typbasetype != 0
UNION ALL
    SELECT pg_type.oid, atttypid
    FROM pg_attribute
    INNER JOIN pg_class ON (pg_class.oid = pg_attribute.attrelid)
    INNER JOIN pg_type ON (pg_type.oid = pg_class.reltype)
    WHERE NOT attisdropped
      AND attnum > 0
),
-- Now construct a recursive query which includes a 'depth' element.
-- This is used to ensure that the "youngest" children are registered before
-- their parents.
-- Deduplicate relationships at each depth so shared dependencies do not
-- multiply the work at every level of a nested composite type.
relationships(parent, child, depth) AS (
    SELECT DISTINCT 0::OID, selected_types.oid, 0
    FROM selected_types
UNION
    SELECT pc.parent, pc.child, relationships.depth + 1
    FROM pc
    INNER JOIN relationships ON (pc.parent = relationships.child)
),
-- composite fields need to be encapsulated as a couple of arrays to provide the required information for registration
composite AS (
    SELECT pg_type.oid, ARRAY_AGG(attname ORDER BY attnum) AS attnames, ARRAY_AGG(atttypid ORDER BY ATTNUM) AS atttypids
    FROM pg_attribute
    INNER JOIN pg_class ON (pg_class.oid = pg_attribute.attrelid)
    INNER JOIN pg_type ON (pg_type.oid = pg_class.reltype)
    WHERE NOT attisdropped
      AND attnum > 0
    GROUP BY pg_type.oid
)
-- Bring together this information, showing all the information which might possibly be required
-- to complete the registration, applying filters to only show the items which relate to the selected
-- types/classes.
SELECT typname,
       pg_namespace.nspname,
       typtype,
       typbasetype,
       typelem,
       typdelim,
       pg_type.oid,
       COALESCE(multirange.rngtypid, 0) AS rngtypid,
       COALESCE(pg_range.rngsubtype, 0) AS rngsubtype,
       attnames, atttypids
    FROM relationships
    INNER JOIN pg_type ON (pg_type.oid = relationships.child)
    LEFT OUTER JOIN pg_range ON (pg_type.oid = pg_range.rngtypid)
    LEFT OUTER JOIN pg_range multirange ON (pg_type.oid = multirange.rngmultitypid)
    LEFT OUTER JOIN composite USING (oid)
    LEFT OUTER JOIN pg_namespace ON (pg_type.typnamespace = pg_namespace.oid)
    -- Only emit typtype = 'b' rows that are true arrays (typcategory = 'A'). Other base
    -- types, including ones with a non-zero typelem for non-array reasons (box, point,
    -- line, lseg, name, ...), already have a codec registered and must not be re-emitted,
    -- or LoadTypes will overwrite their correct codec with a bogus ArrayCodec.
    WHERE NOT (typtype = 'b' AND NOT (typelem != 0 AND typcategory = 'A'))
    GROUP BY typname, pg_namespace.nspname, typtype, typbasetype, typelem, typdelim, pg_type.oid, pg_range.rngsubtype,
        multirange.rngtypid,
        attnames, atttypids
    ORDER BY MAX(depth) desc, typname;
-- with ["{ticket_state,_ticket_state,place,positive,stretch}"]
-- SELECT 5: typname | nspname | typtype | typbasetype | typelem | typdelim | oid | rngtypid | rngsubtype | attnames | atttypids
--   ticket_state | public | e | 0 | 0 | , | 16691 | 0 | 0 | null | null
--   _ticket_state | public | b | 0 | 16691 | , | 16690 | 0 | 0 | null | null
--   place | public | c | 0 | 0 | , | 16697 | 0 | 0 | {street,number} | {25,23}
--   positive | public | d | 23 | 0 | , | 16699 | 0 | 0 | null | null
--   stretch | public | r | 0 | 0 | , | 16704 | 0 | 701 | null | null
