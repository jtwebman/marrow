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

`WITH NO DATA` creates an empty table. `IF NOT EXISTS` leaves an existing table alone. In both cases the query still needs to make sense, but it doesn't run. A populated table reports `SELECT` and the row count. An empty definition or a skipped creation reports `CREATE TABLE AS`.

For a new permanent table you can also put `INTO` after the select list. This form needs a new name and always runs the query.

```sql
SELECT region, amount INTO TABLE large_sales
FROM sales WHERE amount >= 40;
```

Put `INTO` on the first `SELECT` of a `UNION`, `INTERSECT` or `EXCEPT`. The table receives the result of the entire query. A nested `SELECT` can't create a table.

Creation and insertion form one statement. If the query fails, the new table disappears with its rows. You can roll back a successful statement too.

Temporary destinations, `AS EXECUTE` and `EXPLAIN CREATE TABLE AS` aren't supported yet.
