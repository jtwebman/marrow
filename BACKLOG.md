# Backlog

What's done and what's next. How to work through it: `AGENTS.md`. Why we're doing it: `plan.md`.
Status is `todo`, `doing`, `built` (not tested yet), `done` or `blocked (why)`. Task IDs start with their step in `plan.md`. Later steps are rough on purpose; split them when we get there.

## Current state (2026-12-28)
- Works: storage with crash safety, transactions with history, backups, SQL on several tables (joins, grouping, queries in queries, `UNION`, `WITH` and `WITH RECURSIVE`), numbers that count up, generated columns, text in the order of a language, dates, arrays, JSON, `COPY`, dump and load, the library, the shell, and a server that `psql` and the drivers and ORMs under `compat/` can use. Tested on Windows, Linux (x86-64 and ARM) and a Mac. The Mac's Docker is off, so ARM Linux wasn't in the last runs.
- Next: step 6 (wider SQL) before connections and speed (step 5), the user's call.
- 0.0.1 is out. For 0.2.0 so far: S2-8c (small files), S4-1f (memory of computed values), S6-2 (`GROUP BY`), S6-3 and S6-3c (queries in queries, `WITH`), S6-8 (sequences), S0-C (our own Blood) and most of S0-B. Also S6-4 (indexes). Also S4-3c (system tables). On branches: the rest of S6-2, S6-3b, and S4-3i (regular expressions).

## What comes first
**Now, the user's order (2026-12-30):** all the features first, then testing, then a release. No test runs until they say so (`AGENTS.md`). `built` means that it's on `main` and passes `blood check`, but still has to be tested. `release/0.2.1` is finished and tested, and stays unpublished. The features that are left, in five lines of work that go on side by side:
1. **Functions and tools:** S6-14e, S6-14k, S6-14d, S6-14g, S6-14h, S6-14i.
2. **Types and transactions:** S6-10h, S6-10f, S6-10d, S6-12, S6-14f if the user wants it.
3. **Who may see what:** TLS 1.2 (S6-13e), S6-13g, S6-13b, S6-13c, S6-13f.
4. **Search:** S4-1p, then S6-15, S6-16, S6-17, S6-18, S6-14b.
5. **Blood, tables made for a job, and tools:** Blood's newest `dev`, S6-3s, S4-2e, S6-18b, S6-21, S6-22, S6-19, S6-20, S6-23.

The user's test (2026-12-27): why does anyone have a database, what do they build with it, and what would most software engineers expect? So the order isn't Postgres's list of features but what an ordinary app needs. Take the first one here whose `deps` are done; after these, the order below.
**Before anything else, the user's order (2026-12-27):** no workarounds for Blood, so S0-G, S0-C (both done), then S0-B.

**Then, the user's call (2026-12-27):** S6-2 `GROUP BY`, and the system tables that tools read to find out which tables exist (S4-3c, then S6-14, with the subqueries of S6-3 that their questions use). S4-2d collects what each tool asks. Then S6-20b, `marrow schema`, which is small and helps everyone who builds with an AI.

1. **Text people read:** S6-8c, sorting in the order of a language, straight from an index.
2. **Questions over several tables:** S6-1 joins, S6-4 indexes, S6-2 grouping, S6-3 subqueries, S4-3g arrays with S3-6c (`id = ANY ($1)`, how ORMs load related rows).
3. **The values apps store:** S6-10 dates and `bytea`, S6-10c enums, S6-10a time zones, S6-10b JSON, S6-8 numbers that count up, S6-8b UUIDs.
4. **Data that stays right:** S6-6 `ON CONFLICT`, S2-10 row locks and waiting jobs, S6-7 foreign keys.
5. **Living with an app for years:** S4-3d and S6-5 `ALTER TABLE`, S4-3c and S6-14 what ORMs and migration tools read, S6-13 passwords and TLS, S6-13b who sees which rows and columns, S6-13c which user and trace a query is for, S2-8c small files.
6. **Then:** S6-3b, S6-6b, S6-11 window functions, S4-3j formatting, S6-9 views, search (S6-15 to S6-17), and tables made for a job (S6-21, S6-22), and Marrow inside programs in other languages (S6-23).

### S0-D Release 0.0.1
- status: done
- deps: S0-E, S2-8d, S4-1g, S4-1h, S6-1, S6-8c, S6-10, S6-10a, S6-10b
- note: the user's call (2026-12-27): a first release that people can install and try in development. A pre-release, because the file format still changes.
- scope (2026-12-27): S2-8c (small files), S4-1f (memory of computed values), S6-4 (indexes) and S4-3i (regular expressions) go into the release after it, 0.2.0, so that people can start trying it. The release notes say what that means for them.
- do: programs for Windows (x86-64), Macs (ARM) and Linux (x86-64), built and tested on our own machines (the user's call, 2026-12-27: nothing runs on GitHub for now), with checksums. `curl .. | sh` for Macs and Linux, `irm .. | iex` for Windows, without administrator rights. The README says how to start, what works, what doesn't, and how to report a problem.
- done when: the full set passes on all four systems, both installers are tried on a clean system, and `psql` works against what they install.
- note: released on 2026-12-27: https://github.com/jtwebman/marrow/releases/tag/v0.0.1. `docs/building.md` says how. All 792 tests passed on Windows, Linux (x86-64 and ARM) and a Mac, and the published files were installed and used on each.

### S0-I Release 0.2.0
- status: done
- deps: S0-D
- note: the user's call (2026-12-28): get everything we have into `main`, then get all tests passing, then release 0.2.0. So no new features until it's out. S0-K comes right after it, then TLS (S6-13e) and moving to Blood's `dev` branch.
- do: 1. (done) merge what's finished into `main`. 2. (done, 2026-12-29, from c9305049) cut `release/0.2.0` from `main`. The installers' version, the top of `README.md` and its `marrow schema` example change only in the last commit before publishing, since people install from `main`. On that branch, with one Blood: the full set on Windows, Linux and the Mac (ARM Linux if its Docker is on), long fuzzing and crash runs, the data race check, every `KIND` of `scripts/sql-diff.sh` and the other comparisons, and every driver and ORM under `compat/`. 3. Fix what that finds there, run again what a fix touches, and merge the fixes back into `main`. 4. Write `docs/releases/0.2.0.md`, the README and the site, and build as in `docs/building.md`.
- tested (2026-12-30): the user ended the testing here, since far more had been done than was needed. The full set, long crash runs, the data race check, the comparisons and the libraries ran on commits of the last two days. After those came mostly fixes for domains, dumps and the library's memory, each with its own tests and comparisons. After the release the second half of the last round ran on the Mac and on ARM Linux, and the 15 library setups on 0.2.0 itself. `check.sh` passes whole on both, on d5c396a7: v0.2.0 with one test corrected, whose limit counted a plan with the size it had before 3f4ad703. 20 new seeds of every package pass on both, 197 tests natively and 45 in the interpreter; those of what hadn't changed since dd15c391 ran on that commit. Not run on the released code: `check.sh` on x86 Linux, and the last pass of the comparisons.
- done when: all of that passes on the commit that's released, the installers are tried on clean systems, and the release says how many steps each driver and ORM passes. The notes and the top of `README.md` say that people can start building apps with it, but not run them in production yet, and why (the user's call, 2026-12-29): "Is it ready for my app?" in the notes has the words, and the ORMs' results go there too.
- landed (2026-12-30): v0.2.0 is a49a6122, with downloads for Windows, Linux, ARM Linux and the Mac, all tried with `installer/try-release.sh`, and the site is up to date. On its code 545 tests passed on Windows (calls, expr, catalog, run, marrow, front, desk and the program). What ran after the release, and what didn't, is under `tested`. It found nothing that needs a 0.2.1.

### S0-K Say how fast we are
- status: done
- deps: S0-I
- note: the user's call (2026-12-29). Before any other work goes on: helpers, builds and containers all stopped, so the machine is quiet.
- do: run `scripts/race-sample.sh` with longer rounds on the released 0.2.0, stock Postgres 19 beside it, at least twice, with memory in use and the time to load. Put the numbers in `docs/speed.md` and a short table in `README.md`, beside what works and what doesn't yet. Say what machine it was, and where Postgres wins.
- done when: two runs agree well enough to quote, both files have the numbers, and it's pushed.
- landed (2026-12-30): two runs of three rounds with 0.2.0, in `docs/speed.md` and shorter in `README.md`. Postgres is 1.6 to 4 times faster with single rows and short lists, and 3 to 10 times over whole tables. For S5-1: big joins (10 times) and `GROUP BY` (9 times) are furthest behind, lookups gain only 4 times from 1 to 16 clients where Postgres gains 10, and we hold 535 MB where Postgres holds 110.

### S0-L A smaller program
- status: todo
- deps: S0-K
- found (2026-12-29): the Windows program has 12.7 MB (6.2 zipped), 6.5 around 0.0.1. Machine code went from 4.3 to 9.7 MB, and tables of languages and time zones from 2.2 to 2.9. SQLite has 1.6 MB, and the `postgres` program 11 MB of the 48 that Postgres installs.
- do: find what the code is made of, by function, and what's there many times: generic code made anew for each type, functions copied into their callers, and drops and clones of big enums. Fix in Blood what belongs there. Measure what the library adds to a small app, too.
- done when: `docs/speed.md` says where the bytes go, what can go without losing speed is gone, and the full set says when the program grows by more than a tenth.

### S0-H The Windows installer waits for other programs
- status: todo
- deps: S0-D
- found (2026-12-27): removing Marrow took 78 seconds on a PC with many programs open. Probably `SetEnvironmentVariable`, which tells every window that the PATH changed and waits for those that are slow to answer.
- do: find out where the time goes. If that's it, tell the others without waiting for them. Also try the installer with PowerShell 7, which this PC doesn't have, now that GitHub doesn't.
- done when: installing and removing take a few seconds on the same PC, and a new terminal finds `marrow`.

### S4-1h A rollback that can't go on
- status: done
- deps: S2-8b
- found (2026-12-27): if a rollback stops for good (full disk, no memory, an old version that can't be read), the session keeps the half-undone transaction, and its next statement commits what's left of it. Found while doing S2-8c, whose branch hands such a transaction to the cleaner. Blocks 0.0.1.
- do: the desk takes the transaction over and undoes it once it can, and until then others wait for its rows. The session gets a new one. The same for ROLLBACK TO, for the rollback after a commit that failed, and for a client that's gone.
- done when: tests bring about each cause on a simulated disk, fail without the fix and pass with it, and the full set passes.
- note: `Desk.hand_over` gives it to the sweeper, which undoes it or sets it aside and tries again at the next `tick`. One failed read was enough to bring it about. Left: S4-1i.

### S4-1i Rollbacks that can't go on, with real threads
- status: done
- deps: S4-1h
- do: hand a transaction over while the helpers run in threads of their own, and through a real connection to the server (`Host`, `become`), with the data race check. Open a database where a transaction that wasn't undone needs a page that's damaged for good: today its rows stay locked until the database is opened again, and nobody tested what opening does then.
- done when: both have tests, and a page damaged for good costs its own rows and not the whole database, or `docs/storage.md` says why it must.
- note: tested with real threads and 40 seeds of the data race check, and through the server on the simulated network. If replaying the log needs a damaged page, opening still refuses: the log then has the only copy of confirmed changes (`docs/storage.md`).

### S4-1o Notice clients that vanished
- status: doing
- deps: S4-1
- found (2026-12-29): the server never turns on TCP keepalive, as Postgres always does. A client whose computer or network goes away in a transaction keeps its locks until `transaction_timeout` ends it, 10 minutes unless set otherwise; that works, also with a client that's really gone (measured with a limit of 4 s: free after 4.1 s at most). Outside a transaction nothing ends its connection, so it takes one of the `--connections` until the server stops, unless `idle_session_timeout` is set. macOS also loses the news of some ordinary leaves: 21 of 400 in plain Python without Marrow, when a client closed with data still on its way. Linux lost none of 400.
- do: `SO_KEEPALIVE` on each connection, and `tcp_keepalives_idle`, `_interval`, `_count` and `tcp_user_timeout` as in Postgres. Blood's `std.sys.Net` can't set these, so that comes first, in Blood.
- done when: a client whose packets are dropped (a firewall rule in the Linux box) is gone after the time that was set, and its locks with it.
- state (2026-12-30): written: keepalive on every connection, the four settings, `docs/server.md`, and `scripts/vanish.sh`, which cuts a client's network. The network was only cut in a test of Blood's part so far. Left: run that script, and `scripts/system-tables.sh`, because stock's descriptions of the four settings in `pkg/settings/about.blood` were written by hand.

### S4-3k The right error for a parameter that nobody gave
- status: todo
- deps: S4-1
- found (2026-12-29): a simple query with `$1` whose text a driver has also prepared gets `08P01` and not `42P02`. The message is from `Run.new` in `pkg/run/statement.blood`.
- done when: both ways of asking give `42P02`, with a test over the protocol.

### S0-E `marrow dump` and `marrow load`
- status: done
- deps: S4-3f
- found (2026-12-27): 400 random databases (695 tables, 2,498 rows) are the same in Marrow and in stock after a dump. Waits for the full set, and for indexes (S6-4).
- note: the user's call (2026-12-27): no promise before 1.0 that a newer version opens an older file, so people need a way to move. 0.0.1 must have it, or nobody can leave it.
- do: `apps/marrow/dump.blood` on `Connection.definitions` (`pkg/marrow/dump.blood`) and `Table.script` (`pkg/catalog/script.blood`). Indexes from `CREATE INDEX` go after a table's rows (S6-4), and so must everything that later steps add to the catalog: sequences, foreign keys, views, enums, comments, roles. **A task that adds a kind of thing to the catalog isn't done before a dump has it.**
- done when: `scripts/dump-diff.sh` finds no difference between random databases, their dumps loaded into Marrow, and the same dumps loaded into stock.

### S0-F The site at marrowdb.com
- status: doing
- deps: S0-D
- note: the user's domain (2026-12-27). Simple for now; a video and a better site come closer to 1.0.
- do: `site/public`, plain HTML and CSS, published as in `docs/site.md`. On release day, check the lists between `RELEASE DAY` and `END`, and run its examples.
- done when: https://marrowdb.com shows it, and both install commands on it work on a clean system.

## Questions for the user
- **Several databases in one server (S6-14f)?** Today one file is one database, and `CREATE DATABASE` is an error. Prisma's `migrate dev`, Entity Framework's `EnsureDeleted()` and the usual test runs of Django and Rails want to make and drop databases. We tried those two with a small app each, also on Postgres as a user who may not make databases: `manage.py test` stops at `CREATE DATABASE "test_app"`, and `bin/rails test` starts with `DROP DATABASE IF EXISTS "app_test"` after every new migration. Neither goes on with the database that's there. Django's tests do pass with a second Marrow that has a file `test_app.db` and `--keepdb`. We recommend keeping them all in the one file: with one database nothing changes, and a copy of the file always has everything. The price is that one of several can't be copied as a file, only dumped, and that the file doesn't get smaller when one is dropped. The other choices are a file for each, or none, with a second server where one is needed. Details are in `plan.md`, "To decide".

## Step 0: set up

### S0-1 Project skeleton
- status: done
- note: `scripts/check.sh` (Windows or Linux) and `scripts/linux.sh [command..]` (same inside `marrow-dev`, on a copy) both pass. The program's namespace is `marrow_app`, because `marrow` is the library.
- deps: none
- do: Git, the MIT license and the GitHub repo are already set up. Add `workspace.blood` pinned to 0.0.25 with packages `pkg/store` (caps `.Fs`), `pkg/sql` (no caps), `pkg/wire` (no caps), `pkg/marrow` (the engine and public library) and `apps/marrow` (command line and server). Add `scripts/check.sh` (check, lint, test) and `scripts/linux.sh` (the same inside `marrow-dev`).
- done when: both scripts pass with one small test in each package.

## Step 1: speed ceiling

### S1-1 Time a bare Blood server against stock Postgres
- status: done
- note: `docs/speed.md`. Rows repeat within 10% except 2 and 4 threads at 8 clients, which jump between two speeds; the ranges are there.
- deps: S0-1
- do: `spikes/ceiling` answers every query with one fixed row, using 1, 2 or 4 threads. Fix `bench.sh` first: `psql -c 'vacuum analyze; checkpoint'` fails because VACUUM can't run in a transaction, so use two `-c` options. Then run it.
- done when: `docs/speed.md` has simple and prepared lookups at 1, 8 and 32 clients for stock and for 1, 2 and 4 threads, from two full runs that agree within about 10%.

### S1-2 One thread or many? **DECISION**
- status: done
- note: one event loop per core, all sharing the database, never a process or thread per connection. See "Threads and connections" in `plan.md`.
- deps: S1-1
- do: recommend a threading design from the numbers. The bare server does no SQL or storage work, so its lead over stock is the whole budget for both.
- done when: the decision and its reasons are in `plan.md` and the user has been told. If the bare server doesn't clearly beat stock, say so plainly and rethink before step 2.

## Step 2: storage

### S2-1 Storage design
- status: done
- note: `docs/storage.md`, with rules R1 to R17. Pages have fixed numbers and moving slots, joined by a page map, so writes never touch a live page and many writers can work at once.
- deps: S1-2
- do: write `docs/storage.md`: page layout, checksums (in the page and its parent), two alternating file headers, free pages, WAL records, history area, checkpoints, recovery, disk reserve, memory budget and backups. Waiting for a row lock or a flush must be something the caller can set aside, not a blocked thread. It must answer: how recovery undoes changes from an unfinished transaction that a checkpoint already wrote; how a transaction bigger than memory commits as one; and what a failed flush does.
- done when: every ACID promise in `plan.md` points to the part of the design that keeps it. Show the user a short summary.

### S2-2 Model-check the design
- status: done
- note: three models in `pkg/model` (checkpoint, log, undo and readers). They found three real holes in the design, now fixed in `docs/storage.md`. Splits, backups and a full disk aren't modelled.
- deps: S2-1
- do: model writes, commits, checkpoints, WAL reuse, crashes and recovery with `verify.spec`. SQLite's 2010 to 2026 corruption bug was a checkpoint racing a write, so cover that exactly. Rules to break one at a time: R2 to R11 and R17 to R19 in `docs/storage.md`.
- done when: the model is `.Proved` at a useful size, and deliberately broken versions are caught.

### S2-3 A file system that fails on purpose
- status: done
- note: `pkg/faultdisk`: write a `Scenario` layer for a store, then `faultdisk.sweep(..)` or `random(..)`. 13 faults, and every failure prints a token for `replay`. It assumes commits are confirmed in log order, so S2-7 may need to loosen that.
- deps: S0-1
- do: Blood's `std.sim.SimDisk` and `std.sys.SimFs` already crash at any write, keep random mixes of unflushed 512-byte sectors, tear one sector, fail reads, writes and flushes, and run out of space. Build on them. Add what they lack: damaged bytes, writes the disk confirmed but lost or put in the wrong place, and older versions of a sector written twice between flushes. Add a harness that runs a storage scenario, crashes it at every write with many seeds, and checks it after reopening.
- done when: everything it adds has tests, flushed data always survives a crash, the harness catches a deliberately broken toy store for each kind of fault, and any failure can be replayed from its seed.

### S2-4 File and pages
- status: done
- note: `page.blood` and `header.blood` (formats), `file.blood` (create, open, lock, checkpoint headers), `slots.blood` (free space), `cache.blood` (shared page cache). Lock frames through a slice, as the comment on `Cache.seek` shows. The page map itself isn't written yet: it's part of S2-5b.
- deps: S2-2, S2-3
- do: create, open and lock the file; headers, page read and write, checksums, free pages, and a page cache inside the memory budget.
- done when: damaged pages and headers are always reported and never trusted, and opening random bytes never traps (fuzzed).

### S2-5a Inside a tree page
- status: done
- note: `node.blood`, in namespace `store.node`. After `Full`, split with the same key and value, then repeat on whichever page `holds` the key: it always fits. Lookups on an 8 KB page take 38 to 51 ns on Linux in memory, 19 to 44% faster than a plain layout. At 8 KB the longest key is 1,014 bytes, where Postgres allows about 2,700: count that when choosing the page size. Leaves filled in key order are left full, so measure rows that grow later.
- deps: S2-2
- do: `pkg/store/node.blood`, on plain bytes with no files: sorted cells with fences, search, insert, replace, delete, split, merge and a full check of a page's structure.
- done when: long random runs match a simple in-memory model, and no page bytes can make it trap (fuzzed).

### S2-5b B+tree
- status: done
- note: `store.blood`, `tree.blood`, `scan.blood`, `values.blood`. Every step either finishes or says what it waits for (`Stop`) and changed nothing. 29 deliberate breaks are all caught, and the thread tests are clean under the thread sanitizer. Page size stays 8 KB (`docs/speed.md`).
- deps: S2-4, S2-5a
- do: the page map (a radix tree of map pages kept in the cache); insert, replace, delete, look up and scan both ways; large values in overflow pages; new page copies after each checkpoint.
- done when: long random runs match a simple in-memory model, including reopening the file.

### S2-6a Log every change and replay it
- status: done
- note: `redo.blood`, `wal.blood`, `recover.blood`. `create_store` and `open_store` are the way in, and `Store.checkpoint(mut writer)` the way to let go of the log. 25 deliberate breaks: all caught but one, which turned out harmless. A crash halfway through storing a big value leaves its pages until S2-6b.
- deps: S2-5b
- do: a record for each change to a tree or big value, replay on every open, and checkpoints that let go of the log. After a failed flush, accept no more changes.
- done when: after a crash at any write, the trees equal the state after some change at or past the last flushed one, also when threads split pages while a checkpoint runs.

### S2-6b Undo what didn't commit
- status: done
- note: `txn.blood`, `txns.blood`, `undo.blood`, `old.blood`, `history.blood`. `Store.write`, `commit`, `undo_to`, `roll_back`, and `Store.clean` for a helper thread. Every worker needs `Store.retire` at its end.
- deps: S2-6a
- do: transactions in the log, old versions in history files, rollback, and recovery that undoes what didn't commit, big values that nothing points to included.
- done when: crashing at every single write in long random runs keeps every confirmed commit and shows no half-finished one.

### S2-7 Transactions and history
- status: done
- note: `snapshots.blood`, `view.blood`, `waits.blood`. Read with `Store.read` and `scan_seen` through a `View`; write with a snapshot to be told about conflicts. `isolation_tests.blood` checks every read against the log's order of commits. Someone must call `cut_off` with the clock, `clean` and `drop_history`. Refusing serializable is up to S3-4.
- deps: S2-6b
- do: many open write transactions, read committed and repeatable read, row locks with deadlock detection, savepoints, old versions in the history area with cleanup at each commit, and the 10-minute limit. Refuse serializable for now.
- done when: random concurrent histories pass an isolation check, a read held open to its limit always sees its start point, a transaction bigger than memory works, and history shrinks back afterwards.

### S2-8 Memory budget
- status: done
- deps: S2-7
- do: count memory before allocating, and refuse or spill when over budget.
- done when: tests with tiny memory give clean errors, commit, rollback and delete still work, and a program's real memory on Linux stays within its budget.
- note: `budget.blood`. `open_store_in(path, .Bytes { .. })` divides the budget: half for pages, an eighth for old versions, the rest for transactions and whoever asks with `Store.take_memory` (queries, connections). On `Stop.OverBudget`: `clean`, then `cut_oldest`, or else `53200`. A worker's own buffers and a session's snapshot aren't counted here, so S4 must count them for each connection.

### S2-8b Disk reserve
- status: done
- deps: S2-8, S2-9
- do: room for the log and data file is made ahead with real zeros, so a flush never runs out. Every change first makes sure that the next checkpoint can still finish (R16). Ordinary changes stop earlier than deletes, rollbacks and commits. Old versions that don't fit on disk fail the checkpoint without stopping the database. Give up a held backup if that's what takes the room. Turn `Slots.waiting`, `leaving` and `fresh` into `Bits`, so that they don't grow with every page written.
- done when: with the disk full at any write, nothing traps or is lost, reads, commits, rollbacks and deletes still work, a restart works, and changes go on once there's room.
- note: works; `docs/storage.md`, "Disk space" (R16, R32 to R36), and `room.blood`. A change calls `Store.start(rank)` first and `done` after. `Stop.NoRoom { rank }` means `make_room` on the writer thread, `HistoryFull { rank }` means `spill(rank)` on a helper; if those fail with a full disk it's `53100`. A new database takes 9 MB, and 11 after its first change (it was 1). One transaction can't delete more than 2 MB of old rows on a full disk. The crash sweeps take two to three times as long, because every opening writes zeros. Passed on Windows and Linux; waits for the Mac.

- found 2026-12-29 by a random run (seed 700019): a new database whose disk was full before its files ever grew could refuse a delete with 30 slots free. The list of page numbers jumped to 1,024 with the first page, and that length says how many map pages a checkpoint may write. Now it's as long as the highest number ever used.

### S2-8d Replay looked for old versions that were gone
- status: done
- deps: S2-8b
- do: after a crash or from a backup, under load, the database sometimes couldn't be opened (`HistoryLost`): 1 of 232 backups made while threads worked, 1 of 40 power cuts. Replay read old versions of transactions that had ended, which nothing keeps (R37). In `main` since the disk reserve (`96122bf`); the part about cleaning up is older.
- done when: a test that changes rows between any two pages of a checkpoint fails without the fix and passes with it, and the threaded tests of backups and power cuts pass under load for as long as it took to see them fail ten times.
- note: 2,300 backups made while threads worked and 2,300 power cuts, with half the processors kept busy, on ARM Linux before 0.0.1: none failed.

### S2-9 Backup
- status: done
- note: `backup.blood`, `restore.blood`. `begin_backup` on the writer thread, `backup_some` on a helper until it returns false, `end_backup` from anywhere; `open_store` opens the file. Per megabyte it's 88 to 92% of `cp` from the cache and 120% from disk, on a noisy PC. R27 has no test that catches it being broken, because the race is too narrow.
- deps: S2-7
- do: hold one checkpoint in place and stream it to a file or pipe while writes carry on, checking each page.
- done when: backups taken during heavy writes open and match one exact moment, and `docs/speed.md` compares the speed with a plain file copy (goal: 90%).

## Step 3: first SQL

### S3-1a Values
- status: done
- note: `pkg/types`. About 926,000 random and edge-case questions matched stock (`scripts/types-diff.sh SEED COUNT`), and 5,391 saved answers run with the normal tests. Call `op_type` before running a query, because `arith` gives null as soon as one side is null. Refused with `0A000` for now: `interval`, and zones whose rules change, such as `America/New_York`.
- deps: S0-1
- do: `pkg/types` (no caps): bool, int2, int4, int8, float8, numeric, text, varchar, timestamp, timestamptz and uuid. Postgres text and binary input and output, comparison, a sortable key form, and the arithmetic and casts step 3 needs.
- done when: values, messages and error codes match stock Postgres on random and edge-case input, key order matches SQL order, and fuzzed input never traps.

### S3-1b Row format
- status: done
- note: `pkg/row`. Reading one column takes about 10 ns however many there are. `plan` says which values must leave the row, `write` builds it, and `outside_of` finds what to free. When a whole row goes to value pages, keep its change header in the leaf, or every visibility check reads another page. A column's default must be kept for good once rows can lack it.
- deps: S2-1, S3-1a
- do: how a row of values is stored in a page, with nulls and large values.
- done when: random rows survive a round trip, and damaged rows are reported and never trap.

### S3-2 SQL parser
- status: done
- note: `pkg/sql`: `parse`, `shape`, `Ast`. 6,120 queries and 6.7 million altered ones showed no difference from stock in what we support; the rest gets `0A000` naming the feature (`scripts/sql_stock.sh`). For S3-6: two queries with the same shape key can still differ in tree, so read the comment on `Shape`.
- deps: S0-1
- do: lexer and parser for the step 3 statements, using Ferrogres's as the reference. Literals keep their position so S3-6 can swap them out.
- done when: Postgres's syntax errors and positions match for the supported statements, and fuzzing finds no trap.

### S3-3 Catalog and table changes
- status: done
- note: `pkg/catalog`, on ordinary rows, so table changes roll back and survive crashes like any other. Overlapping transactions agree with a model, and every crash and disk fault while tables are made, emptied and dropped leaves all or nothing. What is still open is S4-1e.
- deps: S2-7, S3-1b, S3-2
- do: tables, columns and schemas stored in the database itself; `CREATE TABLE`, `DROP TABLE` and `TRUNCATE` inside transactions.
- done when: rolling back or crashing during any of them leaves no trace.

### S3-4a Expressions
- status: done
- note: `pkg/expr`: `Binder`, `Tree.compile`, `Machine`, `Totals`. Over 2 million random queries compared with stock (`scripts/expr-diff.sh`). The one known difference: about one in 200,000 fails in stock while planning, and gives an answer or another error here. For S3-4: compile outputs, WHERE, HAVING, OFFSET, LIMIT in that order; after `run` asks for a column, `give` it or make a new `Machine`; negative LIMIT, ORDER BY by place or name, `SELECT *` and DEFAULT are the executor's; a cached plan depends on the session's time zone; check the number of parameters before `Machine.new`. For S3-6: `Tree.pins`.
- deps: S3-1a, S3-2
- do: names, types, casts, operators and aggregates checked as Postgres does, then evaluated without allocating for each row. No storage.
- done when: random expressions give the same values, types, errors and positions as stock Postgres.

### S3-4 Run queries
- status: done
- note: `pkg/run`, explained in `docs/queries.md`. Make a `Client` for each session, `start` a statement and call `step` until it's done; each reply says what must happen first. 96,000 statements in over 3,000 random scripts, many with three clients at once, gave stock's answers, apart from the differences listed there (`scripts/sql-diff.sh SEED COUNT`). `error_for` turns a stop that can't be helped into an error. Parameters need their types before `step`: working them out first and converting the client's text is up to S3-5 and S4-2.
- deps: S3-3, S3-4a
- do: a statement that reads what it changes works out all its new rows first (`docs/storage.md`, Reading). `INSERT`, `SELECT`, `UPDATE`, `DELETE`, `WHERE`, `ORDER BY`, `LIMIT`, `count`/`sum`/`min`/`max`/`avg`, and transaction commands. Enforce types, not null, primary key, unique and check.
- done when: a file of SQL gives the same output on Marrow and stock Postgres.

### S3-4d Rows that don't fit in memory
- status: done
- note: `app.db-temp`, `Stop.Temp`, `pkg/run/sorter.blood` and `spool.blood`. To hold rows, use `Spool` or `Sorter` with the statement's `Purse`, and close them on every path. `DISTINCT`, `GROUP BY` and joins can build on both.
- deps: S3-4
- do: sort, and collect rows for `INSERT .. SELECT` and key changes, in temporary files once a statement has used its share of memory. Helper threads write and read them, and they go away with the statement and after a crash. Count statement memory in the total budget too. Until then such a statement gets `53200`.
- done when: a sort ten times bigger than its memory gives the right order at a speed that's in `docs/speed.md`, and a full disk or a crash in the middle leaves no file behind.

### S3-4e `RETURNING`
- status: done
- note: works, also with `old` and `new`, and with values too long for memory. Seeds 6 and 7 (154,526 statements in 5,073 scripts) found nothing but the two allowed differences added to `scripts/sql_diff.py`.
- deps: S3-4
- do: `RETURNING` on `INSERT`, `UPDATE` and `DELETE`. It's in step 6 of the plan, but most ORMs use it for every insert, so do it before testers arrive.
- done when: `scripts/sql-diff.sh` has it in its random scripts and finds no difference.

### S3-5 Library and shell
- status: done
- note: `pkg/marrow` (`database.blood`, `connection.blood`), `apps/marrow` and `examples/notes`, explained in `docs/library.md`. The library starts no threads: a caller that must wait does the helpers' turns itself. The shell prints what `psql` prints (`scripts/shell-diff.sh`). Its thread test found that idle workers could hold every block of history and leave the others waiting for ever, so workers share blocks now (`History` lanes).
- deps: S3-4
- do: the embedded API (`marrow.open`, query, transaction) and the `marrow app.db` shell.
- done when: a short example program works on Windows and Linux.

### S3-6 Fast lookups
- status: done
- note: `run.Plans` keeps statements with their plans, and `Client.reuse` uses one if `Store.same_tables` says that no table changed since (`docs/queries.md`). The library keeps 16 for each connection. A lookup by key costs a quarter of the instructions it did. For S4-1: give each loop one `Plans`, and set its size by the memory budget.
- deps: S3-4
- do: keep plans, and go straight to the row for key lookups.
- done when: a repeated lookup skips parsing and planning, with instruction counts in `docs/speed.md`.

## Step 4: server

### S4-0 Event loops
- status: done
- note: `pkg/server`: `Loop`, `Posts`, and the trait `Engine` that a session layer implements. A step never blocks: it returns `Read`, `More`, `Park` or `Close`, and any thread can `Posts.wake` a parked one. Tested over Blood's simulated network with cut-up, delayed and broken connections, and with real threads. 100,000 idle connections took about 270 MB, without sessions (`docs/speed.md`).
- deps: S1-2
- do: sockets, buffers, limits and fairness on one loop per core, without knowing SQL.
- done when: random clients on a bad network get exactly their answers, and the memory per connection is measured.

### S4-0b Helper threads
- status: done
- note: `pkg/desk`. A session keeps an `Errand`: `resume`, then its step, and `stopped` if that stops. `is_safe` must say yes before anyone hears "committed". Commit, roll back and let go of snapshots through the desk, or whoever waits isn't told. Whoever runs it must call `Desk.tick` and `Snapshots.cut_off` about once a second, start all threads with `for_n_bounded`, and let each call `crew.Crew.gather` first. Tested with real threads, but not yet with `pkg/server`'s loops and sockets: that's S4-1, which must make `Posts` a `Bell`. Checkpoints still hold up requests for memory while they run, and everyone who waits for a row is told at once, though only one can have it.
- deps: S4-0, S2-8
- do: `pkg/desk`: threads that do what a `Stop` asks for (read pages and old versions, flush for many commits at once, write pages, clean, checkpoint, cut off snapshots) and wake whoever waits.
- done when: sessions on event loops run random transactions with memory for few pages, none ever blocks a loop, and none waits for ever.

### S4-1 Simple queries
- status: done
- note: `pkg/front`, explained in `docs/server.md`, on `pkg/session`, which the library uses too. Over 30,000 messages with random SQL gave the same as stock (`scripts/serve-diff.sh SEED COUNT`). The whole server is also tested on a simulated network, with clients that cancel, leave and send garbage. `Host.go_wrong` fails an open transaction for a mistake outside a statement.
- deps: S3-4, S4-0b
- do: `marrow serve app.db` on 127.0.0.1 only: startup, simple queries, errors, notices and cancel.
- done when: `psql` can create, fill and query a table, and fuzzed messages never trap.

### S4-1f Memory of computed values
- status: done
- deps: S4-3a, S3-4d
- do: count what expressions make against the memory limit before it's made. Today they aren't counted, so one query with 300 columns of `''::char(10485760)`, or of a 10 MB parameter joined with `||`, takes gigabytes and ends the whole server. Kept plans aren't counted either: 128 for each loop (`PLAN_SETS`), each with a text of up to 16 KB, its tree, and a plan that grows with the table's columns. Nor is what `catalog.Reader` holds while a statement runs, such as every table of a schema that's dropped. Also: a row of about 200 MB closes the connection without an error (40 MB is fine).
- done when: such queries get `53200` or `54000` and everybody else goes on, tested with small and big limits, and a row that's too big to send gets an error.
- note: a program asks for room before it makes anything of 512 bytes or more (`expr.Meter`, `run.Purse`), and too much fails that statement with `53200`. Rows that are handed on take their memory along. A new function needs a line in `calls.room`, a new type `heft`, `weight`, `text_room`, `width`, `longest_key` and `stored_room`, a new step `Step.weight`; whoever holds rows uses a `Purse` or `pay_rest`. Groups count theirs too. Not counted: values under 512 bytes in a row, answers of functions under 4 KB, 32 KB each for parsing and planning.
- note: a random test with more seeds found that small pieces weren't added up for each client, so a few greedy ones could leave nothing for the others. Now they are (`pkg/store/tab.blood`). Whoever keeps memory for a client on another thread, or hands it from one client to another, must say so with `off_tab` and `on_tab`; `Host.owed` shows in tests what was forgotten.

### S4-1k Smaller errors
- status: todo
- deps: S6-3, S6-4, S6-8
- do: every `?` keeps room on the stack for a whole `expr.Error`, about 150 bytes, and an unoptimised build keeps it for each branch, so deep expressions need far more stack than they should (`Folder.fold` and `Builder.emit` were split for that). Keep the detail, hint, context and what it's about in a list of none or one. Then look at the largest frames again: `objdump`, and the first subtraction from the stack pointer.
- done when: an `Error` takes 80 bytes or less, the same nested queries need at most half as much stack, and all tests pass.

### S4-1n Fair memory in the library
- status: todo
- deps: S4-1f
- do: the server counts what each client has (`Store.begin_turn`), but connections of the library (`pkg/marrow`) don't, so there one connection can still take nearly everything in small pieces. Give each a tab as well. They can be used from any thread, so they need a place of their own instead of a loop's.
- done when: a small query works beside greedy connections in one process, tested as in `pkg/store/tab_tests.blood`.

### S4-1p Statements pay before they start
- status: built (what's below under "not tested or measured" is left)
- deps: S0-I
- why: `memory_mb` and `--memory` count rows, values, sorts, locks and messages, but not what running a statement takes itself: its steps, its machines for expressions and its rows on the way. `docs/server.md` and `docs/library.md` say how far that goes, with the numbers from `apps/crowdbench`.
- how: a statement already pays for its plan just before it starts, and gives that back at its end, or its cursor's. `Plan.room` (`pkg/run/working.blood`) says how many bytes running the plan takes, by its steps and the types of its columns, and goes into the same payment. Without the memory it's `53200` at once. Nobody waits, so there's nothing to hold while waiting, no circle and no one passed over.
- why not the wait (2026-12-30): a first version, the branch `statement-room`, let go of its plan and snapshot, rested up to 65 times and began again. Some tests took minutes with it. The reason was a rule, not the rests: a waiting statement asked to leave a tenth of the memory free, and with an idle transaction that held 4,000 row locks a tenth never was. One round of 300 jobs took 30 to 74 seconds with that rule and 54 to 71 ms without it.
- to show, each with a test:
  - **What worked goes on working** in the same memory. If a statement is refused now that wasn't, a part set aside for running statements comes first.
  - **Never refused halfway:** `COMMIT`, `ROLLBACK`, `CLOSE`, a cursor's next `FETCH`, foreign keys and deferred checks at commit use what was paid before.
  - **What it costs:** an idle connection costs exactly what it did (100,000 of them is a goal), every way out gives everything back, a join or deep view pays by its scans, and the instructions of `select 1`, a lookup, a change and a join are measured before and after.
  - **After a refusal** the connection works.
- done when: those hold, `crowdbench 13`, `16`, `64` and `256` pass and run in `scripts/check.sh` (the process stays within the limit, and no connection takes more than it pays for, also with a query over 300 columns), and the docs say again that the limit is for everything. An early version took 70 KB for each connection with 256 MB and paid 46. Averaging another way is only right if you can say what those 24 KB are.
- built (2026-12-30): a statement pays for its plan and its room in one go, out of a 32nd of the limit that's set aside for that and comes out of the page cache, or out of ordinary memory. Batches between steps start at 4 KB, and a deferred check is paid when the row changes. `pkg/marrow/paying_tests.blood` has a test for each point above but the instructions, and `apps/sql_diff/room_tests.blood` limits what running 17 queries may cost. Tests that measure a query's memory leave that room out. On Windows all tests passed with main up to bd3111ec, and none was refused.
- not tested or measured, because all testing waits until the features are finished (the user's call, 2026-12-30):
  - **`crowdbench` hasn't run once with this,** so whether the process stays within the limit isn't known, nor whether as many connections get in as with 0.2.1. The docs still say to leave a quarter more. Its step in `scripts/check.sh` has never run. The 24 KB for each connection aren't explained.
  - **Instructions:** `select 1` takes 29,839 instead of 28,108, 6% more, measured once. Find out why. A lookup, a change, rows, an insert and a join weren't counted, and what an idle connection of the server costs wasn't measured.
  - **Linux and the Mac:** no tests at all with this. `membench` and `stack.py` neither.
  - **With TLS and keepalive** (7903a3e0) it's only been through `blood check`.
  - **The sizes of the page cache** in `docs/server.md` are worked out, not measured.
  - **Not counted, as far as reading the code shows:** the list of changed tables in `pkg/store/changing.blood` (up to 4,096 entries), and the key and index entry that a foreign key check holds while it goes from an index to the row (`Keep.follow` in `pkg/run/bonds.blood`, about 2 KB at most).

### S4-1q Memory of an event loop that isn't counted
- status: todo
- deps: S4-1p
- do: each loop of the server has a worker, a batch and lists that nobody pays for, about 590 KB by estimate, so 2.3 MB with four. Take it from the budget at the start and refuse to start without it. Also: `news` of a library connection (up to 64 KB) is uncounted for a moment, `ask` makes a new batch each time, and the weight of a plan is a little under what it takes.
- done when: `membench` with `--loops 16` stays within the limit.

### S4-1r Library connections that share what's idle
- status: todo
- deps: S4-1p
- do: each connection has a worker, a batch and a place for plans of its own, about 90 KB while it does nothing. Let a few be made and lent to whoever runs a statement, as the server's loops do. Plans of the same text could then be shared too.
- done when: an idle connection takes a few KB, a pool of 64 in 13 MB works, and a lookup takes no more instructions than now.

### S4-1t Sorts go to disk sooner when many connections are open
- status: todo
- deps: S4-1p
- why: a sort of 3,000 rows takes 774 KB while it fits in memory, and 199 KB once it has gone to disk. Sorts may use three quarters of what's free when the database opens, whoever comes first, and keep it until they're read to the end. About 11 get the big share at 64 MB, and then those who come later are refused. Up to 605aada8 about 8 did, because plans and row batches lay in those three quarters too. So a sort should look at how many connections are open, or give memory back when others need it.
- found (2026-12-30), perhaps the same cause, not proven: with 13 MB and seven busy library connections, one that connects late gets `53200` more often since 6f10a3b6, in 178 of 600 rounds on Linux, and in 96 of 600 on 605aada8. It gets in a moment later. It isn't the 784 bytes that a connection pays more, nor the second try for memory that 605aada8 had. Now and then the log showed up to 150 KB on nobody's account: find out whether that's only the moment between taking and noting it. Should `connect` wait a little before it gives up?
- done when: with 64 MB and 3,000 rows each, at least as many library connections get in with a half-read sort as before 6f10a3b6 (27, now 23), one sort alone is as fast as now, what connections keep only to be faster still isn't why anyone is refused, and the late connection is explained.

### S4-1s Freeing memory never needs memory
- status: todo
- deps: none
- do: after many rollbacks in a short time, `Db.connect` can be refused though a flush would free enough, because it can't write (it has no `std.sys.Fs`). Statements do flush first. Let connecting do so too, which changes its signature. And with nothing at all left for queries, one of nine `DELETE`s at the same moment got `53200` (2026-12-30, 13 MB), though what it deletes may free some: `Store.lock` asks for the table's lock with `.Ordinary`, and finding the rows takes a little too. Rollbacks and commits all work then.
- done when: a test that rolls back until memory is short can always connect, and one that deletes with nothing left for queries always can.

### S4-1l Memory limits without settings
- status: todo
- deps: S4-1f
- do: on Linux the memory limit holds only with two `MALLOC_` variables set (`docs/server.md`), because glibc keeps freed blocks for each thread; without them it went 65 MB over. Blood has no way to set that from a program: add it in our fork and offer it.
- done when: the container test passes without them.

### S4-1m `jsonb` that isn't rebuilt for every read
- status: todo
- deps: S4-1f
- do: `Value.from_stored` checks and rebuilds a whole `jsonb` each time a row is read. Check it once, when it's stored, or read from it in place.
- done when: `d ->> 'k'` on a 100 KB document costs in step with the part it reads.

### S4-1g Rows whose primary key changes while someone waits for them
- status: done
- deps: S4-1, S2-7
- do: an update that changes a primary key deletes the row under the old key and inserts it under the new one. In read committed, an `UPDATE` or `DELETE` that waited for that row found it gone and left it out, where Postgres follows it to its new key. The deleted row keeps the key it went to (R41, R42 in `docs/storage.md`), and the statement follows it.
- done when: scripts of several sessions that change keys give the same rows and errors as stock, in read committed and repeatable read, also with joins, swapped keys and crashes in between.
- note: found by the random comparison of joins on 2026-12-27. `FOR UPDATE` and `ON CONFLICT` need the same when they come.

### S4-3e `COPY` in the library
- status: done
- note: `pkg/marrow/moving.blood`: `copy_in`, `send`, `send_row`, `end_copy`, `copy_out`, `take_data`. The shell uses them, and prints what `psql` does.
- deps: S4-3b
- do: `COPY` for programs that embed Marrow (`marrow.Connection`), which now get `0A000`: give it rows or bytes in pieces, and take them in pieces.
- done when: the library loads and writes the same data as the server, with the same errors, and never holds all of it in memory.

### S4-1c `SET`, `SHOW` and `RESET`
- status: done
- note: `pkg/settings` has the table and what a session changed; `scripts/serve-diff.sh SEED COUNT settings` compares random scripts with stock. Passed the full set on all three machines. Not there: `SHOW ALL`, `options` at login.
- deps: S4-1
- do: one table of settings for the server, the library and the login, which now has its own short list (`pkg/front/login.blood`). `SET LOCAL`, rolling back, `options` at login, and telling clients of changes (`ParameterStatus`). Settings that drivers and tools send and that change nothing here are taken; others get `0A000`, never silence.
- done when: random scripts with settings give the same as stock, and the settings that psycopg, node-postgres, JDBC and `pg_dump` send are taken or refused on purpose.

### S4-1d Time limits
- status: done
- note: `Engine.next_due` and `overdue` in `pkg/server/loop.blood`, and one deadline per connection in `pkg/front/host.blood`. `scripts/serve-diff.sh 1 1 times` lets limits run out on stock and on Marrow. Where we differ on purpose is in `docs/server.md`. The library refuses to set limits, because nobody watches the clock there. New statements must call `Host.starts` before they run.
- deps: S4-1c
- do: `transaction_timeout` (10 minutes unless set, idle or busy, as `plan.md` promises), `statement_timeout`, `lock_timeout` and `idle_in_transaction_session_timeout`, with Postgres's errors. Until then only a read with one snapshot ends after 10 minutes, and an idle transaction with changes can hold rows and history for ever.
- done when: each limit ends exactly what it should, in the simulated network's tests with a test clock.

### S4-1e Gaps in tables and the server
- status: done
- note: `SIGTERM` and Ctrl-C stop the server in good order (`Loop.stop_on`, `Loop.wind_up`), except on Windows, where Blood's watcher has no file to wait for. Also done: table and column numbers in `RowDescription`, `54011` before anything is changed, `25P02` for portals of a failed transaction, and `VACUUM` beside a query that waits. Decided and written down: `fillfactor` does nothing, a constant that fails is told at `Parse`, and whoever loses a race for a name gets the same error as if they had come later.
- deps: S4-2
- do: what is left of `S3-3` and `S4-2` that is too small for a task of its own.
- done when: each is done with a test, or refused with a clear error and listed in `docs/server.md`.

### S4-2 Prepared queries and binary values
- status: done
- note: `pkg/front/prepared.blood` and `host.blood`, explained in `docs/server.md`. A seat keeps the text, types and columns of its statements, a chair its portals; plans are shared by all of a loop's connections. `scripts/drivers.sh` runs programs with psycopg 3.2.6 and node-postgres 8.23.1, `scripts/serve-diff.sh SEED COUNT pipelines` compares every message with stock. `Client.set_aside` and `take_up` let a half-read query wait while others run.
- deps: S4-1
- done when: psycopg and node-postgres pass a test program using parameters, transactions and every step 3 type.

### S3-4f Half-read queries that must be held
- status: done
- note: done with S4-2b, in another way: they aren't held at all, but go on with the old rows (`docs/cursors.md`). Only `SCROLL`, `WITH HOLD` and statements that can't stop halfway keep rows, in a `Rack` that goes on in the temporary file (`pkg/run/stand.blood`).
- deps: S3-4d
- do: when other work of the same connection has to wait for a query that's half read, its rows are kept in memory and fail with `53200` when there are many (`Host.keep_rows`, `docs/server.md`). Keep them in a `Spool`.
- done when: a huge query that's read in pieces between other statements arrives whole, within the memory limit.

### S4-2c Drivers of other languages
- status: doing
- deps: S4-2
- note: the user's wish (2026-12-27): test what people build with ourselves.
- do: small, ordinary programs with postgres.js (Node), pgx and `lib/pq` (Go), tokio-postgres and sqlx (Rust), Npgsql (C#) and PDO (PHP), each run against stock and Marrow in a container of its own, with pinned versions: every type we have, parameters as text and binary, prepared statements and pools, transactions and savepoints, errors by their SQLSTATE, cancelling, `COPY` where the driver has it. Fix in Marrow what differs.
- done when: `scripts/compat.sh` runs them all and finds the same answers, apart from what's listed in `docs/compat.md` with the task that brings it.

### S4-2d ORMs and frameworks
- status: doing
- deps: S4-2c
- note: the user's wish (2026-12-27): Drizzle, Prisma, Kysely, Laravel, and what Go, Rust and C# programmers use. Someone offered to test Drizzle (issue 1); the user would rather we do it ourselves.
- do: the same small app (users, posts, tags, comments) in Drizzle, Prisma, Kysely, Laravel's Eloquent, GORM, Diesel and Entity Framework Core, with Dapper beside it, made the way each one's own guide says: its migrations, inserts that return ids, related rows, paging, search, totals by group, upserts, transactions. A step that fails doesn't stop the others. `docs/compat.md` says which steps work in each, and for the others the SQL that was sent and the task that brings it.
- then: put the tasks under "What comes first" in the order in which they let the most steps work.
- done when: every step of every app gives the same as with stock. Until then this stays `doing` and is run again after each task that it waits for.

### S4-2f Rails and Django
- status: todo
- deps: S4-2d
- why: **no Rails program could even connect with 0.2.0.** Rails 8.1 sends `SET intervalstyle = iso_8601` on every connection, which is `0A000`, and then `SHOW max_identifier_length`, which we don't know. Found on 2026-12-30, while trying its test run.
- landed 2026-12-30: `IntervalStyle` with all four styles and `max_identifier_length`. Rails 8.1 and Django 6.1 connect and do what `scripts/first.sh` tries.
- do: both as setups of `compat/`, with the same steps as the others and their own migrations. A `schema.rb` that was made with Postgres has `enable_extension "pg_catalog.plpgsql"`, which is right to answer once S6-14d is done.
- done when: `scripts/compat.sh rails django` gives the same as stock, apart from what's in `docs/compat.md` with the task that brings it.

### S4-2g The quick look: which libraries can start at all
- status: done
- deps: S4-2d
- why: a library that sends something on every connection which we refuse can do nothing at all. Rails was one, and nobody had noticed.
- do: `scripts/first.sh` with a small program for each library in `compat/first`: connect the way it does by itself, make a table, put a row in, read it, list the tables. It runs before each release beside `compat.sh`. The table is in `docs/compat.md`.
- note: found with 0.2.0 on 2026-12-30, by how many people it stops: Hibernate, and so Spring Boot with JPA, and Liquibase couldn't start (`pg_get_keywords()`); SQLAlchemy with asyncpg couldn't connect (`client_encoding = 'utf-8'`); pgAdmin couldn't (`pg_show_all_settings()` and `pg_stat_gssapi`); JDBC couldn't list primary keys; SQLAlchemy and MikroORM couldn't compare tables; DBeaver couldn't open a table's tree; Sequelize's `sync({ alter: true })` failed.
- landed: `scripts/first.sh` with 24 libraries and tools. All start now but pgAdmin, which wants `pg_stat_gssapi` (S6-14e). `SHOW ALL`, `pg_settings`, `pg_cast`, `tableoid` and `pg_get_function_arguments` came with it. DO (S6-14d) must also bring `plpgsql` in `pg_language` and `pg_extension` and `CREATE EXTENSION IF NOT EXISTS "plpgsql"`: Rails' `schema.rb`, DBeaver and pgAdmin look for it.
- done when: each program that only waits for S6-14d or S6-14e says so in `docs/compat.md`, and the others give the same as stock.

### S4-2b `PREPARE`, `DECLARE` and `DISCARD`
- status: done
- note: `docs/prepared.md` and `docs/cursors.md`; `pkg/run/prepared.blood` and `cursors.blood`. `run.Client` keeps prepared statements, cursors and portals for the library and the server, so `Host` doesn't any more. An open query doesn't see later changes of its own transaction (`Run.pin`), so nothing is read ahead of them. `KIND=prepared` and `KIND=cursors scripts/sql-diff.sh` compare them, and `scripts/serve-diff.sh` mixes them with the protocol's.
- deps: S4-2, S3-4d
- do: `PREPARE` and `EXECUTE` as SQL on what `Parse` made, `DECLARE`, `FETCH`, `MOVE` and `CLOSE` on portals (psycopg's named cursors, `pg_dump`), and `DISCARD ALL`, which pools send. Rows that a half-read query must hold go to the temporary file.
- done when: psycopg's named cursors and random scripts with these statements give the same as stock.

### S4-2e `WHERE CURRENT OF`
- status: todo
- deps: S4-2b
- do: `UPDATE` and `DELETE .. WHERE CURRENT OF` a cursor, for simple queries on one table. The cursor must know which row it's at, and the row must still be the one that it showed, or nothing is changed. It's `0A000` until then. Few programs use it: PL/pgSQL does most.
- done when: random scripts give the same as stock.

### S4-3a `char(n)`
- status: done
- note: `Value.Bpchar` holds the padded text and compares without the spaces at the end. Memory that such values take isn't counted yet: S4-1f.
- deps: S3-4
- do: the type `bpchar`, which `pgbench` uses for its fillers: padding, comparing and measuring without the spaces at the end, casts, text and binary, `char` without a length as `char(1)`.
- done when: `scripts/types-diff.sh`, `scripts/expr-diff.sh` and `scripts/sql-diff.sh` have it in their random values and find no difference.

### S4-3b `COPY`
- status: done
- note: `pkg/copy` reads and writes the formats; a `COPY .. FROM` is an `INSERT` whose rows come from its `Intake`. `scripts/serve-diff.sh SEED COUNT copies` compares with stock. Not in the library yet: S4-3e.
- deps: S4-2
- do: `COPY` of a table, some columns or a query, from and to the client, as text, CSV and binary, with Postgres's options. Files and programs on the server are refused. A long one takes turns with others and holds little memory.
- done when: random tables and options give the same bytes, rows, errors and `CONTEXT` as stock, and damaged input never traps.

### S4-3f The types of system tables
- status: done
- deps: S4-2
- do: `oid`, `name`, `"char"`, `real` and `xid`: text, binary and stored forms, keys, casts, operators and totals, as in stock.
- done when: `types-diff.sh`, `expr-diff.sh` and `sql-diff.sh` find no difference with them among the types.

### S0-M Random tests that spend their time beside the query
- status: todo (after 0.2.0)
- deps: S6-3i
- do: make the helper work in `apps/sql_diff` cheaper. `Crowd.shake` does some of what helper threads do after every stop, and with 0 bytes of memory for sorts there's a stop for each block of the temporary file. In a profile of one slow query of seed 750002, 87% of the time went there and 11% to the query. `History.spill` alone took about half: it locks every slot, also when there's hardly anything to spill.
- done when: seed 750020 of `long values that steps hand on are the ones that short ones would be` takes less than 100 s on a quiet machine, and the helper work still comes after stops of every kind, at odd moments. A test shows that, or fewer stops with helper work would only look faster.
- to know: until then run random seeds of `apps/sql_diff` with `BLOOD_TEST_TIMEOUT_MS=400000`, as `scripts/check.sh` does with `--timeout 400`. With the usual 30 s some run out of time.
- note: measured 2026-12-29 in the Linux box with nothing of ours beside it, about 20 s of building included: 750020 254 s, 750002 71 s, seed 1 23 s.

### S0-C Build with our own fixes to Blood
- status: done
- deps: none
- note: the user would rather fix Blood than work around it (2026-12-27).
- do: a branch of the user's fork that is the release we're pinned to plus our fixes, one commit each, and a script that builds and installs it beside the release on Windows, in the Docker image and on the Mac. Moving to a new release puts the fixes on top of it and drops the ones it has.
- done when: the full set passes on all three with a Blood we built, and `README.md` says how others get it.
- note: `scripts/blood.pin` names a commit of the fork's branch `marrow`, and `scripts/blood.sh` prints the folder of that Blood, after building it with the release the first time (1 to 2 minutes on the Mac, about 13 on this PC and in Docker). `check.sh`, `mac.sh` and the Linux box (`scripts/box.sh`) use it. In it so far: #9609 (a `const` array copied whole by the tests' native code; their own fix is in PR #10463) and #8553.

### S0-G Blood refuses a step that calls back into `Work.step`
- status: done
- deps: none
- note: a recursion that changes more than 256 places has them cut short, and Blood then took a value that owns all it holds for something borrowed. Fixed in our fork with a test (`own-truncated-owned-writes`), and told on anomalyco/blood#8553, where someone else had met it. Groups fetch their own rows again, as first written.

### S0-J Reading through what a call returned copies nothing
- status: todo
- note: not in 0.2.0, so that S0-K measures without it and the difference shows. The branch passes all of Blood's plan tests, and its own fail with the old rule. Still to run: the rest of the ownership set, and the new compiler building itself.
- deps: S0-C
- do: in Blood, `rows(x)[i] == "y"`, `rows(x)[i].name.len()` and `whole(r).name.len()` each copied the whole text, and `.clone()` of one copied it twice, on 0.0.26 too. Our branch `lend-through-calls` lends them instead. Left: a list inside what the call returned (`whole(r).cells[0].len()`), where nothing proves yet that the list stays as it is between fetching the element and its use.
- done when: none of these copies, reads that need their copy still have it, both are tested in Blood's suite, there's an issue with the diff, the fix is on the fork's `marrow` branch, and Marrow's queries are measured before and after.

### S0-N Put the next stage back as it was first written
- status: done
- note: a workaround got into 51c87d65 (2026-12-29): `next_stage` in `pkg/run/windowing.blood` was split because Blood refused to pass a `Vec` field of a `mut` slice's element as a read slice (anomalyco/blood#12390). It's out again, before 0.2.0 and not after it, because the pin had to move anyway: Blood also refused an atomic operation through a `view` in a field (anomalyco/blood#12826), which the library's memory needs. The pin is now 485978283, f3bb183c5907 and those two fixes.
- landed (2026-12-30): 0.2.0 was released with the new pin; what of Marrow's tests ran on it is under S0-I. Blood's own tests were stopped before the end, because the pin moves on to Blood's `dev` (S0-O).
- ran: all 1,462 of Blood's test files on Linux with the new pin (23,041 of 23,701 tests passed), and 280 on Windows. On the Mac 17 tests failed, against 16 with the old pin. Where both were compared, nothing failed only with the new one but a stale test.
- didn't run: about 645 of the 660 failures on Linux came from the container (no Clang 23, a limit of 30 seconds, running as root). It was mended, but the 149 files were stopped after 60 with the old pin, before the new one had its turn. On Windows 1,182 files.
- done when: the full set passes with the new pin, and Blood's own tests fail nowhere where they didn't with the old one.

### S0-O Follow Blood's `dev`
- status: done
- deps: S0-I, S0-N
- do: as `plan.md` says, "After 0.2.0 we follow Blood's `dev` branch". A commit whose tests passed, our fixes on it, those that upstream has by now dropped, and Blood's old tests that our fixes made wrong corrected. Then the pin, the docs and `AGENTS.md`'s "Upgrading".
- landed (2026-12-30): Marrow is built with Blood's `dev` at a84a30506 and our fixes that it lacks, the fork's `marrow` branch at 79c247fe5. The released 0.0.28 builds it, so that one has to be installed. Blood's tests that our fixes reach pass on Linux (293 files), after three faults of ours were fixed that only showed there. Marrow's 1,460 tests pass on Windows, Linux (both builds) and the Mac, and none needs the interpreter by itself any more. ARM Linux wasn't tested.
- must know: a package has to declare every package it uses itself, also one that comes in through another. The second pin (360ab5062, 2026-12-30) has keepalive for S4-1o (anomalyco/blood#1274), a pattern that lends a `Mutex` or an `Atomic` where it lies (anomalyco/blood#4407) and a fix in `pkg/tls` (anomalyco/blood#13240). Marrow's tests pass with it on Windows, Linux and the Mac, but for expectations in `apps/sql_diff` that were out of date and have been corrected since.
- measured (2026-12-30, Callgrind on Linux, the same Marrow with the old and the new Blood, two runs each, in instructions for each statement):

  | | old | new | |
  |---|---|---|---|
  | `select 1` | 28,300 | 27,600 | 3% less |
  | lookup by key | 41,600 | 40,100 | 3% less |
  | update by key | 119,100 | 114,100 | 4% less |
  | the program | 13.18 MB | 11.77 MB | 11% smaller |

  Instructions only: how long they take wasn't measured.
- done when: Blood's tests for what our fixes touch fail nowhere where plain `dev` passes, Marrow's own tests pass on Windows and Linux, and the instructions for a lookup, an update and `select 1` and the program's size are compared.

### S0-P Say `pub` where we mean it
- status: todo
- deps: S0-O
- do: Blood plans that a name without `pub` can only be seen in its own package, and a field without it only in its own namespace. They have been marking their own code for weeks (`skills/blood/references/language.md`). Mark ours before it comes: `pub` on what another package uses, `priv` on what only its file uses, as today.
- done when: nothing that another package uses lacks `pub`, and a check that finds such a name is part of `scripts/check.sh`.

### S0-B Fix what we worked around in Blood
- status: todo
- deps: S0-C
- note: how is in `AGENTS.md` under "Bugs in Blood". Every workaround we have goes, on the user's order (2026-12-27).
- do: go through "Things that already bit us" and pick out what is a bug and not a design. First candidates: whole `f32`s from 2^24 up print more digits than needed, `blood check` accepts code that `blood test` refuses with `BorrowedDef`, an interpolated string inside `fail ..` is refused as `BorrowedReturn`, and indexing a big `const` array copies all of it. Known already: `s.clone()` of a `str` parameter counts as borrowed when the caller passes a view (anomalyco/blood#1610 and #9347, said to be fixed on their `dev`); when a release has it, `calls.owned` can go. `BorrowedReturn` in `fail ..` is their #518, with a fix waiting in #724; for `BorrowedDef` see #1342, #787 and #3566. The digits of `f32` are fixed.
- done when: each one has a small program that shows it on the newest release, and is either fixed and reported with the diff, with our workaround taken out, or struck off with the reason.

### S4-3h Ordinary functions
- status: done
- deps: S4-3f
- note: there was no task for these. Arrays, JSON, dates and system tables all need the way to call them.
- do: one way to call a built-in function: any number of arguments, `VARIADIC`, defaults, strict ones, and whether an answer may be worked out while planning. All of stock's `pg_proc` is in the catalog, with the name of each one's source, so that choosing one and its mistakes are as in stock also for those we lack, and aliases and operators share one implementation. Each function says how much memory it needs before it runs (S4-1f). Then the functions on text (`length`, `lower`, `substring`, `position`, `replace`, `split_part`, `lpad`, `trim`, `format`, ..), numbers (`abs`, `round`, `trunc`, `power`, `sqrt`, `mod`, `random`, ..), `md5`, `version`, `current_schema` and such, and the operators that are still missing (`^`, `@`, `&`, `|`, `<<`, ..). `pg_typeof` waits for `regtype` (S4-3c).
- done when: `scripts/expr-diff.sh` makes random calls of every function we have and finds no difference, and each function we lack still says so with `0A000`.
- note: about 215 sources work (`pkg/calls`: `named`, `call`, `room`). `scripts/expr-diff.sh SEED COUNT functions` calls them all; the last 200,000 calls showed no difference, but for last digits of what isn't exact. `VARIADIC` waits for S4-3g, `version`, `current_schema` and such for S4-3c, functions on dates for S6-10. `calls.room` says how much memory an answer can take: S4-1f's `need_of` must use it, and `Value.text_room` for casts of numbers to text, because `1e131000` is short as a number and long as text.

### S4-3i Regular expressions
- status: doing
- deps: S4-3h
- landed 2026-12-28: everything under "do", and `regexp_matches` and `regexp_split_to_table`. Memory is asked for first, and a slow pattern stops in between and can be cancelled. How it works: `docs/regex.md`. `KIND=regex scripts/sql-diff.sh SEED COUNT` asks random ones in SQL.
- left: long fuzzing, the Mac and ARM. An index for `~ '^abc'` and `LIKE 'abc%'` is S6-4c.
- to know: `calls.Searcher` works all of them out, in steps. A function that searches has a `.Regex` in `calls.SOURCES`, with a twin whose name ends in `/C`. `expr.Input.Turn` means that others should have a turn: whoever runs a program stops with `store.Stop.Again`, keeps the machine and calls `run` again. `Purse.once` and `Purse.again` do that.
- do: an engine of our own in `pkg/are` with Postgres's rules (its manual, 9.7.3): advanced, extended and basic ones, longest and shortest matches as it decides them, back references, lookaround, classes, embedded options, and its error messages. Blood's `pkg/regex` chooses matches differently, so it can only be read for ideas. Time and memory are limited for hostile patterns, and a statement can be cancelled while one runs. Then `~`, `~*`, `!~`, `SIMILAR TO`, `substring .. from`, and the `regexp_` functions.
- done when: random patterns and texts match stock, stock's own regression patterns pass, and the parser and the matcher have fuzz tests.

### S4-3j Formatting numbers and dates
- status: doing
- landed 2026-12-28: all four, with every pattern of the manual. How it works: `docs/queries.md`. `scripts/expr-diff.sh SEED COUNT patterns` compares random patterns, values and texts with stock, and every unit of `extract`, `date_part` and `date_trunc`, which only lacked `timetz` (S6-10f). That found a wrong answer, now fixed: `extract(ms from time '00:00:10')` was `1.000`.
- to know: `types.Pattern` gives the pieces of a pattern one by one and keeps none. `types.pattern_room` says how much memory an answer takes. `.Pattern` in `types.Error` has a detail and a hint.
- left: the full set, before it's `done`.
- deps: S4-3h
- do: `to_char`, `to_number`, `to_timestamp` and `to_date` with every pattern in the manual (9.8). `extract`, `date_part` and `date_trunc` come here too.
- done when: random patterns and values match stock, and the pattern reader has a fuzz test.

### S6-10a Time zones by name
- status: done
- deps: S4-3h
- note: `pkg/types/zone_table.blood` reads `zone_data.blood` (148 KB for 598 names, version 2026f), which `scripts/zone-tables.sh` renews from the Linux box. `scripts/types-diff.sh SEED COUNT zones` asks stock about times around the changes of every zone. Names such as `US/Eastern`, which Debian's Postgres lacks, work too.
- note: found when looking for quiet simplifications (2026-12-27): `America/New_York` is refused with `0A000`, though it's what most programs set. Only UTC, fixed offsets and POSIX rules work.
- do: the IANA time zone database (public domain) built in, small enough for a phone or a browser, with a script that renews it. `SET TimeZone`, `AT TIME ZONE`, zones and old abbreviations in literals, and years before and after the tables. No reading of the system's own files, so that the answer never depends on the computer. A column default or check that was written with a zone keeps meaning what it did when the tables are renewed, or says in the docs why it can't.
- done when: random times in every zone, around every change of its offset, are the same as in stock with the same version of the tables.

### S4-3g Arrays
- status: done
- deps: S4-3h
- note: planned layout: a value holds its stored bytes (dimensions, which are null, then the elements), so reading one from a row is a copy, and an element is found without reading the others. Stock's answers to 240 questions were collected first; the rules that surprise most are in the comparisons.
- do: arrays of every type we have, several dimensions, subscripts and slices, `ANY` and `ALL`, `array_agg`, `unnest` and the usual functions; also `int2vector` and `oidvector`.
- done when: the same comparisons cover them, and their readers have fuzz tests.
- note: `scripts/expr-diff.sh SEED COUNT arrays` asks random questions, `sql-diff.sh` has tables with arrays. `array_agg` is left to S6-2, `unnest` and `VARIADIC` to S6-3b, looking up `= ANY` in an index to S3-6c.

### S3-6c Several keys at once
- status: done
- landed 2026-12-28 with S6-4b: also for `IN (SELECT ..)` and arrays from a query. "Choosing an index" in `docs/queries.md` has how. The test that counts pages: "looking a user's few posts up" in `apps/sql_diff/index_tests.blood`.
- deps: S4-3g, S6-4
- do: `id IN (1, 2, 3)`, `id = ANY ($1)` and `id = 1 OR id = 2` look each key up instead of reading the table, in the order of the key and each once, also for the first columns of a longer key and in `UPDATE` and `DELETE`. ORMs load related rows this way.
- done when: `sql-diff.sh` finds the same rows and errors as before, and a test counts the pages read.

### S6-8c Text in the order of a language
- status: done
- deps: S4-3h
- note: the user's call (2026-12-27): sorting by bytes is a bad default, because it puts `Äpfel` after `Zebra`, and an app can't sort for itself without fetching all the rows. The next helper that's free does this. Columns already keep the name of their collation, and names of other orders are refused. Blood has no tables for this.
- do: Unicode's root order as the default of every new database, built in, with the version of its tables kept in the file, so that no update of a system or of Marrow changes an index without anyone knowing. Databases made before keep sorting by bytes. Then the languages that differ from it (`de-x-icu`, `sv-x-icu` and so on), a default for a whole database that's chosen when it's made, and `COLLATE` in queries, columns and indexes, `"C"` among them. `name` columns stay with `"C"`. Two texts are equal only if their bytes are.
- also: orders that ignore case, or case and accents, with `CREATE COLLATION .. (provider = icu, deterministic = false)`, so that a unique e-mail address or a search for `jose` works as people expect. Numbers inside text by their value (`kn`), so that `file2` comes before `file10`.
- fast: `ORDER BY name LIMIT 20` reads 20 entries of an index and sorts nothing. Text that's only ASCII takes a short way. Text that's only looked up by equality needn't be read back from a key.
- done when: Unicode's own conformance tests pass, random texts in many scripts sort as in stock with ICU apart from differences between Unicode versions, keys sort as comparing does, and a test counts the pages that a sorted page of rows reads. The docs say how much bigger and slower such an index is.

### S6-8d The rest of collations
- status: todo
- deps: S6-8c, S6-4
- do: `CREATE COLLATION` and `DROP COLLATION`, `COLLATE` in `CREATE INDEX`, `pg_collation_for`, `pg_unicode_fast`.
- done when: random texts and rules give the same as stock with ICU, apart from differences between Unicode versions.

### S4-3c The first system tables
- status: done
- landed 2026-12-28: 43 tables of `pg_catalog`, made as they're read (`docs/system-tables.md`). `scripts/sql-diff.sh` with `KIND=system` asks stock the same. 53 of the 129 questions that the tools of `compat/` ask have an answer now; the views and `information_schema` (S6-14) are most of the rest.
- deps: S4-3g, S3-4d
- do: a way to read tables that are made up as they're read from our own catalog, and never stored (`plan.md`), with `pg_class`, `pg_namespace`, `pg_attribute`, `pg_type`, `pg_index` and `pg_constraint` on it, and `regclass`. `pgbench -i` asks `pg_class` for the `relkind` of each table it fills and stops if it gets no answer. Joins come with S6.
- done when: queries of one of them give the same as stock for the same tables, apart from numbers that differ by nature.

### S4-3c4 What tools ask at every start is quick
- status: todo
- deps: S4-3c
- do: `information_schema.columns` takes about 33 ms with 40 tables and 40 views (21 before it asked who may see what), because it goes through every column of the system tables even if the query wants one schema, and asks for rights row by row. `column_privileges` allocates 48 MB for everything. ORMs ask both at every start. Look up the schema or table first, and work out a table's rights once.
- done when: both are measured beside stock, `columns` of one schema doesn't read the others, and `KIND=system` still gives the same as stock for every kind of user.

### S4-3c5 A table that's named often is held once while a statement is planned
- status: todo
- deps: S4-3c4
- do: planning may take 1 MB when others hold everything, and `information_schema.columns` with four more of its views joined to it (`key_column_usage`, `table_constraints`, `referential_constraints`, `constraint_column_usage`) counts 920 KB before the binder has even begun: 600 KB for system tables, 256 KB for the five views' queries, 64 KB for their columns. The five name system tables 33 times, 10 different ones, and each mention has a table of its own, counted four times (`Sources.to_plan`): 6 times `pg_constraint` at 7 KB, 5 times `pg_class` at 8.5 KB, 12 times `pg_namespace` at 1.3 KB. Hold each once and let the mentions share it. So it's refused with `53200` on a full server with 64 MB or 256 MB, though it works on an idle one with 16 MB.
- measured 2026-12-29: `select count(*) from information_schema.columns` takes 512 KB at its peak: 138 KB for the tables and the view's query, 61 KB for its plan and 312 KB while it runs. Joining `pg_attribute` to `pg_class` takes 170 KB of that last kind and reading either alone almost none, so look at what a join asks for before it has rows. Which part of a join that is hasn't been traced.
- done when: that query works with 1 MB for planning, and a test asks it with nothing left for big statements. What a join of two small tables takes is explained, and less if it isn't needed.

### S4-3c1 Definitions as text, as tools read them
- status: done
- deps: S3-4d
- do: defaults, checks, generated columns, constraints and indexes as the text that `pg_get_expr`, `pg_get_constraintdef` and `pg_get_indexdef` show, because tools compare it with their own schema.
- done when: random tables have the same text as stock, and it's in the full set.
- note: all of it is written and the same as stock (`scripts/spell-diff.sh`); only the full set hasn't run yet. `Table.default_text`, `condition_text`, `rule_text`, `rule_index_text`, `index_text`, `key_text` and `index_condition_text` (`pkg/catalog/spelled.blood`) are what the SQL functions call. `expr.Spelling` has the reader's zone, the schemas they needn't name, the sequences' names as SQL writes them, and the budget. A default that's only null has no text, and stock has no row in `pg_attrdef` for it.
- note: for S6-7, `rule_text` gets one more case.
- note: the text comes from the checked tree and from notes that the binder keeps only after `keep_spelling` (`pkg/expr/spelled.blood`). A new kind of node for an operator needs its name in `operator_name`, and a new kind of expression a case in `Tree.pieces`: without one it's `0A000`, never a wrong text. Then add it to `CHECKS` in `scripts/spell_diff.py`.

### S4-3d `ALTER TABLE .. ADD PRIMARY KEY`
- status: doing
- note: adding, dropping and changing a key works, also with `USING INDEX` and together with other changes (`docs/altering.md`). `Change.alter_table` gives the table new trees when its key differs, and `pkg/run/remake.blood` sorts. The full set has to run.
- deps: S3-4d, S4-2
- do: rows are kept in the order of the key, so this makes the table again with an external sort, checks for `null` and doubles, and switches over in the transaction.
- done when: it's in the catalog's random stories with crashes and faults, and in `scripts/ddl-diff.sh`.

### S4-3 `pgbench`
- status: todo
- note: `VACUUM` and `ANALYZE` are there (`pkg/run/tidy.blood`).
- deps: S4-3a, S4-3b, S4-3c, S4-3d
- do: `VACUUM` and `ANALYZE` of tables, checked like Postgres does but with nothing to do, because old rows are cleaned all the time and there are no statistics; `VACUUM FULL` is refused.
- done when: `pgbench -i` and its built-in tests run unchanged, in all three query modes.

### S4-4 Behave when things run low
- status: todo
- deps: S4-1, S2-8b
- do: the 80/85/90/95% steps in `plan.md`, spare admin connections and the `marrow_health` table.
- done when: floods of connections, tiny memory and a full disk give the right errors, and it recovers by itself.

### S4-5 Prove ACID on the real server
- status: todo
- deps: S4-3
- do: kill the server at random during heavy concurrent writes, over and over, and check every confirmed commit and the isolation rules.
- done when: a one-hour run on Linux finds nothing.

### S4-6 Compare answers with Postgres
- status: todo
- deps: S4-3
- do: run Ferrogres's `qfuzz` with stock Postgres as A and Marrow as B, limited to SQL we support.
- done when: a long run shows no wrong answers. Every mismatch found becomes a test.

## Step 6: wider SQL

Before step 5, because everything should work before we test connections and speed (the user's call, 2026-12-27). Each task updates `docs/queries.md` and the README's list.

### S6-1 Joins
- status: done
- deps: S3-4d
- do: Several tables in `FROM`, `JOIN` of every kind with `ON`, `USING` and `NATURAL`, `UPDATE .. FROM` and `DELETE .. USING`. Lookups by key where there is one, otherwise a hash or merge join that goes to disk past its memory. `Rows` keep their place when a statement stops, as `docs/queries.md` demands.
- done when: Random queries give the same rows and errors as stock Postgres 19 (`sql-diff.sh`), joins of up to 5 tables run within the memory budget with inputs that don't fit in it, and nobody starts over after a stop.

### S6-2 Grouping
- status: done
- deps: S6-1
- do: `GROUP BY`, `HAVING`, `DISTINCT`, aggregates with `DISTINCT`, `FILTER` and `ORDER BY`, `ROLLUP`, `CUBE` and `GROUPING SETS`.
- done when: Random queries give the same rows and errors as stock Postgres 19 (`sql-diff.sh`), also with more groups than fit in memory.
- how: the rows go through `Sorter` by the grouping columns, which already goes to disk past its share of memory, and the reader sums up one group at a time as they come out. If a key gives that order, nothing is sorted. `DISTINCT` is the same without totals. Groups in memory by hash come after that, where measuring shows that they're faster.
- order of work: 1. `GROUP BY` with columns, positions, output names and expressions, `HAVING`, and columns that a grouped primary key settles. 2. `SELECT DISTINCT` and `DISTINCT ON`. 3. `DISTINCT` and `ORDER BY` inside aggregates, `array_agg` and `string_agg`. 4. `ROLLUP`, `CUBE`, `GROUPING SETS`. Each with random comparisons.
- note: 1 to 4 are done (2026-12-28): also `json_agg`, `jsonb_agg` and those that make objects, with `_strict`. Then `bool_and`, `bool_or`, `every`, `bit_and`, `bit_or`, `bit_xor`, `any_value`, the variances and deviations, and those over pairs (`corr`, `regr_slope` ..). `_unique` is `0A000`. `KIND=aggregates scripts/sql-diff.sh SEED COUNT` compares random ones (`scripts/aggregate_scripts.py`). Not run on Linux or the Mac as a full set. Left, all `0A000`: `_unique`, aggregates and `GROUPING` of the query around (`(SELECT grouping(a))`), aggregates in the `ORDER BY` of `VALUES`, and `ORDER BY .. USING`. Sets that are the start of one another, as in `ROLLUP`, could share one sort: that's for when speed is measured.
- note: `FEW_TAPES` in `pkg/run/sorter.blood` keeps 17 KB for tapes, so a share below about 5 blocks makes a tape of each row. Real blocks are 8 KB or more, so it only shows in tests. Lowering it makes merging many tapes much slower.

### S6-3 Subqueries and set operations
- status: done
- deps: S6-1
- do: Subqueries in expressions and in `FROM`, correlated ones too, `EXISTS`, `IN`, `ANY`, `ALL`, `LATERAL`, `UNION`, `INTERSECT`, `EXCEPT` and `VALUES` anywhere in a query.
- done when: Random queries give the same rows and errors as stock Postgres 19 (`sql-diff.sh`), with several levels of nesting.
- landed 2026-12-28: all of it, also in what `INSERT` reads. A program that needs an answer stops its row, the query runs, and the row goes on (`pkg/run/asking.blood`). The same answer isn't worked out twice for the same values, so once there are functions such as `random()` and `nextval`, a query with one mustn't be remembered. How it works: `docs/queries.md`, "Queries in queries". Subqueries in `UPDATE`, `DELETE` and `RETURNING` are S6-3d. Not run on ARM Linux yet.

### S6-3c `WITH`
- status: done
- landed 2026-12-28: `WITH` and `WITH RECURSIVE` in queries and in front of `INSERT`. How it works: `docs/queries.md`, "Queries in queries". In front of `UPDATE` and `DELETE` it came to S6-3d, the rest to S6-3f. `scripts/with_scripts.py` makes the random ones.
- deps: S6-3
- do: `WITH` in queries and in front of `INSERT`, `UPDATE` and `DELETE`, also `RECURSIVE`. Each is worked out once and only as far as it's read, so that a `LIMIT` ends an endless one. What's read once, right there, runs like a query in `FROM`. Those that change rows come with S6-3d. Then `SEARCH` and `CYCLE`.
- done when: random ones, nested, read several times and recursive, give the same rows as stock, also with little memory and in the temporary file.

### S6-3f The rest of `WITH`
- status: todo
- deps: S6-3c
- do: 1. `WITH RECURSIVE` with `UNION` puts the hashes of the rows it has seen in the temporary file when they don't fit in memory (`Seen` in `pkg/run/recur.blood`), so that a graph with a hundred million nodes can be walked. 2. A query that's read once is put in place wherever that is, not only in the `FROM` beside its `WITH`: less to copy, and columns that nobody reads aren't worked out. 3. `SEARCH` and `CYCLE`, which need rows as values. 4. Finding what a name in a `WITH` means looks at all queries of the statement (`Ast.with_named`): 1,000 of them take 0.3 seconds.
- done when: walking such a graph with 64 MB gives what a walk in a program does, and random ones give the same as stock.

### S6-3d Queries in statements that change rows
- status: done
- landed 2026-12-28, part 1: queries anywhere in `UPDATE`, `DELETE`, `ON CONFLICT DO UPDATE` and `RETURNING`, and `SET (a, b) = (SELECT ..)`. Such a statement has a step of its own, and its queries hide what it did in it (`Sight.before`). `scripts/change_scripts.py` makes the random ones. Part 2, the same day: `WITH` in front of `UPDATE` and `DELETE`. Part 3, the same day: statements inside `WITH` that change rows, also several, and parts that nobody reads. They run on the shelves of `WITH`, each to its end (`pkg/run/parts.blood`), and `Store.last_change` tells whether another part had a row first. How it works: `docs/queries.md`, "Changing rows".
- deps: S6-3c
- do: Subqueries in `UPDATE`, `DELETE` and `RETURNING`, `WITH` in front of `UPDATE` and `DELETE`, and `WITH x AS (DELETE .. RETURNING ..)`. All parts of a statement see the rows as they were before it, so the storage must tell a statement's own changes apart.
- done when: random ones give the same rows as stock, with several clients at once and after a conflict too.

### S6-3e Fast subqueries
- status: doing
- deps: S6-3
- do: `IN`, `EXISTS` and `NOT IN` as joins when nothing is found by key: today each row reads the whole table. Conditions go into queries in `FROM` that lock rows: Postgres then locks only the rows that meet them (the table of differences in `docs/queries.md` has it). Into others they go since S6-4b. An outer join becomes a plain one if an `EXISTS` in the `WHERE` drops the rows with nulls: then `FOR UPDATE` works on it too. Rows with big values are copied less on their way through `LATERAL` and queries in `FROM`. `(a, b) IN (SELECT ..)` compares each row with every row of the query (`Kind.Each` with `others`), even if the query needs nothing from outside: 10,000 with 10,000 are 100 million comparisons. Then aggregates of the query around.
- landed: `EXISTS`, `IN`, `NOT IN` and the like in a `WHERE`, also of `UPDATE` and `DELETE`, are joins of their own kind (`pkg/expr/semi.blood`, `pkg/run/semi.blood`; how: "`EXISTS`, `IN` and their opposites as joins" in `docs/queries.md`). Two tables of a million rows without an index, on a busy machine: 5 to 7 seconds for the join, 7 to 10 for `EXISTS`, 5 to 7 for `NOT IN`; stock takes about 0.9 for each of them. An `EXISTS` or `IN` that drops an outer join's rows with nulls makes it a plain one, also for `FOR UPDATE`, through queries in `FROM` too. `(a, b) IN (SELECT ..)` is joined like one column, and `NOT IN` with columns that may be null takes up to three joins; where it can't be a join, the rows are looked up in order.
- left: the full set of tests. Rows with big values landed with S6-3i, and the rest has tasks of its own: S6-3j, S6-3k and S6-3l.
- done when: `EXISTS` over two tables of a million rows without an index takes about as long as the join.

### S6-3b Functions that give rows
- status: doing
- landed 2026-12-28: `unnest` (also of several arrays), `generate_series`, `generate_subscripts`, `string_to_table`, `json(b)_array_elements(_text)`, `json(b)_each(_text)` and `json(b)_object_keys`, in `FROM` with `WITH ORDINALITY` and `ROWS FROM`, and among the outputs. `VARIADIC` in calls. How it works: `docs/queries.md`. `scripts/sql-diff.sh SEED COUNT rows` asks random ones.
- memory: a 2.1 MB array of a table's row takes 4.2 MB to take apart, in `FROM` and among the outputs. That's what reading it alone takes (it was 12.6 and 8.4 MB). For one that's too long there's `53200` before it's taken.
- left: the tools in `docs/compat.md` that wait for 3b weren't run again. Column definitions and `json_each` among the outputs are S6-3g and S6-3h, joins that hand on long values S6-3i.
- left: renew the saved answers with `scripts/sql-diff.sh 2 80 save` once Blood's `MemFs` is fixed. Each close goes through every handle that was ever opened, so with the newest scripts `answers don't depend on how little memory there is` runs out of time on seed 6 (a cube of 12 columns, sorted with 3,000 bytes of memory). Until then they're without the newest scripts, which `scripts/sql-diff.sh` does compare.
- to know: the saved answers are from `scripts/sql-diff.sh 2 80 save`. Seed 1 differs in one statement: in the whole run, stock misses a deadlock (`create index` against a waiting `delete`) that it finds when the script runs alone. Its `deadlock_timeout` is 1 ms there, so that isn't why; the cause isn't known.
- to know: a new one needs a line in `ROW_SOURCES`. `regexp_matches` and `regexp_split_to_table` came with S4-3i.
- deps: S6-1, S4-3g
- do: `generate_series` for numbers and times, `unnest`, `generate_subscripts` and `regexp_matches` in `FROM`, with `WITH ORDINALITY`, and among the outputs. Apps fill the gaps in a report with the first, and insert many rows at once with `INSERT .. SELECT unnest($1), unnest($2)`.
- do: `VARIADIC` in calls too, such as `concat(VARIADIC names)`.
- done when: a series of a billion takes no more memory than one of ten, and random calls give the same rows as stock.

### S6-3g JSON as rows of a table
- status: doing
- landed 2026-12-28: `json(b)_to_record(set)` with column definitions, also in `ROWS FROM`, and `json(b)_populate_record(set)` with `null::people`. Definitions are in `sql.Ast` (`RowSource.columns`, `Source.Function.columns`) and in its dump. A record goes column by column through `calls.Record`, and a value through `Value.from_json`. `KIND=records scripts/sql-diff.sh` compares chosen and random ones.
- to know: a table's row type is `types.Meant.RowOf`, and `types.Env.rows` holds its columns while a statement is planned. It's recognised only as the first argument of the populate functions (`pkg/expr/records.blood`). S6-3h needs a real type for it, and can then start from a row that isn't null.
- to know: definitions as text needed nothing, because functions that give rows can't be in a stored expression.
- left: the full set, before it's `done`. The saved answers don't have the new scripts (see S6-3b). Seed 2 of `answers don't depend on how little memory there is` and seed 4 of `random crashes and faults in random scripts` take more than 400 s, and did so before this too.
- deps: S6-3b
- do: `json(b)_to_recordset` and `json(b)_to_record` with column definitions (`AS x(a int, b text)`), which are only of use for them, then `json(b)_populate_record(set)`. Apps insert many rows at once this way: `INSERT .. SELECT * FROM jsonb_to_recordset($1) AS x(..)`. It needs the definitions in `sql.Ast` (`Parser.column_types` reads and drops them), in its dump and in the text of definitions, and JSON turned into any type, arrays too.
- done when: random documents and column definitions give the same rows as stock, and hostile documents are fuzzed.

### S6-3h Whole rows as values
- status: done
- landed 2026-12-28, part 1: rows compared field by field (`pkg/expr/bind_row.blood`): `=`, `<`, `IN`, `BETWEEN`, `IS NULL`, `IS DISTINCT FROM`, and with a query's rows. `(a, b) < ($1, $2)` is a range of an index on `(a, b)`: a `Test` that `follows` narrows the one before it (`pkg/run/span.blood`). `KIND=composite scripts/sql-diff.sh` asks random ones.
- landed 2026-12-28, part 2: rows are values (`types.Value.Row`). `ROW(..)`, `SELECT t FROM t`, `(t).a`, `(t).*`, `count(t)`, `array_agg(t)`, `row_to_json(t)`, `json_agg(t)`, `to_jsonb(t)`, `json_each(..)` among the outputs, rows in rows and in arrays, sorting, grouping and joining by them, `t IS NULL`, and their text and binary forms. How it works and what differs from stock: `docs/queries.md`, "Rows as values". `KIND=whole scripts/sql-diff.sh` asks random ones.
- to know: a row's type is `.Record(n)`, whose `n` counts in the plan's `rows` (`types.RowShape`), so it means nothing outside its plan. The whole row of a table is made where it's used from the columns that are asked for; whether an outer join found one is the column `PRESENT` (`pkg/expr/bind_whole.blood`).
- left: S6-3m.
- deps: S6-3b
- do: a type for rows: `SELECT json_each(d)`, `(json_each(d)).key`, `SELECT t FROM t`, `row_to_json(t)`, `json_agg(t)`, `count(t)`, `ROW(1, 2)`, comparing them, and how they're written as text and in binary.
- done when: random queries with them give the same as stock.

### S6-3m What's left of rows as values
- status: todo
- deps: S6-3h
- do: whole rows of `old` and `new` in `RETURNING`, `name(t)` as another way to write `t.name`, `UNION` and `CASE` of rows whose fields have different types, sorting rows by another collation, rows made in definitions (`Part.is_kept`: their shapes must be numbered with the statement's, and dumps must write them), and the whole row of a full join that's inside another outer join. Each gets `0A000` or, for `name(t)`, `42883` until then. Columns that hold rows need types that people make (`CREATE TYPE .. AS (..)`), so they aren't part of this.
- done when: `KIND=whole` asks for them too and gives the same as stock.

### S6-3n A query mustn't fail because there was more memory
- status: done
- landed 2026-12-29: what only saves work asked for the last bytes like what a query can't do without: what a statement remembers of the catalog, tables known from before, the rest of a 64 KB loan, and the room for kept plans. Now it leaves a quarter to others (`run.pay_to_keep`, `.Elastic`). Queries that ask the catalog a lot get by with 60 to 160 KB less. A plan's last try has all there is (`run.pay_more`), before it was up to an eighth less, by chance.
- to know: whoever adds something that can be refused without harm must take it as `.Elastic`. It can't be promised to the last kilobyte: a sort may have its first few blocks whatever's left, or every small ORDER BY went to disk on a busy server. `pkg/marrow/less_tests.blood` allows for 16 KB, and it was up to 120 KB before.
- done when: a test takes away a little more memory each time, and once a query fails it keeps failing.

### S6-3o Views that a statement names more than once
- status: done
- landed 2026-12-29: planning counted a view once, but checks its query anew wherever it's named. Each further time is counted before it's made, by what the first took (`Binder.view_query`). Joins made a node for every column of both sides, at each level of a FROM: now a column gets one when it's named. In the Linux box a view of 400 columns joined with itself 40 times had 39 MB in use at the most, and 88 before. Making a view, table, index or policy asks for all there is before it gives up, not only for four times as much.
- to know: views over a join were noted as reading all columns of its tables, so `DROP COLUMN` refused ones that no view reads. A view that was made before keeps what was noted until it's replaced.
- open: a statement near the limit that names a big view several times can now be refused where it used to take memory that nobody had counted.
- done when: `pkg/expr/often_tests.blood` shows that it grows with the number of times, and is refused at the same point however often it's named.

### S6-3p Memory for queries that nest deep
- status: todo
- deps: S6-3
- do: each query and step gives those inside it a share of its own share of the memory (`Reader.set_up`, `Merger.new`), so little is left after many levels, though nobody uses what was set aside. With the default memory and tables of two rows, `EXCEPT` with a `LIMIT` gets `53200` between 60 and 70 levels, `EXCEPT` alone between 80 and 90, and a `UNION ALL` in which every level casts another column before 60. The stack would let the first two go to 104 and 176 (`pkg/run/stack.blood`). Share it out by who needs it at once.
- done when: each shape in `scripts/stack.py` gets its answer on a server with the default memory, at the limit that the script finds, and no statement takes more than its limit.

### S6-3r A domain's name in errors from inside WITH
- status: todo
- deps: none
- found (2026-12-29): for a generated column, `with w as (insert ..)` says `domain public.d does not allow null values` where the same insert alone says `domain d`, as stock does. `Client.know_types` gives only the statement's own table the names that the session sees, not the ones that a `WITH` changes. Nothing else differs.
- done when: both say the same.

### S6-10i What stock treats otherwise beside a domain or an array of one
- status: todo
- deps: none
- found (2026-12-30), both beside arrays of a domain `num` over `int`: 1. a foreign key from an `int[]` to a `num[]` key is taken, where stock says `42804`. 2. a literal beside such an array is read as its base type, so `n || '{-1}'` gives an `integer[]`, and `n <> '{-1}'` compares, where stock says `23514` because -1 breaks the domain's check. Since 2026-12-30 a literal that the domain takes has its length and precision (`Binder.fit_bare`), so only what's refused is left. In a definition it's shown as the domain's array if the domain takes it, and else as the base type (`Binder.takes_literal`), so it means the same after a dump. Nothing wrong gets stored: `pkg/marrow/domain_tests.blood` tries `INSERT`, `UPDATE`, `ON CONFLICT`, `MERGE`, `COPY`, defaults and generated columns. 3. a literal beside a plain column of a domain, only in `lag` and `lead`: `lag(n, 1, '1.25')` gives 1.25 for a `numeric(4,1)`, stock 1.3. 4. after `ALTER COLUMN .. TYPE text[]` of an array of a domain over `varchar(5)`, a check with `CASE` or `COALESCE` and a literal no longer refuses values longer than 5, where stock casts them to the old domain (`22001`). 5. a value whose type is the array below, beside one of the domain's array: another column, or a parameter that the client declares as `varchar[]` or `int[]`. With `COALESCE`, `CASE`, `GREATEST` and `LEAST` stock makes it the domain's array and so refuses what breaks its rules; ours stays the array below. `=` and `NULLIF` stock refuses (`42883`), and we compare. 6. a parameter whose type a cast says first, and that then stands bare beside an array of a domain: with `a word3[]` over `varchar(3)`, `select $1::varchar, array_append(a, $1) from t` and 'abcd' gives `22001`, and over `numeric(4,1)` it rounds. In stock the first use decides, so `$1` is a `varchar` and nothing is cut. `Binder.is_bare` only leaves out the node with the cast itself (`Level.cast`), also when it plans again.
- done when: all do as stock, and a database that has such a definition from before still opens, dumps and loads.

### S6-3q Two gaps in counting how deep a query nests
- status: todo
- deps: none
- found (2026-12-29, reading badcf51c): neither can end the server in an optimised build.
  1. `GROUPING SETS` inside each other aren't counted on the way to a view (`Binder.sets_of`). 23 views with 230 levels each stayed under 4 MB of the 8. Unoptimised it wasn't measured.
  2. `CREATE VIEW` checks how deep the text is, but not the plan. 32 views on each other with five `UNION .. LIMIT` in each can be made, and the upper 12 then give `54001` when they're read.
- done when: the first counts, with a shape in `scripts/stack.py`, and `CREATE VIEW` refuses what nobody could read.

### S6-3i Long values that a join hands on
- status: doing
- deps: S6-1
- landed (2026-12-28): a program reads long values where they are, and a join, a function in `FROM` or `LATERAL` hands one on once for each batch (`docs/queries.md`, "Big values"). In the Linux box, two rounds of one run, with others at work: 25 ms without `cardinality(a)` and 34 to 40 with it; stock 30 and 1,768 to 2,879.
- open: "the same memory" doesn't hold to the letter. Each step that has the row at hand holds a copy, however many rows there are: 0.6 MB more than without `cardinality(a)` for an array of 300 KB, and up to 1.6 with a join. Less needs values that several rows can share, or working out before the join what needs one side only.
- found (2026-12-28): `SELECT id, cardinality(a) FROM t, unnest(a) x` copies the whole array for each of its elements: 20,000 texts of 100 bytes didn't end within 30 seconds. Every join does that with a long value of either side that's asked for after it. The memory is counted and others get their turn, but it's slow.
- do: hand on long values without a copy, or work out before the join what only needs one side.
- done when: the query above takes about as long as without `cardinality(a)`, with the same memory.

### S6-3j An `IN` that can't be a join, over many rows
- status: todo
- deps: S6-3e
- found (2026-12-28): below an `OR`, or among the outputs, `x IN (SELECT ..)` keeps all that the query gives in memory, as an array that's put in order (`Machine.look_through` and `order_rows`, `pkg/expr/machine.blood`), and fails with `53200` if that's too much. In the Linux box with the settings it has by default, `SELECT count(*) FROM a WHERE id < 0 OR k IN (SELECT k FROM b)` failed for a million rows, and `(k, id) IN (SELECT k, id FROM b WHERE id < 200000)` for 200,000. It says so within half a second, and nothing is wrong afterwards, but stock answers. Rows of 300 bytes in the query take about 2 KB of memory each.
- do: work the condition out in a join that keeps every left row and says whether it matched (a mark), with the nulls of `IN` and `NOT IN`, so that it's hashed and goes to the temporary file like any other. The `OR` then reads the mark. For outputs too. What's left in memory should take about what its values do.
- done when: both queries above answer in about the time of the same `IN` without `OR`, within a join's memory, and random ones give the same rows as stock.

### S6-3k Conditions into queries that lock rows
- status: todo
- deps: S6-3e
- do: a condition around a query in `FROM` goes into it also if it locks rows, as in Postgres, which then locks only the rows that meet it (the table of differences in `docs/queries.md` has it). It can make an outer join in there a plain one too: today `FOR UPDATE` of a query over one with `ORDER BY` and a left join is refused with `0A000` where stock isn't (`KIND=locks scripts/sql-diff.sh 31 600`, the one that differs).
- done when: random queries with several clients lock the same rows as stock, and its row in the table of differences is gone.

### S6-3l Aggregates and the query around them
- status: todo
- deps: S6-3e
- do: what S6-3e left over: queries in expressions whose aggregates belong to the query around them (`SELECT (SELECT sum(t.a)) FROM t`).
- done when: random ones give the same as stock.

### S6-3s `CREATE TABLE .. AS` and `SELECT INTO`
- status: todo
- deps: S6-3
- do: `CREATE TABLE [IF NOT EXISTS] t [(names)] AS query [WITH NO DATA]`, also with `TEMP`, of `EXECUTE` and `VALUES`, and `SELECT .. INTO t`. pandas, dbt and people at a prompt use them, and today both are `0A000`.
- done when: random queries made into tables give the same columns, types, collations and rows as stock, also with a crash in the middle.

### S6-4 Indexes that aren't unique
- status: done
- landed 2026-12-28: `CREATE INDEX` and `DROP INDEX` with all of the above. How a way to the rows is chosen: `docs/queries.md` and `pkg/run/choice.blood`. Not yet: `CONCURRENTLY`, and merging or `BitmapAnd` of several indexes.
- deps: S3-4d
- do: `CREATE INDEX`, `DROP INDEX`, several columns, `DESC`, expressions, `WHERE`, `INCLUDE`. The planner uses them for equality, ranges and order.
- done when: the storage tests with crashes and random changes run with such indexes, every index has exactly its table's rows, and each query gives the same rows with and without them.

### S6-4b What the indexes' work left over
- status: doing
- landed 2026-12-28: all five. Waits for the full set.
- to know: 4 was a trap that any client could cause: a portal that failed partway, followed by a query that can't be read (`Client.finish`). 5: a script whose first line has `/* pages of 8 KB */` gets those (`page_for` in `apps/sql_diff/crowd.blood`), and `KIND=keys` has such scripts. A key with its row's number takes at most 1,014 bytes there, so stock takes some that we refuse.
- more on 1 to 3: Of 3 only what stock takes from outside `VALUES`: identity numbers of several rows. `KIND=boxes scripts/sql-diff.sh` compares both with stock, and `box_tests.blood` and `index_tests.blood` run each line with and without. For S6-11: a query with window functions must not take conditions in (`Inner.open_columns`, `pkg/expr/sending.blood`), except on what all its `PARTITION BY` have, and must not be merged (`Inner.is_like_a_table`, `pkg/expr/merge.blood`).
- deps: S6-4
- do: 1. A condition outside a query in a FROM picks an index inside it: `select * from (select a, b from t) x where b = 5` reads the whole table now, and ORMs write such queries. 2. `b in (select ..)` and `b = any(array(select ..))` use an index on `b`. 3. An INSERT of several rows that fails on `currval` has taken an identity number already, and stock hasn't. 4. "random big values leave nothing behind" fails on extra seeds (the `starved` branch of its helper): find out why. 5. Keys over 512 bytes with pages of 8 KB in the random SQL scripts.
- done when: each has a test that failed before.

### S6-4c An index for text that begins with something
- status: todo
- deps: S6-4, S4-3i
- do: `name LIKE 'abc%'`, `name ~ '^abc'` and `starts_with(name, 'abc')` read only that part of an index whose order allows it (the "C" collation). `are.Regex.fixed_prefix` gives the text for a pattern. Decide what happens with other collations: Postgres needs an index with `text_pattern_ops` there.
- done when: the same random queries give the same rows with and without such an index, and a search for a prefix in a big table reads only a few pages.

### S6-5 `ALTER TABLE` and `COMMENT`
- status: doing
- note: what touches no row works, and so do `SET NOT NULL`, `ADD CHECK`, `ADD UNIQUE`, `UNIQUE USING INDEX`, foreign keys, `NOT VALID` and `VALIDATE CONSTRAINT`, which lets others write meanwhile (`docs/altering.md`). A dump has them all, with comments. New columns can have any default, be `serial`, identity or generated: `pkg/run/remake.blood` writes a table again where it must, and sorts by another key. `ALTER COLUMN .. TYPE` is in `pkg/catalog/retype.blood`, where `check_may_change` has all that refuses a column, and so is `SET EXPRESSION`.
- deps: S4-3d
- do: Add, drop and rename columns and constraints, defaults, `NOT NULL`, change a type, rename and move tables.
- done when: changes in overlapping transactions and crashes in the middle leave the old table or the new one.

### S6-5d `current_user` and its like in defaults
- status: doing
- do: `DEFAULT CURRENT_USER`, `SESSION_USER`, `CURRENT_DATABASE()`, `CURRENT_SCHEMA`, `CURRENT_SCHEMAS(..)` and `version()` in `CREATE TABLE` and `ALTER TABLE`.
- done when: `scripts/ddl-diff.sh`, `scripts/dump-diff.sh` and `scripts/sql-diff.sh` have them in `CREATE TABLE` and `ADD COLUMN`, and a plan that's kept isn't used for another user.
- landed: a statement that asks for them itself still has the answer put into its plan, which is used once. An expression of a table asks when it runs (`calls.Asks.About`), so its plan suits everybody. Rows that are there get what holds for whoever adds the column. In a `CHECK` they stay `0A000`, and in a generated column or an index's condition they're `42P17`, as in Postgres. Waits for the full set.

### S6-6 `ON CONFLICT`
- status: doing
- deps: S6-1
- do: `DO NOTHING`, `DO UPDATE` with a target or constraint, `excluded`, `WHERE` and `RETURNING`.
- done when: many threads that insert the same keys lose nothing and never get `23505` from it, and random statements give the same as stock.
- note: what's there is in `docs/queries.md` under "ON CONFLICT", in `pkg/run/conflict.blood` and `rival.blood`. File format 4: a row's last change can name a step of its transaction (`Txn.next_step`), which `MERGE` and `FOR UPDATE` can use too. `Store.holder` says who has a key now, and `row.change_len` what a change adds to a row: count that before writing one.
- note: it hasn't been through the full set (Linux, the Mac, fuzzing, long crash runs), nor `scripts/compat.sh`, so `docs/compat.md` still says 6 for upserts.
- note: `DO UPDATE` locks the row and then changes it, which makes two versions of each. That's for the speed tasks. Under repeatable read `DO NOTHING` waits for a row that's only locked, because how new it is only shows in the version before the lock, and a row that was locked after the snapshot gives `40001`. S2-10 ended both.

### S6-6c `ON CONFLICT DO SELECT`
- status: doing
- deps: S6-6, S2-10
- do: new in Postgres 19: gives back the row that's in the way, with `FOR UPDATE` and its kin if asked, and `WHERE`. It's refused with `0A000` until then.
- done when: random statements give the same as stock, also while others change the same rows.
- note: `pkg/run/peek.blood` reads the index and the row with one new snapshot, and locks with the `Claim` of `FOR UPDATE`; the `Editor` then does `WHERE` and `RETURNING` (`Errand.Selects`). `scripts/select_scripts.py` has the scripts. `docs/queries.md` has the rest under "`ON CONFLICT`".
- note: waits for the same fix of Blood as S6-6d. Still to run then: `KIND=selects scripts/sql-diff.sh` through a real server.

### S6-6d `MERGE`
- status: doing
- deps: S6-6
- do: `MERGE` with all its actions, `BY SOURCE` and `BY TARGET`, and `RETURNING merge_action()`.
- done when: random statements give the same as stock, also while others change the same rows.
- note: `pkg/expr/combined.blood` reads it, `pkg/run/combine.blood` plans it and `pkg/run/combiner.blood` runs it, with the `Editor` and `Inserter` of the other changes. Whole rows of `old` and `new` in `RETURNING` are still `0A000`, as everywhere. `docs/queries.md` has the rest under "`MERGE`".
- note: waits for Blood to compile types nested deeper than 64: with `MERGE`, `pkg/front`, `pkg/session`'s tests and `apps/sql_diff` are refused. Still to run then: `KIND=merge scripts/sql-diff.sh`, `apps/sql_diff/change_tests.blood` (crashes), the tests of `pkg/session` and `pkg/front`, and new `answers.txt`.

### S6-6e `LISTEN` and `NOTIFY`
- status: doing
- deps: S4-2
- note: they work in the server, the library (`Connection.heard`) and `marrow shell`: `docs/notify.md`. What waits is shared by all listeners (`pkg/store/notices.blood`), and the one furthest behind is cut off with `53200` when there's no room, so nobody holds up a `NOTIFY`. Sessions that talk to each other hear the same as with stock: `scripts/serve-diff.sh SEED COUNT notices`. `pg_typeof` works its argument out now, which it didn't. Still to do: the full set, on Linux and the Mac too.
- do: `LISTEN`, `UNLISTEN`, `NOTIFY` and `pg_notify`, sent once the transaction is flushed, in that order, and never for one that was undone. Apps use it to wake up workers and to tell browsers. What waits for a slow client counts in the memory budget, and an idle listener costs what any idle connection does.
- done when: psycopg's and node-postgres's own examples work, and with random transactions and crashes every listener hears of exactly the commits it should.

### S2-10 Row locks without a change
- status: done
- deps: S3-4d
- note: `FOR UPDATE`, `FOR NO KEY UPDATE`, `FOR SHARE` and `FOR KEY SHARE` work, with `OF`, `NOWAIT` and `SKIP LOCKED`, in joins, subqueries and `WITH` ("`FOR UPDATE` and its kin" in `docs/queries.md`, "Rows held without a change" in `docs/storage.md`). `Write.Lock` is gone: `UPDATE` and `ON CONFLICT` hold rows with `Store.hold_row` too, so a row that was only held gives nobody `40001`. `KIND=locks scripts/sql-diff.sh` compares three sessions with stock.
- note: `FOR KEY SHARE` holds the row and its entry in every plain unique index (`Store.hold_key`), and `FOR UPDATE` the entries by which foreign keys refer to it. An `UPDATE` that changes such a key deletes the entry, so it's kept out without holding anything extra. S2-10c has to give rows in a query in `FROM` the same `Marked.indexes`.
- do: `FOR UPDATE`, `FOR NO KEY UPDATE`, `FOR SHARE` and `FOR KEY SHARE`, with `NOWAIT` and `SKIP LOCKED` (how apps hand out waiting jobs), kept in memory with a limit as the advisory locks are. `Write.Lock` writes the row again instead, so it can't be shared, and a repeatable read transaction then fails with `40001` where Postgres goes on. Foreign keys need the shared ones.
- done when: the same schedules of two and three sessions end the same way in Marrow and stock Postgres.

### S2-10c `FOR UPDATE` that reaches into queries in `FROM`
- status: done
- deps: S2-10
- note: the clause is passed on to the query in `FROM` (`pass_on`, `pkg/expr/locking.blood`), and a plain one is merged into the one around it, so that only rows that come out are locked (`Tree.merge`, `pkg/expr/merge.blood`; how: "It reaches into queries in `FROM`" in `docs/queries.md`). Views get this for free once they're a query in `FROM`. `KIND=locks` wraps the queries of the kinds `ask` and `joins` too. Merging more than those that lock rows belongs to S6-3e.
- done when: the scripts of `KIND=locks` have it, and agree with stock.

### S2-10e `FOR UPDATE` on system tables
- status: todo
- deps: S2-10c
- note: `0A000` today. We know of no app or tool that does it, and in Postgres only a superuser may.
- do: hold rows that are made up while they're read, which have no tree and no key that `Store.hold_row` could use.
- done when: the scripts of `KIND=locks` have it, and agree with stock.

### S2-10d `LOCK TABLE`
- status: done
- note: `LOCK TABLE` works in its eight modes with `NOWAIT` ("`LOCK TABLE`" in `docs/queries.md`). `Hold` in `pkg/store/locks.blood` has all eight, against a model, and holding rows takes only `ROW SHARE`. `CREATE INDEX` and `ALTER TABLE` could take the weaker modes that Postgres gives them: they still take the table for themselves. `KIND=locks` compares every pair of modes with stock.
- deps: S2-10
- do: `LOCK TABLE` in its eight modes with `NOWAIT`. We have two ways to hold a table, so decide which modes share one, and say in the docs who waits longer than in Postgres. **L** in `docs/compat.md` says who may need it: check those first, since that mark also stood for row locks.
- done when: schedules of three sessions agree with stock, but for what the docs say.

### S6-8e Functions that do something
- status: done
- deps: S4-3c
- note: `set_config` works, and `current_setting` of a name that's only known while the query runs. With them came what tools ask of a schema: sizes (`pkg/store/measure.blood` samples big trees), `has_.._privilege`, `pg_has_role`, `pg_index_has_property` and its like, `pg_backend_pid`, `txid_current`, `pg_postmaster_start_time` (`pkg/run/facts.blood`). `KIND=system scripts/sql-diff.sh` compares them all with stock. `COPY pg_class TO STDOUT` never ended; it works now.
- note: naps and advisory locks work ("Advisory locks and `pg_sleep`" in `docs/queries.md`). `KIND=advice scripts/sql-diff.sh` has three sessions take, line up for and let go of them, with rows, savepoints and deadlocks: 1,513 scripts agree with stock but for who gets a freed lock first. `Waits` looks at who is in the way at that moment, which S2-10 can use for shared row locks. `pg_notify` comes with S6-6b.
- do: `set_config`, `pg_sleep`, the advisory locks and the facts that tools ask for.
- done when: they do what stock's do, in the order the rows come, also when the statement fails or is undone.

### S2-10b Tables: lining up without a deadlock
- status: done
- deps: S6-8e
- note: `Waits` sees who holds a table and who's in the line for it as it is at the moment (`Lacks.Table`, `pkg/store/waits.blood`), as for advisory locks. Someone who waits only for their turn, and because of that in a circle, goes out of turn (`Store.lock`). It also finds a deadlock at once with any of several holders.
- done when: schedules of three sessions that change a table and its rows give no deadlock that stock doesn't.

### S3-4g Rows of a `UNION ALL` that are held twice
- status: todo
- deps: S4-2b
- note: measured with 2 loops and 14 MB: one query may use about 13.62 MB of that, and row 18 of a `UNION ALL` of growing rows took 870 KB, counted once in its part and once in the whole query. So the biggest row that fits is half as big as without the `UNION ALL`. It's no leak: both are given back with the row. `docs/server.md` says so.
- do: hand a part's batch on to the whole query as it is, instead of copying each row, where the part's columns have the types of the whole and nothing else is worked out.
- done when: a test shows that a `UNION ALL` sends rows as long as its part alone can, and `KIND=ask` and `KIND=rows` agree with stock.

### S2-10f A fair line for advisory locks
- status: todo
- deps: S2-10b
- do: `pkg/store/advisory.blood` remembers only one waiter that wants a lock alone (`wants`), so of several any can get it next, and one of them may never. Keep them in the order they came, as `Lock.line` in `pkg/store/locks.blood` does for tables.
- done when: a test shows the order, the model in its tests knows the line, and `KIND=advice` agrees with stock also on who gets a freed lock first.

### S2-10g A fair line for tables
- status: todo
- deps: S2-10b
- note: for after 0.2.0. Only the strong ways to hold a table line up (`Hold.has_line`, `pkg/store/locks.blood`). So a `TRUNCATE` that came later can go before an `INSERT` that waited longer for the same table, and one after the other could keep it waiting for ever. The answers are right either way. Stock serves them in the order they came ("Two transactions wait for the same key or table" in `docs/queries.md`). Found with `KIND=foreign`, seed 14001.
- do: whoever waits longest goes first, also with the weaker ways to hold a table. Those that go together may go at once, and who waits only for their turn must still not make a deadlock (S2-10b). Do it together with S2-10f if they can share the line.
- done when: the model in `pkg/store/locks_tests.blood` knows the order for all eight ways, a threaded test shows that a writer gets its turn beside a stream of `TRUNCATE`s, the comparison no longer passes over who goes first for a table (`two_were_let_go`, `scripts/sql_diff.py`), and the docs say so.

### S6-10e `inet`, `cidr` and `macaddr`
- status: doing
- deps: S6-10
- note: pgx and sqlx have types for them, and apps that log requests use `inet`.
- note: written, and compared with stock on their own (`types-diff.sh`, `expr-diff.sh`, `KIND=networks scripts/sql-diff.sh`, "Network addresses" in `docs/queries.md`). Still to come before it's `done`: the full set. `inet_client_addr` and its kin work too, with `std.sys.Net.peer_addr`, a fix of ours in Blood.
- do: the types with their text, binary and stored forms, order, operators and functions.
- done when: `types-diff.sh` and `expr-diff.sh` find no difference with them among the types.

### S6-10g `inet` in a network by an index
- status: todo
- deps: S6-10e
- note: `a << '10/8'` and `a <<= '10/8'` read every row. Postgres turns them into a range of the index and checks what it finds.
- do: the same in `pkg/expr/pin.blood`: from the network itself up to the last address in it, for `inet` and `cidr` columns, with the network known only when the query runs too.
- done when: such a query finds its rows by the index, agrees with stock in `KIND=networks`, and reads no more than what's in the network.

### S6-7 Foreign keys
- status: doing
- note: `CREATE TABLE` makes them with every action, and rows are kept by them (`pkg/catalog/foreign.blood`, `pkg/run/bonds.blood`, `pkg/store/keeps.blood`, "Foreign keys" in `docs/queries.md`). It needed only the keeping of keys from S2-10, whose `FOR KEY SHARE` can use `Store.keep_key`. `DEFERRABLE` and `SET CONSTRAINTS` work too (`pkg/run/late.blood`): a check that waits is a record in a queue of the transaction, so whoever adds another kind of check that waits (`UNIQUE DEFERRABLE`, still `0A000`) can use the same one. `ALTER TABLE` adds, validates and drops them on tables that are there (`pkg/run/proof.blood`), and a dump has them.
- deps: S6-4
- do: Every action, `DEFERRABLE`, self-references and `NOT VALID`.
- done when: random changes on several threads never leave a row without its parent, and errors match stock.

### S6-8 Sequences, `serial`, identity and generated columns
- status: done
- note: all of it but what S6-8f lists. The catalog has format 5. Numbers belong to no transaction (`Store.overwrite`, R46) and only go out once a row past them is flushed (`pkg/catalog/counters.blood`, R47). An expression that needs the session stops with an `Inquiry`, which `pkg/run/clerk.blood` answers: S6-8b and S6-8e add theirs there. `KIND=sequences scripts/sql-diff.sh` compares only these with stock.
- deps: S4-3h
- do: Sequences with all their options and functions. Numbers aren't taken back, and never come twice, also after a crash.
- done when: a crash at every write never lets a number that was handed out come again.

### S6-8f The rest of sequences and generated columns
- status: todo
- deps: S6-8
- do: `VIRTUAL` generated columns, which a column without either word is in Postgres 18 and later, `nextval` in `CHECK`, reading a sequence like a table (`SELECT last_value FROM s`, which some tools do), `ALTER SEQUENCE .. RENAME TO`, `SET SCHEMA` and `OWNER TO`, and temporary sequences once there are temporary tables.
- done when: scripts with them give the same as stock.

### S6-8b UUIDs
- status: done
- deps: S4-3f
- note: the user's call (2026-12-27), see `plan.md`.
- landed 2026-12-28: everything under "do", also as defaults. See "UUIDs, random numbers and the clock" in `docs/queries.md`. `KIND=chance scripts/sql-diff.sh SEED COUNT` compares only these with stock. In `CHECK` they're still `0A000`, like `nextval` (S6-8f).
- to know: they are `calls.Asks.Draw` and `calls.Asks.Clock`, which `pkg/run/chance.blood` answers. Each opened database has one secret and one `Ticks` for version 7 (`run.RowNumbers.new(secret)`), and each session makes its own `Chance` from it the first time it needs one. Whoever runs a `Client` tells it the time before each step (`tell_time`), because `needs { Clock }` can't get there; a query that asks for `clock_timestamp()` stops with `.Again`, and goes on with the time it's told next. An answer from the session is counted in the purse when it arrives (`Purse.answer_for`).
- do: `random()` and its kin, `setseed`, `clock_timestamp()` and `statement_timestamp()`. Stock's functions: `uuidv7()` with its shift, `uuidv4()`, `gen_random_uuid()`, `uuid_extract_version` and `uuid_extract_timestamp`. Those of version 7 made by one server never go backwards, also when the clock does.
- done when: many threads never get the same one twice, each thread's go up, and the functions match stock.

### S6-9 Views
- status: doing
- deps: S6-3
- do: `CREATE VIEW`, and what depends on what for `DROP .. CASCADE`. `docs/views.md` tells how.
- how (2026-12-28): a view is a `catalog.Table` with a query, as the system views are. It keeps the query as a `Written` (its text, and what literals, sequences and types in it meant then), and for every table it names, in the order of the text, that table's number with the name and number of each column it saw. Whoever reads the view finds tables and columns by those numbers. So a rename changes nothing in it, a column added later doesn't show in its `*`, and whatever it uses can't be dropped without `CASCADE`. While the binder is in a view, `env` is the view's own.
- how: `marrow dump` and `pg_get_viewdef` write the text with today's names: `*` spelled out, each table as `schema.name AS alias`, with a list of column names if one was renamed.
- steps: 1. make, read, replace, drop, rename, comment. 2. What depends on what, `CASCADE`, `pg_depend` and `pg_rewrite`. 3. `pg_views`, `pg_get_viewdef`, dump and `marrow schema`.
- done when: Random queries give the same rows and errors as stock Postgres 19 (`sql-diff.sh`), through views too.

### S6-9b Changing rows through a view
- status: doing
- note: works, and agrees with stock in 260 chosen statements (`pkg/marrow/through_tests.blood`). Random ones are `KIND=through`. Left: a check option, or `ON CONFLICT DO UPDATE`, on a view whose condition has a query (`0A000`).
- deps: S6-9
- do: `INSERT`, `UPDATE`, `DELETE`, `MERGE` and `ON CONFLICT` through simple views, also through views of views, `WITH CHECK OPTION`, defaults of a view's columns, `pg_relation_is_updatable` and `is_updatable`.
- what stock does (asked, 19): a view can be changed if it reads one table or such a view and has no `WITH`, `DISTINCT`, `GROUP BY`, `HAVING`, `LIMIT`, `OFFSET`, `UNION`, aggregates, windows or functions that give rows; otherwise `55000 cannot update view "v"` with a detail that names the reason. A column that isn't one of the table's gets `0A000 cannot update column "a1" of view "v"`, two that are the same one `42601 multiple assignments`. The new row needn't show in the view, unless `CHECK OPTION` says so (`44000`, and it names the view whose condition fails; `CASCADED` covers those below, `LOCAL` only itself and those below that have one). `ON CONFLICT DO UPDATE` on a row that the view doesn't show is `55000`. `excluded` has the view's columns. `ON CONSTRAINT` doesn't find the table's constraints. `COPY .. FROM` into a view stays `42809`. A view's own default goes before the table's.
- how: the binder gets the view as its target, as a query in FROM. Afterwards `Tree.merge`'s work is done in place: the table below takes the view's number instead of a new one (`Move.tables`), so the row that changes is still table 0, and `old`, `new` and `excluded` are treated alike. Again, while that table is itself a view. The view's `WHERE` joins the statement's. What's set is moved from the view's columns to the table's, by those outputs that are plain columns. Rights: the statement's on the view for its user, the same on the table below for the view's owner (`Need.reader`). Locks: both.
- done when: random changes through views give the same rows and errors as stock (`KIND=views`).

### S6-9c Names of objects as constants in a view
- status: todo
- deps: S6-9
- do: `'people'::regclass` and the like in a view's query, a default and a check. They're `0A000` in a view, because the name would mean another object once that's renamed. Keep the object's number, write today's name in dumps, and let the object need the view.
- done when: `KIND=views` has them, with renames, and nothing differs from stock.

### S6-10 Dates, times, intervals and bytes
- status: done
- deps: S4-2
- do: `date`, `time`, `interval` and `bytea` with their operators and functions, `extract`, `date_trunc`, `date_bin`, `age`, `OVERLAPS`, `AT TIME ZONE`, `make_interval(days => 3)` and other named arguments, and all of it in keys, `COPY` and the drivers. Enums and domains are S6-10c.
- done when: text and binary values match stock in both directions, and each parser has a fuzz test.

### S6-8g Which number a row takes first
- status: todo
- deps: S6-8
- note: found by random scripts, 2026-12-28, and older than JSON as rows. Stock works out a row's values from left to right and an identity number where its column stands, but after a value that fails. Here the row has taken its number by then, so a failed `INSERT` leaves a gap that stock doesn't have:
  ```sql
  CREATE TABLE t (k int UNIQUE, a int GENERATED ALWAYS AS IDENTITY, b serial, w text DEFAULT 'w');
  CREATE SEQUENCE q CYCLE;
  INSERT INTO t (a, b, w) VALUES (DEFAULT, DEFAULT, DEFAULT), (DEFAULT, currval('q'), DEFAULT) RETURNING *;  -- 55000 in both
  INSERT INTO t (w) OVERRIDING SYSTEM VALUE VALUES ('v') RETURNING *;  -- stock: a = 2, b = 2; Marrow: a = 3, b = 2
  ```
- do: find stock's order for one row and for several, with defaults, identity and `serial`, and take numbers in the same one. Gaps are allowed in both, so this is no wrong answer, only a difference that random scripts keep meeting. If the right order costs speed, write it down in `docs/queries.md` and teach the comparison instead.
- done when: this script gives the same as stock, or the docs say why not, and random scripts with failing defaults show no difference.

### S6-10f `time with time zone`
- status: todo
- deps: S6-10
- note: Postgres's own manual advises against the type, so few use it. Until then it's `0A000`.
- do: the type `timetz` with its text and binary forms, casts, operators, `AT TIME ZONE`, `extract` and `date_part`, in keys, arrays and `COPY`, and `current_time`.
- done when: `scripts/types-diff.sh` and `scripts/expr-diff.sh` cover it and match stock.

### S6-10c Enums and domains
- status: done
- landed: enums ([how they work](docs/types.md)): `CREATE TYPE .. AS ENUM`, `ALTER TYPE` (labels, name, schema) and `DROP TYPE`, with `CASCADE` too (`cascade.blood`), columns, arrays, defaults, checks, keys, indexes, parameters, `COPY`, casts, the `enum_` functions, `COMMENT ON TYPE`, `pg_type`, `pg_enum` and dumps. Compared with stock by `KIND=enums scripts/sql-diff.sh` and `scripts/dump-diff.sh`.
- landed: domains ([how they work](docs/types.md#domains)): `CREATE`, `ALTER` and `DROP DOMAIN`, over any type, enum, array or other domain, `COMMENT ON DOMAIN` and on its constraints, casts, columns, arrays, parameters, `COPY`, `PREPARE`, the system tables, `marrow schema` and dumps. Compared with stock by `KIND=domains scripts/sql-diff.sh` and `scripts/dump-diff.sh`. psycopg and node-postgres use an enum (`scripts/drivers.sh`).
- landed with owners, `ALTER COLUMN .. TYPE` and JSON as rows: a column can become one of a domain and stop being one, a domain has an owner and rights (`GRANT .. ON DOMAIN` too), and the records of a document keep to the rules of their columns. `DROP OWNED` tells of everything that its sequences and types take along.
- fixed on the way: a statement that waits for several locks keeps its place in line for each while it begins again (R31).
- rights: domains ask in `pkg/catalog/guard.blood` like the rest. `must_use_types` also asks for the types that a new expression names, by `Written.is_new`, so a new place for a `Written` is covered once it's in `Table.expressions`.
- the next one must know about domains: `RowsCall.sure` has the checks for a function that gives records, and `Env.know` and `Chores.know_types` are the places that learn types for rows. In a dump sequences come before types, since a domain's default can use one and no sequence needs a type. A value is a plain value of the type below, and a column and an expression's node keep that type, with the domain's number beside it (`Column.domain`, `Node.domain`, `Bound.domain`). `Binder.as_domain` puts the checks where a value becomes one, and whatever stores a value must go through it (`fit`, `cast`, `COPY`'s program). What the checks say when they refuse is in `Tree.refusals`, so whoever puts a tree into another must take these along, as `Tree.move_onto` does: a program without them is `XX000`. A domain's own rows in the catalog are part `.TypeRule`, for its rules and its default. `Reader.learn_types` finds a type with all that it uses in turn, and `Table.domains` has those of a table. For expressions and dumps a domain is a `Table` with one column called `value` (`domain_shape.blood`). Whatever works on a row that's there already uses `expr.Machine.trusting`, which goes past the rules. A new rule on old rows is a `Chores.domains` that `proof.blood` reads the tables for.
- the next one must know: a value holds the place of its label, and whatever turns it into text needs `types.Env.enums`. `Reader.enum_with` gives an enum's name and labels, `Reader.types_in` a schema's types, `Survey.enums` all of them (for `marrow_schema()`). An expression in the catalog keeps the numbers of the types that it names (`Written.types`) and when it was written (`as_of`): use `Table.env_of(w)`, never `Written.env` alone. Whoever adds a `Written` to a table must put it into `Table.expressions`. Key kinds 10 and 11 are the types'. Under read committed a statement can meet a label that's newer than its snapshot, so whoever reads values goes through `Current` with the `env`, which asks for it (`Purse.ask_label`, `Client.find_label`) or says `XX001`.
- deps: S6-10
- do: `CREATE TYPE .. AS ENUM`, adding and renaming values, `CREATE DOMAIN` with its checks, and dropping both. Most ORMs make enums. They're the first types that a user makes, so they need a table of types in the catalog, with numbers that clients can look up in `pg_type` and `pg_enum`.
- done when: random queries give the same rows and errors as stock Postgres 19 (`sql-diff.sh`), and the drivers' programs use an enum.

### S6-10b `json` and `jsonb`
- status: done
- deps: S6-10
- note: the user's idea (2026-12-27): Blood has a very good JSON parser, so these could be much faster than in Postgres. `std.json.Cursor` and `Pull` (0.0.25) read strictly by RFC 8259, 32 bytes at a time, without building a tree. Postgres differs where it matters, so test each: numbers keep every digit, `jsonb` sorts its keys by length and then bytes and keeps the last of two equal ones, `json` keeps its text, `\u0000` is refused in `jsonb`, and error messages and depth.
- do: `json` as text, checked in one pass. `jsonb` in a layout of our own: sorted keys and places to jump to. Both in columns, casts, parameters, `COPY`, arrays, keys and system tables, with every operator and function that gives one value.
- done when: random documents, paths and expressions give the same as stock, the parsers and the reader of stored bytes have fuzz tests, damaged bytes never trap, and the drivers' programs use both types.
- note: `pkg/types/jsonb` (the layout), `pkg/types/json.blood` (values and sort keys), `pkg/calls/json.blood` (functions), `docs/json.md`. Compare with `scripts/json-diff.sh` and `scripts/expr-diff.sh SEED COUNT json`.

### S6-10d The rest of JSON
- status: todo
- deps: S6-10b, S6-2, S6-4
- do: in this order: `json_agg`, `jsonb_agg` and the two that make objects, which ORMs use to load related rows in one query; the functions that give rows, in `FROM` and in the select list; `UPDATE .. SET doc['a'] = ..`; reading one field of a long value without reading the rest (`Finder` in `pkg/types/jsonb`); an index for `@>` and `?`; `jsonpath` with its functions and operators; the SQL standard's functions, `IS JSON` and `JSON_TABLE`. Use `Containment.step` where a query must be cancellable.
- done when: each gives the same as stock for random documents, and reading one field of a 10 MB document reads only the pages it needs.

### S6-11 Window functions
- status: doing
- landed 2026-12-28: `OVER`, `WINDOW`, every frame, the ranking functions, `lag`, `lead`, `first_value`, `last_value`, `nth_value`, and aggregates over windows. How: `docs/queries.md`, "Window functions".
- landed 2026-12-28: rows that leave a frame are taken out of `count`, `sum`, `avg`, `min`, `max` and the like.
- landed 2026-12-28: `row_number()`, `rank()` or `dense_rank()` `<= n` around a window query, and `LIMIT`, keep only the first rows while sorting (`pkg/run/heads.blood`).
- left: `IGNORE NULLS` (`0A000` until then; it's written on the branch `changes-nulls` and waits for Blood issue 2264, types nested more than 64 deep), and `max` of a moving frame whose rows come in falling order.
- deps: S6-2
- do: `OVER`, `WINDOW`, every frame, and the built-in functions.
- done when: Random queries give the same rows and errors as stock Postgres 19 (`sql-diff.sh`), also with partitions that don't fit in memory.

### S6-10h Composite types and ranges
- status: todo
- deps: S6-10
- do: `CREATE TYPE .. AS (..)` as the type of columns, parameters and arrays, and the ranges, also with `CREATE TYPE .. AS RANGE`. Both are `0A000` until then. The type of a table's rows is in the system tables already, but has no array type of its own.
- done when: the step "composite types and ranges" of `compat/pgx`, `npgsql`, `tokio-postgres` and `sqlx` gives the same as stock, and random values do too.

### S6-12 Serializable
- status: todo
- deps: S6-4
- do: Real serializable transactions. Refused until then.
- done when: the known anomalies and random histories on several threads are checked for an order that explains them.

### S6-13 Users and passwords
- status: doing
- deps: S4-3c
- do: `CREATE`, `ALTER` and `DROP ROLE`, SCRAM login and `marrow serve --listen`, so that the server may listen beyond this computer. The decisions are in `plan.md`.
- done when: `psql` and drivers log in with a password, nobody gets in without a right one or learns which names there are, and a crash never leaves half of a change.
- note: `pkg/scram`, `pkg/catalog/roles.blood`, `pkg/front/password.blood`, `docs/server.md`. `scripts/login-check.sh` uses real clients. `\du` needs the view `pg_roles`, which waits for S4-3c. `CONNECTION LIMIT` is kept but not followed.

### S6-13d Owners, `GRANT` and `REVOKE`
- status: doing
- deps: S6-13
- do: owners of tables, schemas and sequences (`OWNER TO`, `ALTER DEFAULT PRIVILEGES`), `GRANT` and `REVOKE` of rights and of roles, `SET ROLE`, roles in roles, `ALTER ROLE .. SET`, `CONNECTION LIMIT`, and users that aren't superusers. `has_table_privilege` and its like answer for real. Rights are checked when a statement is planned, and kept plans are checked again when rights change.
- done when: with random users, rights and statements, each gets what stock gives them, `42501` at the same places, and nobody reads or changes what they may not, also through `COPY`, `RETURNING`, error messages, kept plans and foreign keys.
- note: landed: owners, `OWNER TO`, `REASSIGN OWNED`, `DROP OWNED`, `SET ROLE`, roles in roles (`pkg/catalog/deeds.blood`, `bonds.blood`, `Session.act_as`), rights on objects and their defaults (`acl.blood` has the rules, `grants.blood` the statements), and **users that aren't superusers**, with a check wherever something is read or changed. What a new feature has to do for that is in `docs/server.md`: `Need` for a query's tables (`pkg/run/needs.blood`; `whom` is there for views), `guard_of` and `fee_of` for new kinds of statements and functions (`pkg/run/guards.blood`), and `pkg/catalog/guard.blood` for changes to the catalog. New statements belong in `pkg/marrow/rights_tests.blood` and `scripts/grant_scripts.py` too. Settings kept with `ALTER ROLE .. SET` and `ALTER DATABASE .. SET` are in `pkg/catalog/role_settings.blood`, and `Client.start_of` applies them at the login. `Front.lodge` counts sessions for `CONNECTION LIMIT`. What's left is S6-13f. Before this is `done` it needs the full set of tests.

### S6-13f The rest about roles
- status: todo
- deps: S6-13d
- note: the views `pg_roles`, `pg_user`, `pg_shadow` and `pg_group` are there (S6-14).
- do: `GRANT` on system tables and their views, which is `0A000` now; pgbouncer is often given `pg_shadow`. `information_schema` shows a user who isn't a superuser only what they have a right to. `\du`. Postgres's own roles, such as `pg_read_all_data` and `pg_database_owner`: granting one now says that the role doesn't exist. `ALTER DATABASE .. OWNER TO`.
- done when: `\du` works for every user, and scripts with these say the same as stock.

### S6-13e TLS
- status: doing
- deps: S6-13
- do: look at the choices first and write down the decision: Blood's own TLS, which isn't audited, a proxy in front that we document, or a library that is audited, for which Marrow would need FFI. Then certificates, `sslmode=require` and `verify-full`, and channel binding (`SCRAM-SHA-256-PLUS`).
- decided (2026-12-30): Blood's own, off until there's a certificate (`plan.md`, "Decided without asking"), and with TLS 1.2, which we add to it.
- parts, in this order:
  1. done: Blood reads the certificate and key files that OpenSSL writes (anomalyco/blood#13084 and #12953, branch `tls-certs` of our fork).
  2. done (2026-12-30): TLS 1.3 in the event loop, after `SSLRequest`, and direct as in Postgres 17. Handshakes run in threads of their own. Files loaded again without a restart. Other computers must use it, unless `--allow-plain`. `scripts/tls-check.sh` on Linux: `psql`, psycopg, node-postgres and Npgsql with `verify-full`, from the same computer and another, with an ECDSA and an RSA key, and what must fail does. The nearest tests pass on Windows, Linux and the Mac, where `psql` was tried too.
  3. TLS 1.2 for servers in Blood (anomalyco/blood#4160), branch `tls12` of our fork, read by a helper that didn't write it. To do: all of `pkg/tls` and the http tests, Linux, and the comparisons with OpenSSL and BoringSSL on 292de37a5. Then the pin after 360ab5062 takes it, and Marrow turns it on (written, with `--tls-min 1.3` to turn it off).
  4. done (2026-12-30): channel binding (`SCRAM-SHA-256-PLUS`), tried with all four, and with psycopg it stops someone in between who has a certificate that the client accepts. The docs show stunnel in front, tried with Marrow behind it.
  5. .NET on the Mac, which only knows TLS 1.2 by itself.
  6. done (2026-12-30): 1,000 logins with an RSA key, 50 at once, while someone else runs `select 1` all the time, on Linux: half within 0.1 ms as before, 99% within 0.7 to 1.0 ms instead of 0.35, the slowest 24 ms, no login failed. Two runs with nothing else in Docker.
- done when: `psql`, psycopg, node-postgres and Npgsql connect with `sslmode=verify-full`, also with TLS 1.2, and a client that can't is told why. 1,000 logins at once with an RSA key don't hold up others.

### S6-13g TLS keys leave no copies in memory
- status: todo
- deps: S6-13e
- do: Blood wipes the keys of a connection where they are, but a move can leave the bytes at the old place on the stack. A review saw such copies in the compiled code of the TLS 1.2 server, on the way of a handshake that succeeds and in `srv12_abort`, and TLS 1.3 in the same package is written the same way. Nobody gets in through that alone: it takes a second bug that shows memory, and then the connection's data can be read. Keep the secrets of a handshake and of a session in one allocation that moves only as a pointer, so that one wipe reaches all of them, for 1.2 and 1.3. Fix it in our fork, with an issue at `anomalyco/blood`.
- done when: a test looks through the stack and the heap after handshakes that succeed, fail and are given up, and finds none of the keys. The optimised code was looked at too. Logins cost no more than before.

### S6-13b Who sees which rows and columns
- status: doing (row-security)
- deps: S6-13, S6-3
- note: the user's idea (2026-12-27), off unless a table asks for it. Apps with many customers in one table rely on it, and so does what's built for Supabase, so the syntax is Postgres's.
- do: `CREATE`, `ALTER` and `DROP POLICY`, `ENABLE` and `FORCE ROW LEVEL SECURITY`, permissive and restrictive rules, `USING` and `WITH CHECK`, `current_setting` and `set_config` for who's asking, and `GRANT` and `REVOKE` for single columns. A rule such as `tenant_id = current_setting('app.tenant')` uses an index. An error, a constraint, a plan that's kept, `COPY`, `RETURNING`, a rollup or a function that fails must not tell of rows that a client may not see, apart from what Postgres's manual says can't be helped, which our docs repeat. Say so when a rule doesn't hold for the table's owner, which surprises people in Postgres.
- done when: with random rules, roles and queries, each client gets exactly what a query with the rule written out by hand gives, and changes only what it may.
- done so far: the rules themselves (`pkg/catalog/policy.blood`), and that everything goes by them (`pkg/catalog/ruled.blood`, `pkg/run/ruled.blood`): queries, changes, `MERGE`, `RETURNING`, `ON CONFLICT`, `FOR UPDATE`, `COPY`, kept plans, `row_security`, errors. `KIND=rules scripts/sql-diff.sh` compares random rules, roles and statements with stock, and `pkg/marrow/rows_tests.blood` runs statements with and without hidden rows, where any difference is a leak.
- left: queries in rules (after S6-9, with its numbers for tables), also in what a new row must hold to, whole rows as values in rules (they need one list of shapes for the statement and its rules, and a way to write them in dumps), the view `pg_policies` (after `systables`), and the same for views' own tables when they meet this: `Setting.must_be_ruled` refuses them until then.

### S6-13c Request context: which user and which trace a query is for
- status: todo
- deps: S4-2
- note: the user's wish (2026-12-27): programs connect as one database user for all their own users, so a database can't say who a query is for. It's for logs, tracing and security (S6-13b).
- do: a user id, a trace id and any labels, which belong to one transaction and are gone after it, so that a connection from a pool never carries one user's over to the next. Set by `SET LOCAL app.user_id`, by connection parameters, and by comments as OpenTelemetry's libraries write them (sqlcommenter, W3C `traceparent`), without another trip to the server. Comments aren't part of the key of a kept plan. Shown in the slow query log, in errors in the log, in `pg_stat_activity` and with who waits for whom. Rules read it with `current_setting`. A comment counts only for logs, never for security: who can add to the SQL can add a comment. Look at a signed token that the database checks itself and that holds until the transaction ends, so that even an SQL injection can't become someone else. Limits for its size, and what's in it is cleaned before it's logged.
- then: spans for OpenTelemetry (waiting, reading, committing), if they cost nothing when nobody asks; and an audit trail of who changed which row, without triggers.
- done when: psycopg, node-postgres and an ORM with OpenTelemetry show up in the log with their users and traces, with no change to the program but its settings; a random mix of users over few connections never sees another's context; and it's measured that queries without one are as fast as before.

### S4-3c2 `pg_get_constraintdef` and `pg_get_indexdef` in SQL
- status: done
- deps: S4-3c, S4-3c1
- do: the functions that give definitions, answered by the clerk with the statement's own snapshot, as names are. `col_description`, `obj_description` and the like say null until there's `COMMENT`.
- done when: they give the same as stock for random tables, also in a query over all of `pg_index`.
- note: `Reader.definition` (`pkg/catalog/objects.blood`), asked by `Client.define`, which takes more memory as a text needs it. `pg_get_functiondef` is null for a number that's no function and `0A000` for ours, which have no SQL.

### S4-3c3 System tables looked up for each row
- status: todo
- deps: S4-3c
- do: a join with `pg_attribute` or `pg_class` by number, or a subquery that depends on the row outside, reads the whole system table once, or once for each row. With thousands of tables, look the object up by its number, and find `relname = '..'` by name.
- done when: `\d` of one table takes as long with 10,000 tables as with 10.

### S6-14 System tables for ORMs and `\d`, `EXPLAIN`
- status: doing (systables)
- done so far: the system views and `information_schema`, written as queries of our own over the system tables (`pkg/catalog/system_views.sql`, `docs/system-tables.md`).
- deps: S4-3c, S6-3, S6-9
- do: What `psql`'s `\d` family, `pg_dump`, SQLAlchemy, Django and the apps of S4-2d ask for. `EXPLAIN` shows our own plans.
- done when: each of those runs its own checks or migrations against Marrow.

### S6-14c `EXPLAIN`, also of a prepared statement and as JSON
- status: doing (all written; testing waits until every feature is, see "not tested")
- deps: S6-14
- do: `EXPLAIN` of our own plans as text and with `FORMAT JSON`, also `EXPLAIN .. EXECUTE name(..)`. About 4 to 6 days for a person. A plan is compiled programs and places of columns, so nothing keeps what a column is called or how an expression was written: each kind of step (`pkg/run/steps.blood`) and each statement that changes rows needs its output as text.
- note: sqlx sends `EXPLAIN (VERBOSE, FORMAT JSON) EXECUTE sqlx_s_1(NULL, NULL)` for `query!`, `cargo sqlx prepare` and `describe`, and gives up when it fails. It reads `Join Type`, `Parent Relationship`, `Output` and `Plans`: a column of the top `Output` may be null if the same text is in the `Output` of a `Full` join or of the `Inner` child under a `Left` or `Right` one. An `Output` that's wrong or left out makes it say "never null" of a column that can be, so don't answer for some kinds of statements only.
- landed: `docs/explain.md`. `scripts/explain-diff.sh SEED COUNT [KIND]` turns the plans of random queries back into queries and compares the rows. No costs, since we don't work any out, and no `ANALYZE` (S6-14j). A new kind of step or expression needs its text in `pkg/run/explain.blood` or `pkg/expr/told.blood`, or it shows as `?`, which that script reports.
- **not tested (2026-12-30, testing waits until all features are written):**
  - `apps/sql_diff`: 127 of 130 tests passed on an older commit. The other three check how much memory a join takes, and plans are bigger now (`run.Plan` 4,288 bytes, `run.Step` 1,280). Their limits in `join_tests.blood` were raised to match, but the tests weren't run again. The limit of "a join by key reads the whole table once that's cheaper" is the one to look at: it now allows for a plan, which is our guess at why it failed.
  - Not run on this commit: `pkg/calls`, `blood lint`, Linux, the Mac, `scripts/explain-diff.sh`, `scripts/compat.sh sqlx` and fuzzing. Before main was merged in, about 28,000 random plans matched and 42 of sqlx's 43 steps did.
- done when: sqlx's steps "describe" and "queries checked while compiling" (`compat/sqlx`) give the same as stock, also for left, right and full joins, and random plans show each step's columns as they are.

### S6-14j `EXPLAIN ANALYZE`
- status: todo
- deps: S6-14c
- do: run the statement and say of each step how many rows it gave, how often it ran and how long it took, with pages read and what went to the temporary file for `BUFFERS`. Also `SUMMARY`, `SETTINGS`, `MEMORY`, `WAL` and `SERIALIZE`. `docs/explain.md` has what works without.
- note: a statement that isn't explained mustn't get slower by it.
- done when: on random queries the rows of each step are those that its query gives (`scripts/explain-diff.sh` makes it), a statement that changes rows does so, and `pgbench` runs as many instructions as before.

### S6-14d `DO` with PL/pgSQL
- status: todo
- deps: S6-14
- do: anonymous blocks in PL/pgSQL, properly: variables, IF, loops, PERFORM, INTO, EXECUTE, RAISE, blocks with EXCEPTION, each a savepoint. Nothing that only knows one tool's text. Until then `DO` is `0A000`.
- decided: a real one that grows, of which this is the first part (`plan.md`, "Decided without asking"). It comes right after S6-14c and before S6-14e. It changes no file format.
- note: `dotnet ef database update` and `Migrate()` of Entity Framework Core (Npgsql) send one before the first migration, in a transaction that has begun with READ COMMITTED, so no migration of theirs runs without it: `DO $EFHistory$ BEGIN IF pg_catalog.to_regclass('"__EFMigrationsHistory"') IS NULL THEN BEGIN CREATE TABLE IF NOT EXISTS "__EFMigrationsHistory" (migration_id character varying(150) NOT NULL, product_version character varying(32) NOT NULL, CONSTRAINT pk___ef_migrations_history PRIMARY KEY (migration_id)); EXCEPTION WHEN duplicate_schema OR duplicate_table OR duplicate_object OR unique_violation THEN NULL; END; PERFORM 1 FROM pg_catalog.pg_class LIMIT 1; END IF; END $EFHistory$`.
- also: what it doesn't know is `0A000` when the block is read. Behaviour is read in Postgres and Ferrogres, but the design is our own, for steps that stop and go on.
- done when: the 11 steps of `compat/efcore` that wait for it give the same as stock, and so does the script of `migrations script --idempotent`; a set of blocks and random ones give the same as stock; its parser has a fuzz test; and a block that never ends, one that calls itself through `EXECUTE`, one that builds a huge text and a cancel in the middle each end as they should while other clients go on.

### S6-14g Functions of your own
- status: todo
- deps: S6-14d
- do: the second part of PL/pgSQL (`plan.md`): `CREATE FUNCTION`, `CREATE PROCEDURE` and `CREATE OR REPLACE` in PL/pgSQL and SQL, `DROP FUNCTION`, called by itself with `SELECT f(1)` and `CALL`. Rights to run them, what they need when a table goes, `pg_proc`, `pg_get_functiondef` and `marrow dump`. **The catalog's format goes up: ask before starting.**
- done when: `diesel setup` works in a new project (step "setup as in the guide" of `compat/diesel`), random functions give the same as stock, and a dump brings them back.

### S6-14h Triggers
- status: todo
- deps: S6-14g
- do: the third part: `CREATE TRIGGER` before and after, for each row or statement, with `NEW`, `OLD`, `WHEN`, `UPDATE OF` and `TG_OP` and its like, `ALTER TABLE .. DISABLE TRIGGER`, and `INSTEAD OF` for views. A statement stops halfway, lets the function run and goes on from its place. `NEW` and `OLD` are whole rows, as in S6-10h.
- done when: a trigger made by `diesel_manage_updated_at` sets the column, random triggers on random changes, also with foreign keys, `ON CONFLICT` and `MERGE`, give the same as stock, and one that sets itself off without end is an error and not a crash.

### S6-14i Functions anywhere in a query
- status: todo
- deps: S6-14g
- do: the fourth part: functions of your own in any expression, in defaults, checks, indexes and rules about rows as far as Postgres allows it, and those that give rows (`RETURNS SETOF`, `RETURNS TABLE`, `RETURN NEXT`, `RETURN QUERY`).
- done when: random queries that call random functions give the same as stock, one that waits or never ends holds up nobody else, and a query without them is as fast as before.

### S6-14f `CREATE DATABASE` and `DROP DATABASE`
- status: todo
- deps: S6-14
- waits for: the user's answer to "Several databases" under "To decide" in `plan.md`.
- do: what's decided there. Prisma's `migrate dev` works meanwhile with a second Marrow server as its shadow database (`docs/compat.md`).
- done when: the steps "prisma migrate dev" and "made without migrations" of `compat/prisma` and `compat/efcore` give the same as stock.

### S6-14e `pg_stat_activity`
- status: doing
- deps: S6-14
- do: who is connected, since when, from where, as what application, in which state and with which query, seen by others as rights allow. What a session is doing is only known to the thread that serves it (`Seat` in `pkg/front/host.blood`), so it needs a list that all threads can read, kept without slowing down small queries, with the memory for query texts counted. Until then it's `0A000`: no rows that are made up.
- why: **pgAdmin can't connect without it.** The fourth thing it asks is `pg_stat_gssapi`, one row for each session.
- note: Laravel's `php artisan db:show` counts its rows and fails without it, with and without `--counts`.
- done when: `compat/laravel` gives the same as stock, and with many clients on many threads each row is what that client is doing or just did.

### S6-14k `pg_cancel_backend` and `pg_terminate_backend`
- status: todo
- deps: S6-14e
- do: stop another session's query, or the session, by its number in `pg_stat_activity`. Superusers may stop anyone, others themselves and the roles that they're a member of. Both are `0A000` until then. The server has a way to reach a session's thread already (`Front.cancel`, `Posts.tell`), and the library has none.
- why: whoever sees a query that hangs, or a forgotten transaction that holds a lock, wants to end it. Test runners do it to all others before they drop a database.
- done when: both do in the server and in the library what they do in stock, for a session that's idle, runs, waits for a lock, sleeps or commits, and nobody can stop whom they mayn't.

### S6-14b `ltree`: paths in a tree
- status: todo
- deps: S6-4, S4-3g
- note: the user's wish (2026-12-27); they wrote "ptree", read as `ltree`.
- do: `ltree`, `lquery` and `ltxtquery` as in Postgres's own extension, with their operators and functions, and `create extension ltree` accepted. A plain index finds all below a path by its start; decide whether `lquery` needs one of its own.
- done when: random paths and queries give the same as stock with the extension.

### S6-15 Search by words, with BM25
- status: todo
- deps: S6-4, S6-10
- note: the user's idea (2026-12-27); what it covers is in `plan.md`.
- do: first a short design in `docs/search.md`: how the index is written (names from extensions people know, such as `using bm25`), its layout on our pages, how totals that BM25 needs stay right with many transactions and old snapshots, and how updates stay cheap. Then tokenizers (Unicode words, stems for the common languages, n-grams, Chinese and Japanese), several columns with weights, phrases, prefixes, typing mistakes, the best N without scoring everything, and highlighting.
- done when: rankings equal a simple model that scores every row, on several threads and through crashes; a search in a transaction finds exactly the rows its snapshot shows; and every reader of bytes has a fuzz test.

### S6-16 Search by meaning, with vectors
- status: todo
- deps: S6-4, S4-3g
- do: `vector(n)`, half precision and sparse vectors with `pgvector`'s text and binary forms, operators and functions. Exact search first, then an index for the nearest ones that takes changes and rollbacks, with `WHERE` conditions that don't lose results. Look at the choices (HNSW, IVF, graphs on disk) for a database much bigger than memory, and write the decision down.
- done when: `pgvector`'s clients for Python and Node work unchanged, exact search equals `pgvector`'s, and the share of true nearest ones that the index finds is measured and tested.

### S6-17 Both searches in one query
- status: todo
- deps: S6-15, S6-16
- do: merge the rankings (reciprocal rank fusion and weights), a function that cuts long texts into pieces by tokens, and a whole example program.
- done when: the example searches real documents by words, by meaning and by both.

### S6-18 Postgres's own text search
- status: todo
- deps: S6-15
- do: `tsvector`, `tsquery`, `to_tsvector`, `ts_rank`, `@@`, configurations and `GIN` indexes for them, on S6-15's parts.
- done when: random texts and queries give the same as stock.

### S6-21 Tables made for time series
- status: todo
- deps: S6-2, S6-4, S6-10
- note: the user's idea (2026-12-27): choices at `CREATE TABLE` that make a table better at one job than Postgres is.
- do: first look at how others do it (TimescaleDB, ClickHouse, DuckDB, InfluxDB, SQLite's own tricks) and write the design down: the options in `WITH (..)`, blocks of rows by time, when a block is turned into columns and compressed, late and changed rows, isolation, recovery, backups, and what it costs. Then build it: appending in blocks, a smallest and largest value for each block so that a query skips most of them, compression made for times, numbers and repeated text, and `time_bucket`. Split it once the design is there.
- done when: the storage tests with crashes, random changes and model checks run on such tables too, every query gives the same rows as on an ordinary table, and both are measured side by side: rows written each second, size on disk, and a day's average over a year of data.

### S6-22 Rollups that keep themselves up to date
- status: todo
- deps: S6-21, S6-9
- note: also useful for ordinary tables: counts and sums are slow in Postgres because it reads every row.
- do: a summary by hour or day that's changed in the same transaction as the rows, so it's never stale or wrong after a rollback. Choose how it's written, starting from `CREATE MATERIALIZED VIEW .. WITH (..)`. Many writers that change one group mustn't wait for each other until commit. Late rows, changed and deleted rows, and keeping rows for 90 days but their summary for ever.
- done when: with random changes, rollbacks, crashes and many writers, the summary always equals the query it stands for.

### S6-18b Databases in memory
- status: todo
- deps: S4-1f
- note: the user's idea (2026-12-27), see `plan.md`. `std.sys.MemFs` won't do as it is: each close goes through every handle that was ever opened.
- do: a layer for `std.sys.Fs` that keeps files as blocks in memory and counts them in the budget. `:memory:` for the library, the shell and `marrow serve`; each `open` gets its own. The docs explain how a Blood program puts in storage of its own.
- done when: the library's and server's tests also run on it, a full one gives `53100` or `53200` and goes on, and closing it gives all of its memory back.

### S6-23 `mlib`: Marrow inside programs in other languages
- status: todo
- deps: S0-D, S6-18b, S4-3c
- note: the user's idea (2026-12-27), "a mlib like pglib to do the same thing". Today only Blood programs can use Marrow without a server. PGlite does this for Postgres in JavaScript, and bloodgres aims at it too.
- do: a small C interface (open, close, query with values, prepare, step, cancel, the last error with its SQLSTATE) in a package of its own, built with `blood build --emit cdylib` and `staticlib` and a generated header. A second entry takes and gives Postgres's wire messages, as PGlite does, so that existing drivers and ORMs run on it without a socket. Then packages: npm (Node first, the browser with the WebAssembly work under "Later") and Python. Ours has what PGlite doesn't: many connections at once, and no Postgres inside.
- rule: `@export` counts as FFI. The engine's packages stay without it; only this one has it, and no `std.Unsafe` where Blood lets us do without. A mistake inside must come back as an error, not end the caller's process: Blood's libraries return zero after a trap, so test that with a program that makes one happen.
- done when: the same tests as the Blood library's pass from C, Node and Python on all three systems, memory is given back on close (address sanitizer), and wrong use (null, a closed handle, two threads) gets an error.

### S6-19 `marrow lint`
- status: todo
- deps: S6-14, S6-18b
- note: the user's wish (2026-12-27); what these tools are is in `plan.md`.
- do: errors from the parser and, with `--db FILE` or migrations that are run on an empty database in memory, from the types. Then rules, each with a name, an example and a way to switch it off in a comment (the lexer skips comments today, so let it hand them over), such as `update` or `delete` without `where`, `= null`, `not in` with a query that can give nulls, `limit` without `order by`, joins without a condition, conditions that can't use an index because of a cast, foreign keys without an index, `timestamp` where `timestamptz` is meant, and changes to big tables that lock out others. `--fix` only where the meaning stays the same. `--json`.
- done when: each rule has tests for what it finds and what it must leave alone, `--fix` never changes an answer in random tests, and it exits 1 only for what's surely wrong unless asked to be strict.

### S6-20b `marrow schema`, for people and for AI
- status: doing (all works, tested on Windows; it waits for the full set)
- landed: `marrow_schema()`, `marrow_find()` and their `_json` forms in `pkg/catalog/outline.blood` do the work, a few tables at a time, and the command only asks them, so a file, a server and any driver get the same. `scripts/schema-same.sh` checks that. New kinds of things (views, enums, domains) must be added to `Outline`, `Subject` and the JSON. `marrow guide` will be named in the first line once it's there (S6-20).
- deps: S0-E
- note: the user's wish (2026-12-27): an AI that writes code for a database should learn its tables with one command, not with a series of queries. It reads our own catalog, so it needn't wait for the system tables. `S6-20` builds on it.
- do: `marrow schema FILE` lists every table in a few words each: columns, types, keys, what's unique, checks, defaults and what refers to what. `marrow schema FILE users posts` says all about those, and `--find email` finds tables and columns by a part of their name. Short text by default, since an AI pays for each word, and `--json` for programs. It never shows rows unless asked with `--sample N`, because they may be private. It changes nothing in the file.
- do: also for a database that a server has open, since a file can only be open once: given `--port 5432` in place of a file, it asks the server, which answers with the same code.
- do: it says what version made the file, and names `marrow guide` for the SQL that works.
- done when: a schema of 200 tables is listed on a page or two, the JSON has everything that `marrow dump` writes about tables, both ways of asking give the same, and an example is in the README.

### S6-20 `marrow docs` and `marrow guide`
- status: todo
- deps: S6-14
- do: `COMMENT ON`, kept in the catalog and shown to `\d+`. `marrow docs FILE` writes tables, columns, types, keys, references and comments as Markdown or JSON. `marrow guide [TOPIC]` has the statements, types and functions we support, what's refused and what differs from Postgres, made from the same tables the binder uses so that it can't fall behind.
- done when: every example in the guide is run as a test, and every function and type the binder knows is in it.


## Step 5: connections, speed and go/no-go

After step 6. No benchmarks and no connection tests before it.

### S2-8c Small databases that start small, and a warning before the disk is full
- status: done
- deps: S2-8b
- note: the disk reserve made a new, empty database 9 MB (11 after its first change); it was 1. The user asked for a much smaller start, a setting and a warning (2026-12-27): the next helper that's free does it.
- do: log regions, history blocks and slots that start small and grow with the database, so that what's set aside is in proportion to what one change can need there. How much, and whether at all, belongs to the kind of storage and not to the engine (the user's point, 2026-12-27): nothing for a database in memory (S6-18b), little or nothing in a browser, where zeros would use up the site's quota. A setting for how much is set aside, down to nothing. With nothing, a full disk may stop all changes until there's room, but still loses nothing. At most once a minute, after a write, look at how much disk is free, and warn in the log while there's still time. Blood can't ask for free disk space, so add that in our fork first (S0-B).
- done when: a new database with one small table takes about 1 MB, all tests of a full disk pass from that size up and with every setting, a database in memory writes no zeros ahead, and the warning comes before the first refused change.
- note: a new database takes 1.2 MB after closing (it was 9 to 11), and one with 100 MB of rows 115 MB. Closing also deletes old versions and spare blocks that nobody needs. A page damaged for good no longer keeps the database from opening (R45). The warning goes by whether a file can still grow; by free space is S2-8e.

### S2-8e Warn by free disk space
- status: todo
- deps: S0-B
- do: `std.sys.Fs` can't tell how much room is left on a disk (anomalyco/blood#3692). Add it in our fork, and warn once less than a settable part is free.
- done when: the server warns before a file can't grow, tested with a pretend disk that fills up, on Windows, Linux and the Mac.

### S2-8f Pages that stay nearly empty
- status: done
- deps: S2-8b
- did: pages that ran nearly empty and couldn't be merged at once are remembered (`pkg/store/sparse.blood`), and the desk's sweeper goes back to them. `VACUUM` goes through every page of a table and its indexes (`Store.go_round`, `pkg/run/rounds.blood`) and finds what a crash or a very big rollback left. Cleaning reads old versions from disk a block at a time (`pkg/store/near.blood`): it opened the file for each one, so after a big delete it fell behind for good.
- measured (2026-12-29, Windows, `--memory 14`, 80,000 rows of 230 bytes with two indexes, before and after): a queue after 20 rounds has 4,767 and 2,517 pages of 8 KB in its table (2,509 at the start). Deleting everything each night, the file has 157 MB and 84 MB after 4 nights. `VACUUM` of a table that the old code had left took 0.4 s, and a write beside it 4 ms at most. Deleting is as fast as before, with one client and with eight.
- know: the list is only in memory and takes at most 64 KB, from the budget. A page with changes of an open transaction isn't merged, so that a rollback on a full disk has room.

### S2-8h A big rollback reads the disk once for each row
- status: todo
- deps: S2-8f
- do: once a transaction's old versions are only on disk, a session asks a reader for each one (`Desk.ask` with `.Old`), and that opens the file every time. Rolling back a delete of 80,000 rows with two indexes took 60 s with the default memory and 1.6 s with 1000 MB on Windows, 3 to 5 s and 0.2 to 2 s on Linux (2026-12-29). `Near` already does this for the sweeper. A reader could keep one too, but only read more than one row if whoever asks goes backwards through the file: readers of a snapshot need single rows from anywhere. Its memory is taken from the budget. S2-8i probably has the same cause: a file that's opened anew for each block or old version. Look at both together. S2-8k is the same for queries.
- done when: that rollback takes at most twice as long as with enough memory, and single old rows are read as fast as before.

### S4-1j Cleaning that meets a damaged page
- status: todo
- deps: S4-1i
- do: cleaning up after a commit that needs a page damaged for good waits for the next opening. Find out what it does while the database is open, and test it.
- done when: one damaged page costs only its own rows and room, and cleaning goes on with everything else.

### S2-8j `Store.trace` that knows the transaction's own changes
- status: done
- deps: S6-7
- `Store.trace` finds where a row went since a snapshot, and passes over the caller's own changes. So a statement mustn't ask it about a row that its transaction has changed itself before: it would get the row as it was before that. Three places got that wrong before 0.2.0: `UPDATE` and `DELETE`, `MERGE`, and `SELECT .. FOR UPDATE`. Now each of them makes sure of it, some by a check and some because it can't happen.
- done when: the caller tells its transaction, and trace gives the newest version if that's the transaction's own from an earlier step; no caller has to know; and a test for each kind of statement that comes to such a row fails if trace doesn't do it.
- note: `trace` takes a `View`, with the caller's transaction in it. The three callers still don't look again when someone only holds the row, because there's nothing new to see, so no statement gets to `trace` with a row that it changed itself. To see that they needn't know, those checks were taken out once: `foreign_tests` (`UPDATE`, `DELETE`, `MERGE`) and `apps/sql_diff/lock_tests` (`FOR UPDATE`) then pass, and fail with the old `trace`. The model in `trail_tests.blood` has it for good.

### S2-8l An update sees that a unique key is held before it changes the row
- status: done
- deps: S2-8j
- do: whoever changes or deletes a row waits for those who keep one of its other unique keys only when it comes to that index, after it has changed the row. If the one it waits for then wants the row too, that one gets `40P01`, where Postgres lets it go on and the other one waits or fails. It takes a second unique column (`homes (id primary key, code unique)`) and one of these: `FOR KEY SHARE` by hand beside a change of `code`; or a new child whose foreign key refers to `code`, beside a delete of the parent or a change of `code`. Foreign keys to the primary key are right (`pkg/marrow/overtake_tests.blood`). Perhaps as Postgres does: a foreign key's check keeps the row too, and an update takes `.Update` when a unique value really changes, not just because its column is set (ORMs set them all). First of the tasks about locks.
- done when: the test has the foreign key to `code` and `FOR KEY SHARE` with each of its changes, whoever holds the row goes on in all of them, the pairs beside stock show nothing new, and updates that change no key are as fast as before.
- note: all unique keys of a row are held at the row now (R58 in `docs/storage.md`; the choice is in `plan.md`), and `FOR KEY SHARE` and foreign keys no longer hold index entries. An update counts as one of keys only if a value really differs. Tests: `queue_tests`, `overtake_tests`, `foreign_tests`, `keys_tests`, the model in `holding_tests`; each of three faults put in on purpose makes some of them fail. Beside stock (6,258 random scripts about foreign keys and locks) nothing differs that didn't before. Instructions for each statement: an update without keys -0.1%, one that sets every column to what it was +0.3%, one that changes another unique key +1.8%, a new row that refers to such a key +3.3%. `CREATE INDEX` waits for all who hold rows of the table, where Postgres lets some of them be. The line about deadlocks in `docs/releases/0.2.0.md` can be left out of the notes of the release that has this.

### S2-8g A store that checks itself in tests
- status: todo
- deps: S2-8b
- do: a build option or a test layer that has the store compare its slots with the page map after each write, checkpoint and opening: every used slot has exactly one page, list or map page in it, unchanged map pages in memory are what's on disk, and after a checkpoint none counts as changed. Branch `slot-check` has it built in for good, which is why it's not merged; `slots_wrong` and `notes_hold` in `slots_walk_tests.blood` are its core. Whatever changes storage next runs with it from the first day.
- done when: it's off in every release build and costs nothing there, one command runs the seeded tests of `pkg/store`, `pkg/catalog`, `pkg/marrow` and `pkg/desk` with it, and it notices when `write_some` no longer passes over map pages and the guards in `write_out` and `write_map` are gone.
- note: found in the first runs, so nobody has to find it again. A damaged map page is right after a fault that spoils the disk (`Damage`, `LostWrite`, `MisplacedWrite`). A frame's page number and its bytes must be read under one lock, or a client thread swaps the page in between. Only index 0 exists on the top level. It must not mark pages as used, or it changes what's pushed out of memory. The tests that try every crash in turn need more than 30 seconds with it.

### S2-8i Temporary and history files are slow on Windows
- status: todo (the first speed task for Windows after 0.2.0)
- deps: S2-8
- do: keep a handle open for the temporary file (`Temp.carry_out`) and for each history file, instead of opening them for every block or old version. On Windows each opening after a write costs milliseconds, probably because what scans files for viruses looks at the whole file again; that wasn't checked with it off. S2-8h (rolling back a big change) probably has the same cause: undoing 80,000 deletes took 60 s on Windows and 3.3 s on Linux, and it opens the history file for each old version. Look at both together. S2-8k (long queries) gains from it too.
- to know: Blood opens files on Windows so that they can still be deleted, and on NTFS the name is gone at once. Where a disk can't do that, such as exFAT, the name stays until the last handle is closed, so making a file of the same name again could fail. On every system a deleted file keeps its disk space until then, so close the handle before deleting, or space that was given back isn't there. `trim_temp` may cut through the same handle, but no helper may be writing past the end at that time (`TempList.cut` sees to that; history has `cut_history`). A handle that failed must be opened again.
- done when: a sort of 18 MB with little memory takes about as long on Windows as on Linux, files are deleted and cut as before on Windows and Linux, also while a helper writes and when the database closes, and the tests with crashes and full disks pass.
- note: measured 2026-12-29 on this PC. A `GROUP BY` on 864 rows with texts of 9,000 characters takes 4.2 s, of which the processor works 0.8 s; on Linux 0.17 s, stock Postgres there 0.08 s. Without Marrow, 18 MB in blocks of 64 KB: 1.2 to 1.5 s when the file is opened for each, 0.01 s with one handle.

### S2-8n A repeatable read and tables that others change: what's left
- status: todo
- deps: S2-8j
- do: rule R57 (`docs/storage.md`) holds, and a8094's review couldn't break it. Smaller things from that review, and one that a1c8 saw. 1. Nothing holds a caller of `Store.lock_as_it_is` to the reason it gives, above all `.AsksLater`: let the type force it, so that `Change` can't begin its tasks without having asked. 2. `40001` though the table is the same, because the other transaction only held it strongly and changed something else: `LOCK TABLE t IN SHARE MODE` and then `CREATE TABLE`, `ADD COLUMN IF NOT EXISTS` of a column that's there, or an index that was undone with a savepoint. 3. Another transaction makes a schema after the snapshot, and this one makes a table in it. That works, but the table can't be found until the `COMMIT`: it should work or give `40001`. 4. The list of tables that changed (`Changing`) isn't counted against the memory budget. It keeps 4,096 at most, which should be 100 to 200 KB (not measured).
- done when: a caller that forgets the check doesn't compile or fails at once, and tests show that none of these gives `40001` without need or a table that can't be found.

### S2-8m Open a database whose log lost a region's headers
- status: todo (after 0.2.0)
- deps: none
- note: builds from `main` between 0.0.1 and 0.2.0 could lose both headers of the region where the log starts, by a kill or a failed flush while closing and then a power cut. No release can (R56 in `docs/storage.md`). The database is then refused with "the database's log is missing", though all batches are still there: shown for all 86 cases that the test "a region that was copied while the file was cut .." finds in the code before the fix (2026-12-29).
- do: each batch says which place in the log it is, which epoch and which database, so a region without headers can be known by its batches. Do it only where it's sure: every batch from the checkpoint on is there, in one epoch, and nothing contradicts it. Otherwise refuse as now, but tell a log that's there without its start from one that's missing or another database's.
- done when: those 86 cases open with every commit, a foreign, cut or older log is still refused, and the fuzz tests of opening cover it.

### S2-8k A long query beside many writers reads several old versions at once
- status: todo (after 0.2.0)
- deps: S2-8h
- do: a query that needs a row as it was goes back through its old versions, and once they're only on disk it stops and asks for each one by itself. What others commit meanwhile gives the rows it hasn't got to yet more versions, so a long query beside writers that never pause falls further and further behind. It keeps its place and does end. Find a way to get more with one read: the versions of a row that lie in the same block, those of the next rows on the page, or a short cut past versions that no snapshot needs any more. S2-8h (a rollback reads one at a time too) and S2-8i (the file is opened for each) are of the same family: look at the three together, handles first.
- measured (2026-12-29, `apps/sql_diff/moment_tests.blood`, seed 3, pages of 4 KB, 64 of them in memory, history spilled often): `select count(*), sum(v)` of 1,024 rows stops 106 times when nothing is committed meanwhile, 1,267 times with 40 commits. Reading all rows: 3,678 times with 40 commits, 1,126 with 7. With a commit after every third stop and no limit it hadn't ended after 966 commits and 3,040 stops. This counts stops with a very small memory: it says nothing yet about time with real settings, so measure that first.
- done when: `docs/speed.md` has a long query beside eight writers with the default memory, before and after and beside stock; the count above with 40 commits stops at most a third as often; and single old rows are read as fast as before.

### S2-9b Backups that get along
- status: todo
- deps: S2-9, S4-1, step 6
- do: a speed limit for backups, because changes fell to 32 to 81% of their speed during one; measure what a plain `cp` does to them. A `marrow verify` command that reads every page of a database or backup and names the table a damaged page belongs to. A test of R27 with threads that are stopped at chosen places.
- done when: the slowdown with and without the limit is in `docs/speed.md`, and R27's test fails without R27.

### S3-6c Long lists take less memory
- status: todo (after 0.2.0)
- deps: none
- note: measured on the Mac, optimised, idle, with the default memory (2026-12-29). `a IN ($1, ..)` with 32,767 parameters took 23 to 30 MB and 0.7 to 0.8 s, and with as many literals 24 to 38 MB and 0.03 to 0.2 s. 65,535 and 100,000 gave `53200`. `= ANY($1)` with 100,000 took 20 to 36 MB. The tree needs 40 bytes for each element, 80 with the room that its lists grow by, plus the text. But `parse_within` reckons `TOKEN_COST` (256 bytes) for each token before it reads, so 512 for an element and its comma. That's 33.5 MB for 65,535 elements, about all that one client may take there.
- do: a price for each kind of token, still held to the worst case by the tests in `pkg/sql/limits_tests.blood`; a comma can't add as much as a name. Measure what the finished plan takes for each element, which isn't known yet. Measure why a parameter takes about 20 µs, up to ten times as long as a literal.
- done when: 65,535 parameters, the most that the protocol allows, work on an idle server with the default memory, and the notes say what they take.

### S3-6d More memory asked for than there is
- status: todo (after 0.2.0)
- deps: none
- note: found by giving every option its largest values (2026-12-29). With `--memory 65536` on a computer with 2 GB, Linux ends the server at the start (exit 137) and nothing says why. With 4096 it starts and is ended once it's used. Nothing committed is lost. The docs say to give it less. Blood has no way to ask how much memory there is, nor a container's limit (anomalyco/blood#5755).
- do: ask for it in our fork's std on Linux (the container's limit too), macOS and Windows. Refuse to start with more than that, in `marrow serve` and in the library, and say both numbers.
- done when: tests in a container with a limit, and one on each system, show the message instead of an end without a word.

### S3-6e Old names of languages
- status: todo (after 0.2.0)
- deps: none
- note: `--collation iw` is refused as unknown since 0.2.0, and so are `in` and `mo`. ICU takes them for `he`, `id` and `ro`, their names today.
- do: take CLDR's list of language aliases into `pkg/collate` with the other data, and look a name up there before it's refused. Say the new name in the catalog.
- done when: every alias in that list that stock Postgres 19 accepts sorts here as it does there, and a test goes over the whole list.

### S3-6f Two untyped literals in an `IN` list with arrays
- status: todo
- deps: none
- do: `SELECT '{1}' IN ('{ 1 }', ARRAY[2])` is true here and false in stock. If the left side and an item are both literals without a type, stock compares those two as text and only the others as arrays; we take the type that the whole list has in common. Found on 2026-12-30 with 6,000 random lists: only then do they differ. A column, a typed value or a parameter on the left and lists of single values are the same as in stock.
- done when: those two are compared as text, also in definitions, or `docs/` says what we do and why.

### S3-6b Plans for queries with other literals
- status: todo
- deps: S3-6, S4-1, step 6
- do: `where a = 5` and `where a = 6` have different texts, so each is planned anew. Drivers that send parameters don't need this, `pgbench` in simple mode does. Look a query up by its shape, with its literals as parameters, where that can't change the answer or an error (`LIMIT`, `'now'`, types that follow from a literal's size, positions in errors). Measure with the server first whether it's worth it.
- done when: the comparison with stock runs through it, and its gain is in `docs/speed.md`, or a note there says why it isn't worth it.

### S4-1b Many connections
- status: todo
- deps: S4-1, step 6
- note: a rollback of many changes, a big sort in memory and a checkpoint still hold up their loop or thread until they're done. Blood tells the number of CPUs only through FFI, so `--loops` is an option. What a seat and a chair cost (`SEAT_COST`, `CHAIR_COST` in `pkg/front`) is a guess to be measured.
- found: 100,000 clients that logged in fit in a 1 GB container (`docs/speed.md`; a VM and a quiet machine are missing). 10,000 clients of `pgbench` that read work without errors. When each changes a row in a transaction, with `--memory 512`, thousands get `53200` and a few `72000` (`snapshot too old`), so measure what a chair really takes and let work wait for memory instead of failing.
- also: when a statement has to wait (`Next.Park`), what its pipeline answered so far goes out in a send of its own, so a prepared commit costs two sends and wakes the client twice. Keeping it in `Conn` until the next answer, as stock does, should save that. Measure it.
- do: one event loop per core, and queries that wait (row lock, commit flush, slow client) set aside without blocking their loop.
- done when: 100,000 idle connections stay open in a machine or VM limited to 1 GB with no swap (stock Postgres: 383), and still answer queries; memory per connection, kernel included, is in `docs/speed.md`; 10,000 active clients work without errors; the next connection past the limit gets `53300`; and one stuck client or lock never delays the others. A container's own memory count leaves out most socket memory, so measure the whole machine.

### S5-1 Race stock Postgres **DECISION**
- status: todo
- deps: S3-6, S4-4, S4-5, S4-6, S2-9, step 6
- found (2026-12-28, a rough sample on a busy machine, `docs/speed.md`): stock is 2 to 5 times faster at nearly everything. Look first at a small join by key (0.7 ms) and at a lookup over the network (0.1 ms, where the library needs 2 us): both are what every app does most.
- do: run every ACID and low-resource test, then `pgbench` lookups and writes at 1, 8 and 32 clients with full durability on, against stock Postgres 19.
- done when: the results are in `docs/speed.md`, and the choice to carry on or tune more is in `plan.md`.

## Later
- **S7 Moving in:** `marrow import postgres://...`.
- **Linux on ARM:** build and test in an ARM container (the Mac has Docker), before any claim that it works there. Then a 64-bit Raspberry Pi: a Pi 5 should run the normal build, a Pi 3 or 4 needs `BLOOD_CPU=generic`, and SD cards are a hard test of flushing. 32-bit boards are out, because Blood doesn't support them.
- **Connection race:** before claiming more than "far more than stock Postgres", hold idle connections in 1 GB on other SQL databases and on Postgres behind PgBouncer, measured the same way.
- **S8 Testers:** downloads, a "what works" page, a one-command bug report and long comparison runs.
- **In a browser** (the user's idea, `plan.md`): first try a WebAssembly build of the library with files in memory (S6-18b), to see what doesn't build and how big it is. Then storage in OPFS and IndexedDB, in a package of its own because it needs JavaScript calls.
- **Temporary files on a slow disk:** measure reading ahead and block sizes (S3-4d reads and writes one block at a time).
- **Ideas:** time travel, backups of only what changed, page compression and grouped writes, automatic restart, and one crash per query once [Blood issue 3113](https://github.com/anomalyco/blood/issues/3113) lands.
