# Types that users make

`CREATE TYPE mood AS ENUM ('sad', 'ok', 'happy')` makes a type for a column that takes one of a few words. Most ORMs make them. This is how they work inside, and where they differ from Postgres.

Marrow supports `CREATE TYPE .. AS ENUM`, `ALTER TYPE` (`ADD VALUE`, `RENAME VALUE`, `RENAME TO`, `SET SCHEMA` and `OWNER TO`) and `DROP TYPE`, enums and arrays of them in columns, defaults, checks, keys, indexes, parameters and `COPY`, comparing, sorting, `min` and `max`, casts, the `enum_` functions, `COMMENT ON TYPE`, `pg_type` and `pg_enum`, and dumps. See also [domains](#domains), [composite types](#composite-types), [built-in ranges](#built-in-ranges) and [custom ranges](#custom-ranges).

## What a value is

A value of an enum is stored as a **place**: a few bytes that say where its label stands among the others. Sorting by those bytes is sorting by the enum's order. The label itself is only in the catalog.

- **Small:** one byte with up to 62 labels, and two or three with thousands. Postgres takes four.
- **In order:** an index on an enum compares bytes, and knows nothing about labels.
- **A place never changes.** Renaming a label or the type writes one row of the catalog and none of any table.
- **There's always a place between two others,** so `ALTER TYPE mood ADD VALUE 'meh' BEFORE 'ok'` changes no row either, however often it's done.

A place is a number between 0 and 1, written in base 126 without zeros at its end, with a byte from 2 to 127 for each digit. Bytes 0 and 1 are left out because keys use them to end a text. New places come from `pkg/types/enums.blood`:

- The labels of `CREATE TYPE` are spread out evenly, with room between them.
- One more at an end takes the next digit after its neighbour. So does one that's put before the same label again and again, which is what happens when the last one is `other`. That way a hundred of them cost one more byte, and not a byte for every seven.
- Anywhere else it's the middle.

## What a type is

`types.Type` is copied everywhere, so it stays small: an enum is `.Enum(id)`, and an array of one is `.Array(..)` with that number inside. The number is the type's OID, which clients see.

**An OID says what kind of type it is.** An enum gets a multiple of four. A domain gets a number two above a multiple of four. The corresponding array gets the next number. The object counter skips the block from 2³⁰ through 2³¹ − 1 reserved for composite types, their arrays and future types. See [the OID layout](../pkg/types/numbers.blood).

What the number stands for is an `EnumType`: its name, and each label with its place and OID. Whatever turns a value into text or back needs it, and finds it in `types.Env`, beside the time zone. It gets there with the tables:

- A `catalog.Table` holds the enums of its columns and expressions.
- `Reader.know_types` looks up those that a statement names, as in `'ok'::mood`, before it's planned.
- A plan is made anew when one of its types changed, as it is when a table changed.

## Names that change

A default is kept as its author wrote it: `'ok'::mood`. Both words may be renamed later, so an expression in the catalog keeps the numbers of the types that it names, and the last object number that had been given out when it was written. **A label is then looked up as of that number:** each keeps its former names, and until when it had them. `RENAME VALUE` forgets those that no expression goes by any more. What's shown, in a dump too, are the names of today: a dump has the author's words, with only the labels and names in them replaced.

**Nobody waits for a new label.** `ADD VALUE` doesn't wait for those who use the type, nor they for it. So an `UPDATE` can wait for a row and then find a label in it that wasn't there when the statement began. It asks the catalog for that one label and goes on where it was. Labels that it knew keep the names that they had for it.

**A label that not even the newest catalog has is damage** (`XX001`). It's told wherever such a value is met, and never shown as something else.

`RENAME VALUE`, `RENAME TO` and `SET SCHEMA` change what words mean, so they wait for whoever makes a table or an index with the type.

## Domains

`CREATE DOMAIN email AS text CHECK (VALUE ~ '@')` gives a type another name, and rules that each of its values keeps to: write them once, and every column of that type has them. `CREATE DOMAIN` with `DEFAULT`, `COLLATE`, `NOT NULL` and any number of `CHECK`s works, over any type, an enum, an array or another domain. So does all of `ALTER DOMAIN` (rules with `NOT VALID` and `VALIDATE CONSTRAINT` too), `DROP DOMAIN`, `COMMENT ON DOMAIN`, arrays of domains, the system tables and dumps. A domain has an owner and rights like any other type: `ALTER DOMAIN .. OWNER TO`, `GRANT USAGE ON DOMAIN`, `ALTER DEFAULT PRIVILEGES .. ON TYPES`.

**A domain's value is a plain value of the type below it.** It's stored, sorted, compared and sent as that. Even a client is told `integer` for a column of a domain over it, as in Postgres. So a rule costs nothing except where a value becomes one of the domain: when it's stored, by `COPY` too, and by a cast. Elsewhere an expression only knows the domain's name, for `pg_typeof` and arrays. `x + 1` is a plain number again.

**The rules of the domain below come first,** then its own by their names, and `NOT NULL` before all of them. A column without a value or default of its own gets the domain's, or a null, and that has to keep to the rules like any other value.

**Where a document becomes rows,** as in `json_to_record(..) AS x(age age)` or `jsonb_populate_recordset(null::people, ..)`, each value has to keep to the rules, also one that the query doesn't use or that's missing in the document.

**A column can become one of a domain and stop being one,** with `ALTER TABLE .. ALTER COLUMN .. TYPE`. All rows are checked then, and the table stays as it was if one of them breaks a rule. A default of the column stays. If it has none, new rows get the domain's.

**A new rule reads the rows that are there,** in every table with a column of the domain, or of one that's over it, and is refused if one breaks it. Those who change such a table wait meanwhile, and readers don't. With `NOT VALID` it only holds for values from then on. `VALIDATE CONSTRAINT` reads the rows later.

A plan holds the domains that it uses, and is made anew when one changes. So a rule holds for every session and every prepared statement as soon as it's committed. A transaction that began before, at repeatable read, gets `40001` if it stores such a value.

## Composite types

A composite value groups named fields into one column. A field can itself hold another composite value or an array.

```sql
CREATE TYPE coordinates AS (x integer, y integer);
CREATE TYPE address AS (label text, pos coordinates);
CREATE TABLE places (id integer PRIMARY KEY, site address);
INSERT INTO places (id, site.label, site.pos.x) VALUES (1, 'home', 3);
UPDATE places SET site.pos.y = 4 WHERE id = 1;
SELECT (site).label, (site).pos.x, (site).pos.y FROM places;
```

Use parentheses around the column when reading a field. Leave them off the assignment target. In this example the insert leaves `y` null. The update sets `y` and keeps `label` and `x`. A partial insert starts with null fields even when the column has a default. A full value can also be written as `ROW('home', ROW(3,4)::coordinates)::address`.

When an attribute is dropped, its original position stays reserved. Reading a value written before an `ALTER TYPE` matches the surviving fields by position and supplies nulls for new attributes. A dump puts the nested types before the tables that use them. Both text and binary `COPY` support named composites.

## Built-in ranges

A range represents the values between two bounds. Marrow supports `int4range`, `int8range`, `numrange`, `daterange`, `tsrange` and `tstzrange`, including arrays of them. Use `tsrange` for local timestamps and `tstzrange` for instants.

```sql
CREATE TABLE stays (id integer PRIMARY KEY, nights daterange);
INSERT INTO stays VALUES (1, daterange('2027-01-01', '2027-01-04'));

-- The guest stays on January 3 and leaves on January 4.
SELECT id FROM stays WHERE nights @> DATE '2027-01-03';

-- Find stays that overlap a requested interval.
SELECT id, lower(nights), upper(nights)
FROM stays
WHERE nights && daterange('2027-01-03', '2027-01-06');
```

The default bounds `[)` include the lower end and exclude the upper end. Pass `'[]'`, `'(]'` or `'()'` as the third argument to change that. Integer and date ranges advance open lower bounds and closed upper bounds where possible. For example, `'[1,3]'::int4range` reads back as `[1,4)`.

A null endpoint leaves that side open. `int4range(NULL, NULL)` covers all integers. `'empty'::int4range` contains none. Test these cases with `lower_inf`, `upper_inf` and `isempty`. Use `lower_inc` and `upper_inc` for inclusion.

`*` takes the intersection, `+` the union and `-` the difference. A union or difference that would need two pieces raises `22000`. `range_merge(a, b)` gives the smallest range covering both, including any gap.

B-tree indexes support equality and ordering. Equal numeric bounds with different scales have the same index key, and each stored value keeps its own scale. Multiranges and GiST indexes are still pending.

## Custom ranges

Use `CREATE TYPE .. AS RANGE` to give a span its own name and choose the type of its endpoints.

```sql
CREATE TYPE stretch AS RANGE (subtype = float8);
CREATE TABLE paths (id integer PRIMARY KEY, length stretch);
INSERT INTO paths VALUES (1, stretch(1, 2, '[]'));
SELECT length, lower(length), upper(length)
FROM paths
WHERE length @> 1.5::float8;
-- [1,2] | 1 | 2
```

The two-argument constructor uses `[)`. The three-argument form takes the bounds as text. Custom ranges keep the bounds you supply, including for integer and date subtypes. For example, a custom integer range `(1,2)` stays `(1,2)`. PostgreSQL only converts such bounds when the type has a canonicalization function.

Supported subtypes are `int2`, `int4`, `int8`, `float4`, `float8`, `numeric`, `date`, `time`, `timestamp`, `timestamptz`, `interval`, `boolean`, `uuid`, `bytea`, `oid`, `inet`, `cidr`, `macaddr` and `macaddr8`. You can use these ranges in arrays, keys, defaults and views. Look up the subtype in `pg_range.rngsubtype` and the two constructors in `pg_proc`.

Only the `subtype` option is supported. Marrow rejects collatable and user-defined endpoint types and extra range options. It does not create a matching multirange type.

## What depends on a type

The catalog has a row for each column of the type, or of an array of it, and one for each table with an expression that names it. `DROP TYPE` finds them there. Without `CASCADE` it lists them and refuses.

With `CASCADE` it takes them along: columns of the type, generated columns that use one of these or name the type, defaults, checks and indexes that name it, and whatever a dropped column takes along: its constraints and indexes, foreign keys elsewhere that need those, and its sequences with the defaults that use them. The tables stay, with all their rows. `DROP SCHEMA .. CASCADE` does the same for the types in the schema. If one of the columns is in a primary key, the key goes too, and all rows of that table are written again, because they stand in the key's order.

A table with a column of the type holds a lock on it while it's made, and `ALTER TYPE` and `DROP TYPE` hold it alone.

A domain goes along with the type it's over, and with a type or sequence that its default uses, as in Postgres. If only a rule names the type, only the rule goes.

## Where it differs from Postgres

- **Labels take at most 1 MB for each type.** Whoever uses a table with such a column keeps all of them in memory. That's some 10,000 labels of 60 letters.
- **`pg_enum.enumsortorder`** counts 1, 2, 3 and so on. In Postgres a label that's added between two others has a number between theirs.
- **An array type's name** is the type's after a `_`, and it gives way to whoever wants that name, all as in Postgres. But tables have no array types here, so they never make one give way.
- **The list of what goes along** can be in another order, and can say that something needs the column where Postgres says that it needs the column's type.
- **A new label can be used at once,** in the transaction that added it. Postgres gives `55P04`. It can't take the label out of an index again if the transaction fails, and we undo every change.
- **A domain over an enum compares like the enum.** Postgres has no operator for it (`status = 'open'` gives `42883` there), nor for an array of a domain beside an array of the type below.
- **Parameters that are declared as a domain are described as the type below it,** since that's what a driver has to send. They're checked all the same.
- **A wrong default of an array of a domain,** such as `code[] DEFAULT '{much too long}'`, is refused when a row would get it. Postgres refuses the table.
- **A literal beside an array of a domain** gets the domain's length and precision, as in Postgres: beside a `numeric(4,1)` it's 1.3 for `'{1.25}'`. But one that the domain refuses isn't an error, only another array: `a = '{-1}'` is false if the domain only takes what's above 0, and Postgres says `23514`. So with a parameter without a type, what comes out is an array of what the domain is over: `a || $1` gives a `numeric[]`. `pg_get_constraintdef` shows such a literal as it's read, so 1.3.
- **Arrays of a domain that's over an array** are `0A000`, because an array here can't have arrays inside.
- **Arrays of a domain** can show other casts in definitions, as in `pg_get_expr`, such as `(ARRAY[1])::pos[]` for `ARRAY[(1)::pos]`, and so can a check or an index: `('{1}'::integer[])::pos[]` for `'{1}'::pos[]`. It means the same.
- **Rows from a JSON document** are checked one by one as they're read, so `LIMIT 2` says nothing of a third that breaks a rule. Postgres reads all of them first.
- **A domain and all that it's made of take at most 1 MB** (`54000`), because every session that uses it has all of that in memory. Rules that name each other's domains in a circle give `54001` when they're used, as in Postgres.
- **A statement keeps the names that labels had when it began,** also if another session renames one meanwhile. Postgres shows the new name from then on.
