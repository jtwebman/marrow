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

## Named databases in a directory

The shell and library can open separate databases in an existing private directory. For example, after making a directory named `data`, run

```sh
marrow --root data shop "create table items (id int primary key)"
marrow --root data shop_test "select current_database()"
marrow --root data shop "select * from items"
```

The library calls are `marrow.open_in("data", "shop", options)` and `marrow.open_in("data", "shop_test", options)`. Each handle has its own memory budget, transactions and file lock. Set `options.create` to `false` to require an existing database. A missing name then gives `3D000`.

Opening `postgres` with `open_in` or `marrow --root` lets you [list registered databases](server.md#starting-with-a-database-directory) in `pg_database`. Opening another name or using `marrow.open` shows just the current database. Creating a file with `open_in` does not register it with a server.

Use 1 to 63 lowercase ASCII letters, digits, underscores or hyphens. A leading hyphen and Windows device names are reserved. Use a directory under your control. Nobody else should be able to replace its files or links while Marrow is using it.

After a normal close the directory contains `shop.db`, `shop.db-wal`, `shop_test.db` and `shop_test.db-wal`. Marrow can create history and temporary files while it runs. History files can remain after a crash, a failed close or when the disk is too full to move the reserve into the database. Leave these files in place for Marrow. Copying a live `.db` file alone can lose commits. See [storage and recovery](storage.md). Use `marrow serve --root` to accept connections to registered databases in one directory.

Reserve every filename starting with `shop.db-` for Marrow. History and temporary files include a numeric database ID. An unexpected ID or a link in this set stops recovery before Marrow can reuse a file belonging to an earlier database.

Marrow stores the name of a root database inside both copies of its header. Moving `shop.db` and `shop.db-wal` to `test.db` and `test.db-wal` by hand fails the name check before recovery writes. To use a different name, restore a portable backup under that name. Standalone databases opened with `marrow.open` keep their existing naming behavior. Use fresh roots for development builds.

If creation stops just before the final rename, repeat the original command or call `open_in` with creation enabled. Marrow can finish a matching, complete `shop.db-new` and `shop.db-wal` pair. A missing file, a changed byte or an unexpected file with the same prefix prevents the retry. With `create: false`, Marrow leaves the unfinished creation alone.

## marrow schema
What's in a database, for people and for an AI that has to learn it without asking the system tables one question after another. It changes nothing.

- `marrow schema app.db`: a line for each table, with columns, types, keys, what refers to what, defaults, checks and comments. What Marrow works out by itself, such as the names of constraints, isn't in there. Tables of the schemas on the `search_path` have no schema in front of their name.
- `marrow schema app.db notes people`: all about these tables, as you'd write it in SQL, with their indexes and what refers to them, and for a view its query.
- `marrow schema app.db line_total` lists all overloads of a function or procedure. Use `public.line_total` to restrict the list to one schema. A table with the same name appears alongside the routines.
- `--find mail` searches names of tables, columns, sequences, domains, enums, composites, ranges and routines. It also matches enum labels and composite field names. The search ignores case.
- `--json` preserves the original names for programs. The optional `composites` and `ranges` lists describe fields and endpoint types. When routines match, `routines` lists each qualified signature, its arguments, language and properties. Functions also include their return type. Text output displays control characters as spaces.
- `--sample 3`: also the first three rows of each table that you named. Without it you never see data, because that may be private.
- `--port 5432` in place of the file: asks the server that has the file open.

Any driver can ask the same with `SELECT marrow_schema()`, `marrow_schema('notes', 'people')` and `marrow_find('mail')`, and `marrow_schema_json(..)` and `marrow_find_json(..)` for JSON. They're ordinary functions: a transaction sees its own changes in them.

## Offline SQL help

Run `marrow guide` to list topics. The guide works without a database or server.

```sh
marrow guide select
marrow guide create table
marrow guide statements
marrow guide pg_stat_activity
marrow guide pg_cancel_backend
marrow guide marrow_health
marrow guide types
marrow guide functions
marrow guide function length
marrow guide timestamp with time zone
marrow guide --json int4
```

Statement and view topics include runnable examples. Use `marrow guide pg_stat_activity` to see how to find waiting queries and open transactions. Use `marrow guide marrow_health` to check connections and memory and disk usage. Start with an empty database when trying an example. Some examples create tables or change rows. The guide only prints the SQL.

To [cancel a query](activity.md#cancel-a-running-query) from another connection to the same open database, use `pg_cancel_backend(pid)`. If the program has paused between batches, the next `fetch` reports the cancellation.

Type lookup accepts the same names as queries do, including aliases and array names. A type entry shows its SQL and catalog names, the numeric identifier a driver sees, where you can use it, whether it supports equality and ordering, and its array type when available. The guide describes the underlying type for names with a length or precision such as `varchar(30)`. Use [`marrow docs`](#documenting-a-database) for types defined in a particular database.

Use `marrow guide functions` for function signatures or `marrow guide length` for one name. Use `marrow guide function NAME` if a function name is also a type or statement. Each entry shows the argument types and result, including set returns, optional arguments, aggregates and window functions.

The guide checks signatures by binding typed calls without running them. For generic arguments such as `anyarray`, it tries a representative type. Functions that need objects from your database or a special calling context can be missing. The output describes which calls Marrow can bind. Results still depend on actual values, permissions and session settings.

Use `--json` to get the `statements`, `types` and `functions` lists. Without a topic, the JSON contains the full guide. Unknown topics give exit status 1 and invalid options give 2. From Blood, call `marrow.guide("create table", false)?` for text or `marrow.guide("types", true)?` for JSON.

## Documenting a database

`marrow docs` turns an existing database's schema into a Markdown document. It reads table and column descriptions from `COMMENT ON`. For example, run the following in `marrow shop.db` and close the shell.

```sql
CREATE TABLE teams (id integer PRIMARY KEY, name text NOT NULL);
CREATE TABLE tasks (
    id integer PRIMARY KEY,
    team_id integer REFERENCES teams(id),
    title text NOT NULL,
    done boolean NOT NULL DEFAULT false
);
COMMENT ON TABLE tasks IS 'Work tracked by the team.';
COMMENT ON COLUMN tasks.team_id IS 'Empty until a team claims the task.';
```

Write the result to standard output, redirect it to a file, or get the same schema as JSON.

```sh
marrow docs shop.db
marrow docs shop.db > schema.md
marrow docs --json shop.db > schema.json
```

Each table or view has its own heading and a list of columns with their types, nullability, defaults, generated expressions and comments. Keys, references, checks and indexes follow the columns. The document also lists domains, enums, composite types, ranges, standalone sequences and routine signatures. Both formats omit routine bodies. Use `pg_get_functiondef(oid)` to read a definition. Names include the schema so you can distinguish tables with the same name. Line breaks and formatting characters in comments display as text.

If the database is running on a server, connect with `psql` and run `\d+ public.tasks` to see column comments. Use `\dt+ public.tasks` to see the table comment.

The JSON output uses the same structure as `marrow schema FILE --json`. Neither format includes sample rows. Review comments and default expressions before sharing the output.

The file must already exist and be closed by other programs. Exit status 0 means success, 1 means the schema query failed and 2 means the arguments or database couldn't be used. To inspect a database that a server has open, use [`marrow schema --port`](#marrow-schema).

In Blood, use `c.docs(.Markdown)?` or `c.docs(.Json)?` on an open connection. The result is a string. Both calls read the schema visible in your current transaction, including changes you might later roll back.

## Moving a database to another version

```
marrow dump old.db all.sql        writes everything into a new file, as SQL
marrow load new.db all.sql        runs it, or any other script, and stops at the first error
```

Do the first with the Marrow that made the database, and the second with the new one. Until version 1.0 that can be needed with any release.

- **It's one moment:** the dump is a single transaction. Nobody else can have the file open meanwhile, also no server.
- **Once `dump` returns with status 0, the script is safe on disk.** It never overwrites a file, and if it fails, nothing is left behind.
- **Text sorts as it did:** a comment in the dump names the database's collation, and `load` makes the new database with it. `marrow --collation NAME load ..` chooses another. For stock Postgres, make the database with the same one yourself.
- **`load` first looks whether a dump has its end,** so one that was cut off isn't loaded half. If a statement fails, what came before it stays: delete the new database and start again.
- **Stock Postgres can load it too,** with `psql -f all.sql`. `scripts/dump-diff.sh` does that with random databases and compares every table, rule and row. It also runs each check, index and default again from the text that `pg_get_constraintdef` and its like give.
- **All of it is there:** tables, views, rows, sequences and how far they've come, indexes, constraints (also those that aren't valid) and comments.
- **Defaults and checks** mean what they did: `default '02/01/2026'` is written as the date it was. Only a check that was compared with `'now'` can't be kept, and `dump` warns of it.
- **Users and their passwords** aren't in it, as with `pg_dump`. Make them again after loading. Neither is who owns what, who may do what and who's a member of whom: `dump` warns of it, and everything belongs to whoever loads it.
- Without a second name, `dump` writes to the output. Don't use `>` for that in Windows PowerShell 5.1, which changes the text.

## What the shell prints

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
- **`show`** gives a value as text, as Postgres would send it. It fails for an enum's value that this connection never got: only the database knows what its label is.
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
- **`heard(wait_ms)`** gives the next notification after a `LISTEN`, or nothing if none comes in that time (`docs/notify.md`).
- **When a commit returns, it's on disk.** If it fails with `58030`, nobody knows whether it will be there after opening the file again, just as with a lost connection.
- **A statement waits up to 5 seconds** for a row that someone else is changing, or for an advisory lock (`lock_wait_ms`), then fails with `55P03`. Deadlocks are found at once.
- **Errors** have Postgres's code, message, detail, hint and position.
- **A parameter has the type of its value.** `.Text("1")` isn't a number, and `.Null` fits anywhere. Working the types out from the statement comes with S4-2.
- **Text sorts as people expect,** in every language. `collation` in the options chooses another order when the database is made: `docs/collations.md`.
- **`memory_mb` is what the database may use:** pages, rows, values, sorts, locks and connections ask for it first, and what doesn't fit gets `53200`. The least is 13 MB with 8 KB pages. Marrow doesn't check yet whether the computer has that much, and Linux ends a program that takes more than there is.
  - At 80% usage a connection can receive a memory warning (SQLSTATE `01000`) in `Rows.notices` at most once a minute. This can happen on the first statement with a 13 MB budget. Query [`marrow_health`](server.md#checking-database-health) to see what the database reserved when it opened and what it uses now.
  - **A statement pays before it starts:** for its plan and for all that running it takes, whatever its rows are like. If that isn't there, it gets `53200` at once and has done nothing. A 32nd of `memory_mb` is set aside for that, out of the page cache, so small statements can start while big ones use the rest. `docs/server.md` says what's asked for later, and how big the cache is.
  - **Leave your program a quarter more than `memory_mb`.**
  - **An open connection takes about 90 KB,** also while it does nothing, and gets `53200` if that isn't there. Transactions and queries come on top of that. If you raise `most_connections`, raise `memory_mb` too: 13 MB is enough for 10 connections with small statements, and the usual 64 MB for the usual 64. `memory_used` on a `Db` says how much is taken now. With little memory a new connection can be refused while others are at work, though it would get in a moment later, so open a pool's connections at the start, or try again.
  - **Plans and copies of index pages** only make statements faster. They have a small part of `memory_mb` to themselves (3 of 64 MB), which open connections share evenly, so nobody is refused because of them. With 64 connections and 64 MB each keeps about three usual statements. A quarter of that part is for reading rows in bigger batches: six connections at a time with 64 MB, one with 13. The others get their rows in smaller pieces.
  - **A value of more than 1 MB** takes two to three times its size on the way, also in `COPY`, and must leave a quarter of what queries can have to others. With 64 MB that quarter is about 3 MB, so a value of 1.2 MB works while about 6 MB are free, and gets `53200` beside 64 open connections.
  - **The rows that `query` returns** are your program's, and aren't counted. `start` and `fetch` need no more than a batch.
  - **Linux shows more than that,** because it also counts the parts of the program's own file that are in memory, about 12 MB. It drops those when it needs room.
- **Sorts that don't fit in memory use `app.db-temp`,** which goes when the database closes. `temp_mb` says how big it may get: 10 GB unless you change it. Past that a statement fails with `53400`.
- **A new database takes about 1 MB,** and some of that is room set aside so that deletes and rollbacks still work on a full disk. It grows with the database. `reserve_mb` sets about how much it is. With 0 nothing is set aside, and a full disk stops all changes until there's room, but nothing committed is lost.
- **A full disk** fails what needs more room with `53100`. A commit can fail with `08007`: it will last as soon as there's room, unless the program ends before that.

Use [`marrow_health`](server.md#checking-database-health) to inspect the current database's memory and temporary space budgets, active connections and write status from SQL.

### The stack

Queries run on the thread that calls, and one that nests very deep needs up to 4 MB of its stack. **Give each thread that uses the library 8 MB,** as Blood does for its own threads and for a program's main thread on Windows. On Linux and macOS the main thread has what `ulimit -s` says, usually 8 MB. Other threads on macOS get only 512 KB unless you ask for more, and there one join of 250 tables can end your program. With too little stack that happens instead of an error (`54001`). An unoptimised build needs up to 7.5 MB.

### No threads of its own

A server has threads that read pages, flush the log and write checkpoints. A library shouldn't start any in someone else's program. So when a statement has to wait for the disk, the thread that called does that work, through the same `pkg/desk` that the server uses, and for whoever asked. Several threads that commit at once share a flush.

The rule that makes it safe: **whoever did some work goes on until there's none left.** It may have led to more, and those who wait for that are asleep.
