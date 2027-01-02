# Running queries

How `pkg/run` turns a statement into rows and changes. `docs/storage.md` covers what's underneath.

## The short version

1. `pkg/sql` parses the text into a tree.
2. `Client.start` takes the statement, and `Client.step` does some of it. Each step returns rows, "done", an error, or what must happen first: a page to read, a row to wait for, a commit to flush.
3. **A step never waits.** Whoever calls it sees to what it stopped for and calls it again, so one thread can serve thousands of clients.

**A step that stopped has changed nothing that isn't written down,** so doing it again goes on from the same place. Anything half done, such as a long value or an index entry that's gone while the new one isn't there yet, is kept in the running statement. Buffers that a stopped step may have filled don't count.

**Never start over after a stop.** A worker holds one old version at a time. Work that needs two and begins again whenever it stops would fetch the first, then the second, then the first again, for ever.

## Serializable transactions

Use `BEGIN ISOLATION LEVEL SERIALIZABLE` or set `default_transaction_isolation` to `'serializable'` for the connection. Read committed remains the default.

```sql
BEGIN ISOLATION LEVEL SERIALIZABLE;
UPDATE duty SET available = false
WHERE id = 1 AND (SELECT count(*) FROM duty WHERE available) > 1;
COMMIT;
```

If two people try to take the last two staff off duty at the same time, each can see two people available. Both updates may succeed. Only one can commit against that snapshot. **Check the result of COMMIT.** On SQLSTATE `40001`, roll back if a transaction is still open and retry the whole transaction from `BEGIN`, including the decision about whom to take off duty. Wait for a successful commit before acting on the result outside the database.

The first query takes a snapshot of durable commits. As in repeatable read, later queries see that snapshot and their own changes. A writer must also have seen every earlier writer in the same database when it commits. Marrow checks this under the lock that appends the commit record to the WAL. A commit still waiting to reach disk counts as a conflict. This check covers ranges, empty results and changes to different rows. It can also cause retries for unrelated writes to different tables in the same database. Other databases have independent logs.

Read-only transactions can take their place in the serial order at the snapshot. `BEGIN ISOLATION LEVEL SERIALIZABLE READ ONLY DEFERRABLE` therefore needs no extra wait. Use serializable for every transaction that participates in a rule like the one above. Live monitoring views and sequence allocation still follow their own rules.

## Tables and indexes

- **A table is a tree under its primary key.** Without one, rows get a hidden number that only goes up, and come out in the order they went in.
- **A unique constraint is a tree of its own.** Its key is the columns, and its body is the row's key. If a column is null and nulls may repeat, the row's key is added, so the entries can't clash.
- **Long values** go into pages of their own before the row is written. `UPDATE` takes hold of the row first, so nobody else can change it while they're stored.
- **An index from `CREATE INDEX` is a tree too.** Its key is the indexed values, each with its own order, and then the row's key, so equal values can stand beside each other and come in the order of the table. A unique index has the row's key there only if a value is null. The body has whatever part of that is needed to find the row, and `INCLUDE`'s columns.
- **Limit:** a key can take about an eighth of a page, or 1,014 bytes with the usual 8 KB pages, and in an index that includes the row's key. Longer ones get `54000`. Postgres allows about 2,700 bytes. Text in the order of a language takes more of that (`docs/collations.md`).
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

`pkg/run/choice.blood` picks a way to one table's rows for a filter, an order and a limit. Joins ask it the same for each table they read or look rows up in.

- **What counts:** the conditions that must all hold. `pkg/expr/match.blood` finds those that compare a key of the index, a column or an expression, with something that's the same for every row, and `IS NULL`. It also says whether the filter implies a partial index's condition; if it isn't sure, the index isn't used.
- **One of several values:** `b IN (1, 2)`, `b = 1 OR b = 2`, `b = ANY ($1)` and `b = ANY (ARRAY(SELECT ..))` look up each value, sorted and each once, in the order of the index (`spans_for`, `pkg/run/span.blood`). So they also give `ORDER BY b`. Of several such conditions on one index the first counts, and the filter does the rest. After eight values without a row it looks where the next row is, and leaves out the values before it (`Scan.go_on`). With more than 100,000 values, or too little memory for them, it reads as if the condition weren't there.
- **A value that can't be worked out** says nothing about the rows, also if it's a query that fails. The error comes only if a row needs the value (`Asking.failure`, `pkg/run/asking.blood`).
- **Best first:** at most one row; then the most keys with one value or one of several from the front on; then a range; then the order wanted, if there's a `LIMIT`; then the table itself. A partial index gets credit for its condition.
- **Rows aren't counted yet.** So `b > 5` goes through an index on `b` even if that's nearly every row, where Postgres would know better.
- **Order:** an index gives `ORDER BY` forwards or backwards, past keys that have one value, and with the table's key at the end. Nulls have to be on the right side too, unless there can't be any.
- **Pages after a certain row** (keyset paging): `WHERE (created_at, id) < ($1, $2) ORDER BY created_at DESC, id DESC LIMIT 20` starts right behind that row in an index on `(created_at, id)`, however far down the page is. It works for as many keys as the row has in front, with all of them ascending or all descending, also behind keys that have one value (`WHERE tenant = $1 AND (created_at, id) < ..`). If only the first keys fit, those still help.
- **The filter always runs,** so the choice changes how fast an answer comes, and never what it is.
- **In a join** a value may also come from a row of the tables before it, so `p.puid = u.id` reads `p` through an index on `puid`, once for each row of `u`.
- **An `UPDATE` that changes what its index is read by** finds all its rows first, or it could meet a row again further on.

## Changing rows

- **A statement never sees its own changes.** `INSERT .. SELECT` from the same table collects its rows first, and an `UPDATE` that changes the key finds all its rows first. Queries in `SET`, `WHERE`, `RETURNING` and `DO UPDATE` run while rows change, so they leave the statement's own changes out: such a statement gets a step of its own (`Txn.next_step`), and its queries look with `Sight.view`, which hides that step.
- **Queries** are asked as in a `SELECT` (see "Queries in queries"): one that's given nothing runs once, one that counts on the row runs again if what it's given changes. `SET (a, b) = (SELECT ..)` asks once for both. A `WITH` in front works as in a query, and doesn't see the table that changes.
- **Statements in `WITH` that change rows** (`WITH gone AS (DELETE .. RETURNING ..) INSERT INTO archive SELECT * FROM gone`) are the parts of one statement (`pkg/run/parts.blood`). All parts see the tables as they were before it, so what one did shows to the others only through its `RETURNING`. Each runs to its end, even if nobody reads it. One that's read runs as soon as somebody wants a row of it, and its rows wait in memory or in the temporary file. The others run at the end, the last one first, as in Postgres. The number of rows in the answer (`INSERT 0 5`) is that of the statement behind the `WITH`.
- **Two parts and one row:** the first to come to a row changes it, and the other passes over it. Which one that is isn't settled, in Postgres either, so don't write such statements. A key that a part deleted is free for the parts that read its rows.
- **Read committed:** each statement has its own snapshot. If someone changed a row after it, the statement waits for them, takes the row as it is now, checks `WHERE` again and works out the new values again. Queries that count on the row are asked again with its new values, still under the statement's snapshot, and the others keep their answer, as in Postgres. So of several workers with `UPDATE jobs .. WHERE id = (SELECT id .. LIMIT 1)`, one gets the job, and the others must also check that it's still free (`AND state = 'new'`). If they gave it another key, it's followed there, however often it moved (R41 and R42 in `storage.md`). A row that was deleted is gone, even if another one has its key by now.
- **Each row is changed once, though our own changes always show.** A row that the statement puts under a key further on could be met there again, or hide the row that its snapshot shows there. So a statement that changes keys finds all its rows first. The same goes for one that changes what the index it goes by holds. Any other goes through the table as it changes it, until it has to follow a row to another key: then it finds the rest first too. Keys that it takes from a row someone else moved away or deleted are remembered, and that row, if it was found, is followed from there.
- **Repeatable read:** one snapshot for the whole transaction, taken by its first query. A row that changed since gives `40001`.
- **A row stays the same one when its key changes.** If a row is deleted and another is put under the same key, that's another row.
- **Errors undo the statement.** Outside a transaction block that's everything. Inside one, the block can only be rolled back, or go back to a savepoint.
- **`RETURNING`** tells about each row as soon as it's changed. It can name the row before and after the change as `old` and `new`, as in Postgres 18 and later. When the client's batch is full the statement pauses, and changes the rest once there's room.
- **Deadlocks** are found the moment the circle closes, and the one that closed it gets `40P01`. If there's only a circle because someone lines up for a table behind another who waits for it, that one goes first instead, as in Postgres.

### `ON CONFLICT`

`pkg/run/conflict.blood` finds the indexes that the clause is about, `pkg/run/rival.blood` adds the rows, and the `Editor` of an `UPDATE` does what `DO UPDATE` says.

1. **First the indexes are asked who has the row's key** (`Store.holder`), as it is now and not as the snapshot shows it. A row that someone is still changing is waited for. We have nothing in the table for this row meanwhile, so two statements that add the same single row can't block each other.
2. **If nobody has it, the row goes in as always.** Someone else may have been faster by then. Then the row is taken out again (`undo_to` where it began), and it starts over with the question. The same goes if *another* unique index has a key of the row: only if nobody is in the way at the second look is that a `23505`.
3. **`DO NOTHING`** leaves the row out.
4. **`DO UPDATE`** holds the row that's in the way (`Store.hold_row`), looks whether the index still leads to it, and changes it as it is then. If it's gone meanwhile, or moved to another key, it starts over with the question. A row for which `WHERE` isn't true stays held, as in Postgres.
5. **`DO SELECT`** (new in Postgres 19) changes nothing and gives the row that's in the way to `RETURNING`, so one statement finds a row or makes it: `INSERT INTO tags (name) VALUES ('red') ON CONFLICT (name) DO SELECT RETURNING id`. Since nothing keeps others from the row, `pkg/run/peek.blood` reads the index and the row with one new snapshot. If they don't belong together there, someone was faster, and it starts over with the question. So exactly one row comes back for each that's proposed, unless `WHERE` leaves it out. With `FOR UPDATE` or another lock it then holds the row and its index entries as such a query does (below), follows it if it moved, and reads both once more. What it held stays held, also if `WHERE` leaves the row out.

- **A row can be changed only once** (`21000`). `DO SELECT` with a lock doesn't take a row that the statement itself added or changed either. Without one it does. Each row says which step of its transaction changed it last (`docs/storage.md`), so nothing has to be remembered, however many rows there are.
- **Repeatable read:** a row in the way that's newer than the snapshot gives `40001`, also with `DO NOTHING`.
- **Several rows in one statement** can still block each other, if two statements have the same ones in another order: `40P01` for one of them. Sorting them by key avoids that, in Postgres too.

## `FOR UPDATE` and its kin

`FOR UPDATE`, `FOR NO KEY UPDATE`, `FOR SHARE` and `FOR KEY SHARE` hold the rows that a query gives until the transaction ends, so that nobody changes them meanwhile. With `SKIP LOCKED` they hand out jobs: each goes to one worker, and nobody waits.

```sql
UPDATE jobs SET state = 'taken' WHERE id =
  (SELECT id FROM jobs WHERE state = 'new' ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED) RETURNING *;
```

1. **Rows are held last, as in Postgres:** after `WHERE`, joins and `ORDER BY`, and before `OFFSET` and `LIMIT`. So `LIMIT 1` with `SKIP LOCKED` goes on until it has one, and holds no more than it gives and `OFFSET` skips.
2. **Reading and holding are apart.** A query only reads, and has no transaction. For each row it leaves a `Claim` (`pkg/run/claim.blood`) with the statement and stops. The statement carries that out and lets the query go on where it was (`Gate`, `pkg/run/locking.blood`). That works the same in a subquery or a `WITH` query, however deep, and also while the claim waits.
3. **Read committed:** if someone else changed the row since the statement began, it's held as it is now. The new values take the place of the old ones, and the conditions of the joins and `WHERE` are checked once more. If they aren't true any more, it's not a row of the query, but it stays held. The other tables' rows stay those that were found first, also if the new values would match others, and the order stays as well. Postgres does the same (EvalPlanQual).
4. **Repeatable read:** a row that was changed or deleted since the snapshot gives `40001`. One that was only held doesn't.
5. **`NOWAIT`** gives `55P03`. If one table has several clauses, the strongest counts, and `NOWAIT` goes before `SKIP LOCKED`, which goes before waiting.

- **`FOR KEY SHARE` only needs the row's unique keys to stay.** It waits if a unique key was changed, the row was deleted, or another transaction holds it `FOR UPDATE`. If only other columns changed, it normally gives the row as the snapshot has it. Waiting for a different row or for a lock taken after the update leaves that answer unchanged. If the other transaction took `FOR UPDATE` on the original row before changing it and the reader had to wait for that lock, the result depends on the isolation level. At read committed the reader checks the conditions again and gives the updated row. At repeatable read it gets `40001`, as it would for a change to a unique key or a deletion.
- **`FOR UPDATE` keeps out rows that would refer to this one,** by whichever unique key. The others don't.
- **`OF` names tables** as `FROM` calls them. Without it, all tables there are held, also those in its joins. Not those of a query in `WITH`, whose own `FOR UPDATE` counts.
- **It reaches into queries in `FROM`,** and into those in theirs. A plain one, with only a `WHERE`, is merged into the query around it first (`Tree.merge`, `pkg/expr/merge.blood`), so `SELECT * FROM (SELECT .. WHERE ..) x LIMIT 1 FOR UPDATE` holds one row. One with an `ORDER BY`, a `LIMIT`, a `WITH` or a `FOR UPDATE` of its own, or with something like `random()` among its outputs, holds every row that it gives. With `DISTINCT`, `GROUP BY`, `UNION`, sums or functions that give rows it's refused (`0A000`), as in Postgres.
- **A row that the same statement has changed is left out**, as in Postgres.
- **Portals:** whoever fetches a few rows at a time holds only those. An `INSERT`, `UPDATE` or `DELETE` in between doesn't make the rest be read, unlike with other queries, because that would hold it too. The query tells later changes from what it saw by the transaction's steps. A statement that changes tables does make it read the rest.
- **It holds its tables as `ROW SHARE`,** so nobody drops or alters them meanwhile. In a read-only transaction it's refused (`25006`).
- **Memory:** each row takes 160 bytes until the transaction ends. If there's no room it's `53200` (R55 in `storage.md`).

## `LOCK TABLE`

`LOCK TABLE t IN .. MODE` with all eight modes, `NOWAIT` and several tables, until the transaction ends. EF Core's migrations use it, and apps do to keep others from adding rows while they check something. The modes keep each other out as in Postgres, with one difference: **a query takes no lock,** because its snapshot is enough. So `ACCESS EXCLUSIVE` keeps out everyone who changes or locks something in the table, but not those who only read it, and doesn't wait for them either. If readers must wait too, have them take `LOCK TABLE t IN ACCESS SHARE MODE` first.

- **A transaction that keeps to one snapshot should lock first,** as in Postgres: `LOCK TABLE` doesn't take the snapshot, so the next query sees all that was committed before the lock. If it reads first and the table's definition changes before it's locked, changing its rows or the table itself gives `40001`. Creating or moving an object into a schema that another session created after the snapshot also gives `40001`. Retry the transaction with a fresh snapshot. Holding a lock alone, skipping all actions of `ALTER TABLE` with `IF EXISTS` or `IF NOT EXISTS`, or rolling a change back to a savepoint leaves the original definition in effect.
- **`CREATE INDEX`, `ALTER TABLE` and `TRUNCATE`** take `ACCESS EXCLUSIVE`, also where Postgres takes less.
- System tables can't be locked (`42501`).

## Advisory locks and `pg_sleep`

`pg_advisory_lock` and its kin (`pkg/store/advisory.blood`, `pkg/run/advice.blood`) are locks that apps give a number of their own, for jobs that only one should do at a time. They work as in Postgres: alone or shared, one number or two, until the session lets go or its transaction ends. They're only in memory, and count against its limit.

- **A session's lock outlives its transactions,** also those that fail. It goes with `pg_advisory_unlock`, `DISCARD ALL`, or when the connection ends, however it ends. Pools that hand a connection on without `DISCARD ALL` hand on its locks too, as with Postgres.
- **Whoever gets a transaction's lock sees what that transaction committed.** The lock is free only once the commit is flushed.
- **Lining up:** one that wants a lock alone has those that share it line up behind it, or it might wait for ever. If the line itself would be a deadlock, the one that shares goes first, as in Postgres.
- **Deadlocks** are found across advisory locks, rows and tables, and whoever is in the way counts at that moment, with every one of those that share a lock.
- **A nap** (`pg_sleep`, `pg_sleep_for`, `pg_sleep_until`) keeps no thread busy, so thousands can sleep. `statement_timeout`, a cancel and a lost connection end it.
- **What's different:** a session that lets go of a lock and takes it again in the same query may have it before one that waited to share it. `pg_locks` doesn't show these locks yet (S6-14).

## UUIDs, random numbers and the clock

**Use `uuidv7()` for keys:** `id uuid PRIMARY KEY DEFAULT uuidv7()`. They sort by the time they were made, so new rows go to the end of the table instead of all over it. `uuidv4()` and `gen_random_uuid()` are random all through, and `uuid_extract_timestamp` and `uuid_extract_version` read them. The code is `pkg/calls/chance.blood` and `pkg/run/chance.blood`.

- **`uuidv7()` goes up across the whole server,** in every connection and thread, also when the clock is set back while it runs. That's the order they're made in: a query may make a few rows ahead of when its client asks for them. Postgres promises that only within one connection. Two servers, or a clock that was set back before a restart, can still give out times that overlap. The rest of each UUID is random, so they don't clash.
- **Nobody can guess the next one.** The operating system gives 32 random bytes when the database is opened, and each connection gets a ChaCha20 key made from those, which is replaced as it's used. So a UUID or a `random()` asks the operating system for nothing. A copy of a running machine, memory and all, gives out the same ones as the original until both are started again.
- **`setseed` gives the numbers that Postgres gives,** for `random()`, `random(1, 6)`, `random_normal()` and the others. Which row gets which number depends on the order in which rows are read, and that can differ. UUIDs don't follow `setseed`, as in Postgres.
- **The clock:** `now()` is when the transaction began, `statement_timestamp()` when the client's message came, and `clock_timestamp()` goes on while a query runs.
- **Each row gets its own,** also as a column's default, with `COPY` and in a query inside a query.

## Network addresses

`inet` holds an address, IPv4 or IPv6, and may have a mask (`10.1.2.3/16`). `cidr` holds a network, with nothing behind its mask. `macaddr` and `macaddr8` hold the address of a network card. They have the text, the binary form, the operators and the functions that Postgres has, and work in keys, indexes, foreign keys, arrays and `COPY`. The code is `pkg/types/network.blood`, `network_ops.blood` and `mac.blood`.

- **Small:** an `inet` or `cidr` takes 5 bytes for IPv4 and 17 for IPv6, and a `macaddr` 6.
- **They sort as in Postgres:** IPv4 first, then by network, then the wider network, then the address. An index compares only bytes: the family, the network, the mask, and the whole address if there's anything behind the mask.
- **Is it in this network?** `a << '10/8'` and its kin (`<<=`, `>>`, `>>=`, `&&`) look at every row for now. Postgres can use an index on `a` for the first two.
- **`inet_client_addr()`** and the three like it tell both ends of the session's connection, and NULL in the library.
- **What differs:** some text that's more likely a mistake is refused: `10./8` for an `inet`, a mask such as `/4294967304`, a `macaddr` with a sign, `0x` or a digit missing, and a `macaddr8` with something behind its last byte. And `ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff - ::` fails with `22003`, where Postgres says -1.

## Numbers and times as text

`to_char`, `to_number`, `to_timestamp` and `to_date` take the patterns of [Postgres's manual](https://www.postgresql.org/docs/current/functions-formatting.html), all of them, and give the same answers, odd ones too. `pkg/types/pattern.blood` reads a pattern piece by piece, `time_pattern.blood` and `number_pattern.blood` write, and `time_read.blood` and `number_read.blood` read.

- **Names are English:** months and days don't follow a language setting, and `TM` changes nothing but the blanks behind a name. A number has a point, commas between thousands, and a blank for the currency sign (`L`), as in a Postgres with the `C` locale.
- **What surprises people in Postgres too:** `MM` is the month and `MI` the minute. `HH` goes to 12, so `13` is an error: write `HH24`. A number gets a blank for its sign, and names are filled up with blanks: `FM` leaves both out. `to_number('1,234', 'FM9,999')` is 123, because with `FM` the comma of the text takes the place of a digit: leave out the `FM`. A number that's too long for its pattern is shown as `##`.
- **For programs, a cast is better:** `'2026-12-28'::date` checks more than `to_date`, which passes over what it doesn't expect.
- **Memory:** a short pattern can ask for much text (`J` is up to nine digits), so a long one is read once beforehand to count what the answer takes. Without room for it, that's `53200`.

## Plans of several steps

A query on one table goes straight from the table to its answer. Everything else is a list of **steps** (`pkg/run/steps.blood`), each a place in the list, and the last one gives the rows that the query's outputs, totals and sorting work on.

- **Every step does one thing: put rows in a batch, or say that there are no more.** It asks the steps it reads from for batches in the same way, so a new kind of step (grouping, `UNION`, a subquery) needs nothing from the others. A batch needn't be full: a step that has some rows and would have to work for the next ones may hand over what it has, since a `LIMIT` may not want more. So never ask again with a batch that has rows in it, unless there's a stop.
- **The plan and what's going on in it are apart.** Plans are kept and shared. Each run has its own state for every step.
- **A mistake in a row counts only when that row is wanted.** How many rows a step works out at once depends on the memory there is. So if the fifth row of a batch can't be worked out, the four before it are handed on, and the error comes with the next call, if there is one. Without this, `EXISTS (..)`, `LIMIT` or a join with an empty side would give rows with little memory and an error with more.
- **A stop goes through all steps up to the caller.** Each keeps its place, and rows that are in a batch by then count. The next call finds its way down again, and only the step that stopped goes on.
- **Rows between steps have only the columns that a later step needs.** Expressions are compiled for the places these have in their step's input.
- **Each step that holds rows has a share of the statement's memory,** and goes to the temporary file past it, as sorting does.

### Joins

- **Names:** `pkg/expr/names.blood` works out what a `FROM` lets be named, in Postgres's order, so the first mistake is the same one.
- **Conditions run as early as they can.** `WHERE` and `ON` are split at each `AND`. A part goes to the first step that has all its tables, but never into the side of an outer join that may be filled with nulls. An outer join becomes an inner one if a later condition can't hold for the nulls it adds.
- **Order:** within a list of inner joins, first the table with the most said about its key, then whichever table can be reached by key or through an index, then one that shares an equality, and anything else last. If no table is found by key and there's a `LIMIT`, the table whose index gives the `ORDER BY` goes first. Outer joins stay where they're written.
- **By key:** if the rows so far say what the other table's key is, or how it begins, each looks up its matches. The same goes for any of its indexes.
- **An index's order saves the sort** with a `LIMIT`, if all other tables are looked up from the one that gives it. Such a join never changes to hashing, which would lose the order.
- **By hash:** otherwise both sides are read in turns, and the first that ends while everything still fits is held and the other one goes past it. So the small side is held without anyone knowing sizes.
- **An empty side ends a join early.** Before anything else it finds out whether both sides have rows, in the same order however much memory there is. A left join begins with its left side, and never reads the right one if that has none. The same goes for a condition that's done as a join.
- **By merging:** if neither side fits, both are sorted by the join's columns through the temporary file, and rows with the same key meet. If even one key has more rows than fit, they come in several lots, and the other side's rows with that key are read again for each. A join without an equality is this with one key for all.
- **Looking up many rows one by one can cost more than reading the whole table.** So a join by key guesses how big the table is, and changes to a hash join once the lookups have cost as much as reading it all would. A row fetched through an index counts as a lookup too. At worst that takes twice as long as the better way.
- **Keys** are the bytes that sorting uses, after both sides became one type, so `1.0` meets `1.00` and `'a'` meets `'a '` as a `char(n)`. The hash has a secret seed.

### Rows side by side

`(a, b) = (1, 2)`, `<`, `IN ((1, 2), (3, 4))`, `BETWEEN`, `IS NULL` and `IS DISTINCT FROM` compare field by field, as in Postgres (`pkg/expr/bind_row.blood`). `=` becomes one condition for each pair, which joins and indexes use like any other. For `<` and its kin the first pair that differs decides, and the fields after it aren't worked out. A null in the pair that would decide makes it null. `(a, b) = (SELECT ..)`, `IN (SELECT ..)`, `ANY` and `ALL` work too.

### Queries in queries

- **A query in `FROM` with only a `WHERE`** becomes part of the one around it (`Tree.merge`, `pkg/expr/merge.blood`), so `SELECT * FROM (SELECT a, b FROM t) x WHERE b = 5` uses an index on `b`. Its own conditions are still worked out before those around it, so `WHERE b <> 0` inside protects `10 / b` outside. Beside an outer join its conditions go to that join's `ON`, and an output that isn't null by itself becomes `CASE WHEN .. IS NULL THEN NULL`. It stays by itself if it has something like `random()` among its outputs, or if that would change what comes out in another way (`Tree.can_merge`).
- **Conditions go into the others** (`Tree.send`, `pkg/expr/sending.blood`): into `GROUP BY` and `DISTINCT` if they're about the keys, into both sides of `UNION`, `INTERSECT` and `EXCEPT`, and past an `ORDER BY`. Only those that can't fail, because they may meet rows that wouldn't have come out. Never past a `LIMIT`, sums without `GROUP BY`, grouping sets or `nextval`, nor on text that a language holds for equal though it looks different.
- **Otherwise, in `FROM`** a query is a step that runs its own plan and hands on only the outputs that are read (`pkg/run/derived.blood`). `nextval` and the like are worked out even if nobody reads them, as in Postgres. `UNION`, `INTERSECT` and `EXCEPT` read such steps in turns, or sort and compare them (`pkg/run/sets.blood`).
- **In an expression** it's asked when the row at hand needs it (`pkg/run/asking.blood`). The row then waits, the query runs, and the row goes on where it was. An answer is kept until what the query is given from outside changes, so one that's given nothing runs once, as in Postgres. One that's given something and counts on a sequence runs again for each row (`expr.Lasts`). What `IN` and `ANY` look through is sorted once and searched, also if it's rows of several columns.
- **`EXISTS`, `IN` and their opposites as joins:** a condition in a `WHERE` that asks a query about each row, such as `EXISTS (SELECT 1 FROM o WHERE o.user_id = u.id)`, becomes a join of its own kind (`Tree.probes`, `pkg/expr/semi.blood`; `pkg/run/semi.blood`). It gives each row at most once and nothing of the query's own rows. The same goes for `NOT EXISTS`, `NOT IN`, `= ANY`, `<> ALL` and the like, for `(a, b) IN (SELECT ..)`, for such conditions inside each other, and in `UPDATE` and `DELETE`. So it goes by key, by hash or by merging like any join, in the memory that a join may take. Its rows are looked up from whichever side has fewer, and it stops at a row's first match.
- **`NOT IN` and nulls:** a null among the query's rows means that nothing comes out, and a row whose own value is null comes out only if the query has no rows. The join takes care of both, and stops at the first null. If the query is given something of the row, a pair with a null matches unless something else tells them apart. For several columns, `(a, b) NOT IN (SELECT ..)`, there's one join for pairs that are equal, and one more for each side's rows with nulls, which are compared one by one (`Matches`, `pkg/expr/semi.blood`). Columns that are `NOT NULL` need none of that, so it's faster with them.
- **Rules about rows in such joins:** the query's tables are tables of the statement by then, so `steps_of` gives them their rules like all others, and each is checked where its rows are read. A null in a row that isn't there for you doesn't count, and a table whose rules were forgotten is an error (`must_be_ruled`).
- **What's still asked for each row:** a condition below an `OR` or among the outputs, a query with a `LIMIT`, `GROUP BY` or aggregate that's also given something of the row, one that locks rows, has a `WITH` or `nextval` and the like in it, and one whose outer join names the row in its `ON`. Also one of several tables that are found by key, if few rows are left to ask for (`Planner.is_worth_joining`).
- **Written twice, asked once:** the same query in `SELECT` and in `ORDER BY` or `GROUP BY` is one. If it counts on a sequence (`nextval`, `currval` ..), it's another one each time it's written in `SELECT`.
- **`LATERAL`** runs the query again for each row of what's to its left (`pkg/run/beside.blood`). What it reads of that row is given to it like a parameter.
- **`WITH`:** a query that's read once, in the `FROM` right beside its `WITH`, runs there like any other. The rows of all others go on a shelf (`pkg/run/shelf.blood`), in memory or in the temporary file, and everyone who reads the query finds them there. It goes on only when a reader wants a row that isn't there yet, and one that nobody reads never runs. A reader doesn't make it go on itself: it stops, and the statement does it (`Shelves.serve`). So any number of them can read one another in a row without using up the stack.
- **`WITH RECURSIVE`** goes in rounds (`pkg/run/recur.blood`). Each round reads the rows of the one before from a shelf of their own. With `UNION`, a row counts if it wasn't there before, which is told by 128 bits of a keyed hash, 16 bytes for each row.
- **Slow so far:** a query that's asked for each row and finds nothing by key reads its whole table each time.

### How deep a query may nest

Each query, join step and expression in another one takes more of the thread's stack, and a stack that runs out ends the whole process. So a statement that would need too much is refused with `54001`, as in Postgres, before it does anything. A thread has 8 MB, and the optimised build leaves at least half of it free.

- **The text** (`pkg/sql/parser.blood`): 500 levels. An expression counts as one and a query in a query as five. A view counts as if its query stood where the view is named.
- **The plan** (`pkg/run/stack.blood`): what's inside each other when the query runs, in measured KB. The text doesn't show that. A `UNION` of 490 queries is one step, but 490 times `EXCEPT` are 490 steps, each in the next. A query of a `WITH` that's read once is as deep as the place that reads it, and each table of a join is a step of its own, as is each sort order that window functions want.

That's enough for more than 100 of any one thing in each other, except queries that count five or more in the text: about 80 queries in expressions, or 40 of the kind `SELECT max(x) FROM (SELECT .. WHERE a IN (..))`. With many tables on each level it's less: 28 queries in each other that join 20 tables each. `scripts/stack.py` measures how much each shape needs at its limit, and `scripts/check.sh` runs it.

### Functions that give rows

`unnest`, `generate_series`, `generate_subscripts`, `string_to_table`, `json_array_elements`, `json_each`, `json_object_keys`, `regexp_matches`, `regexp_split_to_table`, `pg_get_keywords` and their kin give one row after another (`pkg/calls/rows.blood`), and one step runs them all (`pkg/run/spread.blood`).

- **In `FROM`** they may read what's to their left, with or without `LATERAL`. `WITH ORDINALITY`, names for the columns, `ROWS FROM (..)` and ordinary functions work too.
- **Among the outputs** the query without them becomes a step below, and theirs hands on a row for each that they give, with nulls after the shorter ones. `LIMIT` stops them.
- **Nothing is made beforehand:** a series of a billion rows takes the memory of a short one, and lets others have a turn like any long query. An array or document in a parameter is read where it is. One that comes from a table isn't copied on the way either, unless something else in the query needs it too.

### Rows as values

`SELECT t FROM t`, `ROW(1, 'a')`, `(t).name`, `(t).*`, `row_to_json(t)`, `json_agg(t)` and `count(t)` take a whole row as one value. ORMs use them to get a row and all that belongs to it in one query: `SELECT t.id, json_agg(u) FROM t LEFT JOIN u ON .. GROUP BY t.id`.

- **A row's type is its shape:** the name and type of each field. Shapes only live as long as the statement, which numbers them (`types.Env.shapes`, `pkg/types/rows.blood`). `types.Type` holds just that number, `.Record(3)`. Two rows with the same names and types have the same shape.
- **A value knows its fields' types,** also when it lies in the temporary file, so nothing else is needed to read, compare or print it. Only JSON needs the names.
- **Nobody makes a row for one of its fields.** `(t).name` is read as `t.name`, `t IS NULL` asks each column, and `count(t)` only asks whether there's a row. An index on `name` is therefore used for `(t).name = 'x'` too.
- **A row that an outer join doesn't have is null,** while a row of nulls is there: `t IS NULL` is true for both, and `t IS DISTINCT FROM NULL` only for the second. To tell them apart, a table that may miss a row hands on one more column, which is true in every row (`expr.PRESENT`).
- **Two ways to compare,** both as in Postgres. Rows that are written out on both sides, as in `(a, b) < (1, 2)`, are compared field by field, use indexes and may give null. As values, as in `x = y`, `ORDER BY t`, `DISTINCT t` or `max(t)`, two nulls are alike and come last.
- **Limits:** 1,664 fields, and rows in rows up to 100 levels.
**JSON as rows** (`pkg/calls/records.blood`, `pkg/types/from_json.blood`): `INSERT INTO people SELECT * FROM jsonb_to_recordset($1) AS x(id int, name text)` adds many rows with one parameter.
- **Two ways to say the columns:** `json_to_record`, `json_to_recordset` and their `jsonb` twins need column definitions, also in `ROWS FROM`. `json_populate_record(null::people, $1)` and its kin take a table's columns.
- **Values** become any type we have, arrays too, by Postgres's rules. A missing key gives null, and the last of several equal ones counts. Each record is gone through once, however many columns there are.
- **`0A000` so far:** starting from a row that isn't null (`json_populate_record(p, ..)`), the type of a table's rows anywhere else, these functions among the outputs, and columns of type `regclass` or `regtype`.

### Groups and repeats

- **`GROUP BY`** is a step (`pkg/run/group.blood`). It sorts its rows by the values they're grouped by, through the temporary file if there are many, and sums up one group at a time. So memory doesn't depend on how many groups there are.
- [`JSON_ARRAYAGG` and `JSON_OBJECTAGG`](json.md#building-one-document-per-group) build a document for each group. Use `WITH UNIQUE KEYS` on an object to reject duplicate keys within that group.
- **Aggregates that keep their rows** (`array_agg`, `string_agg`, `json_agg` and the like, `pkg/calls/collect.blood`) count their memory before they take it. An answer that's too big is `53200`. Rows come in the order they were read in.
- **`ORDER BY` and `DISTINCT` in an aggregate:** each such aggregate has a sorter and a share of the memory of its own, so none can starve another, and starts over with every group. A small group never touches the temporary file, and a big one needs little memory. Without `GROUP BY`, such a query is one group that's always there.
- **`ROLLUP`, `CUBE` and `GROUPING SETS`** turn into a list of sets, 4096 at most. Each row goes into the sort once for each set, by the set's number and only that set's values, and has nulls for the rest. So it's one pass over the table however many sets there are, but the sort has that many times the rows. `GROUPING(..)` is a small number beside a group's values, known while planning. A set without values gives a row even if the query reads none.
- **What a group may show** is decided while checking (`pkg/expr/grouping.blood`): the same expressions as in `GROUP BY`, aggregates, and any column of a table whose whole primary key is among them, in every set if there are several.
- **`DISTINCT` is sorting too** (`pkg/run/distinct.blood`). The outputs that `ORDER BY` doesn't name are added to the sort, repeats then come one after the other, and the sorter drops them wherever it meets them: in memory whenever there are enough rows to make it worth it, when it writes to the temporary file, merges, or hands out. `DISTINCT ON` is the same with only the start of the key deciding what a repeat is. An index or the table itself gives the order instead only if no two rows can be alike, because their primary key is among the outputs. `GROUP BY` always sorts.
- If the rows come in the order of a key that tells them all apart, nothing is sorted.

### Window functions

`OVER`, `WINDOW` and every frame there is (`ROWS`, `RANGE`, `GROUPS`, `EXCLUDE`), with `row_number`, `rank`, `dense_rank`, `percent_rank`, `cume_dist`, `ntile`, `lag`, `lead`, `first_value`, `last_value`, `nth_value` and every aggregate that takes no order of its own.

Use `IGNORE NULLS` with `lag`, `lead`, `first_value`, `last_value` and `nth_value` to skip missing values. The default is `RESPECT NULLS`. For example, to carry the latest reading forward for each sensor, including when the current reading is null, use

```sql
select sensor, recorded_at,
       last_value(reading) ignore nulls over (
           partition by sensor order by recorded_at, id
           rows between unbounded preceding and current row
       ) as latest_reading
from readings;
```

`lag` and `lead` count non-null values in the partition. An offset of zero returns the current value even if it is null. The other three functions count only values in the frame after exclusions. A plain column uses a separate list of non-null values that can spill to disk. For expressions, Marrow visits candidate rows in order and stops once it finds the answer. Repeated searches through long runs of nulls in an expression can be slow.

- **A window is a step** (`pkg/run/windowing.blood` plans it, `windower.blood` runs it) over a query that sorts its rows. Windows with the same `PARTITION BY` share a step and a sort if the order of one begins with that of the other. Any other gets a step of its own, on top. If the last one leaves the rows as `ORDER BY` wants them, they aren't sorted again.
- **Rows are read only as far as the current one needs,** and forgotten once no later one can want them (`partition.blood`, `reel.blood`). So numbering rows, running totals, `lag` and frames that move along take little memory, however long the partition is.
- **What needs all of the partition** (`ntile`, `percent_rank`, `cume_dist`, a frame up to `UNBOUNDED FOLLOWING`) keeps it, in the temporary file if it doesn't fit.
- **Looking back at any row:** a `lag` whose distance differs from row to row, `nth_value` likewise, and `first_value` and its kin with `EXCLUDE` keep the partition too, with a list of at most 1,024 places in it to start reading from.
- **The ends of a frame only move forward,** so each is looked for from where the last row's was.
- **Rows that leave a frame are taken out of its aggregates again** (`Aggregate.take_back`). That goes for `count`, `sum`, `avg`, `variance` and its kin over whole numbers, `numeric` and intervals, for `min`, `max`, `bool_and`, `bool_or` and `bit_xor`. A `numeric` sum may need the frame again to find how many decimal places to show.
- **Moving minima and maxima** keep a queue of values that can become the next result. For example, when 9 leaves a frame containing 9, 4, 7 and 3, the next maximum is 7. The queue can drop 4 as soon as it sees 7 because 4 will leave first. Each candidate enters and leaves at most once while the queue fits. Marrow reads the frame again if it needs a candidate it couldn't keep within the window's memory budget. Values weighing more than 512 bytes also use that fallback.
- With 10,000 integers and a frame of 1,500 rows, descending `max` fell from 1.25 seconds to 0.045 and ascending `min` from 0.88 to 0.046. The other direction took 0.043 seconds for each. These are medians of three Windows shell runs on 2027-01-01, including startup. The query was `select sum(v) from (select max(-i) over (order by i rows 1499 preceding) as v from generate_series(1,10000) i) q` and the other three combinations of `min` or `max` and `i` or `-i`.
- **Slow so far** are aggregates that add up the whole frame for each row when its start moves or it has an `EXCLUDE`. These include sums of `float8` and `real`, whose rounding would show what was there before, and `array_agg` and the like. A sum of `float8` over the last 5,000 rows, for 30,000 rows, took about 19 seconds on a busy PC, and one of whole numbers under 0.2.
- **The first rows of each group** (`pkg/run/heads.blood`): `SELECT .. FROM (SELECT .., row_number() OVER (PARTITION BY a ORDER BY b) n ..) WHERE n <= 3` sorts, but the sorter keeps only what can still be among the first three of its group, while rows are in memory and whenever it writes or merges tapes. So it needs memory for the rows that are wanted, not for all. The same goes for `rank()` and `dense_rank()`, for `<`, `<=` and `=` with a constant or a parameter, and for a `WITH` query that's read once. Without a `PARTITION BY`, `row_number() <= n` is a `LIMIT` for the query underneath, and so is a `LIMIT` around window functions if they give the order that's asked for: then an index can give the first rows, and no others are read.
- **All rows are still sorted** if another function in the same step looks further on, such as `count(*) OVER (PARTITION BY a)`, `lead` or `ntile`, or if the query inside has a `LIMIT` or `DISTINCT` of its own.

### `MERGE`

`pkg/run/combine.blood` plans it and `pkg/run/combiner.blood` runs it. The changes themselves go through the same `Editor` and `Inserter` as an `UPDATE`, `DELETE` and `INSERT`, so checks, defaults, generated columns, foreign keys and indexes are theirs.

1. **The source and the table are joined** as far as the `WHEN`s need it: rows without a partner come along only if some `WHEN` does something with them. What comes out waits, sorted by the table's key, in memory or in the temporary file.
2. **Rows of the table come first, in the order of their key.** Source rows that met none come last. Each takes the first `WHEN` that fits.
3. **A row that a second source row wants to change** gives `21000`. `DO NOTHING` doesn't count as a change, holds nothing, isn't in `RETURNING` and isn't in the number that `MERGE 5` tells.

- **Read committed:** if someone changed the row since, it's waited for, followed if it moved, and the `ON` and the `WHEN`s are asked again with the row as it is now and the same source row. If they no longer belong together, both are left over: the first `NOT MATCHED BY SOURCE` that fits is done with the row, and the first `NOT MATCHED BY TARGET` that fits with the source row. If the row was deleted, only the latter is done. This is as in Postgres.
- **It isn't an upsert.** Two sessions that both find no row for a key both insert, and the second gets `23505`, as in Postgres. `INSERT .. ON CONFLICT` is made for that.
- **Repeatable read:** a row that changed since gives `40001`.
- **Rules about rows:** the join sees the rows that a `SELECT` does. What a `WHEN` does to a row is asked once it's chosen (`Edit.before`), and is an error (`42501`) if the rule for `UPDATE` or `DELETE` forbids it. A row that was waited for is asked again whether it's there (`Combine.rule`), and if it isn't, it's as good as gone.
- **`RETURNING`** can name columns of the source, `old`, `new` and `merge_action()`. What it needs of the source is kept beside the row.

### Changes that read other tables

`UPDATE .. FROM` and `DELETE .. USING` first run the whole join, with the changed table's key as one more column, and sort what comes out by that key (`pkg/run/matching.blood`). Then each row is changed once, for the first of its matches that works. If someone changed the row since, the conditions are checked again with the row as it is now and the same rows of the other tables, as Postgres does.

## Foreign keys

`pkg/run/bonds.blood` looks after them while a statement changes rows, on both sides.

- **A row that refers to another keeps that one's key** (`Store.keep_key`, R48 to R51 in `docs/storage.md`), as soon as the row is there. Until the transaction ends nobody else can delete that row or give it another key, but they can change the rest of it, and any number of transactions can keep the same key. The rest includes a unique column that the new row doesn't refer to. To keep the whole row as it is, take it `FOR SHARE` or `FOR UPDATE` first. The key is looked up in the index that the constraint relies on, and a statement remembers about a thousand of those it has found.
- **If the other row isn't there yet,** the row joins a queue, and is looked at again once the statement's own rows are done. So a table that refers to itself can get its rows in any order.
- **A key that goes or changes joins the same queue.** Then, one key after another:
  - `NO ACTION`: it's fine if another row has the key by now. If not, no row may refer to it.
  - `RESTRICT`: no row may refer to it.
  - `CASCADE`, `SET NULL` and `SET DEFAULT` run an ordinary `DELETE` or `UPDATE` of the rows that refer to it, planned once for each statement and constraint. So it uses an index on those columns if there is one, waits, checks and files rows like any other statement, and **what it changes joins the end of the queue.** Nothing gets deeper, however long a chain of tables is.
- **`DEFERRABLE` constraints can wait for the end of the transaction,** by themselves (`INITIALLY DEFERRED`) or after `SET CONSTRAINTS` (`pkg/run/late.blood`). A check that waits is only a record: this row, or this key that went. It's made when `COMMIT` or `SET CONSTRAINTS .. IMMEDIATE` comes, with what's there then. One that fails at `COMMIT` undoes the transaction, and the answer is `23503`.
  - As in Postgres only checks wait. `CASCADE`, `SET NULL`, `SET DEFAULT` and `RESTRICT` do their work at the end of the statement.
  - A row whose check waits keeps no key yet, so others can still take the other row away. Then the check fails.
  - **The records** are kept like the queue: in memory up to the statement's share, and then in the temporary file. They stay until the transaction ends, or until all are checked and there's no savepoint, because going back to a savepoint can bring back what a check was satisfied with. A savepoint remembers how long the queue was, and what was added since is passed over.
  - If the temporary file is full (`53400`) while one is added, nobody knows what must be checked. The transaction can't commit any more, whatever savepoint it goes back to.
  - A table with checks to come can't be dropped, emptied or get an index in the same transaction (`55006`).
- **Give the referring columns an index** if rows of the other table are ever deleted or get another key. As in Postgres nobody makes one for you, and without it each such key reads the whole table.
- **The queue** holds one record for each such row and key. What doesn't fit in the statement's memory goes to the temporary file.
- **Both tables are held** as long as the transaction changes rows that matter to the constraint, so neither can be dropped, emptied or altered meanwhile. `CREATE TABLE .. REFERENCES` waits for those who change the other table.
- **One that isn't valid** (`NOT VALID`) holds for every row that's added, and for those whose referring columns or key change. `docs/altering.md` tells how `VALIDATE CONSTRAINT` goes through the rest.
- **Repeatable read:** a row can only refer to one that the transaction's snapshot shows (`23503`), and one that was deleted since is `40001`. So is one in a table that was changed since, if the snapshot doesn't show the row. `CASCADE` and the others look for rows with a new snapshot, and stop with `40001` if one of them was added or changed since the transaction's own.

## Rows that must be held

A sort, an `INSERT` that reads its own table and an `UPDATE` or `DELETE` that may move rows have to hold rows before they can go on. Each statement has a share of memory for them. What's over goes to `app.db-temp` (see `docs/storage.md`).

- **Sorting:** rows are packed into chunks with their sort key in front, and each full chunk is sorted. If all of them fit, they're merged as rows are asked for. If not, whatever is in memory becomes a sorted run in the file each time memory is full, and in the end the runs are merged. If there isn't memory to read all runs at once, some are merged into longer ones first. The same happens as soon as remembering the runs would take more than an eighth of the memory.
- **Only neighbouring runs are merged,** so rows that sort alike keep the order they came in. While more runs are to come, those of about the same length are, so that a long one isn't written again for each short one that comes.
- **`LIMIT`** (with `OFFSET`) keeps only the rows that can still be among the first. Later rows that can't be are dropped as soon as their key is known, and runs end at the limit. What `SELECT` asks for is still worked out for every row, so a mistake in a row past the limit is an error here, where Postgres sometimes stops before it.
- **Up to 256 rows, or one block, stay as they are.** Packing pays off only for more, and most sorts are small.
- **Memory:** everything held counts in the database's budget. Once three quarters of it are taken, big sorts use the file, so small statements still get memory. However small a share is, a statement may have four blocks, because merging takes two to read and one to write. If the database can't even spare that, it's `53200`.
- **One block at a time:** a statement asks for one read or write and stops until it's done. In between it also stops after every 4,096 rows it moves in memory, so others on its thread get their turn.
- **Errors hurt only that statement:** a full disk is `53100`, the file's limit `53400` as with Postgres's `temp_file_limit`, a failed read or write `58030`, and a damaged block `XX001`. Its blocks and memory are given back on every way out.

## Big values

Blood can't recover from running out of memory: the whole process would end. So whatever a client can make big is asked for from the database's budget **before** it's made. If there isn't that much, that statement fails with `53200` and nothing else happens.

- **Small values cost nothing.** Only text and numbers of 512 bytes or more are counted. The rest is covered by what every session sets aside.
- **A step says what it needs.** Before `||`, a cast, `repeat` and so on, the machine that runs an expression compares an upper estimate with what the row has left (`expr.Meter`). If it's too little, it stops with `Input.Room`, the statement's purse borrows more, and the step is done then. Estimates are simple and may be too high.
- **A row borrows 64 KB or more at a time,** less if the statement's share is small, and gives it back when it's over. A row that's handed on, to a sort, a portal or the client, takes the memory for its values along.
- **Constants while planning** count the same way. A statement starts with 32 KB for its tree and as much for its plan. If that's too little, it asks for four times as much and plans again.
- **Also counted:** parameters, the parser's tree (before it's built, by the number of tokens), kept plans, definitions of tables, settings, savepoints and messages.
- **Whoever has much is refused first.** What isn't set aside for pages and such is shared by all queries. Something of more than 1 MB (or a 256th of a bigger budget) must leave a quarter of it for others, and something of more than 128 KB a tenth. What a client has altogether counts too, however small its pieces are: it must leave four times as much as it has, up to a tenth. So of what's left of that tenth, each client gets a fifth at most.
- **That has an end.** With `--memory 14` queries share a little over 1 MB. When three clients have taken all they can, a small query still runs beside them, and beside a fourth it doesn't.
- **Indexes** count the same way: the programs of their expressions and conditions, the entry that's being worked out with its keys, and what a build sorts. A table's definition, its indexes included, may take 1 MB, because whoever uses the table reads all of it. More gets `54000`.
- **Arrays ask for three times what they hold,** because they're built from a list of values. An array given to `= ANY ($1)` takes about 64 bytes for each element.
- **JSON** asks for up to 24 times a text's size to read it as `jsonb`, and for less if it has few values. Reading a stored one takes nearly as much, because it's made once more to see whether it's sound. Finding a field asks only for what was found (`pkg/types/json_room.blood`).
- **Big values are work, too:** after 8 MB of them a statement lets others have a turn. In the middle of an expression only a regular expression can stop (`docs/regex.md`), and it does the same with its work.

Joins do the same between their steps. Each has a purse of its own for the rows it holds and the two at hand. A row that's taken past many others stays paid for until its turn is over, and so does a key that a whole group shares. A batch between two steps pays for all its rows, small ones too, because a long chain has many of them. It gathers an eighth of the step's share, 4 to 64 KB. Planning a join pays for four copies of what's known about its tables before it begins.

**A long value isn't copied to be read, and a join hands it on once.** `SELECT id, cardinality(a) FROM t, unnest(a) x` has the array beside each of its elements.

- **Reading:** a program finds the long values of its row, or of both rows of a pair, where they are (`Machine.lend`, `expr.AtHand`). Only what it gives out is a copy, and so is an argument of a function with several.
- **Handing on:** if the row that a join, a function in `FROM` or `LATERAL` gives out has the same long value as the row before it, the batch only notes that (`Batch.repeat`, `pkg/run/batch.blood`). Whoever reads the batch goes through it with `turn_to`, which brings the value down from row to row. Such rows don't fill a batch either, so there's one copy for each batch of them, of up to 256 rows. This goes through any number of joins.
- **Memory:** each step that has the row at hand holds one copy, so it depends on how many steps there are and not on the rows. With an array of 300 KB beside 3,000 rows, a query that asks for it holds 0.6 to 1.6 MB more than one that doesn't.
- **Grouping:** what's the same in a whole group, `t.body` in `SELECT t.id, t.body, count(*) .. GROUP BY t.id`, is sorted with the group's first row only.
- **Still copied for each row:** long values of the side that a join holds, if that has more than one row, those that aggregates read (`sum(length(t.body))`) on their way through the sort, and what a query in `FROM` that can't be merged gives out.

A step that reads another's batch must call `turn_to` for each row, in order. A new function whose answer can be long needs a line in `calls.room`. A new kind of step needs one in `need_of`. Whoever holds rows or values between two steps must have them in a `Batch`, or pay with `run.pay`, and give that back on every way out.

`scripts/memory.sh` lets clients ask a real server for far too much, in a container with little more memory than the server was given.

## Numbers, identity and generated columns

- **`nextval`, `currval`, `setval`, `lastval` and `pg_get_serial_sequence` ask the session.** An expression is worked out by a small program that knows nothing but its values. One that reaches such a call stops there and hands over the question, the step ends with `Inquires`, `pkg/run/clerk.blood` answers, and the program goes on behind the call. Nothing is asked twice, so every step that can hold such a program keeps its place in the row: filters, joins, groups, `HAVING`, `VALUES`, outputs and defaults.
- **Such a call is never worked out while planning,** nor moved to where it would be asked more or less often. In a query with `ORDER BY`, outputs that ask are worked out after the sort, in its order, as in Postgres.
- **An `INSERT` whose values ask takes one row at a time,** so `currval` in a row's default or in `RETURNING` is that row's number.
- **Rows that fail take their numbers with them,** as in Postgres: they're gaps.
- **A row is made in this order:** the given values, defaults and identity, generated columns, then the rules and the indexes. An `UPDATE` works out only the generated columns whose sources it changes.
- **What depends on what** is kept with the table: `serial` and identity sequences go with their column, and one that a default names can only be dropped with `CASCADE`.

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
| Repeatable read: a key whose row was deleted after the snapshot, or got another key, is used again, also by `ON CONFLICT DO UPDATE` or `DO NOTHING` | Adds the row, and the transaction may then see two rows with one primary key | `40001` |
| A unique value is taken, and another transaction is changing other columns of that row | Waits, then `23505` | `23505` at once |
| `ON CONFLICT (b) DO NOTHING`, and another transaction is changing other columns of the row that's in the way | Waits | Leaves the new row out at once, unless `b` is the primary key |
| A row that others can refer to by `a` or by `b` gets another `a`, and before that's committed someone adds a row that refers to its `b` | Waits | Goes on, because `b` stays the same |
| A deadlock with one of several transactions that share a row | Told once the others have ended, because it waits for one at a time | Told at once |
| `ON CONFLICT (a) DO UPDATE SET a = 4` on the row whose `a` is 4, while another transaction adds a row that refers to it | Waits, because the key is among the columns to set | Goes on, because the key stays the same |
| An insert with `ON CONFLICT` waited because of another unique key, and meanwhile someone took the key that the clause is about | Goes on where it was: `23505` for the other key | Asks for the clause's key first, and waits for that |
| `ON CONFLICT (a) WHERE b` with a `b` that isn't a boolean, or a table with the alias `excluded` | Works | `42804` and `42712` |
| `DISTINCT ON (2)` where output 2 is there twice, and `ORDER BY` names it by what it is | `42P10`, because it takes the first of them for `ORDER BY` | Works |
| `json_to_recordset('[{"a": 1}, {"a": "x"}]') AS x(a int) LIMIT 1`: a mistake in a record that isn't asked for | Told, because it makes all rows first | Not told |
| A prepared `json_populate_record(null::people, $1)`, and then a column of `people` gets another name or type, is added or dropped | May go on with the old columns, and if the table is gone, it's `XX000` | `0A000`, `cached plan must not change result type`, as for `SELECT *`, and `42704` |
| `a IN (ARRAY['x'], '{y}')` with a `varchar[]` column `a`: arrays of types that differ | `42883`, because it compares `a` with each of them by itself | Works, because it finds a type for all of them, as it does for values that aren't arrays |
| Two collations are in each other's way in a comparison, and no row gets as far as that | Works | `42P22` |
| `SELECT .. FROM (SELECT .. FOR UPDATE) x WHERE ..`, or a query in `FROM` with an `ORDER BY` or `WITH`: which rows are held | Those that meet the outer `WHERE` too, if there's no `LIMIT` inside | All that the inner query gives |
| `t LEFT JOIN u ON .. JOIN LATERAL (SELECT .. WHERE x.a = u.a) .. FOR SHARE`: the inner condition can't hold where `u` has no row | `0A000`, as it doesn't look into the `LATERAL` query for that | Works, and locks the rows it gives |
| `FOR KEY SHARE` with `NOWAIT` or `SKIP LOCKED`, and someone changed the row and then took it `FOR UPDATE` or deleted it | Waits all the same | Fails or skips it |
| Repeatable read: a row got another `b`, which is unique, after the snapshot, and then a row is added that refers to its `a` | `40001` | Works, because `a` stayed the same |
| Repeatable read: a row was deleted after the snapshot and another one has its `a` now, and then a row is added that refers to that `a` | `40001`, at the commit if the foreign key is deferred | Works, because there's a row with that `a` |
| A row is added that refers to another one's `a`, and before that's committed someone changes that one's `b`, which is unique too | Waits, because all keys that a foreign key could refer to count | Goes on if `a` is the primary key, because that stays the same. Otherwise it waits too |
| Repeatable read: the row changed after the snapshot, and someone is changing it again | `40001` at once | Waits for them, then `40001`, or `40P01` if they wait for this one |
| `MERGE` would give a row a value that it can't have, such as a null for `NOT NULL`, while another transaction is changing that row | Told at once | Waits for them, and then looks again which `WHEN` fits. So it's told only if it's still so |
| Repeatable read: a row was changed, and then deleted | "concurrent update" | "concurrent delete", with the same `40001` |
| A condition such as `a = 1 or a > a + 1 and a = 58` fails for some row (`22003`), and an index could keep that row out | Skips the row, if it uses the index | The same, but it may choose another index |
| `b = 100 and c = (select ..)` with an index on `(b, c)`: no row has that `b`, and the inner query fails | Fails (`21000`) if it uses the index, and gives no rows if it reads the table | Gives no rows |
| A partial index's condition has several parts, and one fails for a new row that another part rules out | Fails, if the failing part was written first | Works out the cheapest part first, so the row may go in |
| Conditions contradict each other, as in `a * 2 = 0 and a * 2 = 29`, and working them out fails for some row | May notice, and read no rows | Reads them, and fails with `22003` |
| `ON DELETE SET DEFAULT`, and the default is the key that was deleted | "update or delete on table .." | "insert or update on table ..", with the same `23503` |
| Several rows can't be stored | Complains about the first in its order | Complains about the first in ours |
| `DROP` or `TRUNCATE` of something that an open transaction has only read | Waits for it, and those who want to read wait for the `DROP` | Doesn't wait. The transaction goes on with what its snapshot has |
| An `INSERT .. SELECT` of several outputs fails: which numbers are used up, and which of two mistakes is told | A simple query's outputs are worked out together with the defaults, in the order of the columns | The query's outputs come first |
| `nextval` in a query in `FROM`, with a `WHERE` around it on its other columns | May drop rows first, and so take fewer numbers | Takes a number for each row |
| Two transactions wait for the same key or table, and it comes free | One of them goes first. For a table it's the one that came first | One goes first here too, but it may be the other: a `TRUNCATE` can go before an `INSERT` that waited longer |
| Two transactions make a table or schema of the same name | The second gets `23505` about an index of the catalog, even with `IF NOT EXISTS` | The second gets what it would get later: `42P07`, or the notice that it exists |
| `random() BETWEEN 0.2 AND 0.4` | Takes two numbers, one for each side | Takes one, so it's true for a fifth of the rows |
| Rows without `ORDER BY` | In its order | In the order of the key or of the index it uses, and after a join in whatever order it was done |
| Two rows clash in a new unique index | Shows either of them | So does this, but it may be the other |
| An error shows the key of an index on an expression | In its own words: `(a IS NULL)` | As it was written: `(a is null)` |
| Repeatable read: another transaction made or dropped an index of a table after the snapshot, and this one changes the table | Works | `40001` |
| Repeatable read: another transaction dropped a table after the snapshot, and this one changes it | `42P01`, or changes the new one of that name | `40001`. The next try finds what's there now |
| `DROP INDEX` while another transaction has read the table | Waits for it | Drops it. The other goes on with its snapshot |
| A transaction that made or dropped an index changes the table, while others queue for it | Takes another lock behind them, and may get `40P01` | Has all it needs, and goes on |
| Going back to a savepoint, or a mistake after one, when a table was locked, changed, emptied, dropped or got an index since | Lets go of the table | Holds the table until the transaction ends |
| `GROUP BY` or `DISTINCT` where equal values look different, such as `1.0` and `1.00` | Shows any of them | So do we, but it may be another |
| A condition or value fails for some rows of a join (`1 / a`) | Depends on its plan: rows may be dropped before they get there | Depends on ours, but not on memory, unless something like `LIMIT` or `EXISTS` stops a join early: one that sorts has read both sides by then. `ON`, then `WHERE`, are simplified in the same order, so a mistake in a constant is the same one |
| The length of a column of `EXCEPT` or `INTERSECT`, such as `varchar(4)`, that only the left side has | Told to clients, though `pg_attribute` has none for a view of it | None |
| `FULL JOIN` on something that isn't an equality, such as `ON a.x < b.x` | `0A000` | Works |
| A row waited for someone who changed its `b`, and the condition is `b IN (SELECT ..)`, `NOT IN` or a correlated `EXISTS` | May look for the new `b` only among the rows that matched the old one, depending on its plan. So it can leave a row out, or with `NOT` change one that no longer fits | Looks at all rows of the query |
| `WITH x AS (INSERT ..) SELECT .. FROM x LIMIT 1`, and a later row of `x` can't be stored | Gives rows until it meets that one, so a client that reads few at a time gets some before the error | All of `x` runs before its first row is read, so there's only the error |
| `ON CONFLICT DO UPDATE` meets a row that another part of the statement has changed | `21000` | The same, also if it's a query in its own `SET` that had the other part run |
| An `UPDATE` or `DELETE` waited for a row, which then no longer fits, and its transaction goes on | Keeps the row locked until the transaction ends | Doesn't lock it |
| A `MERGE` gives rows other keys, or adds some that others give up | In the order of its join | Rows that are there first, in the order of their key, then new ones. So either may meet a key that's still in use (`23505`) where the other doesn't |
| `MERGE .. WHEN NOT MATCHED BY SOURCE` with a row that met a source row until someone else changed it | `RETURNING` still shows that source row | `RETURNING` shows nulls for it, as for every row without a source |
| `MERGE .. WHEN NOT MATCHED BY SOURCE`, and while a row was waited for it became one that a rule hides | Goes on with it, and fails with `42501` or even changes it, depending on the rules for `UPDATE` and `DELETE` | Leaves it alone, as it does with a row that was hidden from the start |
| `MERGE .. ON` something that isn't a boolean | Takes it for one, whatever it holds | `42804` |
| `MERGE INTO` a system table with only `DO NOTHING` | Works | `42501` |
| `UPDATE .. FROM` or `DELETE .. USING` where a row has several matches | Any of them counts | So does one here, but it may be another |

| A column of a query in `WITH` that nobody reads, and that fails (`1 / 0`) | Isn't worked out if the query is read only once | The same, but only if it's read in the `FROM` right beside the `WITH`. Otherwise the query fails |
| `WITH RECURSIVE` with `UNION` and millions of rows | Puts those it has seen on disk | Keeps 32 to 64 bytes for each in memory, and stops with `53200` if there's no room |
| `date_part('epoch', ..)` of an interval | Adds up floats, so the last digit can be off: `37015506.789000005` | The nearest float: `37015506.789` |
| `SELECT nextval('s'), generate_series(1, 2)` | Takes three numbers and shows two | Takes two |
| `CACHE` with more than 1 | Each session sets that many numbers aside, and leaves out those it doesn't use | It's kept and shown, but every session gets the next number. Memory holds more than that for all of them anyway |
| A crash | May leave out up to 32 numbers of a sequence | May leave out up to 2,048 |
| `(ARRAY[1 / a])[NULL]`, `json_extract_path(x, NULL)`: a constant null as a subscript or in a path, which makes the answer null | Works out the rest all the same, so a mistake in it is told | Doesn't, so it isn't told |
| `x[1 / a]` where `x` is null | Doesn't look at the subscripts | Works them out, so a mistake in them is told |
| `tz::date` and `tz::time` of the first instant of 4714 BC, in a time zone west of Greenwich | `4714-11-23 BC`, a date that it won't read back | `22008`, as for `tz::timestamp` |
| A generated column whose value is always null, but only through something that depends on the session: `ts::timestamptz` in `nullif(NULL, ts)` | Taken, because it's simplified first | `42P17` |
| `SELECT coalesce(a, 2) + 1 .. GROUP BY CUBE (coalesce(a, 1), coalesce(a, 2))` where `a` can't be null. The same with `coalesce(a, 1)` beside `a`, and with `a IS NULL` twice | Takes both for `a`, so inside another expression it mixes them up: a value where `GROUPING` says that there's none, and the other way round | Keeps them apart |
| `OVERRIDING USER VALUE` with several rows of `VALUES` | Works out the values that it then throws away | Doesn't, so a mistake in them isn't told |
| A default names something that isn't a sequence, as in `nextval('some_table')` | Told with the first row | Told when the table is made |
| A generated value would be worked out from a null that the row isn't allowed to have | The message shows the row with it or without it | It may be the other |

Swapping keys in one statement (`SET a = a + 1`) fails in both if a new key is still in use at that moment, so it too depends on the order.

**Rows as values**
- Their type is always `record`, also for a row of a table. Postgres gives those the table's own type. The text is the same.
- In `ROW(1, 'a')` the `'a'` is a `text`. Postgres leaves its type open, and then fails with `XX000` or `42804` where it needs it.
- `(ROW(1, 2)).f2` works, and so does `(x).a` for any row whose fields are known when the query is read. Postgres knows them less often.
- In a `UNION`, `CASE`, `COALESCE` or array, all rows need the same types: `0A000` otherwise.
- `CHECK`, defaults, generated columns, indexes, policies and `ALTER COLUMN .. USING` can't make a row (`0A000`). They can compare them, as in `(a, b) <> (1, 2)`.
- Rows with a text whose collation isn't the database's can't be sorted (`0A000`). They can be told apart, unless the collation takes different texts for equal. Compare the columns instead.

**Arrays**
- Everything ordinary is as in Postgres: `id = ANY ($1)`, `tags @> ..`, `||`, subscripts and slices, `array_append` and the other functions, arrays as columns and keys, and `UPDATE t SET tags[2] = ..`.
- `INSERT INTO t (tags[1])` is `0A000`. Insert the whole array.
- A comparison of `varchar[]` with `text[]`, which Postgres sometimes refuses, works.
- In a key, each array keeps what sorting ignores (such as the zeros of `1.50`) beside it, 255 bytes for a whole row. A `numeric[]` of a hundred such numbers can be stored, but not as a key: `54000`.

## Not yet

These get `0A000`:
- `FOR UPDATE` on system tables.
- `DEFERRABLE` for `UNIQUE` and `PRIMARY KEY`.
- In `ALTER TABLE`: `ALTER CONSTRAINT`. `docs/altering.md` tells how the rest works.
- Aggregates and `GROUPING` that belong to the query around the one they're in, `SEARCH` and `CYCLE`, whole rows of `old` and `new`, and `name(t)` for `t.name`.
- `CREATE INDEX CONCURRENTLY`, and kinds of index other than `btree`.
- `VIRTUAL` generated columns. **Write `STORED`:** Postgres 18 and later take a column without either word as virtual, so that's refused too.
- Random numbers, UUIDs, the clock, sequences and `current_user` in `CHECK` (all work in `DEFAULT`), reading a sequence like a table (`SELECT last_value FROM s`), and temporary and unlogged ones.
- `OVER` with aggregates that have an order of their own (`percentile_cont`), which Postgres refuses too.
- `EXPLAIN` with `ANALYZE` and some other options (`docs/explain.md`). What `SET` can change is in `docs/server.md`.

## How it's tested

- **Serializable transactions** (`pkg/store/isolation_tests.blood`, `pkg/store/view_tests.blood`, `pkg/marrow/serializable_tests.blood`). Four threads read and change shared rows, undo work and commit. The test checks each read against the history and verifies that no successful writer took its snapshot before a previous writer committed. A separate test interrupts a losing transaction before rollback and reopens the database. SQL tests cover write skew, empty ranges, savepoints, deferred read-only transactions, held cursors and notifications.

- **Against stock Postgres:** columns, types, rows, tags, notices and errors with their positions. The random scripts insert, change, delete and read through all the types, with transactions and savepoints.
- **With little memory:** the same scripts must give the same answers with 64 pages of memory, two rows at a time, with no share for held rows and blocks of 100 bytes in the temporary file, and with spills, checkpoints and cleaning thrown in at random. Afterwards no block and no memory may be left.
- **Sorts on their own** (`pkg/run/sorter_tests.blood`): random rows, keys, limits and memory against a plain stable sort, given up at random points.
- **Joins** (`apps/sql_diff/join_tests.blood`): random joins of every kind against the simplest one there is, by key, by hash and by merging, with keys that most rows share. Five tables that don't fit in memory must stay within it.
- **Aggregates that forget values** (`pkg/types/aggregate_tests.blood`): random values come and go, and the answer must be that of the values that are left, added up anew.
- **Conditions that ask queries** (`KIND=semis scripts/sql-diff.sh`, `apps/sql_diff/semi_tests.blood`): chosen and random ones against stock, with nulls, inside each other, in changes, with and without indexes. Random tables with little memory against the simplest way there is, and tables that don't fit in memory.
- **Groups and `DISTINCT`** (`apps/sql_diff/group_tests.blood`): random rows against the simplest way there is, with little memory, and a table that doesn't fit in it.
- **Window functions** (`KIND=windows scripts/sql-diff.sh`, `apps/sql_diff/window_tests.blood`, `pkg/run/reel_tests.blood`): chosen and random queries against stock, with every frame, function and type. Random frames against the simplest way there is, with little memory. A partition that doesn't fit in memory must stay within it, and what only looks at rows nearby may not use the temporary file for it.
- **Functions that give rows** (`pkg/calls/rows_tests.blood`, `apps/sql_diff/rows_tests.blood`): against counting, lookups and what does the same in one piece, with the memory a row said it needs, little memory, series of a billion and functions nested deep.
- **Rows as values** (`KIND=whole scripts/sql-diff.sh`, `pkg/types/rows_tests.blood`, `pkg/expr/whole_tests.blood`): chosen and random queries with whole rows, their fields, JSON made of them, and outer joins that miss some, against stock. Random rows must come back from their bytes as they were, sort like their keys and fit in the room that was counted for them.
- **JSON as rows** (`KIND=records scripts/sql-diff.sh`, `pkg/calls/records_tests.blood`, `apps/sql_diff/record_tests.blood`): chosen and random documents and columns against stock. Random records against looking up each key, broken documents, the memory a record said it needs, long values with little memory, and lists of 20,000 records in a parameter.
- **Regular expressions** (`pkg/expr/search_tests.blood`, `pkg/marrow/library_tests.blood`, `KIND=regex scripts/sql-diff.sh`): slow ones in every place an expression can stand, hostile ones with little memory, one that's cancelled through the server while others get their answers, and random ones against stock. The engine's own tests are in `docs/regex.md`.
- **Definitions as text** (`scripts/spell-diff.sh SEED COUNT`): defaults, checks, generated columns, constraints and indexes, chosen and random, each with the text that stock shows for it. `apps/ddl_diff/spelled.txt` has a saved list for the normal tests.
- **Patterns for numbers and times** (`scripts/expr-diff.sh SEED COUNT patterns`, `pkg/types/pattern_tests.blood`): random patterns, values and spoiled texts against stock, and every unit of `extract`, `date_part` and `date_trunc` with chosen times. Any bytes as a pattern, what's shown in full read back again, and the memory that was said against what was taken. `apps/expr_diff/patterns.txt` has a saved list for the normal tests.
- **Sequences** (`apps/sql_diff/sequence_tests.blood`, `pkg/catalog/sequence_tests.blood`): after a crash or a disk fault anywhere, no number that a client was told comes again.
- **UUIDs, random numbers and the clock** (`KIND=chance scripts/sql-diff.sh`, `pkg/calls/chance_tests.blood`, `pkg/marrow/chance_tests.blood`): against stock, with `setseed` for the numbers. Six threads make UUIDs at once: none may come twice, and each thread's must go up. They must also go up when the clock goes back. Several clients ask by turns, a few rows at a time.
- **`ON CONFLICT`** (`KIND=conflicts scripts/sql-diff.sh`, `pkg/marrow/upsert_tests.blood`, `apps/sql_diff/conflict_tests.blood`): chosen and random scripts against stock, with three clients. Six threads add the same few keys while others delete them and move them: nothing may be lost, and nobody may be told of a duplicate.
- **`ON CONFLICT DO SELECT`** (`KIND=selects scripts/sql-diff.sh`, `pkg/marrow/found_tests.blood`): chosen and random scripts against stock with every lock, also with three sessions that change, move, share and delete the same rows. Six threads find or make the same few rows while others delete them and give them other keys: each always gets exactly one, of the word it asked for, and those that lock it and count in it lose nothing.
- **`MERGE`** (`KIND=merge scripts/sql-diff.sh`, `pkg/marrow/merge_tests.blood`): chosen and random scripts against stock, also with three sessions that change, move and delete the same rows. Threads book amounts on the same few rows, which come and go, and the sum must be right. Tens of thousands of rows must fit in little memory, and values too big for it are refused.
- **`FOR UPDATE` and its kin** (`KIND=locks scripts/sql-diff.sh`, `pkg/store/holding_tests.blood`, `pkg/marrow/queue_tests.blood`, `pkg/front/front_tests.blood`): chosen and random scripts of three sessions against stock. Random sessions hold, change and wait for rows against a model of who may go on. Six threads take jobs in five ways and move money by amounts they read before: each job is done once, and nothing is lost. Clients of the server are woken by everything that lets go.
- **Queries in changes** (`KIND=changes scripts/sql-diff.sh`, `pkg/marrow/asking_tests.blood`, `apps/sql_diff/change_tests.blood`): chosen and random `UPDATE`, `DELETE` and `INSERT` with queries in every place, with one and three clients, against stock. Six threads take jobs from one queue, and each job may be taken only once. 3,000 rows that each ask something must change in the memory of one, and after a crash or a disk fault a commit is there whole or not at all.
- **Foreign keys** (`KIND=foreign scripts/sql-diff.sh`, `pkg/marrow/foreign_tests.blood`): random tables that refer to each other and themselves with every action, changed by one or three clients, against stock. Then six threads change them at both isolation levels, some of it with `ON CONFLICT`, and no snapshot may ever show a row that refers to nothing, except to a repeatable read transaction that deleted the other row itself (it still sees rows that others have pointed elsewhere, as in Postgres). After a crash or a disk fault no cascade may be there by half.
- **With crashes:** after a crash or a disk fault anywhere, exactly the confirmed commits are there.
- **With and without indexes** (`apps/sql_diff/index_tests.blood`): the same random statements in two databases, one with indexes that come and go. Every query must give the same rows, in the same order if it asks for one.
- **One statement sees one moment** (`moment_tests.blood` in `pkg/marrow` and `apps/sql_diff`): others move money, keys and pairs of rows, while sums, counts and joins that no transaction changes are asked in many ways, once with threads and once step by step with a commit between two steps. Snapshots are cut off meanwhile, so an answer is either right or `72000`.
- **Building indexes** (`apps/sql_diff/build_tests.blood`): a table that doesn't fit in memory gets its indexes while others commit and snapshots are cut off, and must still get an entry for every row.
- **After every script** each index has exactly its table's rows, each row keeps the table's rules, and every page belongs to something.
