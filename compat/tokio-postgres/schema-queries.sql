-- What the tools of tokio-postgres ask about the tables, with the answers of stock Postgres 19 for the blog app.
-- Written by: scripts/compat.sh --schema tokio-postgres

-- ======== a column with a type of its own: state

-- ---- query 1, prepared
SELECT t.typname, t.typtype, t.typelem, r.rngsubtype, t.typbasetype, n.nspname, t.typrelid
FROM pg_catalog.pg_type t
LEFT OUTER JOIN pg_catalog.pg_range r ON r.rngtypid OPERATOR(pg_catalog.=) t.oid
INNER JOIN pg_catalog.pg_namespace n ON t.typnamespace OPERATOR(pg_catalog.=) n.oid
WHERE t.oid OPERATOR(pg_catalog.=) $1;
-- with ["16564"]
-- SELECT 1: typname | typtype | typelem | rngsubtype | typbasetype | nspname | typrelid
--   ticket_state | e | 0 | null | 0 | public | 0

-- ---- query 2, prepared
SELECT enumlabel
FROM pg_catalog.pg_enum
WHERE enumtypid OPERATOR(pg_catalog.=) $1
ORDER BY enumsortorder;
-- with ["16564"]
-- SELECT 2: enumlabel
--   open
--   closed

-- ======== a column with a type of its own: states

-- query 1 with ["16563"]
-- SELECT 1: typname | typtype | typelem | rngsubtype | typbasetype | nspname | typrelid
--   _ticket_state | b | 16564 | null | 0 | public | 0
-- query 1 again, with ["16564"]
-- query 2 again, with ["16564"]

-- ======== a column with a type of its own: home

-- query 1 with ["16571"]
-- SELECT 1: typname | typtype | typelem | rngsubtype | typbasetype | nspname | typrelid
--   place | c | 0 | null | 0 | public | 16569

-- ---- query 3, prepared
SELECT attname, atttypid
FROM pg_catalog.pg_attribute
WHERE attrelid OPERATOR(pg_catalog.=) $1
AND NOT attisdropped
AND attnum OPERATOR(pg_catalog.>) 0
ORDER BY attnum;
-- with ["16569"]
-- SELECT 2: attname | atttypid
--   street | 25
--   number | 23

-- ======== a column with a type of its own: length

-- query 1 with ["16578"]
-- SELECT 1: typname | typtype | typelem | rngsubtype | typbasetype | nspname | typrelid
--   stretch | r | 0 | 701 | 0 | public | 0

-- ======== an enum there and back
-- query 1 again, with ["16564"]
-- query 2 again, with ["16564"]
