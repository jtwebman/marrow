# Prepared statements

A prepared statement belongs to a connection until it's dropped or the connection ends, whatever becomes of the transaction that made it. Drivers prepare theirs with messages of the protocol, and SQL has `PREPARE`, `EXECUTE` and `DEALLOCATE`. Both kinds share their names: `EXECUTE` runs what a driver prepared, and a driver can bind what `PREPARE` made.

```sql
PREPARE by_id (int) AS SELECT * FROM notes WHERE id = $1;
EXECUTE by_id(7);
DEALLOCATE by_id;
```

Use [`CREATE TABLE ... AS EXECUTE`](table-as.md) to save the result of a prepared query as a new table.

- **What can be prepared:** `SELECT`, `INSERT`, `UPDATE`, `DELETE` and `VALUES`, with or without a `WITH`.
- **Types** that aren't given are worked out from how a parameter is used. If that can't be told, it's `42P18`.
- **Composite parameters sent by a driver** stay in text or binary form until execution. Marrow uses the field definitions visible to the statement to reserve memory for decoding them. If it can't reserve enough, Execute returns `53200` before changing rows.
- **What `EXECUTE` gives** can be any expression without queries, aggregates or columns, and is converted as for a column in an `INSERT`. If the statement has no parameters, whatever is given is ignored, as in Postgres.
- **A statement's columns stay as they were promised.** If a table has changed so that `SELECT *` would give others, it's `0A000`, `cached plan must not change result type`. Prepare it again.
- **`DISCARD ALL`,** which pools send when a connection goes back, drops all of them, except for the one without a name, and resets settings, advisory locks and what's known of sequences.
- **`pg_prepared_statements`** lists them.

**What differs from Postgres**
- If several statements come in one message, `pg_prepared_statements.statement` has only the `PREPARE` itself. Postgres keeps the whole message for each of them.
- A plan is never made for one set of values, so `custom_plans` is always 0, and `generic_plans` counts how often the statement was run.
- A mistake that turns up only because a table changed since is told without its place, as that would be one in another text than the one that was sent.
- `EXECUTE` runs only what `PREPARE` could have made. A driver can prepare `BEGIN`, but `EXECUTE` of that is `0A000`.
- After `DISCARD ALL` in a pipeline, `DISCARD ALL` and `VACUUM` are `25001` until the `Sync`. Postgres does them.
- If the cursor of a prepared `FETCH`, or the statement of a prepared `EXECUTE`, came or changed between `Bind` and `Execute`, it's `0A000`, `cached plan must not change result type`. Postgres sends the new rows, whatever it said of their columns.
- `Describe` of a prepared `FETCH` whose cursor is gone says that it gives no rows, and running it is `34000`. Postgres may say `34000` for both.
- After `VACUUM` its portal is gone, also within the pipeline. In Postgres it's still there, but can't be run again.
- `FETCH` or `MOVE` in a portal of the protocol whose statement changes rows is `55000` until the protocol's own `Execute` has run it.
- A parameter type that doesn't exist is told when the statement is prepared (`42704`), even if nothing uses that parameter.
- `EXPLAIN EXECUTE` always shows `$1`, never the values (`docs/explain.md`).

## How it works

`run.Statements` keeps them with the session, by name, and pays for them from the memory budget. The library has the same.

- **`PREPARE` plans the statement** and keeps its text, the types of its parameters and its columns. The plan itself isn't kept there: it goes where the plans of all statements go, found by the text (`docs/queries.md`, "Plans that are kept"), so connections that prepare the same share one.
- **`EXECUTE` has two parts.** What it gives is worked out first, as a query with one row. Then the prepared text takes its place, as if a driver had bound those values to it. All that such a statement does, such as waiting for a row, works the same way, and so do its tag and columns.
- **`pg_prepared_statements` and `pg_cursors` belong to the session,** not to the database. Their rows are made when a statement that names them begins, and don't change while it reads.
