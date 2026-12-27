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
- **An index from `CREATE INDEX` is a tree too.** Its key is the indexed values, each with its own order, and then the row's key, so equal values can stand beside each other and come in the order of the table. A unique index has the row's key there only if a value is null. The body has whatever part of that is needed to find the row, and `INCLUDE`'s columns.
- **Limit:** a key can take about an eighth of a page, or 1,014 bytes with the usual 8 KB pages, and in an index that includes the row's key. Longer ones get `54000`. Postgres allows about 2,700 bytes.
- **`fillfactor` is taken and does nothing.** It's a hint about free space for new versions of a row, and rows here change in place. It's kept with the table, for tools that ask.

## Making an index

`pkg/run/build.blood`, after `pkg/catalog` has written down what the index is.

1. **Hold the table alone.** Writers wait until the transaction ends. Readers don't notice.
2. **Read the rows as they are now** and work out their entries. Now and then it takes a new snapshot, because an old one would keep every old version made meanwhile. The table is held, so it shows the same rows. If the store cuts a snapshot off because memory is short, what was read with it doesn't count, and it goes on after the last row that did.
3. **Sort the entries** like any sort, on disk if there are many.
4. **Store them in order,** as ordinary changes of the transaction. So it's all or nothing after a crash, an error or a rollback, and there's no half-made index to clean up.

It stops after every few hundred rows, so others on its thread get their turn, and it keeps its place across stops.

**`CREATE INDEX CONCURRENTLY` is refused (`0A000`),** and so is `DROP INDEX CONCURRENTLY`. What it promises is that writers go on meanwhile. That takes several transactions, an index that writers keep up but nobody reads by yet, waiting for everyone older, and clearing up after a crash. Doing a plain `CREATE INDEX` instead would stop the writers without saying so.

## Choosing an index

`pkg/run/choice.blood` picks a way to one table's rows for a filter, an order and a limit. Joins can ask it the same.

- **What counts:** the conditions that must all hold. `pkg/expr/match.blood` finds those that compare a key of the index, a column or an expression, with something that's the same for every row, and `IS NULL`. It also says whether the filter implies a partial index's condition; if it isn't sure, the index isn't used.
- **Best first:** at most one row; then the most keys with one value from the front on; then a range; then the order wanted, if there's a `LIMIT`; then the table itself. A partial index gets credit for its condition.
- **Rows aren't counted yet.** So `b > 5` goes through an index on `b` even if that's nearly every row, where Postgres would know better.
- **Order:** an index gives `ORDER BY` forwards or backwards, past keys that have one value, and with the table's key at the end. Nulls have to be on the right side too, unless there can't be any.
- **The filter always runs,** so the choice changes how fast an answer comes, and never what it is.
- **An `UPDATE` that changes what its index is read by** finds all its rows first, or it could meet a row again further on.

## Changing rows

- **A statement never sees its own changes.** `INSERT .. SELECT` from the same table collects its rows first, and an `UPDATE` that changes the key finds all its rows first.
- **Read committed:** each statement has its own snapshot. If someone changed a row after it, the statement waits for them, takes the row as it is now, checks `WHERE` again and works out the new values again.
- **Repeatable read:** one snapshot for the whole transaction, taken by its first query. A row that changed since gives `40001`.
- **A row is its key.** If a row is deleted and another is put under the same key, that's the same row, changed.
- **Errors undo the statement.** Outside a transaction block that's everything. Inside one, the block can only be rolled back, or go back to a savepoint.
- **`RETURNING`** tells about each row as soon as it's changed. It can name the row before and after the change as `old` and `new`, as in Postgres 18 and later. When the client's batch is full the statement pauses, and changes the rest once there's room.
- **Deadlocks** are found the moment the circle closes, and the one that closed it gets `40P01`.

## Rows that must be held

A sort, an `INSERT` that reads its own table and an `UPDATE` or `DELETE` that may move rows have to hold rows before they can go on. Each statement has a share of memory for them. What's over goes to `app.db-temp` (see `docs/storage.md`).

- **Sorting:** rows are packed into chunks with their sort key in front, and each full chunk is sorted. If all of them fit, they're merged as rows are asked for. If not, whatever is in memory becomes a sorted run in the file each time memory is full, and in the end the runs are merged. If there isn't memory to read all runs at once, some are merged into longer ones first.
- **Only neighbouring runs are merged,** so rows that sort alike keep the order they came in.
- **`LIMIT`** (with `OFFSET`) keeps only the rows that can still be among the first. Later rows that can't be are dropped as soon as their key is known, and runs end at the limit. What `SELECT` asks for is still worked out for every row, so a mistake in a row past the limit is an error here, where Postgres sometimes stops before it.
- **Up to 256 rows, or one block, stay as they are.** Packing pays off only for more, and most sorts are small.
- **Memory:** everything held counts in the database's budget. Once three quarters of it are taken, big sorts use the file, so small statements still get memory. However small a share is, a statement may have four blocks, because merging takes two to read and one to write. If the database can't even spare that, it's `53200`.
- **One block at a time:** a statement asks for one read or write and stops until it's done. In between it also stops after every 4,096 rows it moves in memory, so others on its thread get their turn.
- **Errors hurt only that statement:** a full disk is `53100`, the file's limit `53400` as with Postgres's `temp_file_limit`, a failed read or write `58030`, and a damaged block `XX001`. Its blocks and memory are given back on every way out.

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
| Read committed: the key of a row changes while an `UPDATE` or `DELETE` waits for it | Follows the row, and changes it if it still fits | It's another row now, so it's left alone |
| A unique value is taken, and another transaction is changing other columns of that row | Waits, then `23505` | `23505` at once |
| Repeatable read: the row changed after the snapshot, and someone is changing it again | `40001` at once | Waits for them, then `40001` |
| Repeatable read: a row's key changed | "concurrent update" | "concurrent delete", with the same `40001` |
| A condition such as `a = 1 or a > a + 1 and a = 58` fails for some row (`22003`), and an index could keep that row out | Skips the row, if it uses the index | The same, but it may choose another index |
| A partial index's condition has several parts, and one fails for a new row that another part rules out | Fails, if the failing part was written first | Works out the cheapest part first, so the row may go in |
| Conditions contradict each other, as in `a * 2 = 0 and a * 2 = 29`, and working them out fails for some row | May notice, and read no rows | Reads them, and fails with `22003` |
| Several rows can't be stored | Complains about the first in its order | Complains about the first in ours |
| Two transactions wait for the same key, and it comes free | One of them goes first | So does one here, but it may be the other |
| Two transactions make a table or schema of the same name | The second gets `23505` about an index of the catalog, even with `IF NOT EXISTS` | The second gets what it would get later: `42P07`, or the notice that it exists |
| Rows without `ORDER BY` | In its order | In the order of the key, or of the index it uses |
| Two rows clash in a new unique index | Shows either of them | So does this, but it may be the other |
| An error shows the key of an index on an expression | In its own words: `(a IS NULL)` | As it was written: `(a is null)` |
| Repeatable read: another transaction made or dropped an index of a table after the snapshot, and this one changes the table | Works | `40001` |
| `DROP INDEX` while another transaction has read the table | Waits for it | Drops it. The other goes on with its snapshot |
| A transaction that made or dropped an index changes the table, while others queue for it | Takes another lock behind them, and may get `40P01` | Has all it needs, and goes on |
| Someone waits for a table that several others hold, and one of those waits for them | `40P01` at once | `40P01` as soon as the holders that aren't part of the circle are done, because it waits for one at a time |
| Going back to a savepoint after making an index | Lets go of the table | Holds the table until the transaction ends |

Swapping keys in one statement (`SET a = a + 1`) fails in both if a new key is still in use at that moment, so it too depends on the order.

**Arrays**
- Everything ordinary is as in Postgres: `id = ANY ($1)`, `tags @> ..`, `||`, subscripts and slices, `array_append` and the other functions, arrays as columns and keys, and `UPDATE t SET tags[2] = ..`.
- `INSERT INTO t (tags[1])` and `VARIADIC` are `0A000`. Insert the whole array.
- A comparison of `varchar[]` with `text[]`, which Postgres sometimes refuses, works.
- In a key, each array keeps what sorting ignores (such as the zeros of `1.50`) beside it, 255 bytes for a whole row. A `numeric[]` of a hundred such numbers can be stored, but not as a key: `54000`.

## Not yet

These get `0A000`:
- Joins, `GROUP BY`, `DISTINCT`, subqueries and serializable transactions.
- `CREATE INDEX CONCURRENTLY`, and kinds of index other than `btree`.
- `EXPLAIN` and the like. What `SET` can change is in `docs/server.md`.

## How it's tested

- **Against stock Postgres:** columns, types, rows, tags, notices and errors with their positions. The random scripts insert, change, delete and read through all the types, with transactions and savepoints.
- **With little memory:** the same scripts must give the same answers with 64 pages of memory, two rows at a time, with no share for held rows and blocks of 100 bytes in the temporary file, and with spills, checkpoints and cleaning thrown in at random. Afterwards no block and no memory may be left.
- **Sorts on their own** (`pkg/run/sorter_tests.blood`): random rows, keys, limits and memory against a plain stable sort, given up at random points.
- **With crashes:** after a crash or a disk fault anywhere, exactly the confirmed commits are there.
- **With and without indexes** (`apps/sql_diff/index_tests.blood`): the same random statements in two databases, one with indexes that come and go. Every query must give the same rows, in the same order if it asks for one.
- **Building indexes** (`apps/sql_diff/build_tests.blood`): a table that doesn't fit in memory gets its indexes while others commit and snapshots are cut off, and must still get an entry for every row.
- **After every script** each index has exactly its table's rows, each row keeps the table's rules, and every page belongs to something.
