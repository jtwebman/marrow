-- What the tools of sqlx ask about the tables, with the answers of stock Postgres 19 for the blog app.
-- Written by: scripts/compat.sh --schema sqlx

-- ======== queries checked while compiling

-- ---- query 1, simple
SELECT
attrelid table_oid,
attrelid::regclass::text table_name,
array_agg(ROW(attnum, attname)) AS columns
FROM (VALUES (16406, 1), (16406, 7)) lookup(table_oid, attribute_num)
INNER JOIN pg_catalog.pg_attribute ON lookup.table_oid = attrelid AND lookup.attribute_num = attnum
GROUP BY attrelid;
-- SELECT 1: table_oid | table_name | columns
--   16406 | users | {"(1,id)","(7,bio)"}

-- ---- query 2, prepared
SELECT NOT attnotnull FROM ( ( SELECT $1::int4 AS idx, $2::int4 AS table_id, $3::int2 AS col_idx ) UNION ALL ( SELECT $4::int4, $5::int4, $6::int2 ) ) AS col LEFT JOIN pg_catalog.pg_attribute ON table_id IS NOT NULL AND attrelid = table_id AND attnum = col_idx ORDER BY idx;
-- with ["0", "16406", "1", "1", "16406", "7"]
-- SELECT 2: ?column?
--   False
--   True

-- ---- query 3, prepared
EXPLAIN (VERBOSE, FORMAT JSON) EXECUTE sqlx_s_1(NULL, NULL);
-- EXPLAIN: QUERY PLAN
--   [ { "Plan": { "Node Type": "ModifyTable", "Operation": "Insert", "Parallel Aware": false, "Async Capable": false, "Relation Name": "users", "Schema": "public", "Alias": "users", "Startup Cost": 0.00, "Total Cost": 0.02, "Plan Rows": 1, "Plan Width": 506, "Disabled": false, "Output": ["users.id", "users.bio"], "Plans": [ { "Node Type": "Result", "Parent Relationship": "Outer", "Parallel Aware": false, "Async Capable": false, "Startup Cost": 0.00, "Total Cost": 0.02, "Plan Rows": 1, "Plan Width": 506, "Disabled": false, "Output": ["nextval('users_id_seq'::regclass)", "$1", "$2", "0", "now()", "NULL::timestamp with time zone", "NULL::text"] } ] } } ]

-- ---- query 4, simple
SELECT
attrelid table_oid,
attrelid::regclass::text table_name,
array_agg(ROW(attnum, attname)) AS columns
FROM (VALUES (16424, 1), (16424, 3), (16424, 7), (16406, 3), (16480, 4)) lookup(table_oid, attribute_num)
INNER JOIN pg_catalog.pg_attribute ON lookup.table_oid = attrelid AND lookup.attribute_num = attnum
GROUP BY attrelid;
-- SELECT 3: table_oid | table_name | columns
--   16406 | users | {"(3,name)"}
--   16424 | posts | {"(1,id)","(3,title)","(7,created_at)"}
--   16480 | comments | {"(4,body)"}

-- ---- query 5, prepared
SELECT NOT attnotnull FROM ( ( SELECT $1::int4 AS idx, $2::int4 AS table_id, $3::int2 AS col_idx ) UNION ALL ( SELECT $4::int4, $5::int4, $6::int2 ) UNION ALL ( SELECT $7::int4, $8::int4, $9::int2 ) UNION ALL ( SELECT $10::int4, $11::int4, $12::int2 ) UNION ALL ( SELECT $13::int4, $14::int4, $15::int2 ) UNION ALL ( SELECT $16::int4, $17::int4, $18::int2 ) ) AS col LEFT JOIN pg_catalog.pg_attribute ON table_id IS NOT NULL AND attrelid = table_id AND attnum = col_idx ORDER BY idx;
-- with ["0", "16424", "1", "1", "16424", "3", "2", "16424", "7", "3", "16406", "3", "4", "16480", "4", "5", null, null]
-- SELECT 6: ?column?
--   False
--   False
--   False
--   False
--   False
--   null

-- ---- query 6, prepared
EXPLAIN (VERBOSE, FORMAT JSON) EXECUTE sqlx_s_4(NULL, NULL);
-- EXPLAIN: QUERY PLAN
--   [ { "Plan": { "Node Type": "Sort", "Parallel Aware": false, "Async Capable": false, "Startup Cost": 64.39, "Total Cost": 64.77, "Plan Rows": 154, "Plan Width": 120, "Disabled": false, "Output": ["p.id", "p.title", "p.created_at", "u.name", "c.body", "(count(*) OVER w1)", "c.id"], "Sort Key": ["p.id", "c.id"], "Plans": [ { "Node Type": "WindowAgg", "Parent Relationship": "Outer", "Parallel Aware": false, "Async Capable": false, "Startup Cost": 58.64, "Total Cost": 58.79, "Plan Rows": 154, "Plan Width": 120, "Disabled": false, "Output": ["p.id", "p.title", "p.created_at", "u.name", "c.body", "count(*) OVER w1", "c.id"], "Window": "w1 AS ()", "Plans": [ { "Node Type": "Hash Join", "Parent Relationship": "Outer", "Parallel Aware": false, "Async Capable": false, "Join Type": "Inner", "Startup Cost": 34.82, "Total Cost": 56.87, "Plan Rows": 154, "Plan Width": 112, "Disabled": false, "Output": ["p.id", "p.title", "p.created_at", "u.name", "c.body", "c.id"], "Inner Unique": true, "Hash Cond": "(p.user_id = u.id)", "Plans": [ { "Node Type": "Hash Join", "Parent Relationship": "Outer", "Parallel Aware": false, "Async Capable": false, "Join Type": "Right", "Startup Cost": 21.45, "Total Cost": 43.08, "Plan Rows": 154, "Plan Width": 84, "Disabled": false, "Output": ["p.id", "p.title", "p.created_at", "p.user_id", "c.body", "c.id"], "Inner Unique": true, "Hash Cond": "(c.post_id = p.id)", "Plans": [ { "Node Type": "Seq Scan", "Parent Relationship": "Outer", "Parallel Aware": false, "Async Capable": false, "Relation Name": "comments", "Schema": "public", "Alias": "c", "Startup Cost": 0.00, "Total Cost": 19.20, "Plan Rows": 920, "Plan Width": 40, "Disabled": false, "Output": ["c.id", "c.post_id", "c.user_id", "c.body", "c.created_at", "c.updated_at"] }, { "Node Type": "Hash", "Parent Relationship": "Inner", "Parallel Aware": false, "Async Capable": false, "Startup Cost": 20.05, "Total Cost": 20.05, "Plan Rows": 112, "Plan Width": 48, "Disabled": false, "Output": ["p.id", "p.title", "p.created_at", "p.user_id"], "Plans": [ { "Node Type": "Seq Scan", "Parent Relationship": "Outer", "Parallel Aware": false, "Async Capable": false, "Relation Name": "posts", "Schema": "public", "Alias": "p", "Startup Cost": 0.00, "Total Cost": 20.05, "Plan Rows": 112, "Plan Width": 48, "Disabled": false, "Output": ["p.id", "p.title", "p.created_at", "p.user_id"], "Filter": "((p.views > $2) AND (p.published = $1))" } ] } ] }, { "Node Type": "Hash", "Parent Relationship": "Inner", "Parallel Aware": false, "Async Capable": false, "Startup Cost": 11.50, "Total Cost": 11.50, "Plan Rows": 150, "Plan Width": 36, "Disabled": false, "Output": ["u.name", "u.id"], "Plans": [ { "Node Type": "Seq Scan", "Parent Relationship": "Outer", "Parallel Aware": false, "Async Capable": false, "Relation Name": "users", "Schema": "public", "Alias": "u", "Startup Cost": 0.00, "Total Cost": 11.50, "Plan Rows": 150, "Plan Width": 36, "Disabled": false, "Output": ["u.name", "u.id"] } ] } ] } ] } ] } } ]

-- ---- query 7, simple
SELECT
attrelid table_oid,
attrelid::regclass::text table_name,
array_agg(ROW(attnum, attname)) AS columns
FROM (VALUES (16504, 11), (16504, 10), (16504, 6), (16504, 2), (16504, 3)) lookup(table_oid, attribute_num)
INNER JOIN pg_catalog.pg_attribute ON lookup.table_oid = attrelid AND lookup.attribute_num = attnum
GROUP BY attrelid;
-- SELECT 1: table_oid | table_name | columns
--   16504 | samples | {"(11,words)","(10,doc)","(6,price)","(2,token)","(3,day)"}

-- ---- query 8, prepared
SELECT NOT attnotnull FROM ( ( SELECT $1::int4 AS idx, $2::int4 AS table_id, $3::int2 AS col_idx ) UNION ALL ( SELECT $4::int4, $5::int4, $6::int2 ) UNION ALL ( SELECT $7::int4, $8::int4, $9::int2 ) UNION ALL ( SELECT $10::int4, $11::int4, $12::int2 ) UNION ALL ( SELECT $13::int4, $14::int4, $15::int2 ) ) AS col LEFT JOIN pg_catalog.pg_attribute ON table_id IS NOT NULL AND attrelid = table_id AND attnum = col_idx ORDER BY idx;
-- with ["0", "16504", "11", "1", "16504", "10", "2", "16504", "6", "3", "16504", "2", "4", "16504", "3"]
-- SELECT 5: ?column?
--   True
--   True
--   True
--   True
--   True

-- ---- query 9, prepared
EXPLAIN (VERBOSE, FORMAT JSON) EXECUTE sqlx_s_7(NULL);
-- EXPLAIN: QUERY PLAN
--   [ { "Plan": { "Node Type": "Seq Scan", "Parallel Aware": false, "Async Capable": false, "Relation Name": "samples", "Schema": "public", "Alias": "samples", "Startup Cost": 0.00, "Total Cost": 15.12, "Plan Rows": 2, "Plan Width": 100, "Disabled": false, "Output": ["words", "doc", "price", "token", "day"], "Filter": "(samples.words @> $1)" } } ]

-- ---- query 10, simple
SELECT pg_type.oid,
pg_type.oid::regtype::text pretty_name,
typname catalog_name,
original_name,
typtype,
typcategory,
NULLIF(typelem, 0::oid) typelem,
NULLIF(typbasetype, 0::oid) typbasetype,
rngsubtype,
COALESCE((SELECT array_agg(enumlabel) FROM (SELECT *
FROM pg_catalog.pg_enum
WHERE enumtypid = pg_type.oid
ORDER BY enumsortorder) labels),
'{}') enum_labels,
COALESCE(
(SELECT array_agg((attname, atttypid)) FROM (SELECT *
FROM pg_catalog.pg_attribute
WHERE attrelid = pg_type.typrelid
AND NOT attisdropped
AND attnum > 0
ORDER BY attnum) attributes),
'{}') record_attributes
FROM (SELECT DISTINCT ON(lookup_oid) original_name, lookup_oid
FROM (VALUES (NULL, 16400)) lookup_inner(original_name, lookup_oid)
ORDER BY lookup_oid) type_lookup
INNER JOIN pg_catalog.pg_type ON type_lookup.lookup_oid = pg_type.oid
LEFT JOIN pg_catalog.pg_range ON pg_type.oid = pg_range.rngtypid;
-- SELECT 1: oid | pretty_name | catalog_name | original_name | typtype | typcategory | typelem | typbasetype | rngsubtype | enum_labels | record_attributes
--   16400 | ticket_state | ticket_state | null | e | E | null | null | null | {open,closed} | {}

-- ---- query 11, simple
SELECT
attrelid table_oid,
attrelid::regclass::text table_name,
array_agg(ROW(attnum, attname)) AS columns
FROM (VALUES (16512, 3)) lookup(table_oid, attribute_num)
INNER JOIN pg_catalog.pg_attribute ON lookup.table_oid = attrelid AND lookup.attribute_num = attnum
GROUP BY attrelid;
-- SELECT 1: table_oid | table_name | columns
--   16512 | tickets | {"(3,state)"}

-- ---- query 12, prepared
SELECT NOT attnotnull FROM ( ( SELECT $1::int4 AS idx, $2::int4 AS table_id, $3::int2 AS col_idx ) ) AS col LEFT JOIN pg_catalog.pg_attribute ON table_id IS NOT NULL AND attrelid = table_id AND attnum = col_idx ORDER BY idx;
-- with ["0", "16512", "3"]
-- SELECT 1: ?column?
--   False

-- ---- query 13, prepared
EXPLAIN (VERBOSE, FORMAT JSON) EXECUTE sqlx_s_11(NULL);
-- EXPLAIN: QUERY PLAN
--   [ { "Plan": { "Node Type": "Seq Scan", "Parallel Aware": false, "Async Capable": false, "Relation Name": "tickets", "Schema": "public", "Alias": "tickets", "Startup Cost": 0.00, "Total Cost": 25.00, "Plan Rows": 6, "Plan Width": 4, "Disabled": false, "Output": ["state"], "Filter": "(tickets.state = $1)" } } ]

-- ---- query 14, simple
SELECT pg_type.oid,
pg_type.oid::regtype::text pretty_name,
typname catalog_name,
original_name,
typtype,
typcategory,
NULLIF(typelem, 0::oid) typelem,
NULLIF(typbasetype, 0::oid) typbasetype,
rngsubtype,
COALESCE((SELECT array_agg(enumlabel) FROM (SELECT *
FROM pg_catalog.pg_enum
WHERE enumtypid = pg_type.oid
ORDER BY enumsortorder) labels),
'{}') enum_labels,
COALESCE(
(SELECT array_agg((attname, atttypid)) FROM (SELECT *
FROM pg_catalog.pg_attribute
WHERE attrelid = pg_type.typrelid
AND NOT attisdropped
AND attnum > 0
ORDER BY attnum) attributes),
'{}') record_attributes
FROM (SELECT DISTINCT ON(lookup_oid) original_name, lookup_oid
FROM (VALUES (E'ticket_state', to_regtype(E'ticket_state')::oid)) lookup_inner(original_name, lookup_oid)
ORDER BY lookup_oid) type_lookup
INNER JOIN pg_catalog.pg_type ON type_lookup.lookup_oid = pg_type.oid
LEFT JOIN pg_catalog.pg_range ON pg_type.oid = pg_range.rngtypid;
-- SELECT 1: oid | pretty_name | catalog_name | original_name | typtype | typcategory | typelem | typbasetype | rngsubtype | enum_labels | record_attributes
--   16400 | ticket_state | ticket_state | ticket_state | e | E | null | null | null | {open,closed} | {}

-- ======== sqlx prepare
-- query 1 again, with []
-- query 2 again, with ["0", "16406", "1", "1", "16406", "7"]
-- query 3 again, with []
-- query 4 again, with []
-- query 5 again, with ["0", "16424", "1", "1", "16424", "3", "2", "16424", "7", "3", "16406", "3", "4", "16480", "4", "5", null, null]
-- query 6 again, with []
-- query 7 again, with []
-- query 8 again, with ["0", "16504", "11", "1", "16504", "10", "2", "16504", "6", "3", "16504", "2", "4", "16504", "3"]
-- query 9 again, with []
-- query 10 again, with []
-- query 11 again, with []
-- query 12 again, with ["0", "16512", "3"]
-- query 13 again, with []

-- ======== a type that sqlx doesn't know

-- ---- query 15, simple
SELECT pg_type.oid,
pg_type.oid::regtype::text pretty_name,
typname catalog_name,
original_name,
typtype,
typcategory,
NULLIF(typelem, 0::oid) typelem,
NULLIF(typbasetype, 0::oid) typbasetype,
rngsubtype,
COALESCE((SELECT array_agg(enumlabel) FROM (SELECT *
FROM pg_catalog.pg_enum
WHERE enumtypid = pg_type.oid
ORDER BY enumsortorder) labels),
'{}') enum_labels,
COALESCE(
(SELECT array_agg((attname, atttypid)) FROM (SELECT *
FROM pg_catalog.pg_attribute
WHERE attrelid = pg_type.typrelid
AND NOT attisdropped
AND attnum > 0
ORDER BY attnum) attributes),
'{}') record_attributes
FROM (SELECT DISTINCT ON(lookup_oid) original_name, lookup_oid
FROM (VALUES (NULL, 16525)) lookup_inner(original_name, lookup_oid)
ORDER BY lookup_oid) type_lookup
INNER JOIN pg_catalog.pg_type ON type_lookup.lookup_oid = pg_type.oid
LEFT JOIN pg_catalog.pg_range ON pg_type.oid = pg_range.rngtypid;
-- SELECT 1: oid | pretty_name | catalog_name | original_name | typtype | typcategory | typelem | typbasetype | rngsubtype | enum_labels | record_attributes
--   16525 | ticket_state | ticket_state | null | e | E | null | null | null | {open,closed} | {}

-- ---- query 16, simple
SELECT pg_type.oid,
pg_type.oid::regtype::text pretty_name,
typname catalog_name,
original_name,
typtype,
typcategory,
NULLIF(typelem, 0::oid) typelem,
NULLIF(typbasetype, 0::oid) typbasetype,
rngsubtype,
COALESCE((SELECT array_agg(enumlabel) FROM (SELECT *
FROM pg_catalog.pg_enum
WHERE enumtypid = pg_type.oid
ORDER BY enumsortorder) labels),
'{}') enum_labels,
COALESCE(
(SELECT array_agg((attname, atttypid)) FROM (SELECT *
FROM pg_catalog.pg_attribute
WHERE attrelid = pg_type.typrelid
AND NOT attisdropped
AND attnum > 0
ORDER BY attnum) attributes),
'{}') record_attributes
FROM (SELECT DISTINCT ON(lookup_oid) original_name, lookup_oid
FROM (VALUES (NULL, 16524)) lookup_inner(original_name, lookup_oid)
ORDER BY lookup_oid) type_lookup
INNER JOIN pg_catalog.pg_type ON type_lookup.lookup_oid = pg_type.oid
LEFT JOIN pg_catalog.pg_range ON pg_type.oid = pg_range.rngtypid;
-- SELECT 1: oid | pretty_name | catalog_name | original_name | typtype | typcategory | typelem | typbasetype | rngsubtype | enum_labels | record_attributes
--   16524 | ticket_state[] | _ticket_state | null | b | A | 16525 | null | null | {} | {}

-- ---- query 17, simple
SELECT pg_type.oid,
pg_type.oid::regtype::text pretty_name,
typname catalog_name,
original_name,
typtype,
typcategory,
NULLIF(typelem, 0::oid) typelem,
NULLIF(typbasetype, 0::oid) typbasetype,
rngsubtype,
COALESCE((SELECT array_agg(enumlabel) FROM (SELECT *
FROM pg_catalog.pg_enum
WHERE enumtypid = pg_type.oid
ORDER BY enumsortorder) labels),
'{}') enum_labels,
COALESCE(
(SELECT array_agg((attname, atttypid)) FROM (SELECT *
FROM pg_catalog.pg_attribute
WHERE attrelid = pg_type.typrelid
AND NOT attisdropped
AND attnum > 0
ORDER BY attnum) attributes),
'{}') record_attributes
FROM (SELECT DISTINCT ON(lookup_oid) original_name, lookup_oid
FROM (VALUES (NULL, 16531)) lookup_inner(original_name, lookup_oid)
ORDER BY lookup_oid) type_lookup
INNER JOIN pg_catalog.pg_type ON type_lookup.lookup_oid = pg_type.oid
LEFT JOIN pg_catalog.pg_range ON pg_type.oid = pg_range.rngtypid;
-- SELECT 1: oid | pretty_name | catalog_name | original_name | typtype | typcategory | typelem | typbasetype | rngsubtype | enum_labels | record_attributes
--   16531 | place | place | null | c | C | null | null | null | {} | {"(street,25)","(number,23)"}

-- ---- query 18, simple
SELECT pg_type.oid,
pg_type.oid::regtype::text pretty_name,
typname catalog_name,
original_name,
typtype,
typcategory,
NULLIF(typelem, 0::oid) typelem,
NULLIF(typbasetype, 0::oid) typbasetype,
rngsubtype,
COALESCE((SELECT array_agg(enumlabel) FROM (SELECT *
FROM pg_catalog.pg_enum
WHERE enumtypid = pg_type.oid
ORDER BY enumsortorder) labels),
'{}') enum_labels,
COALESCE(
(SELECT array_agg((attname, atttypid)) FROM (SELECT *
FROM pg_catalog.pg_attribute
WHERE attrelid = pg_type.typrelid
AND NOT attisdropped
AND attnum > 0
ORDER BY attnum) attributes),
'{}') record_attributes
FROM (SELECT DISTINCT ON(lookup_oid) original_name, lookup_oid
FROM (VALUES (NULL, 16538)) lookup_inner(original_name, lookup_oid)
ORDER BY lookup_oid) type_lookup
INNER JOIN pg_catalog.pg_type ON type_lookup.lookup_oid = pg_type.oid
LEFT JOIN pg_catalog.pg_range ON pg_type.oid = pg_range.rngtypid;
-- SELECT 1: oid | pretty_name | catalog_name | original_name | typtype | typcategory | typelem | typbasetype | rngsubtype | enum_labels | record_attributes
--   16538 | stretch | stretch | null | r | R | null | null | 701 | {} | {}
