# Views

How `CREATE VIEW` works, for whoever changes the code. What a user could notice is under **What's different from Postgres**.

## The short version

- **A view keeps its query as it was written,** and beside it what each name in it meant: the numbers of its tables, and the names that their columns had.
- **So nothing that's renamed later changes a view.** Columns added later don't show in its `SELECT *`.
- **What a view uses can't be dropped** without `CASCADE`, which drops the view too.
- **Reading a view is reading its query,** as if it stood there in brackets. Locks, `FOR UPDATE` and memory go by the tables below.
- Rows can't be changed through a view yet (`0A000`).

## What's kept

A view is a `catalog.Table` with a `ViewBody` (`pkg/catalog/view.blood`) and no rows.

| | |
|---|---|
| `query` | Its words, and the time, time zone and date order they were written in, as for a default (`Written`) |
| `uses` | For every table in the query, in the order they're written: its number, its name then, the names of all its columns then, and which of them the query reads |
| `keys` | The primary keys it can't do without: `GROUP BY id` lets the other columns be used only while `id` is the key |
| `kinds` | The enums of what it reads |

- When a statement names a view, the tables in the view's query are found by number, and the binder gets them under the names that the query knows (`Sources`, `Use`). A column that came later has no name there, so nothing can mean it by mistake.
- Names of types and sequences keep their numbers too, as in defaults.
- `pkg/catalog/layout.blood` tells how it's stored. An object that a view needs has a row `need(object, view, column)`, so finding a table's views doesn't look at all views.
- At most 32 views deep and 256 in one statement (`54001`).

## Writing it down again

`pg_get_viewdef`, `marrow dump` and `marrow schema` need the query with today's names. `pkg/catalog/view_text.blood` binds the kept query again and replaces only the words that have to change:

- **Tables** get their name of now, and the old one as an alias if it differs: `FROM people` becomes `FROM humans AS people`.
- **Columns** that were renamed come back in the alias's list: `FROM people AS people(id, name)`. So does a table with a new column whose name the query uses, and one in a `NATURAL JOIN`.
- **`*`** is spelled out if the table has columns that the view doesn't know.
- **Dates, times and enum labels** are replaced by their value if they'd mean something else in another session, at another time or by now.
- If the view's columns have other names than the query's, there's a `SELECT * FROM (..) AS v(a, b)` around it.

A dump writes each view after those that it reads. That's not always the order they were made in: `CREATE OR REPLACE` can make an older view read a newer one.

## Dropping and altering

- `cascade.blood` follows needs from tables, columns, types, sequences and keys to views, and from views to views.
- A column that a view reads can't change its type (`0A000`, as in Postgres): drop the view first.
- `CREATE OR REPLACE VIEW` may add columns at the end. Names, types and collations of those that were there stay, or it's `42P16`.
- A view that would read itself is refused with `42P17`.
- Everyone who uses a view locks it like a table, and the tables below it too.

## Rights

- Whoever reads a view needs `SELECT` on the view, or on the columns they read.
- **What the view reads it reads for its owner,** who needs `SELECT` on every column that the query names, also those that nobody asks for. The owner is looked up each time, so `OWNER TO` and `REVOKE` count at once, for kept plans too (`Need.reader`).
- With `security_invoker` it reads for whoever runs the statement, also when another view reads it.
- `FOR UPDATE` takes `UPDATE` as well, on the view and, for its owner, on the tables below. `LOCK TABLE` goes down the same way.
- Making a view takes `CREATE` on its schema, and no right on what it reads. Replacing one takes its owner.
- Postgres's own views read everything. All may read them but `pg_shadow`, which has the passwords.

## What's different from Postgres

- `pg_get_viewdef` gives the author's words, comments and all, not Postgres's own layout of the query.
- A view with the name of an object as a constant, such as `'people'::regclass`, is refused (`0A000`), unless it's one of the system's with its schema in front (`'pg_catalog.pg_class'::regclass`). It would mean another object once that's renamed.
- `WITH CHECK OPTION`, defaults for a view's columns, `INSERT`, `UPDATE` and `DELETE` through a view, and materialized views: `0A000`.
- Every error here has Postgres's SQLSTATE. Some have other words.

## How it's tested

- `KIND=views scripts/sql-diff.sh` makes views of random queries, renames, adds and drops what they read, and compares every answer with stock Postgres 19, system tables included.
- `pkg/marrow/view_tests.blood` closes and opens the database, and builds a database from another one's dump, and a third from that.
