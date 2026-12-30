# Cursors

A cursor gives the rows of a query bit by bit, for a program that can't hold all of them.

```sql
BEGIN;
DECLARE c CURSOR FOR SELECT * FROM events ORDER BY at;
FETCH 1000 FROM c;
CLOSE c;
COMMIT;
```

`DECLARE` with `SCROLL`, `NO SCROLL`, `BINARY`, `WITH HOLD` and `INSENSITIVE`, `FETCH` and `MOVE` in all directions, `CLOSE` and the view `pg_cursors` work as in Postgres. psycopg's named cursors and Django's `.iterator()` use them. The portals of the protocol, which other drivers use to fetch in parts, are the same thing and share their names.

- **It shows what was there when it was opened.** Neither later changes of the same transaction show, nor those of others.
- **It ends with its transaction,** unless it's `WITH HOLD`. Then the rest of its rows is worked out and kept when the transaction commits, so that's when a mistake in them would fail the commit. So would too little memory: then `COMMIT` gets `53200`, nothing of the transaction is saved, and the connection works on. What other commits still have to check is paid for before, when the rows change.
- **Going back:** say `SCROLL` if you need it. The rows that were read are then kept. Whatever doesn't fit in memory goes to the temporary file (`--temp`).
- **If nobody said `SCROLL` or `NO SCROLL`,** the first step back runs the query again from its start, on the same old rows, and keeps them from then on. That's refused (`55000`) if it could give something else, as with `random()` or `nextval()`.
- **A half-read query takes hardly any memory,** whatever its table goes through meanwhile, but the old rows that it could still ask for can't be cleaned away before it's closed.

**What differs from Postgres**
- Postgres goes back without `SCROLL` only if the plan happens to allow it, and otherwise says `55000`. Here it's allowed for every query that gives the same again. `is_scrollable` in `pg_cursors` says so.
- `FETCH` from a portal of the protocol whose statement gives no rows is `55000`. Postgres says `XX000`, an internal error.
- A table can be changed, emptied or dropped while a cursor reads it, also in the same transaction. The cursor goes on with what was there. Postgres refuses that with `55006`.
- `UPDATE` and `DELETE .. WHERE CURRENT OF` are `0A000` for now. Name the row by its key.
- The options with `FOR UPDATE` are those of Postgres: not with `SCROLL`, `INSENSITIVE` or `WITH HOLD`.

## How it works

`run.Client` keeps the open ones (`pkg/run/cursors.blood`), for the library and the server alike.

- **Opening** makes the plan and the snapshot, and then puts the query aside before its first row. From then on it doesn't see what its own transaction does (`Run.pin`): each change of a transaction carries the number of the step that made it, and the query leaves out those of later steps, as an `UPDATE` does with its own changes. So nothing needs to be read ahead of a change.
- **A portal is opened late:** when its first rows are asked for, or right before a statement that would change what it shows. If that fails, whoever asks for its rows hears of it, and the other statement isn't disturbed.
- **`FETCH`** works out where to go and how many rows to give, and goes on with the query until it has them. The query can stop after any row.
- **Kept rows** (`pkg/run/stand.blood`) are packed one after the other, first in memory and then in the temporary file. Each says where the one before it starts, so a step back costs as much as one ahead.
- **Statements that can't stop halfway,** such as `INSERT .. RETURNING` in a portal that's fetched in parts, run to their end first, and their rows are kept the same way.
