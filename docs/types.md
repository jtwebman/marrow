# Types that users make

`CREATE TYPE mood AS ENUM ('sad', 'ok', 'happy')` makes a type for a column that takes one of a few words. Most ORMs make them. This is how they work inside, and where they differ from Postgres.

**What works:** `CREATE TYPE .. AS ENUM`, `ALTER TYPE` (`ADD VALUE`, `RENAME VALUE`, `RENAME TO`, `SET SCHEMA`, and `OWNER TO` yourself) and `DROP TYPE`, enums and arrays of them in columns, defaults, checks, keys, indexes, parameters and `COPY`, comparing, sorting, `min` and `max`, casts, the `enum_` functions, `COMMENT ON TYPE`, `pg_type` and `pg_enum`, and dumps. **Not yet:** other kinds of types, and domains. They get `0A000`.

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

**An OID says what kind of type it is,** so that a stored column needs no second look. Types that users make get a number that 4 divides. The array of that type has the next one. Numbers like that are found by skipping the few before them.

What the number stands for is an `EnumType`: its name, and each label with its place and OID. Whatever turns a value into text or back needs it, and finds it in `types.Env`, beside the time zone. It gets there with the tables:

- A `catalog.Table` holds the enums of its columns and expressions.
- `Reader.know_types` looks up those that a statement names, as in `'ok'::mood`, before it's planned.
- A plan is made anew when one of its types changed, as it is when a table changed.

## Names that change

A default is kept as its author wrote it: `'ok'::mood`. Both words may be renamed later, so an expression in the catalog keeps the numbers of the types that it names, and the last object number that had been given out when it was written. **A label is then looked up as of that number:** each keeps its former names, and until when it had them. `RENAME VALUE` forgets those that no expression goes by any more. What's shown, in a dump too, are the names of today: a dump has the author's words, with only the labels and names in them replaced.

**Nobody waits for a new label.** `ADD VALUE` doesn't wait for those who use the type, nor they for it. So an `UPDATE` can wait for a row and then find a label in it that wasn't there when the statement began. It asks the catalog for that one label and goes on where it was. Labels that it knew keep the names that they had for it.

**A label that not even the newest catalog has is damage** (`XX001`). It's told wherever such a value is met, and never shown as something else.

`RENAME VALUE`, `RENAME TO` and `SET SCHEMA` change what words mean, so they wait for whoever makes a table or an index with the type.

## What depends on a type

The catalog has a row for each column of the type, or of an array of it, and one for each table with an expression that names it. `DROP TYPE` finds them there. Without `CASCADE` it lists them and refuses.

With `CASCADE` it takes them along: columns of the type, generated columns that use one of these or name the type, defaults, checks and indexes that name it, and whatever a dropped column takes along: its constraints and indexes, foreign keys elsewhere that need those, and its sequences with the defaults that use them. The tables stay, with all their rows. `DROP SCHEMA .. CASCADE` does the same for the types in the schema. If one of the columns is in a primary key, the key goes too, and all rows of that table are written again, because they stand in the key's order.

A table with a column of the type holds a lock on it while it's made, and `ALTER TYPE` and `DROP TYPE` hold it alone.

## Where it differs from Postgres

- **Labels take at most 1 MB for each type.** Whoever uses a table with such a column keeps all of them in memory. That's some 10,000 labels of 60 letters.
- **`pg_enum.enumsortorder`** counts 1, 2, 3 and so on. In Postgres a label that's added between two others has a number between theirs.
- **An array type's name** is the type's after a `_`, and it gives way to whoever wants that name, all as in Postgres. But tables have no array types here, so they never make one give way.
- **The list of what goes along** can be in another order, and can say that something needs the column where Postgres says that it needs the column's type.
- **A new label can be used at once,** in the transaction that added it. Postgres gives `55P04`. It can't take the label out of an index again if the transaction fails, and we undo every change.
- **A statement keeps the names that labels had when it began,** also if another session renames one meanwhile. Postgres shows the new name from then on.
