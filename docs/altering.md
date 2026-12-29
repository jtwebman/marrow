# Changing tables

What `ALTER TABLE`, `ALTER INDEX`, `ALTER SCHEMA` and `COMMENT ON` do, and how others go on reading meanwhile. `storage.md` tells how trees and transactions work, and `queries.md` how rows are read.

## The short version

- **An older snapshot sees the old table, a newer one the new, and never a mix.** A definition is ordinary rows of the catalog, so each snapshot reads the one that goes with its rows.
- **Most changes touch no row.** Adding a column with a default that's the same for every row is instant, and so are dropping one, renaming, and changing a default.
- **What must look at every row reads the table once,** however many things there are to check, and can stop and go on.
- **What must write every row writes a new tree** beside the old one. Until the commit the old one is still there, so a rollback or a crash just drops the new one.

## One statement

`Change` looks up the table, holds it alone, and looks again with a new snapshot if the lock was new. Nobody can be changing rows then: whoever writes holds the table until its transaction ends. Readers hold nothing and go on (R31).

Then it works out the whole new definition in memory: a copy of the table, changed by one action after the other. Several actions go in the order that Postgres has them: what drops things first, then types, new columns, constraints, and the rest. So `DROP COLUMN a, ADD COLUMN a int` works, and so does a constraint on a column that's added in the same statement.

Last it compares the catalog's rows for the old and the new table by their keys, and inserts, changes and deletes what differs. There's no code for each action that must remember which rows it has to change. New names go first: if someone took one just before, it all begins again.

Every change gives the table a new stamp. That's how plans that are kept find out, also those of tables that refer to it.

## Columns

- **A dropped column keeps its place.** It loses its name, its default and `NOT NULL`, and nothing finds it any more, but the rows still have what was in it. Postgres does the same, and its tools rely on it: the numbers in `pg_attribute` have gaps. Rows that are written later have a null there, so a changed row lets go of what it had. Dropped columns count towards the 1,600 that a table can have, until its rows are written again.
- **A row can have fewer columns than its table:** it's older than the last ones. What it lacks reads as the column's **missing value**, which the catalog keeps with the column, or as null. The missing value is worked out once, when the column is added, so `DEFAULT now()` gives every old row the same time. Changing the default later doesn't change it. A row that's written again gets the value itself.
- **When adding a column does write every row:** if its default gives each row something else (`random()`, `nextval()`, `serial`, identity), if it's a generated column, or if the value is longer than 2 KB, because every plan would have to carry it.
- **How every row is written again** (`pkg/run/remake.blood`): into new trees, which belong to the transaction, and then the indexes are filled from those. Whoever has an older snapshot still reads the old trees, so nobody sees a mix, and after a crash or a mistake there's only the old table. It stops and goes on like building an index, and a row that was begun is all that's ever done twice.
- **`serial`, identity and `nextval()` number the old rows in the order of the table's key,** or in the order they were added if it has none. Postgres goes by where they lie on disk, which changes when a row does.
- **`attmissingval`** in `pg_attribute` is `text` here, with the same characters in it. Postgres calls it `anyarray`.

## Names in expressions

Checks, defaults, generated columns and indexes keep their expressions as text, with what its literals and sequences mean. So renaming a column rewrites the texts that use it. The parser says where the names are; nothing else of the text changes. A table's own name in one (`t.a > 0`) is left out as soon as the table gets another name or schema.

## Looking at every row

`SET NOT NULL`, `ADD CHECK`, `VALIDATE CONSTRAINT`, and constraints on a new column. The table is read once with a snapshot that's renewed now and then, as when an index is made, and each row must pass everything. A new `UNIQUE` is an index that's made as `CREATE INDEX` does. With `USING INDEX` it takes over the tree of an index that's there, at once, because the keys in it are the same. A foreign key asks for each row whether what it refers to is there, and keeps that key until the transaction ends, as a row that's added does.

All of it happens after the catalog has changed, in the same transaction, one piece of work after another (`pkg/run/toil.blood`). If a row breaks a rule, the statement fails and its changes are undone.

A repeatable read transaction may still see rows from before others changed them. So it doesn't read the indexes that it made itself, which don't have those. And if one of its rows has a null where it asks for `NOT NULL`, that's `40001`: queries leave out `IS NULL` for such a column, so they'd miss the row. Postgres lets it through, and may then give a wrong answer.

`NOT VALID` skips it: the catalog says that older rows may break the rule, and `VALIDATE CONSTRAINT` looks at them later.

**While `VALIDATE CONSTRAINT` runs, others can change rows too.** It holds the table together with them, and only the change of the definition alone. They already obey the constraint, so whatever they write is fine, and only the rows from before need a look. One thing could slip through: a bad row that gets another key moves, perhaps to where the reading has been already. So a row that moves is checked against every foreign key that isn't valid yet, though its referring columns stay the same. That's the one case where Marrow refuses an `UPDATE` (`23503`) that Postgres allows.

This makes the way to add a foreign key to a big table that's in use: `ADD CONSTRAINT .. NOT VALID` takes a moment, and `VALIDATE CONSTRAINT` takes its time without holding up anyone.

## Primary keys

A table's rows stand in the order of its primary key, and its indexes find them by it. So adding, changing or dropping the key writes the whole table again, with its indexes (next but one section).

- **Dropping one** is where that shows most: Postgres only drops an index, which takes a moment, and here each row gets a hidden number instead of its key. They keep the order they had. The columns stay `NOT NULL`, as in Postgres.
- **To change a key, say it in one statement:** `ALTER TABLE t DROP CONSTRAINT t_pkey, ADD PRIMARY KEY (b)` writes the table once, and two statements write it twice. The same goes for a new column: `ADD COLUMN id bigserial PRIMARY KEY`.
- **`PRIMARY KEY USING INDEX`** saves nothing here, because the rows have to be sorted anyway. It works because tools use it. The index's tree goes, and foreign keys that rely on the index stay with the key.
- Nulls and doubles are found while the rows are sorted and stored: `23502` and `23505`. If there are both, either may be told.
- What refers to the key holds it: dropping it needs `CASCADE`, which drops those foreign keys too.

## In a dump

`marrow dump` writes tables first, then rows and indexes, then what refers to other tables, what isn't valid and comments. So tables can refer to each other in a circle, and rows that break a constraint that isn't valid load again.

A default or check means what it did in the session that wrote it (`'02/01/2026'` is January or February). If a table has some from different sessions, those that would mean something else are added by a statement of their own, after a `SET` of what they need. A generated column is made with `(null)` then, and gets its expression by `SET EXPRESSION` before any row comes.

## Writing every row

Adding or dropping a primary key, and the columns above. The rows go from the old tree to a new one that only this transaction knows, and the indexes are made anew.

- If the key stays the same, they're copied in order. If not, they're sorted by the new key first, on disk if there are many.
- Long values are copied to pages of the new tree.
- The old tree goes when the transaction commits, and its pages once no snapshot needs it (R29).
- **After a crash in the middle** the transaction has no commit, so the new tree and the catalog's changes go, as for any other transaction.
- **It doesn't begin again.** It remembers the last row it's done with, and gives way to others every few hundred rows.
- **A repeatable read transaction that changes its own snapshot's table this way** finds the newest rows in the new tree, not those of its snapshot. So does Postgres, whose manual warns about it.

## Another type

- **Values that are stored in the same bytes** need no new rows, only a new definition: `varchar(10)` to a longer one or to `text`, `numeric(6,2)` to `numeric(8,2)`, a time with more digits, or a domain to what it's over. `USING a::varchar(20)`, which some migration tools always write, counts as nothing if the column's words would do.
- **Otherwise every row is written again,** with what `USING` gives or the value cast as an `INSERT` would. `USING` sees the old row, with columns that the same statement drops or changes too.
- **Checks, indexes and constraints that use the column are read again,** from the words that Postgres shows for them: `CHECK (b > 0)` on a `numeric` column becomes `b > 0::numeric::float8` when that gets the type `float8`. If the words make no sense with the new type, the statement is refused. Checks are proven again, even if no row changes, since they may mean something else now.
- **A domain with rules** reads every row, and all of them must keep to the rules. One without a value gives `23502` if the domain is `NOT NULL`. The domain can't change meanwhile. A column without a default gets the domain's for new rows.
- **Foreign keys** must have types that can still be compared, on both sides. Those that refer to the column are proven again once its rows are written, with the other table held so that nobody changes it.
- **The default** keeps its words. A bare `'5'` has the old type, so it's refused if that can't be cast.
- An identity column's sequence gets the new type. A `serial`'s keeps its own, as in Postgres.
- A column that a generated one is made from can't change (`0A000`), as in Postgres.
- Another collation only gives new trees to the indexes that sort by it.

`SET EXPRESSION` works out a generated column for every row again. Constraints on it are proven again, and so are foreign keys that refer to it. It can use columns that the same statement adds.

## In the catalog

The format is still 6. New are values at the end of a column's row: whether it's dropped, and its missing value; and a new kind of row for comments. Files from before simply don't have them.

A comment goes with its object, and a column's with the column. `pg_description` shows them.
