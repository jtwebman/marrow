# `EXPLAIN`

`EXPLAIN` tells how Marrow will run a statement, without running it. Use it to see whether a query goes through an index, in which order tables are joined, and what's sorted.

```
marrow=> EXPLAIN SELECT a.id, b.y FROM a LEFT JOIN b ON b.a_id = a.id ORDER BY b.y;
 Sort
   Sort Key: b.y
   ->  Nested Loop Left Join
         Join Filter: (b.a_id = a.id)
         Alternative: Hash Join on (a.id = b.a_id)
         ->  Seq Scan on a
         ->  Index Scan using b_a on b
               Index Cond: (b.a_id = a.id)
```

- **It's laid out as Postgres does it,** with the same names for steps and facts, so tools that read Postgres plans can read these.
- **What can be explained:** `SELECT`, `VALUES`, `INSERT`, `UPDATE`, `DELETE`, `MERGE`, and `EXECUTE` of a prepared statement.
- **Options:** `VERBOSE` adds each step's columns. `FORMAT JSON` gives one value of JSON. `GENERIC_PLAN` allows `$1` without a value.
- **It needs the same rights** as running the statement.

## What differs from Postgres

- **No costs, rows or widths,** in either format. Marrow chooses plans by rules and by how many rows it finds while it runs, and doesn't guess them beforehand, so there's nothing true to show. `EXPLAIN (COSTS)` is `0A000`; `COSTS OFF` is taken.
- **`ANALYZE` doesn't work yet,** nor `BUFFERS`, `SETTINGS`, `SUMMARY`, `MEMORY`, `FORMAT XML` and `FORMAT YAML`: `0A000`.
- **`Alternative`** is Marrow's own. Such a join looks up rows by a key first, and changes to the way named there once there turn out to be many. It decides while it runs.
- **`Unique Key`** is Marrow's own too. It's there if rows are told apart by other columns than those that the step gives out.
- **Queries inside conditions** are `InitPlan 1` if they run once and `SubPlan 1` if they run for each row, whatever they're for. `EXISTS`, `IN` and `NOT IN` are mostly semi and anti joins.
- **A prepared statement's plan never depends on the values,** so it always shows `$1`. That's what Postgres shows with `plan_cache_mode = force_generic_plan`.
- [`CREATE TABLE AS` and `SELECT INTO`](table-as.md) show the plan for the source query, including a prepared query. No table is created. If the destination exists, `IF NOT EXISTS` gives a notice and no text rows. The JSON form gives `["CREATE TABLE AS"]`.
- `DECLARE` can't be explained.

## How it works

The plan that runs has no names in it: columns are places in a row, and expressions are compiled programs. So `EXPLAIN` plans the statement anew with a binder that keeps what everything was called and how it was written, after conditions were moved and simplified.

- `pkg/expr/told.blood` turns a bound expression into SQL.
- `pkg/run/explain.blood` walks the plan and says what each step does.
- `pkg/run/said.blood` writes that as text or JSON.
- `pkg/run/explaining.blood` has the options, and pays for the text from the memory budget: 256 KB at first and 64 MB at most, then it's `53200`.

## How it's tested

- **By turning plans back into queries** (`scripts/explain-diff.sh SEED COUNT [KIND]`): Marrow's plans aren't those of Postgres, so the texts can't be compared. Instead, the verbose JSON of each random statement is made into a query again, and that must give the same rows. Of the statements that it can't do that with, such as those that go by the order of rows, it checks the rest: `EXPLAIN` fails exactly if the statement can't be planned, the JSON can be read and says the same as the text, and each step's columns have names.
- **`apps/sql_diff/plans.txt`** has some 60 statements with their plans, read by eye.
- **Deep queries** (`apps/sql_diff/deep_tests.blood`): what runs can be explained too, and what's too deep is `54001`.
- **sqlx** checks queries with it while compiling (`compat/sqlx`).
