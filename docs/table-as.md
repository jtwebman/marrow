# Tables from a query

Use `CREATE TABLE AS` to save a result. The new table is independent of the original tables. To see later changes automatically, use a [view](views.md).

```sql
CREATE TABLE sales (region text, amount numeric(9,2));
INSERT INTO sales VALUES ('north', 42), ('north', 8), ('south', 10);

CREATE TABLE totals AS
    SELECT region, sum(amount) AS amount
    FROM sales GROUP BY region;

SELECT * FROM totals ORDER BY region;
-- north | 50.00
-- south | 10.00
```

The result determines the column names, types and collations. A list after the destination name renames columns from the left. The other names stay as they were. Defaults, constraints, generated expressions and indexes stay with the source.

```sql
CREATE TABLE stages (step, title) AS VALUES (1, 'open'), (2, 'done');
CREATE TABLE IF NOT EXISTS next_sales AS SELECT * FROM sales WITH NO DATA;
```

`WITH NO DATA` creates an empty table. `IF NOT EXISTS` leaves an existing table alone. For a direct query the database checks the column definitions and skips evaluating the rows. A populated table reports `SELECT` and the row count. An empty definition or a skipped creation reports `CREATE TABLE AS`.

A prepared `SELECT` or `VALUES` can supply the rows. Its arguments are typed just as they are for a standalone [`EXECUTE`](prepared.md). You can run the prepared statement again after the table is made.

```sql
PREPARE above(numeric) AS
    SELECT region, amount FROM sales WHERE amount >= $1;
CREATE TABLE large_orders AS EXECUTE above(40);
EXECUTE above(10);
```

If the destination already exists, `IF NOT EXISTS` skips the call and its arguments. With `AS EXECUTE ... WITH NO DATA`, the command reports `SELECT 0`. The table stays empty, but a data-changing statement in the prepared query's `WITH` clause still runs. A prepared `INSERT`, `UPDATE`, `DELETE` or `MERGE` can't be the source, even with `RETURNING`.

For a new permanent table you can also put `INTO` after the select list. This form needs a new name and always runs the query.

```sql
SELECT region, amount INTO TABLE large_sales
FROM sales WHERE amount >= 40;
```

Put `INTO` on the first `SELECT` of a `UNION`, `INTERSECT` or `EXCEPT`. The table receives the result of the entire query. A nested `SELECT` can't create a table.

Creation and insertion form one statement. If the query fails, the new table disappears with its rows. You can roll back a successful statement too.

[Explain the statement](explain.md) to see the source plan without creating the table. This also leaves data-changing `WITH` clauses and sequences alone.

```sql
EXPLAIN CREATE TABLE next_totals AS SELECT * FROM totals;
EXPLAIN (FORMAT JSON) SELECT * INTO next_totals FROM totals;
```

Temporary destinations aren't supported yet.
