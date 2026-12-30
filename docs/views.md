# Views

How `CREATE VIEW` works, for whoever changes the code. What a user could notice is under **What's different from Postgres**.

## The short version

- **A view keeps its query as it was written,** and beside it what each name in it meant: the numbers of its tables, and the names that their columns had.
- **So nothing that's renamed later changes a view.** Columns added later don't show in its `SELECT *`.
- **What a view uses can't be dropped** without `CASCADE`, which drops the view too.
- **Reading a view is reading its query,** as if it stood there in brackets. Locks, `FOR UPDATE` and memory go by the tables below.
- **Rows can be changed through a simple view:** one that shows rows of one table, or of another such view, as they are.

## What's kept

A view is a `catalog.Table` with a `ViewBody` (`pkg/catalog/view.blood`) and no rows.

| | |
|---|---|
| `query` | Its words, and the time, time zone and date order they were written in, as for a default (`Written`) |
| `uses` | For every table in the query, in the order they're written: its number, its name then, the names of all its columns then, and which of them the query reads |
| `keys` | The primary keys it can't do without: `GROUP BY id` lets the other columns be used only while `id` is the key |
| `kinds` | The enums and domains of the columns that it reads |

- When a statement names a view, the tables in the view's query are found by number, and the binder gets them under the names that the query knows (`Sources`, `Use`). A column that came later has no name there, so nothing can mean it by mistake.
- Names of types and sequences keep their numbers too, as in defaults.
- `pkg/catalog/layout.blood` tells how it's stored. An object that a view needs has a row `need(object, view, column)`, so finding a table's views doesn't look at all views.
- At most 32 views deep and 256 in one statement (`54001`). A view also counts as if its query stood where the view is named, so all the queries on the way to its tables can nest [500 levels](queries.md#how-deep-a-query-may-nest) together. `CREATE VIEW` refuses one that nobody could read. If `CREATE OR REPLACE` makes one too deep for a view on top of it, that one can't be read any more, but it can still be dropped, listed and dumped. A database made from that dump refuses it.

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

## Changing rows

`INSERT`, `UPDATE`, `DELETE` and `MERGE` on a view change the table below it.

- **Which views:** those that read one table or one such view, without `WITH`, `DISTINCT`, `GROUP BY`, `HAVING`, `LIMIT`, `OFFSET`, `UNION`, aggregates, window functions or functions that give rows. For others it's `55000`, with a detail that names the reason. A column that's an expression can be read but not set (`0A000`).
- **How:** the statement is checked against the view's columns, and `Aim` (`pkg/run/through.blood`) knows what's below. When it's made ready, `Aim.open` puts the table in the view's place, and `Lens` (`pkg/expr/lens.blood`) has what the view's columns are and which rows it shows. From then on it's a change of the table like any other.
- **Rows that the view doesn't show** are left alone by `UPDATE` and `DELETE`, and aren't there for a `MERGE`. If one is in the way of an `INSERT .. ON CONFLICT DO UPDATE`, it's `55000`.
- **A new row needn't show in the view,** unless `WITH CHECK OPTION` says so (`44000`). `CASCADED`, the default, asks the views below too. `LOCAL` asks only the view and those below that have the option themselves.
- **What a column starts as:** the view's own default (`ALTER VIEW .. ALTER .. SET DEFAULT`), then that of the views below, then the table's. The default of a column's domain counts as the view's own, so it goes before the table's, as in Postgres.
- **Rights:** the user needs them on the view, and the owner of each view on what's below it. With `security_invoker` it's the user there too. `SELECT` below is needed only if the statement reads something.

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
- Materialized views, triggers and rules on views: `0A000`.
- `WITH CHECK OPTION`, and `ON CONFLICT DO UPDATE`, on a view whose condition has a query in it: `0A000` for now.
- If a view shows a column twice, an `INSERT` that names both is refused (`42601`), also if one of them is `DEFAULT`. Postgres passes over a `DEFAULT` there in some cases.
- If a row breaks a constraint of the table and the view's `CHECK OPTION`, the `CHECK OPTION` is told first.
- `CREATE OR REPLACE VIEW v AS SELECT .. FROM v` is refused at once (`42P17`). Postgres takes it, and then every query of `v` fails with that.
- Every error here has Postgres's SQLSTATE. Some have other words.

## How it's tested

- `KIND=views scripts/sql-diff.sh` makes views of random queries, renames, adds and drops what they read, and compares every answer with stock Postgres 19, system tables included.
- `pkg/marrow/through_tests.blood` has stock's answers for changes through views, their rights and rules about rows among them.
- `pkg/marrow/view_tests.blood` closes and opens the database, and builds a database from another one's dump, and a third from that.
