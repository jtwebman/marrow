# Running queries

How `pkg/run` turns a statement into rows and changes. `docs/storage.md` covers what's underneath.

## The short version

1. `pkg/sql` parses the text into a tree.
2. `Client.start` takes the statement, and `Client.step` does some of it. Each step returns rows, "done", an error, or what must happen first: a page to read, a row to wait for, a commit to flush.
3. **A step never waits.** Whoever calls it sees to what it stopped for and calls it again, so one thread can serve thousands of clients.

**A step that stopped has changed nothing that isn't written down,** so doing it again goes on from the same place. Anything half done, such as a long value or an index entry that's gone while the new one isn't there yet, is kept in the running statement. Buffers that a stopped step may have filled don't count.

**Never start over after a stop.** A worker holds one old version at a time. Work that needs two and begins again whenever it stops would fetch the first, then the second, then the first again, for ever.

## Tables and indexes

- **A table is a tree under its primary key.** Without one, rows get a hidden number that only goes up, and come out in the order they went in.
- **A unique constraint is a tree of its own.** Its key is the columns, and its body is the row's key. If a column is null and nulls may repeat, the row's key is added, so the entries can't clash.
- **Long values** go into pages of their own before the row is written. `UPDATE` takes hold of the row first, so nobody else can change it while they're stored.
- **Limit:** a key can take about an eighth of a page, or 1,014 bytes with the usual 8 KB pages. Longer ones get `54000`. Postgres allows about 2,700 bytes.
- **`fillfactor` is taken and does nothing.** It's a hint about free space for new versions of a row, and rows here change in place. It's kept with the table, for tools that ask.

## Changing rows

- **A statement never sees its own changes.** `INSERT .. SELECT` from the same table collects its rows first, and an `UPDATE` that changes the key finds all its rows first.
- **Read committed:** each statement has its own snapshot. If someone changed a row after it, the statement waits for them, takes the row as it is now, checks `WHERE` again and works out the new values again.
- **Repeatable read:** one snapshot for the whole transaction, taken by its first query. A row that changed since gives `40001`.
- **A row is its key.** If a row is deleted and another is put under the same key, that's the same row, changed.
- **Errors undo the statement.** Outside a transaction block that's everything. Inside one, the block can only be rolled back, or go back to a savepoint.
- **`RETURNING`** tells about each row as soon as it's changed. It can name the row before and after the change as `old` and `new`, as in Postgres 18 and later. When the client's batch is full the statement pauses, and changes the rest once there's room.
- **Deadlocks** are found the moment the circle closes, and the one that closed it gets `40P01`.

## Plans that are kept

A statement that comes again with the same text isn't parsed or planned again.

- **`Plans` keeps the last few statements** for a connection or a thread. A statement is found by its text, the types of its parameters, and the user, schema path, time zone and date order.
- **Whether its tables are still the same costs two reads of memory.** The store counts the transactions that are changing tables, and remembers where the last of them ended. If none is open and none ended after the plan was checked and after the snapshot, all the tables are as they were. Otherwise the tables are looked up as for a new statement, and the plan is used again if they turn out to be the same.
- **A statement that changes rows holds its table before that check.** Otherwise the table could be dropped in between.
- **Some plans are good only once:** those made in a transaction that changed tables itself, because it may be undone, and those with `now`, `today`, `tomorrow` or `yesterday` in a string, because planning turns them into a time.

## Where the answers differ from Postgres

`scripts/sql-diff.sh` runs the same scripts on both, random ones with three clients that get in each other's way too. These differences are on purpose:

| When | Postgres | Marrow |
|---|---|---|
| Repeatable read: a key that was deleted after the snapshot is used again | Works, and the transaction may then see two rows with one primary key | `40001` |
| Read committed: a row is deleted and put back under its key while an `UPDATE` waits for it | Changes nothing | Changes the row that's there now |
| A unique value is taken, and another transaction is changing other columns of that row | Waits, then `23505` | `23505` at once |
| Repeatable read: the row changed after the snapshot, and someone is changing it again | `40001` at once | Waits for them, then `40001` |
| Repeatable read: a row's key changed | "concurrent update" | "concurrent delete", with the same `40001` |
| A condition such as `a = 1 or a > a + 1 and a = 58` fails for some row (`22003`), and an index could keep that row out | May skip the row, if it uses the index | Reads all rows, and fails as Postgres does without the index |
| Several rows can't be stored | Complains about the first in its order | Complains about the first in ours |
| Two transactions wait for the same key, and it comes free | One of them goes first | So does one here, but it may be the other |
| Two transactions make a table or schema of the same name | The second gets `23505` about an index of the catalog, even with `IF NOT EXISTS` | The second gets what it would get later: `42P07`, or the notice that it exists |
| Rows without `ORDER BY` | In its order | In the order of the key |

Swapping keys in one statement (`SET a = a + 1`) fails in both if a new key is still in use at that moment, so it too depends on the order.

## Not yet

These get `0A000`, or `53200` for memory:
- Joins, `GROUP BY`, `DISTINCT`, subqueries and serializable transactions.
- `EXPLAIN` and the like. What `SET` can change is in `docs/server.md`.
- Sorting more rows than the statement's memory holds (`ORDER BY` with a small `LIMIT` keeps only what it needs). S3-4d will use files for that.

## How it's tested

- **Against stock Postgres:** columns, types, rows, tags, notices and errors with their positions. The random scripts insert, change, delete and read through all the types, with transactions and savepoints.
- **With little memory:** the same scripts must give the same answers with 64 pages of memory, two rows at a time, and with spills, checkpoints and cleaning thrown in at random.
- **With crashes:** after a crash or a disk fault anywhere, exactly the confirmed commits are there.
- **After every script** each index matches its table, each row keeps the table's rules, and every page belongs to something.
