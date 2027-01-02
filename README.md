# Marrow

A new database written in [Blood](https://github.com/anomalyco/blood). It aims to run like SQLite and speak Postgres: one file, nothing to set up, and your existing Postgres drivers just work.

> [!WARNING]
> **Start building apps with it, but don't run them in production yet.** With 0.2.0, Marrow does most of what an ordinary app asks of Postgres. It's good for prototypes, side projects, local development and tests, not for data that you can't lose. [Is it ready for my app?](docs/releases/0.2.0.md#is-it-ready-for-my-app)
>
> **0.2.0 has a bug that can lose data** if tables are changed while a `REPEATABLE READ` transaction runs. The default, `READ COMMITTED`, is safe. [When it happens and how to check](docs/releases/0.2.0.md#known-bug-repeatable-read-and-changes-to-tables-can-lose-data). It's fixed on `main`, and the next release will have the fix.
>
> **Anything may change until version 1.0, the file format too.** We don't promise that a newer Marrow opens a database made by an older one. If it can't, it says so and leaves the file alone. To move your data, run `marrow dump` with the old version and `marrow load` with the new one ([how](docs/library.md#moving-a-database-to-another-version)).
>
> **Marrow can only be as stable as Blood.** The language it's written in is pre-alpha and changes almost daily, and its own authors say that its safety checks have gaps and its cryptography hasn't been audited. Marrow won't reach 1.0 before Blood is stable and has a stable release.

## Install

**Mac (Apple chip, macOS 15 or newer) and Linux (Intel, AMD or ARM):**

```sh
curl -fsSL https://raw.githubusercontent.com/jtwebman/marrow/main/installer/install.sh | sh
```

**Windows 10 or 11,** in PowerShell:

```powershell
irm https://raw.githubusercontent.com/jtwebman/marrow/main/installer/install.ps1 | iex
```

Both install one program for your user only, without administrator rights, and check the download first. On Intel and AMD it needs a processor with AVX2 (2013 or newer), and on ARM Linux one with Armv8.2 and dot products, such as a Raspberry Pi 5 or the ARM servers of the big clouds, but not a Pi 4.

## Try it

As a shell, which makes the file if it isn't there:

```
$ marrow app.db
app=> create table notes (id int primary key, body text not null, at timestamptz default now());
CREATE TABLE
app=> insert into notes (id, body) values (1, 'milk'), (2, 'bread') returning id;
```

As a server, for `psql` or the Postgres driver you already use:

```sh
marrow serve app.db
psql -h 127.0.0.1 app
```

```python
import psycopg
with psycopg.connect("host=127.0.0.1 dbname=app user=me") as db:
    print(db.execute("select body from notes where id = %s", [1]).fetchone())
```

For whoever has to learn a database, also an AI that writes code for it, one command tells what's there in a few words:

```
$ marrow schema app.db
-- Made by marrow 0.2.0. ?: may be null, pk: primary key, ->: refers to, =: default, auto: numbers itself. See marrow guide types.
notes: id integer pk, author bigint -> people, body text, tags text[]?, at timestamptz? = now()
people: id bigint pk auto, email text unique
```

`marrow schema app.db notes` tells all about a table, `--find mail` looks for names, `--json` is for programs, and `--port 5432` asks a server that has the file open. [More](docs/library.md#marrow-schema)

[`marrow guide`](docs/library.md#offline-sql-help) gives offline SQL examples, function signatures and type information. Try `marrow guide create table` or `marrow guide jsonb`.

[`marrow docs app.db`](docs/library.md#documenting-a-database) writes a Markdown reference from your schema and comments. Use `--json` for programs.

[`marrow lint migration.sql`](docs/lint.md) checks a SQL file without running it. Use `--db app.db` to check names and types, `--json` for machine-readable results or `--strict` to fail on warnings in CI.

Only programs on the same computer can connect until someone has a password. [How to let others in](docs/server.md#passwords). There's also a [library](docs/library.md) for programs written in Blood.

## What works today

This is what's on `main`. The installers bring 0.2.0, which has all of it but what's under [New since 0.2.0](#new-since-020).

- **Tables** with primary keys, foreign keys (every `ON DELETE` and `ON UPDATE` action), unique and check rules, defaults, numbers that count up (`serial`, identity, sequences) and generated columns.
- **Changing tables:** `ALTER TABLE` adds, drops and renames columns, changes their types, defaults and `NOT NULL`, adds, validates and drops foreign keys, check and unique rules, and moves tables between schemas. Others go on reading meanwhile. `COMMENT ON` works too.
- **[Views](docs/views.md)** that go on meaning the same when tables and columns are renamed or added. `INSERT`, `UPDATE`, `DELETE` and `MERGE` work through simple ones, also with `WITH CHECK OPTION`.
- **Indexes** on columns and expressions, unique, partial and with `INCLUDE`. Queries, joins and changes pick the one that helps most. Paging with `(created_at, id) < ($1, $2)` starts right at the page.
- **`SELECT`** with every kind of join, `WHERE`, `GROUP BY` (also `ROLLUP`, `CUBE` and `GROUPING SETS`), `HAVING`, `DISTINCT`, aggregates such as `count(DISTINCT ..)`, `string_agg(.. ORDER BY ..)`, `array_agg`, `json_agg`, `bool_or` and `stddev`, `UNION`, `INTERSECT`, `EXCEPT`, `ORDER BY` and `LIMIT`, `WITH` (also `RECURSIVE`), and subqueries in `FROM` (also `LATERAL`), `WHERE`, `IN`, `EXISTS`, `ANY` and anywhere else a value goes, also in statements that change rows, statements in `WITH` that change rows (`WITH gone AS (DELETE .. RETURNING ..) INSERT ..`), rows compared as in `(a, b) IN ((1, 2), (3, 4))`, whole rows as values (`json_agg(t)`, `row_to_json(t)`, `(t).name`), window functions with every frame (`rank() OVER (PARTITION BY ..)`, `lag`, running totals), functions that give rows (`unnest`, `generate_series`, `jsonb_array_elements`, `jsonb_to_recordset` ..); `INSERT` (also `ON CONFLICT`, with `DO SELECT` too), `UPDATE`, `DELETE`, `MERGE` and `RETURNING`.
- **Types** include numbers, text, booleans, dates and times with time zones, intervals, `uuid`, `bytea`, `json` and `jsonb`, [network addresses](docs/queries.md#network-addresses) (`inet`, `cidr`, `macaddr`, `macaddr8`), [enums and domains](docs/types.md), [named composite types](docs/types.md#composite-types) and arrays of all of them. Marrow supports about 450 of Postgres's functions, including `to_char` with all its patterns.
- **UUIDs:** `uuidv7()`, which sort by time, `uuidv4()` and `gen_random_uuid()`, also as a column's default. [How they're made](docs/queries.md#uuids-random-numbers-and-the-clock).
- **[Regular expressions](docs/regex.md)** as in Postgres: `~`, `~*`, `SIMILAR TO` and the `regexp_` functions.
- **Text in the right order,** in every language: `Ä` beside `A`, and `b` before `C`. [How it sorts](docs/collations.md), and how to choose another order.
- **Transactions** with savepoints, read committed, repeatable read and [serializable](docs/queries.md#serializable-transactions), many writers at once, `SELECT .. FOR UPDATE`, `FOR SHARE` and the two others, with `NOWAIT` and `SKIP LOCKED` ([job queues](docs/queries.md#for-update-and-its-kin)), `LOCK TABLE`, and advisory locks (`pg_advisory_lock`).
- **`LISTEN` and `NOTIFY`,** sent once the change is on disk, in the order of the commits ([more](docs/notify.md)).
- **Prepared statements,** as drivers make them and with `PREPARE` and `EXECUTE` ([how they work](docs/prepared.md)), and **cursors** for results that are too big to hold: `DECLARE`, `FETCH`, `MOVE` and `CLOSE`, also `SCROLL` and `WITH HOLD` ([more](docs/cursors.md)).
- **`COPY`** in and out, `SET`, time limits, cancelling. `marrow dump` writes a database as SQL, which stock Postgres can load too.
- **Users, passwords and rights:** `CREATE USER .. PASSWORD ..` with SCRAM, `GRANT` and `REVOKE` for tables, columns, sequences, schemas and types, and roles in roles, as in Postgres ([Rights](docs/server.md#rights)). Rules about rows (`CREATE POLICY`) let each customer of an app see only their own ([how](docs/server.md#rules-about-rows)).
- **Drivers and ORMs:** we ran the same small apps with 15 setups beside Postgres 19, and 581 of 608 steps came out the same. Drizzle, GORM, Kysely, lib/pq, PHP PDO and postgres.js do everything the same. With Diesel, pgx, Laravel, Npgsql with Dapper, Prisma, tokio-postgres and sqlx nearly everything works, and Entity Framework Core works without its migrations. psycopg and node-postgres are tested too. Rails, Django, Hibernate, SQLAlchemy, TypeORM and a dozen more [can start too](docs/compat.md#what-else-can-start), some of them only with what's on `main`, not with 0.2.0. [What works with which](docs/compat.md)

### New since 0.2.0

These features are on `main`. Development builds can change their file layout between commits. Use fresh test databases when switching between incompatible builds.

- **[`CREATE TABLE AS`](docs/table-as.md)** saves a query or `VALUES` as a table. Use `WITH NO DATA` for just the columns. `SELECT .. INTO` works too.
- [Serve a directory](docs/server.md#starting-with-a-database-directory) with `marrow serve --root ./data`. Connect to `postgres` to create or drop databases. Each has its own data file and WAL. The default budgets allow an app and its shadow database to stay open together.

- **[Built-in ranges](docs/types.md#built-in-ranges)** represent intervals of integers, decimals, dates and timestamps. Use `@>` for containment and `&&` for overlap. [Custom ranges](docs/types.md#custom-ranges) support 19 endpoint types.
- **[Window functions](docs/queries.md#window-functions)** accept `IGNORE NULLS` for `lag`, `lead`, `first_value`, `last_value` and `nth_value`.
- **[SQL and PL/pgSQL routines](docs/plpgsql.md)** support standalone function calls and procedures. Anonymous `DO` blocks support variables, loops, dynamic SQL and exception handlers. Each block with a handler gets its own savepoint.
- **[Named databases](docs/library.md#named-databases-in-a-directory)** in the shell and library have separate data files and write-ahead logs under one directory.
- **[TLS](docs/server.md#tls)** from a certificate that you give it. Other computers must then use it. It's Blood's own and nobody independent has checked it. `psql`, psycopg, node-postgres and Npgsql connect with `verify-full`. Only TLS 1.3 so far, which leaves out Npgsql on Macs and older Windows.
- **[`EXPLAIN`](docs/explain.md)** shows how a query runs, as text or JSON, without costs and without `ANALYZE`.
- **[`pg_stat_activity`](docs/activity.md)** shows who is connected, what they're doing and what they wait for.
- **Clients that vanished** are noticed after two minutes and let go of their locks, with Postgres's `tcp_keepalives` settings.
- **Fewer deadlocks:** an update finds out that a unique key is held before it changes the row, as in Postgres.
- **Rails, Hibernate, Liquibase and SQLAlchemy with asyncpg** can connect.

### Not yet

Triggers, stored functions inside larger expressions, materialized views, additional extensions, additional range subtypes and options, multiranges, temporary tables, `EXPLAIN ANALYZE`, and some of what tools ask the system tables. **It's also slower than Postgres** ([how much](#how-fast-is-it)). [The backlog](BACKLOG.md) has the order they're coming in.

## How fast is it?

**Slower than Postgres, so far.** We built the features first and have tuned little. These are queries a second for Marrow 0.2.0 and Postgres 19 on the same PC, with every commit flushed to disk and all data in memory:

| | Clients | Postgres 19 | Marrow 0.2.0 |
|---|---|---|---|
| Look up a row by its key | 1 | 22,173 | 13,975 |
| Look up a row by its key | 16 | 226,928 | 57,091 |
| Update a row | 16 | 5,027 | 3,019 |
| One person's orders (small join) | 16 | 154,887 | 57,491 |
| `GROUP BY` over 200,000 rows | 1 | 93 | 11 |
| Join of 400,000 and 200,000 rows, grouped | 1 | 20 | 1.9 |

For an app that reads and writes a few rows at a time that's plenty. For reports over whole tables, Postgres is the better choice for now. [All the numbers, and how we measured](docs/speed.md#marrow-020-beside-postgres-19-2026-12-30).

## Tell us what breaks

[Open an issue](https://github.com/jtwebman/marrow/issues): a wrong answer, a crash, a file that won't open, or something your app needs. What people try to build decides what comes next. We don't take pull requests, but a good report is worth as much.

## Built on Blood, with our own patches

Blood is moving fast, and so are we. A database asks a lot of a young language, so we keep running into bugs that nobody has met yet. We don't work around them. We fix them in the compiler and [tell Blood's makers](https://github.com/anomalyco/blood/issues?q=author%3Ajtwebman), with a small program that shows the bug and a link to our fix, so that the next project doesn't hit it too.

**Building from source requires [our patched compiler](https://github.com/jtwebman/blood/tree/marrow-v0.0.30).** The build script uses the official Blood 0.0.30 release to build the exact revision in [scripts/blood.pin](scripts/blood.pin). The installer includes a finished program.

We check for upstream fixes hourly and test upgrades on a separate branch. We retire a patch when the regression test passes with the upstream fix. The compiler and its package revisions move together.

To build it yourself, see [docs/building.md](docs/building.md).

## The plan in short

- **Runs like SQLite:** one `app.db` file plus a write-ahead log. Use it as a library, a shell or a server.
- **Speaks Postgres:** the same protocol, SQL and types. Anything unsupported gets a clear error, never a wrong answer.
- **ACID, always on:** "committed" means it's on disk, and no setting turns that off.
- **Many writers at once:** only transactions changing the same row wait for each other, and a transaction can read from its own start point.
- **No vacuum:** rows change in place. Old versions go to append-only history files that are deleted once nobody needs them. Transactions have a 10-minute limit by default to keep it small.
- **Lots of connections:** no process or thread per connection. The goal is 100,000 idle ones in 1 GB, where stock Postgres held 383 on our test machine.
- **Fast backups:** stream an exact snapshot while the database is in use, aiming for the speed of the disk.
- **Spots trouble early:** checksums on every page, and warnings and refusals before disk or memory runs out.

It isn't a port of Postgres or SQLite, and it uses its own file format. Tables and data will move over with an import command.

## What's next

Work in progress includes

1. TLS 1.2, further composite type checks and multiple databases in one server
2. **Triggers and stored functions inside expressions**
3. **Search** that's built in, by words and by meaning
4. **Tables made for time series,** databases in memory, and `marrow lint`
5. **Speed,** once the features are there

## Read more

- **[The full plan](plan.md):** the design, the guarantees, the research behind it and the risks
- **[The backlog](BACKLOG.md):** every task, what's done and what's next
- **[Storage design](docs/storage.md):** how data stays safe through crashes
- **[Running queries](docs/queries.md):** how SQL runs on it, and where it differs from Postgres on purpose
- **[Prepared statements](docs/prepared.md)**
- **[`EXPLAIN`](docs/explain.md):** how to see what a query does
- **[`pg_stat_activity`](docs/activity.md):** who is connected, what they're doing and what they wait for
- **[`LISTEN` and `NOTIFY`](docs/notify.md)**
- **[Cursors](docs/cursors.md)**
- **[PL/pgSQL](docs/plpgsql.md)**
- **[The server](docs/server.md):** what it can do, and how it works
- **[The library and the shell](docs/library.md):** how to use them
- **[Measurements](docs/speed.md):** what we've timed so far, against stock Postgres
- **[Agent guide](AGENTS.md):** Marrow is built with AI coding agents, and this is how they work on it

## License

[MIT](LICENSE). The Blood agent skill in `.claude/skills/blood` comes from the Blood project, also [MIT](.claude/skills/blood/LICENSE).
