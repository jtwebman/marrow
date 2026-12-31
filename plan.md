# Marrow plan

**Goal:** a new database in Blood that runs like SQLite but speaks Postgres: same protocol, SQL and types, so existing Postgres drivers work.
**Half the reason for it:** to help Blood with a real, hard project (the user, 2026-12-28). A bug that we find in Blood gets the time it needs to be fixed there, even when Marrow has to wait.
**License:** MIT, like Blood.
**Who it's for:** people who want to test it hard. Not for data you can't lose while Blood is pre-alpha.

## How it works
- **Runs like SQLite:** one `app.db` file, plus `app.db-wal` and, when needed, `app.db-history-N` files while it's in use, with nothing to configure. Use it as a Blood library, or run `marrow app.db` (shell) or `marrow serve app.db` (Postgres server).
- **Own file format:** a B+tree of checksummed pages. Checkpoints write new pages and never overwrite live ones, so a crash can't leave a half-written tree. Pages can be compressed and written in large batches, which is faster and wears SSDs less.
- **Many writers at once:** any number of transactions can be open and writing. Only two that change the same row wait for each other, never the whole file or table. Readers never block writers, and writers never block readers.
- **Read from your start point:** a repeatable read transaction sees the database exactly as it was at its first query, plus its own changes.
- **Old row versions go in a history area, not the tables:** updates change the row in place and copy the old version to append-only history files. A long reader never bloats the database, and cleaning up is deleting a file once nobody needs it. Hot history stays in memory and the rest spills to disk, so memory doesn't limit transaction size.
- **Cleanup happens as you go:** each commit frees a little history that nobody needs any more. There's no vacuum job. `VACUUM` is for what a crash or a very big rollback leaves: pages that stayed nearly empty (S2-8f, 2026-12-29; before that it did nothing). `VACUUM FULL` is refused, because it promises to give space back to the disk and we don't do that yet (decided 2026-12-27). After a crash, history is used to undo half-finished transactions, then cleared.
- **Time limit:** a transaction can stay open for 10 minutes by default, idle or busy, then it's rolled back with a clear error. Set it per database, user or session with Postgres's own `transaction_timeout`; `0` means no limit. A limit that a client sets inside a transaction replaces the default from then on, because Postgres has no default that could stand in its way; one the client chose earlier isn't replaced, as in Postgres (decided 2026-12-27). Backups, `COPY` loads and index builds are exempt: a load or a build gets 10 more minutes whenever it gets further, so only one that's stuck is ended. A limit that a client chose counts for them too, as in Postgres (2026-12-27).
- **Time travel (later):** keep history for a chosen time, so you can query a table as it was an hour ago or undo a bad `DELETE`.
- **Fast by design:** cache plans by query shape, skip the planner for key lookups, and save many commits with one disk flush.
- **Like Postgres, not a copy of it** (the user's call, 2026-12-27). Drivers, ORMs and the usual tools must work without changes, answers must be right, and an error needs the right code. Beyond that, differ wherever it's simpler or faster: the words of an error, which of two mistakes comes first, odd corners nobody relies on. Never make common queries slower just to match. Differences that a user could notice go in the docs.
- **Never a wrong answer:** unsupported SQL gets a clear Postgres-style error. No unsafe code in Marrow itself.
- **One file is one database,** named like the file. A client that names no database asks for one named after its user, and is let in too, so that `psql` works without options. Any other name is refused, so nobody ends up in the wrong database.
- **Safe defaults:** listens only on this computer until someone has a password, and `--listen` says where else. TLS is off until someone gives a certificate, and says that it's Blood's own and unaudited; whoever needs an audited one puts a proxy in front (see below).
- **Text sorts as people expect** (the user's call, 2026-12-27): Unicode's own order by default, languages that differ from it on top, and `COLLATE "C"` for whoever wants bytes. It's built in, so an order never changes with the operating system (`docs/collations.md`).
- **Changing case knows every letter** (decided 2026-12-27), as Postgres's built-in `C.UTF-8` does: `lower('É')` is `é` and `ILIKE` finds it. Blood's Unicode is 18 and Postgres 19's is 17, which only differ in letters that are new.
- **Big sorts may use 10 GB of temporary files** (`temp_mb`, decided 2026-12-27). Postgres has no limit, but one bad query that fills the disk would stop everyone's commits.

## Versions
- **`marrow dump` and `marrow load` move a database** (decided 2026-12-27, because of the next line). A dump is plain SQL with `COPY` data, so stock Postgres reads it as well. They read and write files themselves, because PowerShell's `>` changes text and it has no `<`.
- **Until 1.0 nothing is promised to stay, the file format least of all** (the user's call, 2026-12-27, as Blood does it). A Marrow opens only databases of its own format and stops with a clear error at any other. No code converts old files; people move with `marrow dump` and an import.
- **Marrow can only be as stable as Blood,** and says so wherever it says what to expect (the user, 2026-12-27). No 1.0 before Blood has a stable release.

## Decided without asking
The user wants to hear of each of these when it's made, and can change any of them. They've seen those up to 2026-12-27 and are fine with them.
- **A running backup is cancelled** when the disk is full and a change needs the room it holds.
- **Sorts may take 10 GB of temporary files,** then the query fails.
- **Defaults:** 8 KB pages, 256 MB of memory, 10,000 connections, 4 event loops.
- **A backup shows the moment it started.**
- **A client that vanished is gone after two minutes** (2026-12-30, S4-1o): `tcp_keepalives_idle` is 60 seconds, `_interval` 10 and `_count` 6. Postgres leaves it to the system, two hours on Linux, and so a lost laptop or container holds its locks until `transaction_timeout`. A minute is also shorter than cloud load balancers and routers remember an idle connection, which is a common reason for broken pools. It costs one small packet each way per minute and idle connection. `tcp_user_timeout` stays off, because on Linux it also ends clients that read slowly.
- **Users and passwords** (2026-12-28). Reasons: it must start without any setup, as SQLite does, and never be open to a network by accident.
  - A new database has no users, and programs on the same computer get in by any name. As soon as one user has a password, everybody who connects needs one. The server doesn't listen beyond this computer before that.
  - Opening the file never asks for a password: whoever can read the file has the data anyway.
  - From outside, a wrong password can't be told from a name that doesn't exist. Only SCRAM, no MD5: Postgres is giving that up too.
  - A dump leaves out users, as `pg_dump` does.
- **Owners and grants** (2026-12-28, S6-13d).
  - Sessions, owners and grants go by a user's number, never by the name, so a rename or a new user of the same name changes nobody's rights.
  - Only what's unusual is written down: an object without a row belongs to the database's owner and has a new one's rights. A database with one user pays nothing.
  - Changes of users and memberships wait for each other. Stock lets two at once make a circle.
  - A dump leaves out owners and grants and warns of it, since the users aren't in it either and a new file has none.
  - Rights on Postgres's own objects, on functions and on system columns can't be changed (`0A000`): nothing of ours would follow them, and saying yes would be a lie.
  - What the right to give rests on goes with it, by Postgres's rules, also where those leave something behind: with roles in roles, a right can outlast its giver's.
  - A default that leaves an owner nothing is followed. Postgres takes it for no default, which gives more than was asked for.
  - Postgres's own schemas and tables, `public` aside, can't change owner (`0A000`), and `public` belongs to the database's owner, not to the made-up role `pg_database_owner`.
  - The catalog's format went up with the first user who may not do everything, or an older Marrow would open the file and let them do it all.
  - Only a superuser can remove the last password. Any other way, whoever has the only one could give it up and then come in by the owner's name.
  - A kind of statement or function that nobody has thought through is `0A000` for users that aren't superusers. The compiler or `Change.plan` finds the ones that were forgotten.
  - A right that's gone counts at once, also in a transaction that keeps to an old snapshot. Only `USAGE` on a schema goes by the snapshot there, because that's how names are found, and rights on the table itself still count.
  - A query in `WITH` that nobody reads takes its rights too, where Postgres doesn't look. Too strict is safe, and it's a query without use.
  - Settings kept for a role or the database count for logins to the server, not for the library, `marrow shell` or `marrow dump`. Those open the file as its owner, and a `statement_timeout` or `role` meant for an app shouldn't change what they do.
  - What's kept is the text as it was given, as in Postgres. It's checked when it's kept and again at each login, so one that a later version of Marrow doesn't take is a warning, not a login that fails.
  - All that's kept for one role in one database takes at most 64 KB, because every login reads it before its memory is counted.
- **Rules about rows** (S6-13b, 2026-12-28), with Postgres's `CREATE POLICY`.
  - They're kept in the row of their table, as their own words, like a `CHECK`. So whatever changes a table changes its rules in the same step, and old snapshots see the old ones.
  - A rule belongs to its table, whatever joins and queries are around it: it's checked where the rows are read, before every other condition, even one that needs no row. Postgres lets functions that it knows to tell nothing go first. We don't need that list, because an index only compares, and nothing else goes before a rule.
  - Whoever plans a way to a table's rows asks whether its rules were added, and fails (`XX000`) if not. So a new kind of statement that forgets them is refused and not a hole.
  - In a transaction that keeps to an old snapshot, a table whose rules changed since gives `40001`. Postgres puts the new rules on the old rows, but the old table may lack what they name, and the old rules would show what somebody may no longer see.
  - The catalog's format went up with this, or an older Marrow would open the file and show every row.
  - A plan is kept with what it asked of the session, such as `current_setting('app.tenant')`, and made again when that's another. So the setting is a plain value in the plan and finds an index.
  - A row that a `MERGE` waited for, and that a rule hides by then, is left alone. Postgres goes on with it as one without a source row, so it can fail with `42501` or be changed, which tells of a row that isn't there for the user.
  - A `MERGE` or `UPDATE` that names no column of its table goes by the rules for `UPDATE` and `DELETE` alone, as in Postgres: it reads nothing, so what a `SELECT` shows doesn't count.
  - A query in a rule, a sequence, and `'name'::regclass` are refused in rules for now. The first needs the tables kept by number, as views do (S6-13b): by name, somebody could put another table in its place.
  - `marrow dump` writes the rules with the names of their roles, warns which users must be there first, and has them after the rows. A rule for the database's owner is written as `current_user`.
- **TLS is Blood's own** (2026-12-30, S6-13e), off until someone gives a certificate. Before, the plan was a proxy in front only.
  - Most people run a database without setting up a second program, and without TLS a password's hash and all data cross the network in the open. Blood's TLS is meant to prevent that, but nobody independent has checked that it does. The server's start, `docs/server.md` and the notes say so.
  - It needs no foreign code, and it does no I/O itself, so it fits the event loop. Measured with `spikes/tls`: 60 microseconds of server time for a login with a P-256 key, 1.8 ms with RSA-2048, 13 ms with RSA-4096, and 2.5 microseconds for 16 KB of data. 200,000 connections with damaged bytes ended none of the servers. That's a test, not an audit.
  - Blood's speaks only TLS 1.3, and we add 1.2 for servers to it (S6-13e): without that, Npgsql can't connect with TLS from Macs, Windows 10, or Windows Server 2016 and 2019, because .NET uses the system's TLS there. C# is one of the languages that we're made for. 1.2 only with ECDHE and AES-GCM or ChaCha20, and with extended master secret. Until it's there, `docs/server.md` names who is left out.
  - There are no client certificates (`cert` logins) and no session tickets.
  - **With a certificate, other computers must use TLS,** unless `--allow-plain` says otherwise. That's stricter than Postgres, where one has to write it into `pg_hba.conf`. Most drivers try TLS and quietly go on without it if that fails (`sslmode=prefer`), so a mistake would mean a connection in the open that nobody notices. Programs on this computer may do without.
  - **Logins are bound to their TLS connection** (`SCRAM-SHA-256-PLUS`) if the client can, by the certificate's hash (`tls-server-end-point`), because that's the only way libpq has, also with TLS 1.3.
  - A proxy in front stays the answer for whoever needs audited TLS, and the docs show one that we tested. With it, Marrow sees every client as one from the proxy's computer, and channel binding can't work.
  - AWS-LC, a library that is audited, isn't taken for now: Blood has a package for it (`tls.awslc`), but it's C code in the same process, which our rules don't allow, and as packaged it speaks only TLS 1.3 too. Our calls to TLS stay in one package, so that it can take its place.
- **Nobody needs `VACUUM`,** it only gives back nearly empty pages, and `VACUUM FULL` is refused.
- **One file is one database,** and other names are refused.
- **Two rows with one key in a repeatable read** give `40001`, where Postgres shows both.
- **A repeatable read never changes a table that isn't as its snapshot shows it** (2026-12-30): `40001`, however it came to hold the table. 0.2.0 only checked that where a statement took a table for the first time, so a table held by a cascade or a DDL command was written to by an old list of indexes, and rows were lost. Now taking the hold is the check (R57), and callers can't leave it out. Postgres goes on, because it always uses the newest definition with the old rows. Here one snapshot shows both.
- **The library starts no threads.**
- **`time with time zone` is left out for now.** Postgres's own manual advises against it, and hardly any app uses it. It's `0A000`, and so is `CURRENT_TIME`, which gives one; `LOCALTIME` works.
- **How much disk is set aside** grows with the database, and belongs to the kind of storage. The user asked for a small start.
- **`main` is the dev branch** (the user's call, 2026-12-29): we're brand new and want to move fast, so work is merged and pushed several times a day and bugs may go in. Releases are cut to a branch of their own and tested there. This changes when the project is older.
- **All features first, then testing, then the next release** (the user's order, 2026-12-30). 0.0.1 and 0.2.0 are out. 0.2.1 is finished and stays unpublished; its fixes are on `main`. One feature at a time, with only the few tests around it (`AGENTS.md`), and the order is in `BACKLOG.md`.
- **After 0.2.0 we follow Blood's `dev` branch,** not its releases (the user's idea, 2026-12-28): it moves by hundreds of commits a day and its tests nearly always pass. About once a day we take a commit whose tests passed, put our fixes on it and pin exactly that. While Marrow is being released the pin stays.
- **`WITH RECURSIVE` with `UNION` tells repeated rows apart by 128 bits of a secret hash** instead of the rows themselves, so it needs 16 bytes a row however long the rows are. Among a billion rows, the odds of taking a new row for an old one are less than one in 10^20. It must fit in memory until S6-3f.
- **New tables for how languages sort need a dump and load,** as a new file format does, until there's a way to rebuild indexes.

- **The numbers of a sequence belong to no transaction** (S6-8). They're taken in batches of 32 to 1,024 and only go out once a row that's past them is on disk. That way nobody waits for another transaction, hardly anyone waits for the disk, and no number comes twice. The price is a gap of at most two batches after a crash; Postgres leaves out up to 32.
- **`CACHE` of a sequence does nothing.** Sessions of Postgres set numbers aside with it, so that they needn't share one place. Here all share one in memory, and skipping numbers would only surprise people.
- **A generated column must say `STORED`.** Postgres takes one without a word as `VIRTUAL` since 18. Quietly storing it would be something else, for example for a program that reads what the database says about it, so it's refused until we have both.
- **System tables are never stored** (S4-3c). Each row of `pg_class` and its like is made from our own catalog when it's read, so they can't disagree. Nobody can change them by hand, not even a superuser: that only breaks databases in Postgres. `adbin` and its like hold SQL, not Postgres's inner form, because no program outside Postgres can read that.
- **Foreign keys** (S6-7). Needed keys are kept in memory with a limit: a transaction that refers to more than 16,384 different rows keeps every row of that table until it ends. That's rare, and without a limit one client could fill the memory. Nobody makes an index on the referring columns by itself, as in Postgres.
- **Checks that wait** (`DEFERRABLE`, S6-7) are kept in the temporary file when there are many, where Postgres keeps them in memory. If the file is full, that transaction can't commit any more (`53400`), because a check would be missing. `DEFERRABLE` for `UNIQUE` and `PRIMARY KEY` stays `0A000`: ORMs don't make them, and they need an index that can hold a key twice for a while.
- **The catalog has format 8.** Older files need a dump and load.
- **`ALTER TABLE` doesn't wait for those who only read,** as `DROP` doesn't: they go on seeing the table as it was. Postgres waits for them, and everyone who comes later queues behind it, which is how a small change stops a busy site.
- **`SET NOT NULL` at repeatable read gives `40001`** if a row that the transaction still sees has a null, though somebody has filled it since. Postgres lets it through, but queries leave out `IS NULL` for such a column, so they'd miss that row.
- **A row that gets another key is checked against foreign keys that aren't valid yet**, which Postgres doesn't do. `VALIDATE CONSTRAINT` lets others write while it reads, so a bad row could otherwise move past it, and the constraint would count as valid with a row that breaks it.
- **A new `serial` or identity column numbers the rows in the order of the table's key.** Postgres goes by where they lie on disk, which nobody can rely on.
- **Dropping a primary key writes the whole table again,** as adding one does, because rows stand in its order and indexes find them by it. In Postgres it takes a moment. The rows keep the order they had. It's rare, and both in one statement write the table only once. Keeping the old order with a hidden key would make every later change of such a table a special case.
- **A column that's dropped keeps its place, and its old values keep their room** until their rows are written again, as in Postgres. So it's instant. Tools find `attisdropped`, and dropped columns count towards the 1600.
- **Renaming a schema gives each of its tables a new version,** because sessions remember tables with their schemas' names. It locks them for a moment.
- **Comments of one object take at most 1 MB together** (`54000`), and `COMMENT ON DATABASE` is refused.
- **Domains** (S6-10c, 2026-12-28). Where they differ from Postgres, and why:
  - A domain over an enum compares like the enum, and an array of a domain like an array of the type below. Postgres says that there's no operator, which nobody can want.
  - A parameter declared as a domain is described as the type below it, as columns are in Postgres too. Drivers then know how to send it. It's checked all the same.
  - An array of a domain that's over an array is refused (`0A000`), because our arrays can't have arrays inside. Hardly anyone makes one.
  - A domain and everything that it's made of take at most 1 MB (`54000`), as an enum's labels do, because each session that uses it keeps all of that in memory.
  - Rows from before a rule can always be deleted, and their old index entries go without asking the rule again. As in Postgres, a domain's rules don't count when an expression has to give the same answer always.
  - A dump writes sequences before types: a domain's default can count with one, and no sequence needs a type.
  - The rows of a JSON document are checked as they're read, so a query that stops early (`LIMIT`) isn't told of a value that breaks a rule further on. Postgres reads all of them first.
  - `ALTER TABLE .. DROP COLUMN` of a `serial` column whose sequence a domain's default uses is refused (`0A000`) until the default is changed. The domain could be in any other table.
- **`marrow schema` is a function in the database,** `marrow_schema()`, and the command only asks for it. So a file, a server and any driver tell the same, and an AI that's only connected through a driver can ask too.
- **Marrow gets a real PL/pgSQL, which grows part by part** (2026-12-30, S6-14d). The agents decided this under the user's standing word to go on; the user has been told and hasn't said anything about it yet. The first part, `DO`, changes no file format, so it can still be taken back. Before a part that does, we stop.
  - **Who meets it, as seen in our own runs.** Entity Framework Core sends a `DO` block before the first migration of every `dotnet ef database update` and `Migrate()`, with `IF`, `PERFORM` and a block with `EXCEPTION`. `migrations script --idempotent` puts every single change in a block of its own. Diesel's `diesel setup` makes two functions in every new project, one of them for a trigger that sets `updated_at`.
  - **Who else, as far as we know:** people who write such triggers, audit tables and search columns in the raw SQL of their migrations. They're the first thing that stops an existing schema from moving to Marrow.
  - **Not by knowing EF's blocks by their text.** In an idempotent script any SQL there is stands inside, so we'd have to run that anyway. It would break with EF's next version, and does nothing for Diesel or triggers.
  - **One parser and one interpreter from the start, in four parts:** `DO`; `CREATE FUNCTION` in PL/pgSQL and SQL, called by itself; triggers; functions anywhere in a query. What a part doesn't have is `0A000` when the block or function is read, and not only when that line is reached.
  - **`DO` runs its statements as a client would,** one after the other in one transaction, through the same `Client.step`. So locks, stops, rights, rules about rows and errors are those we have. A block with `EXCEPTION` is a savepoint, and an expression is a small query whose parameters are the variables, as in Postgres.
  - **It's code from outside.** Variables, calls and the parsed text are counted before they're allocated (`53200`). Calls are kept in a list and not on the thread's stack, and past a fixed depth it's `54001`. Each step of the interpreter counts as work, so an endless loop gives others their turn, and ends with a cancel, `statement_timeout`, or at the latest `transaction_timeout`. A block can do what its user can do in SQL and no more: no files, network or programs.
  - **What comes later is harder:** for triggers and functions in queries a statement must stop halfway, let another run, and go on. Foreign keys that cascade do that already after a row has changed (`pkg/run/bonds.blood`). Functions and triggers have to be stored, so the catalog's format goes up with the second part, which means a dump and load.
- **Views** (S6-9, `docs/views.md`). A view keeps the words it was written with, and beside them the number of every table and type it reads. Postgres keeps only a tree of numbers and prints it back in its own layout, so authors lose their comments and formatting.
  - An object's name as a constant in a view, such as `'people'::regclass`, is refused until S6-9c. The name would silently mean another object after a rename.
  - Rows can be changed through simple views, as in Postgres. A check option on a view whose condition has a query is refused until S6-9d.

## To decide
Written on 2026-12-30 for S6-14f, which waits for the user (`## Questions` in `BACKLOG.md`). Nothing of it is built. Where it says "seen", it's from our own runs; the rest is what we know of these tools and haven't run.

### Several databases
**Who meets it**
- **Prisma's `migrate dev`** makes a shadow database and drops it again (seen). A second Marrow server does the job today (seen, `docs/compat.md`), but one has to know that.
- **EF Core's `EnsureDeleted()`** is `DROP DATABASE` (seen).
- **Test runs of Django and Rails (seen, a small app of each).** `manage.py test` connects to `postgres` and makes `test_app`; if it may not, it stops there. `bin/rails db:create` makes two, and after each new migration `bin/rails test` drops the test database and makes it again. On Postgres, a user who may not make databases is stopped at the same places. Django's tests pass today with a second Marrow whose file is `test_app.db`, and `--keepdb`. A developer meets this on the first day, so it stops more people than Prisma alone.
- **Others,** such as Laravel, make one for each process that tests.

**The choices**
1. **All in one file (recommended).** Each database has a catalog tree of its own in the same file. Log, cache, history, memory limit and helper threads stay shared.
   - **With one database nothing changes:** the same file, the same work, and still one file to copy. With several, a copy holds all of them, so a backup can't forget one. That's how a Postgres server works too.
   - **`CREATE DATABASE`** is an ordinary transaction that writes a name and an empty catalog, and touches no other file. **`DROP DATABASE`** gives the pages back as `DROP SCHEMA .. CASCADE` does. Both are all or nothing after a crash. Neither runs in a transaction block (`25001`), as in Postgres.
   - **The price:** one database can't be copied or deleted as a file, only dumped. After a `DROP` the file doesn't shrink, but its room is used again. A long reader in one keeps old rows for all.
2. **A file for each,** beside the first one.
   - Each can be copied alone, and a dropped one gives its room back to the disk.
   - Each needs a log, a cache, a part of the memory and at least five threads of its own, and every event loop has to juggle several stores. `CREATE` and `DROP` have to be made safe against crashes with files. Users would live in one of the files, so a copy of another has owners that nobody knows. And whoever copies `app.db` doesn't notice that there was more.
3. **None, and a second server where one is needed,** as now. It costs nothing and helps Prisma, but not tests in Django or Rails.

**How the first would work**
- **Connections:** the login picks the database, and it stays that for the session. Every event loop serves every database, and an idle connection takes 4 bytes more. Kept plans, advisory locks and `NOTIFY` go by database too. `DROP` is `55006` while somebody is connected; `WITH (FORCE)` ends them with `57P01`.
- **Names:** any database that isn't there is `3D000`, as today. A client that names none goes on getting the first one. Tools that make databases first connect to `postgres` (`diesel` does, seen), so an empty one of that name would always be there, and cost nothing.
- **Users belong to the file,** as they belong to the server in Postgres, with one password for all. Tables, schemas and rights belong to a database, and `CONNECT` and `CREATEDB`, which we keep already, begin to matter. `DROP ROLE` looks in all of them.
- **`TEMPLATE`** other than an empty one is `0A000` at first.
- **It changes a decision:** "One file is one database" becomes "one file holds everything, and most hold one database". The library and the shell open the first one unless told otherwise.
- **Costs:** middling. The catalog's root is named in 14 places in 7 files, and numbers of tables are never used twice in a file, so storage hardly changes. The catalog's format goes up. The work is in tests: that nothing of one database shows in another.

## Where it runs
- **Linux on Intel/AMD and ARM, macOS on ARM, Windows on Intel/AMD.** Linux is where speed and durability are judged.
- **Not Intel Macs or Windows on ARM** (the user's call, 2026-12-27): few people develop on them now.

## Threads and connections
- **Never a process or thread per connection.** One event loop per CPU core serves every connection, so an idle connection costs a little memory and nothing else.
- **Nothing may block a loop.** A query waiting for a row lock, a commit flush or a slow client is set aside and picked up again when it can go on. Long scans, sorts and joins work in short slices so other connections get their turn.
- **All cores work on one database.** Threads share the page cache, history and WAL. Nothing every query touches may sit behind a single lock. Each thread keeps its own copies of the tree's upper pages and checks their version numbers, and locks only the leaf: measured, that scales 3.9x on 4 threads, where a lock on every page doesn't scale at all.
- **Why many threads:** measured on 2026-12-27 (`docs/speed.md`). One thread that does no database work at all only ties stock Postgres on prepared lookups at 32 clients, so one thread can't win once it does real work.
- **Goal: 100,000 idle connections in 1 GB,** counting everything: Marrow, its cache and the kernel. Linux takes about 4 KB per socket, so an idle session gets at most 4 KB of ours. Stock Postgres held 383 on the same budget. [combd](https://github.com/jtwebman/combd) held about 105,000 on a 1 GB machine, with some swap, using the same rules:
  - Read into a buffer the loop owns. A connection has one of its own only while a message or an answer is unfinished, and gives it back once it's empty.
  - Sessions share plans and settings. Each keeps only its names and what differs from the defaults.
  - Count the kernel's memory too. Watching only our own missed most of it in combd, so it swapped before it knew it was full.
  - When full, turn new connections away and keep serving the ones we have.
- **The library starts no threads** (decided 2026-12-27). A program that embeds Marrow shouldn't get threads it didn't ask for. A call that must wait for the disk does the work itself, with the same code as the server's helper threads, so there's one set of rules to test.
- **Spread connections evenly over the loops,** so a few busy clients can't all land on one.

## ACID, always on
- **Atomic:** a transaction happens completely or not at all, including creating or changing tables, even if the power goes out halfway.
- **Consistent:** a commit that breaks a rule (type, not null, primary key, unique, check, foreign key) fails and changes nothing. A rule we can't enforce yet is refused, never ignored.
- **Isolated:** same levels as Postgres. Read committed by default with row locks and deadlock detection, then repeatable read, then true serializable. A level we don't have yet is refused, never quietly weakened. Where Postgres's own repeatable read shows two rows with one primary key, we fail with `40001` instead (`docs/queries.md`).
- **All of a row's unique keys are held at the row** (2026-12-30). Before, each was held at its index entry, so an `UPDATE` that changed one had the row already when it had to wait, and an ordinary app got a deadlock that Postgres doesn't have. As in Postgres, what an `UPDATE` asks for now goes by the values: an ORM that sets every column to what it was holds up nobody. One step finer than Postgres, at the cost of one strength and one bit: a row that refers to the primary key keeps nobody from changing another unique column. Which of several other keys someone needs isn't told apart, as there: that would take a list for each held row, and few tables have more than one key that others refer to (`docs/storage.md`, R58).
- **Durable:** "committed" is only sent after the data is flushed to disk. If a flush fails, Marrow stops accepting writes instead of guessing. No setting turns this off in the first version.

## Let it crash
For now, a real bug may take the whole server down. Blood can't contain a crash yet, and we expect it will.
- **Crash on purpose if something impossible happens:** if an internal rule is broken, stop at once instead of risking bad data on disk.
- **Restart is the normal path:** there's no separate clean shutdown. Stopping Marrow is the same as killing it, and every start recovers from the WAL, so confirmed commits always come back.
- **Expected problems are ordinary errors:** bad input, a full disk or a damaged file fails one query, using Blood's `fails`.
- **Test it:** fuzz network messages, SQL and damaged files with `blood test --fuzz`, and compare random SQL with Postgres using Ferrogres's query fuzzer.

## Spot trouble before it crashes
- **Damaged files:** every page has a checksum, checked on each read from disk. Its parent page stores it too, which also catches writes the disk silently lost. A slow background check covers pages nobody reads. Only queries that need a damaged page fail; we name the table, and never overwrite the evidence.
- **Full disk:** reserve space for the WAL and a safety margin up front, and watch free space. Then follow the steps below.
- **Out of memory:** Blood stops the whole program if it can't get memory, so Marrow counts what it uses and refuses first. There's one total budget, sized to the machine or container, plus a limit per query. Big sorts and joins spill to disk.
- **See it coming:** a `marrow_health` table shows space, memory, damage and the oldest open transaction.

## When disk or memory runs low
Each step starts before the next is needed, and ends by itself once there's room again. The percentages are starting points to tune.
- **Warn (80% used):** log it, show it in `marrow_health`, and send clients a Postgres warning, at most once a minute each.
- **Save (85%):** shrink caches, clean up history faster, and make big queries wait their turn.
- **Refuse new work (90%):** turn away new connections, and new transactions that would use more of what's short. If only disk is low, reads still work.
- **Protect (95%):** cancel the query using the most memory, or refuse every write that needs more disk. Commits, rollbacks and deletes use the reserve, so they still work.
- **Always let an admin in:** a few connections and some memory are kept back, so someone can log in and fix it.
- **Clear errors:** use Postgres's own codes (`53100` disk full, `53200` out of memory, `53300` too many connections), so apps know to wait and retry.

## Backups as fast as the disk
- **One command, while running:** `marrow backup app.db backup.db`, or send it to a pipe and on to another machine or cloud storage.
- **An exact moment in time:** live pages are never overwritten, so a backup just holds one checkpoint in place and copies it. Writers don't wait. Freed space is reused only after the backup ends. The moment is when the backup started, so a slow reader never makes the log grow (decided 2026-12-27).
- **Speed goal:** at least 90% of what the disk can do for a plain copy, using large parallel reads. An optional speed limit protects live queries.
- **Checked as it copies:** every page's checksum is verified, and the result is a normal database file you can open straight away.
- **Only what changed (later):** unchanged branches of the tree can be skipped whole, so repeat backups take seconds.

## Research we're using
- **Old versions:** Alhomssi and Leis, [Scalable and Robust Snapshot Isolation](https://www.vldb.org/pvldb/vol16/p1426-alhomssi.pdf) (VLDB 2023), and Freitag and others, [Memory-Optimized MVCC](https://www.vldb.org/pvldb/vol15/p2797-freitag.pdf) (VLDB 2022).
- **Disk writes:** Lee and others, [How to Write to SSDs](https://www.vldb.org/pvldb/vol19/p1469-lee.pdf) (VLDB 2026).
- **Page layout:** Müller and others, [B-Trees Are Back](https://www.cs.cit.tum.de/fileadmin/w00cfj/dis/papers/btrees-are-back.pdf) (SIGMOD 2025).
- **Joins:** Qiao and others, [Robust Predicate Transfer](https://www.vldb.org/pvldb/vol19/p1278-qiao.pdf) (VLDB 2026).

## Steps
Steps 1 to 3 are done. Of 4, what's left is the behaviour when things run low (S4-4) and the long proofs (S4-5, S4-6). We're in step 6.

1. **Speed ceiling** (done): a bare Blood server on Linux against stock Postgres 19 with `pgbench`. It decided for many threads, see above.
2. **Storage** (done): pages, B+tree, WAL, recovery, history and cleanup, tested against a simple in-memory model. Include a read left open until its time limit and a transaction bigger than memory. Start fuzzing here, not at the end. Checksums, the disk reserve, the memory budget and full backups belong here too, because they're hard to add later. Simulate a crash or failed flush at every write: every confirmed commit must survive, and no half-finished one may appear. Model-check the checkpoint and WAL rules with Blood's `verify`.
3. **First SQL** (done): create and drop table, primary keys, insert, select, update, delete; many open write transactions, with read committed and repeatable read; int, bool, text, float, numeric, timestamp and uuid.
4. **Server** (works): simple and prepared queries, `COPY`, error codes, and text and binary values. Test with `psql`, `pgbench`, psycopg and node-postgres, and kill the server mid-write over and over to check ACID for real. Run many writers at once and check the results against the isolation rules.
5. **Go/no-go, after step 6** (the user's call, 2026-12-27: everything works first, then we test connections and speed): pass every ACID test, stay up when flooded with connections, starved of memory or out of disk, lose no confirmed commit when killed at random over and over, and beat stock Postgres on simple `pgbench` lookups at 1, 8 and 32 clients with full durability on. If it can't after tuning, stop and rethink. Until then we don't benchmark, but new code still has to have a design that can be fast: no work per row or per connection that we already know we'd have to throw away.
6. **Wider SQL** (now, before step 5). Done: joins, grouping, subqueries, window functions, secondary indexes, foreign keys, `ON CONFLICT`, `MERGE`, views, JSONB, arrays, dates, enums, domains, users and rights, rules about rows, and the system tables that ORMs and `\d` read. Left: functions and triggers, composite types and ranges, serializable transactions, and what follows here.
   **System tables are only a way to read our own catalog** (the user's idea, 2026-12-27). `pg_class`, `information_schema` and the like aren't stored anywhere: their rows are made while a query reads them, from the format we keep anyway, in the query's own snapshot. So nothing has to be kept the same twice, and our format stays free to change. A condition such as `attrelid = 'users'::regclass` goes straight to that table. They're read-only, and we only make those that tools ask for.
   **UUIDs:** Postgres 19's own functions, `uuidv7()`, `uuidv4()` and `gen_random_uuid()` (the user's call, 2026-12-27). Our docs and examples use version 7: it sorts by time, so new rows go to the end of the tree instead of all over it.
   **Search is built in** (the user's wish, 2026-12-27), so nobody needs an extension or a second server:
   - **By words:** an index with BM25 ranking, tokenizers for many languages and for parts of words, typing mistakes, phrases and highlighting. Postgres's own `tsvector` search too, for programs that use it.
   - **By meaning:** vectors from an AI model, with `pgvector`'s type, operators and index options, so that existing libraries work.
   - **Both at once:** one query that merges the two rankings, with ordinary `WHERE` conditions.
   - Indexes change in the same transaction as the rows, so a search never misses a committed row or shows one that was rolled back.
   - The program makes the vectors. Marrow doesn't run models or call outside services itself: that would put a slow, failing network call inside a transaction. Cutting long texts into pieces that fit a model is ours to offer.
   **Tools for SQL are built in** (the user's wish, 2026-12-27), as Blood has for its own code. They use the parser and the types that run the queries, so they never disagree with the database, and need no server:
   - **`marrow lint`** finds mistakes before they run: in the SQL alone, or against the tables in a database or in migration files. Each finding says how to fix it, and `--fix` does the safe ones.
   - **`marrow docs`** writes down a database's tables from its `COMMENT ON` texts and structure, and **`marrow guide`** explains the SQL we support, offline.
   - No formatter (the user's call).
   - Both are also in the library, with JSON output for editors and for coding agents.
   **Other places to keep the data** (the user's idea, 2026-12-27): storage only ever goes through Blood's file service, `std.sys.Fs`, so a program can put something else there. That stays a rule: no file access past it, and nothing that assumes a real disk. On top of it:
   - **In memory:** `:memory:` as in SQLite, for tests and for `marrow lint`. It runs the same code on files that live in memory, so it can't behave differently, and it counts in the memory budget.
   - **In a browser, later:** WebAssembly on one thread, with the browser's private files (OPFS) or IndexedDB as storage. "Committed" is only said after the browser says it's stored, and the docs must say what a browser really promises.
   **Tables made for a job** (the user's idea, 2026-12-27): options in `CREATE TABLE .. WITH (..)`, which Postgres's syntax already has, make a table better at one thing than Postgres is. An ordinary table stays the default, every option says what it costs, and answers, isolation and crash safety are the same for all of them. Time series come first: appended in blocks, old blocks stored by column and compressed, rollups that change in the same transaction, and old blocks dropped whole. Rows already lie in the order of their primary key, so `(sensor, time)` keeps a sensor's rows together.
   **Rules for rows and columns** (the user's idea, 2026-12-27): who sees and changes which rows and columns, checked by the database itself, in Postgres's own syntax and off unless a table asks for it.
   **Request context** (the user's wish, 2026-12-27): programs share a few connections and one database user between all their own users. So a transaction can say which user and which trace it's for, in ways that today's drivers and OpenTelemetry already have. It shows in logs and lists of running queries, and rules for rows can use it.
7. **Moving in:** `marrow import postgres://...` copies tables and data from a running Postgres.
8. **Open it to testers:** downloads (there since 0.0.1), a "what works" page, a one-command bug report, and long random runs compared with stock Postgres.

## Not in the first version
Automatic restart, crash reports, blocking queries that crash it, and keeping one crash to one query (waiting on [Blood issue 3113](https://github.com/anomalyco/blood/issues/3113)).

Replication, extensions, several programs opening one file at once, and matching Postgres's query plans.

## Main risks
- History can still grow large within the time limit on a very busy database, or if someone turns the limit off. We'll show which session is holding it.
- Blood changes almost daily and its safety checker has known gaps. Pin the version and upgrade on purpose.
- A bug can drop every connection until Marrow is started again, or take down an app that embeds it.
