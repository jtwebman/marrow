# JSON

`pkg/types/jsonb` has all of `json` and `jsonb` that doesn't need SQL: reading, printing, operators and functions. `json` is text that was checked and kept as it is. `jsonb` is stored in our own layout, described here. The tests in `layout_tests.blood` pin its bytes.

## What it's for

Finding one field must not need the rest of the document: a long value is spread over many pages, and only the pages that are needed should be read. Most documents are under 200 bytes, so the layout must also be small.

## In SQL

`json`, `jsonb` and arrays of them work in columns, parameters, casts and `COPY`, with the operators `->`, `->>`, `#>`, `#>>`, `@>`, `<@`, `?`, `?|`, `?&`, `||`, `-` and `#-`, places in brackets such as `doc['tags'][0]`, and the functions that build, change and measure documents. `jsonb` can be compared, sorted and a primary key; `json` can't, as in Postgres. `jsonb_to_recordset` and its kin [give a document's records as rows](queries.md#functions-that-give-rows).

To collect rows, use `json_agg`, `jsonb_agg`, `json_object_agg` or `jsonb_object_agg`. For a stable array order, put `ORDER BY` inside the aggregate.

### Reading a document or quoting a value

Use `JSON(text)` to parse a document, or `JSON_SCALAR(value)` to convert a SQL value. The difference matters when you import text.

```sql
SELECT JSON('true') AS flag,
       JSON_SCALAR('true') AS label,
       JSON_SCALAR(12.50) AS price;
```

The flag is the JSON boolean `true`, the label is the JSON string `"true"` and the price is the JSON number `12.50`. Both functions return the `json` type and leave SQL nulls as SQL nulls.

`JSON` preserves whitespace and number spellings in text. Use `JSON(raw WITH UNIQUE KEYS)` to reject duplicate names, including in nested objects. Invalid JSON raises `22P02` and a duplicate key raises `22030`. To check an input without raising those errors, use [`IS JSON`](#validating-an-import). For UTF-8 bytes use `JSON(payload FORMAT JSON ENCODING UTF8)`.

### Building a document

Use `JSON_OBJECT` for named fields and `JSON_ARRAY` for a list of values. Keys and values can be SQL expressions. Separate a key from its value with `VALUE` or `:`. Before `VALUE`, put a key that uses an operator or `::` cast in parentheses, as in `(id::text) VALUE title`.

```sql
SELECT JSON_OBJECT(
    'id' VALUE 42,
    'labels' VALUE JSON_ARRAY('new', NULL, 'urgent'),
    'details' VALUE '{"attempts": 2}' FORMAT JSON,
    'owner' VALUE NULL
    ABSENT ON NULL WITH UNIQUE KEYS RETURNING jsonb
);
```

The result contains the number 42, two labels and a nested object. The `owner` field is absent. Without `FORMAT JSON`, the details would be a quoted string. Invalid JSON in a formatted value raises an error. For UTF-8 bytes use `FORMAT JSON ENCODING UTF8`.

By default an array skips SQL nulls and an object keeps them as JSON nulls. Set either behavior explicitly with `ABSENT ON NULL` or `NULL ON NULL`. The value `'null' FORMAT JSON` stays in arrays and in `json` objects. With `ABSENT ON NULL` a `jsonb` object also omits fields whose value is a JSON null. Nulls inside nested documents stay there.

Use `WITH UNIQUE KEYS` to reject duplicate keys, even if a field would be omitted for a null value. Otherwise `json` keeps duplicates and `jsonb` keeps the last included value. The default result type is `jsonb` if any value has that type and `json` otherwise. Use `RETURNING json`, `RETURNING jsonb`, `RETURNING text` or `RETURNING bytea` to choose explicitly.

Run `marrow guide json_array` or `marrow guide json_object` for examples without opening a database. The existing `json_object(text[])` and `json_object(text[], text[])` functions still build objects from arrays.

### Building an array from a query

Put a single-column query inside `JSON_ARRAY` to make one document from its rows. Put `ORDER BY` in that query to choose the order in the document.

```sql
SELECT JSON_ARRAY(
    SELECT JSON_OBJECT('id' VALUE id, 'label' VALUE label)
    FROM (VALUES (2, 'tea'), (1, 'coffee')) AS items(id, label)
    ORDER BY id
    RETURNING jsonb
);
```

A query with no rows gives `[]`. SQL nulls are skipped. To parse text as JSON, put `FORMAT JSON` after the query. For instance, `SELECT JSON_ARRAY(SELECT 'null' FORMAT JSON)` gives `[null]`. When the column already has type `jsonb`, the result defaults to `jsonb`.

### Building one document per group

Use `JSON_ARRAYAGG` to collect a group's values and `JSON_OBJECTAGG` to pair its keys with values. For example, this gives each team an ordered task list and a count by label.

```sql
WITH tasks(team, id, label, n) AS (
    VALUES ('red', 2, 'done', 3), ('red', 1, 'open', 5),
           ('blue', 3, 'open', 2), ('blue', 4, 'review', NULL)
)
SELECT team,
       JSON_ARRAYAGG(label ORDER BY id RETURNING jsonb) AS labels,
       JSON_OBJECTAGG(label VALUE n ABSENT ON NULL WITH UNIQUE KEYS
                      RETURNING jsonb) AS counts
FROM tasks
GROUP BY team
ORDER BY team;
```

The blue team gets `["open", "review"]` and `{"open": 2}`. Put the ordering inside `JSON_ARRAYAGG` to control the order of items. Both aggregates accept `FILTER (WHERE ...)` and `OVER (...)`. For a running list use `JSON_ARRAYAGG(label) OVER (PARTITION BY team ORDER BY id)`.

- Arrays skip SQL nulls by default. Objects keep them by default. Use `NULL ON NULL` or `ABSENT ON NULL` to choose.
- With no input rows, both aggregates return SQL `NULL`. Use `COALESCE(JSON_ARRAYAGG(label RETURNING jsonb), '[]'::jsonb)` to get an empty array instead.
- Object keys cannot be null. `WITH UNIQUE KEYS` checks every key in the group, including those omitted by `ABSENT ON NULL`. Repeated keys raise SQLSTATE `22030`.
- Use `FORMAT JSON` after a value to parse JSON text. The default result is `jsonb` for a `jsonb` value and `json` otherwise. Use `RETURNING` to choose a different result type.

Postgres also calls the unique-key aggregates `json_object_agg_unique` and `jsonb_object_agg_unique`. Append `_strict` to omit SQL null values.

### Validating an import

Use `IS JSON` to check text before casting it. Add `OBJECT`, `ARRAY` or `SCALAR` to require a specific shape. `IS JSON VALUE` accepts any JSON value. Malformed text returns false. SQL `NULL` gives SQL `NULL` for both `IS JSON` and `IS NOT JSON`. The text `'null'` is a valid JSON scalar.

```sql
CREATE TABLE inbox (id int PRIMARY KEY, raw text);
INSERT INTO inbox VALUES
    (1, '{"qty":1}'),
    (2, '{"qty":1,"qty":2}'),
    (3, 'unfinished'),
    (4, NULL);

SELECT id FROM inbox
WHERE raw IS JSON OBJECT WITH UNIQUE KEYS;
-- 1

SELECT id FROM inbox
WHERE raw IS NULL OR raw IS NOT JSON OBJECT WITH UNIQUE KEYS
ORDER BY id;
-- 2, 3, 4
```

By default, duplicate keys are allowed. `WITH UNIQUE KEYS` compares decoded names inside each object, including objects nested in arrays. Two different objects can each contain `"qty"`. To catch duplicate names, check the text or `json` value before converting to `jsonb`, which has already kept the last value for each name. For `bytea`, invalid UTF-8 or a zero byte raises 22021.

To enforce both presence and shape, declare `raw text NOT NULL CHECK (raw IS JSON OBJECT WITH UNIQUE KEYS)`. A syntax check alone cannot guarantee that a number fits in `jsonb`.

### Changing one part of a document

Use brackets on a `jsonb` column in `INSERT` or `UPDATE`. The new value must be valid JSON. Use `to_jsonb` for a SQL value like a string or a number.

```sql
CREATE TABLE orders (id int PRIMARY KEY, details jsonb);
INSERT INTO orders (id, details['items'][0]['name'])
VALUES (1, '"Tea"');
UPDATE orders
SET details['items'][0]['quantity'] = to_jsonb(3),
    details['paid'] = 'true'
WHERE id = 1
RETURNING details;
-- {"paid": true, "items": [{"name": "Tea", "quantity": 3}]}
```

Missing objects and arrays are created along the path. For a column that's SQL `NULL`, `details[2]` starts an array and `details['2']` starts an object. Within a missing path, a numeric string also starts an array. Array indexes start at zero, and negative indexes count from the end. A write past the end pads the gap with JSON nulls and counts them against the memory budget.

Assigning SQL `NULL` stores a JSON null. A null subscript is an error (22004). Traversing an existing scalar, including JSON null, fails the statement (22023). Other fields and array elements survive the change. The update writes the new document as a whole.

A key for sorting holds the whole document in the order of Postgres: an empty array first, then `null`, text, numbers, `false`, `true`, arrays and objects by their size, then what's in them. Numbers that are equal but look different, such as 1 and 1.0, have the same key, and how they look is kept behind it.

Marrow still lacks `jsonpath`, `JSON_VALUE`, `JSON_TABLE`, an index for `@>`, and partial reads of long documents.

## The layout

Every value starts with one byte. **A value inside a document is a whole document by itself**, so `->` gives a range of the bytes and copies nothing.

| Bits | Meaning |
|---|---|
| 0-2 | 0 null, 1 string, 2 number, 3 false, 4 true, 5 array, 6 object |
| 3-4 | for a number: 0 whole, 1 decimal, 2 wide; for an array or object: the width of its table, less one |
| 5-7 | the version of the layout, now 1 |

What follows:

- **null, true, false:** nothing.
- **string:** its UTF-8 bytes. Their number follows from where the value ends.
- **whole number:** the fewest bytes that hold it, lowest first, two's complement. Zero has none.
- **decimal:** a byte with the digits after the point (1-255), then all digits as a whole number. 1.50 is 2 and 150, so trailing zeros stay.
- **wide number:** what doesn't fit an `i64` or that byte, as `numeric` is stored.
- **empty array or object:** nothing.
- **array:** count, where each value ends, the values.
- **object:** count, where each key ends, where each value ends, the keys, the values. Keys are sorted by length and then by bytes, as in Postgres.

The count and the ends are 1, 2, 3 or 4 bytes wide each, the fewest that hold the size of all keys and values together. Ends count from the first key and from the first value. Nothing is aligned.

`{"a": "x", "c": true, "bb": 1}` is

```
26          object, table 1 byte wide, version 1
03          3 fields
01 02 04    where the keys end
02 03 05    where the values end
61 63 62 62 a c bb
21 78       "x"
24          true
22 01       1
```

To find a key: read the start, halve the list of key ends (a key of another length needn't be read at all), then read where the value starts and ends. In an object with 100,000 fields that takes under 40 reads and 400 bytes. An array's element takes two reads.

A document has exactly one form in bytes, except that 1.0 and 1 are equal and look different, as in Postgres. So equal bytes mean equal documents. Hashing gives equal numbers the same hash.

A typical small document of 84 bytes of text takes 57 bytes here and 114 in Postgres.

### Why not otherwise

- **Postgres's format:** 4 bytes for each key and value and alignment make small documents larger than their text. It stores lengths with an end only now and then, so finding a value adds up to 32 numbers.
- **The table after the values:** it could be written in one go, but the reader would start at the end, and then go back.
- **Keys in the order they came, with a sorted list beside them:** larger, and Postgres shows keys sorted anyway.
- **Each value beside its key:** a search would pull in the values' pages.
- **A dictionary of keys for each table:** much smaller, but a value would mean nothing by itself, and tables would need upkeep. It can still be added in front of this, or as version 2.
- **A tree of objects in memory while parsing:** many small allocations. See below for what we do.
- **`std.json`:** it stops at 128 levels, lets half of a surrogate pair through, and its errors aren't Postgres's. We only use its fast search for the next quote or backslash.

## Reading in parts

`Finder` (one path), `Walk` (every entry), `Printer` (text) and `Containment` (`@>`) get a `Part`, some bytes of the value. When it doesn't have what they need, they fail with `Need { from, to }`. Fetch that, or more, and call again: **they keep their place** and never start over. `Printer` also stops after a given amount of text and `Containment` after a given amount of work, so that a long one can be cancelled. `Walk` keeps up to 1 KB of each table, so it doesn't jump between a table and its values for every entry.

For bytes that are all there, use `find`, `to_text`, `contains` and the others. Comparing, hashing and the operators that change a value need all of it.

## Making a value

The table comes before the values and its width depends on their size, so a value can't be written front to back in one go. The parser goes through the text once and makes a flat list of 8-byte words, one for each value and two for each key, that point into the text. Then all sizes are known, and the bytes are written once, in order. Operators like `||` do the same with words that point into the old value, so what doesn't change is copied as one piece.

**Memory:** everything that is allocated to read a text adds up to at most 24 times its size, and 1.5 MB for the nesting, or 5 MB when 16,000 levels are closed again. That's the worst we found, objects with two tiny fields; plain numbers take 18 and long strings under 3. What's in use at one time is less. The stored value takes at most 3 times the text (`0,` becomes 5 bytes in a very large array). Only printing can grow more, as in Postgres: `1e131071` has 131,072 digits, and `jsonb_pretty` indents. `Printer` gives such text in pieces.

A statement asks for that memory first (`json_room.blood`, measured by its tests). To say how much, a document of 512 bytes or more is gone through once, and a smaller one only if a number in it could be very long.

## Damaged bytes

Readers check every place before they use it, and a value inside another is always smaller, so damaged bytes give an error (XX001) or a wrong document, never a trap or endless work. Page checksums are what finds damage. `check` proves that a value is exactly what we would have written.

## Limits and differences from Postgres

- Text may be nested 16,000 deep. Stock stops at about 14,490 with its default stack, and at 8,148 for `@>`. Stored values can be nested 100,000 deep.
- A string, array or object takes at most 268,435,455 bytes, as in Postgres. We count the table too, and ours has other sizes, so the exact spot differs.
- The errors for too much nesting and too long a text have other details, as those talk about Postgres's stack and buffers.
- Strings compare by bytes, as in stock with the `C` collation, whatever the database's own collation is.
- `json` keeps stock's oddities: with equal keys the last one counts, but a path can still go through an earlier one, and a place counted from an array's end is worked out once, from the first array at that level that is long enough. `'{"x":[1,2,3],"a":[4,5]}'::json #> '{a,-1}'` is null there and here. `jsonb` has none of that.
- In `count(x)`, stock doesn't work out an `x` it can prove is never null, and so misses a mistake in it. We report it.
