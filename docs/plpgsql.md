# PL/pgSQL and SQL routines

## Stored functions and procedures

A function returns one value. Call it as the only expression in a standalone `SELECT`. A procedure runs with `CALL`. Both use the caller's transaction and permissions.

```sql
CREATE FUNCTION line_total(quantity integer, price numeric)
RETURNS numeric LANGUAGE sql STRICT AS $$
    SELECT quantity * price
$$;

SELECT line_total(3, 2.50) AS total;

CREATE TABLE sales (quantity integer, price numeric);
CREATE PROCEDURE sell(q integer, p numeric)
LANGUAGE plpgsql AS $$
BEGIN
    IF q < 1 THEN
        RAISE EXCEPTION 'quantity must be positive';
    END IF;
    INSERT INTO sales VALUES (q, p);
END;
$$;

CALL sell(3, 2.50);
```

- An input can be named or referred to by position with `$1`, `$2` and so on. The input types distinguish overloads. Use the signature to pick one, for example `DROP FUNCTION line_total(integer, numeric)`.
- `STRICT` returns null without running the body when any input is null. A SQL function returns the first row of its final statement, or null if it gives none. A statement that changes rows still completes every change. In PL/pgSQL use `RETURN expression` for a value.
- `CREATE OR REPLACE` keeps the owner and grants. Changing the return type requires dropping the existing signature. New routines normally allow `PUBLIC` to execute them. Use `REVOKE EXECUTE ON PROCEDURE sell(integer, numeric) FROM PUBLIC` and grant access to the roles that need it.
- Use `marrow schema app.db line_total` to see the overloads of a routine and `marrow docs app.db` for a Markdown list of signatures. Look up definitions in `pg_proc` with `pg_get_functiondef(oid)`. `marrow dump` includes the bodies. Restore owners and grants separately.
- Quoted bodies resolve table names at execution. Dropping a referenced table leaves the routine in place. A later call that reaches the statement will fail if the table is still missing.
- The current scope covers input parameters with built-in types and one scalar result or `void`. Output parameters, defaults, sets of rows, calls inside larger expressions and `SECURITY DEFINER` are pending. You can define a PL/pgSQL function returning `trigger` for a migration. Attaching it to a table and firing it are still pending.

## Anonymous blocks

`DO` runs a block of PL/pgSQL. Migrations use it for what SQL can't say in one statement: "make this only if it isn't there yet", or "go on if it's there already".

```sql
DO $$
DECLARE
    r record;
BEGIN
    FOR r IN SELECT id, name FROM people WHERE slug IS NULL LOOP
        BEGIN
            UPDATE people SET slug = lower(r.name) WHERE id = r.id;
        EXCEPTION WHEN unique_violation THEN
            RAISE NOTICE '% is taken, so % gets its number', lower(r.name), r.name;
            UPDATE people SET slug = lower(r.name) || '-' || r.id WHERE id = r.id;
        END;
    END LOOP;
END $$;
```

**What works**
- **Variables** of any type, also a domain, an enum, `t.column%TYPE`, `t%ROWTYPE` and `record`, with `CONSTANT`, `NOT NULL`, a default and `ALIAS FOR`. Assigning to a field of a row and to an element of an array.
- **A variable declared with a table or composite type** has fields from the start. In `DECLARE r t;`, if `t` has a column `a`, reading `r.a` before assigning it gives null. Assignments to fields keep their types, including domain checks, length limits and numeric precision.
- **`IF`, `CASE`, `LOOP`, `WHILE`, `FOR`** over numbers, a query or an `EXECUTE`, **`FOREACH`** over an array, also with `SLICE`, and `EXIT`, `CONTINUE` and `RETURN`, with labels.
- **SQL:** every statement that you can send yourself, also `CREATE TABLE` and its like, with `INTO` and `INTO STRICT`, `PERFORM`, `EXECUTE .. USING`, `FOUND` and `GET DIAGNOSTICS`.
- **Errors:** `EXCEPTION WHEN`, `RAISE` with all its options, `ASSERT`, `SQLSTATE`, `SQLERRM` and `GET STACKED DIAGNOSTICS`. What a block did before its error is undone, as in Postgres.

**What's missing** is `0A000` when the block is read, before anything in it runs:
- Cursors in a block (`OPEN`, `FETCH`, `refcursor`). A `FOR` over a query does what most of them are for, without holding all rows.
- `COMMIT` and `ROLLBACK` in a block.
- A whole row as a value (`x := r`, `f(r)`), arrays of rows, assigning to a slice of an array or to a part of a `jsonb`, and `COLLATE` for a variable.

**What differs from Postgres**
- The words of a syntax error, and which of two mistakes is told first.
- An SQL statement that can't be read is refused when the block is read, so nothing runs before it. A table that isn't there is still only missed once the statement runs.
- At most 200 blocks, loops and branches can be in one another, and 100 blocks can run in one another through `EXECUTE`. Postgres goes by the size of its stack.
- `plpgsql` is always there. `CREATE EXTENSION IF NOT EXISTS plpgsql` says so, and any other extension is `0A000`.

**A block that takes long** keeps nobody else waiting, but for the rows and tables that it locked, like any transaction. It can be cancelled at any time, ends with `statement_timeout`, and its notices are sent as they come.

## How it works

- **Reading** (`pkg/plpgsql`) turns the whole block into a list of steps, such as "work this out and put it there", "go on at step 12 unless it's true", or "enter a loop over this query". Each expression and statement is read as SQL then, with a list of the variables that its names may mean.
- **Running** (`pkg/run/player.blood`) is part of `run.Client`: it takes a step, and whenever that needs SQL, it starts a statement as if the client had sent it, in the same transaction. So locks, waiting, rights and rules about rows are the same as outside. Between two steps the client can stop and go on later, because all that a block has is in `Play`: its variables, and a list of the loops and blocks that it's in. No thread waits for it, and its loops take nothing from the thread's stack.
- **An expression is a small query** whose parameters are the variables that it names. What a name means is found out where the query is planned (`pkg/expr/variables.blood`), because a column can have the same name. Its plan is kept for the next time around.
- **A loop over a query** puts it aside while its body runs, as a cursor does, so it doesn't see what the body changes. A statement that can't stop halfway, such as `INSERT .. RETURNING`, runs to its end first, and its rows wait in memory or in the temporary file.
- **A block with `EXCEPTION`** is a savepoint. One without handlers costs nothing.
- **Memory** for the program, the values, what a step works out and notices that nobody took yet is asked for before it's used. If there's none, that's `53200`, which a handler can catch.
