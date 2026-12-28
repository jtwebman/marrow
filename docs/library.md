# The library and the shell

Both open a database file themselves. Only one program can have a file open at a time; others get `55006`.

## The shell

```
marrow app.db                     opens app.db, or makes it, and runs what you type
marrow app.db "select 1" ..       runs these statements and leaves
marrow app.db < script.sql        stops at the first error, with exit status 1
marrow app.db "copy t from stdin (format csv)" < rows.csv
marrow app.db "copy t to stdout" > rows.txt
```

It prints what `psql` prints, character for character: `scripts/shell-diff.sh` compares the two on a list of scripts. The exceptions are on purpose:

- **Control characters in error messages are shown as text** (`\x1B`), as `psql` does only in tables. No stored value can take over your terminal.
- **Column widths come from the first 1,000 rows.** After that, rows are printed as they arrive, so the size of a result doesn't matter.
- **Each statement is a transaction of its own** unless it's in a block, also when several are given as one argument.
- **`COPY .. FROM STDIN` in a script** takes the lines after it, up to one with only `\.`, as in `psql`. Given as an argument, it takes the whole input as it is, so binary data works too.
- `\q` leaves and `\?` helps. There's no `\d` yet: it needs Postgres's catalog tables (S4).

## The library

`examples/notes` is a whole program. The core of it:

```blood
let db = marrow.open("app.db", marrow.Options {})?
defer db.close()
let c = db.connect()?
defer c.close()

let _ = c.run("create table if not exists t (a int primary key, b text)")?
let _ = c.query("insert into t values ($1, $2)", [.Int4(1), .Text("one")])?

c.start("select a, b from t", [])?
while c.fetch()? { for i in 0..c.rows() { use_it(c.row(i)) } }
```

- **`Db` can be shared by threads.** Each needs its own `Connection`, which has at most one transaction and one statement at a time.
- **`query`** runs one statement and returns all its rows. **`start` and `fetch`** hand them over in batches. **`run`** takes any number of statements without parameters; those outside a block are one transaction, as in Postgres.
- **`COPY`** moves many rows in pieces, so they never have to fit in memory:

  ```blood
  c.copy_in("copy t from stdin (format csv)")?
  while more(mut bytes) { c.send(bytes)? }
  let tag = c.end_copy()?

  c.copy_out("copy t to stdout")?
  while c.take_data(mut bytes)? { save(mut bytes) }
  ```

  Pieces to `send` can be cut anywhere. With `(format binary)`, `send_row` takes a row of values instead, which must have exactly the columns' types. Until `end_copy` returns, nothing is changed, and any other statement gives the load up.
- **When a commit returns, it's on disk.** If it fails with `58030`, nobody knows whether it will be there after opening the file again, just as with a lost connection.
- **A statement waits up to 5 seconds** for a row that someone else is changing (`lock_wait_ms`), then fails with `55P03`. Deadlocks are found at once.
- **Errors** have Postgres's code, message, detail, hint and position.
- **A parameter has the type of its value.** `.Text("1")` isn't a number, and `.Null` fits anywhere. Working the types out from the statement comes with S4-2.
- **`memory_mb` is for everything** the database uses. The least is 13 MB with 8 KB pages.
- **Sorts that don't fit in memory use `app.db-temp`,** which goes when the database closes. `temp_mb` says how big it may get: 10 GB unless you change it. Past that a statement fails with `53400`.
- **A new database takes about 1 MB,** and some of that is room set aside so that deletes and rollbacks still work on a full disk. It grows with the database. `reserve_mb` sets about how much it is. With 0 nothing is set aside, and a full disk stops all changes until there's room, but nothing committed is lost.
- **A full disk** fails what needs more room with `53100`. A commit can fail with `08007`: it will last as soon as there's room, unless the program ends before that.

### No threads of its own

A server has threads that read pages, flush the log and write checkpoints. A library shouldn't start any in someone else's program. So when a statement has to wait for the disk, the thread that called does that work, through the same `pkg/desk` that the server uses, and for whoever asked. Several threads that commit at once share a flush.

The rule that makes it safe: **whoever did some work goes on until there's none left.** It may have led to more, and those who wait for that are asleep.
