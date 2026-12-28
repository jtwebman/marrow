# What works with which library

Small apps made with the libraries people use, run against stock Postgres 19 and Marrow. Each has the same blog tables (users, posts, tags, comments) and the same steps, so you can see whether your stack works.

Marrow is young: with nearly every library below you can read, change and delete rows in tables that are already there, and insert rows, with ids that you choose or that the database counts up, but no library can make its own tables yet. That's what comes first now.

## What works

**The same as Postgres with all of them,** except many-to-many in EF Core: finding rows by id, filtering, searching text, one-to-many and many-to-many relations, updating, deleting, transactions with rollback, the error for a duplicate, and dates, JSON, arrays and other types. Savepoints and connection pools too, where the app uses them.

The rest is in the table: "yes", or the tasks in [`BACKLOG.md`](../BACKLOG.md) that it still waits for. "-" means that the app doesn't do it. Drizzle was tested on node-postgres and on postgres.js.

| | postgres.js 4.4 | Kysely 0.29 | Drizzle 0.45 | Prisma 7.10 | Laravel 13 | PHP PDO |
|---|---|---|---|---|---|---|
| make the tables (its own migrations) | 4, 7, 10c | 3, 4, 7, 10c, S, L | 4, 5, 7, 10c | 3, 4, 5, 7, 10c, S, L | 3, 4, 5, 7, S | 4, 7, 10c |
| change a table later | 4, 5 | 3, 4, 5, S, L | 4, 5 | 3, 4, 5, S, L | 3, 4, 5, S | 4, 5 |
| insert, with ids from the database | yes | yes | yes | yes | yes | yes |
| order and page | yes | yes | yes | 3 | yes | yes |
| count | yes | yes | yes | 3 | yes | yes |
| related rows in one query, as JSON | 2, 3 | 2, 3 | 2, 3 | - | - | - |
| count related rows | - | - | - | 2, 3 | 3 | - |
| totals by group | 2 | 2 | 2 | 2 | 2 | 2 |
| distinct | - | - | - | yes | 2 | - |
| upsert | 6 | 6 | 6 | 6 | 6 | 6 |
| delete a row with its children | 7 | 7 | 7 | 7 | 7 | - |
| `exists` | 3 | 3 | 3 | 3 | 3 | - |
| subqueries | 3 | 3 | 3 | - | - | - |
| enum | 10c, S | 10c | 10c | 10c | yes | 10c |
| only in some | insert from arrays: 3b; `listen`: 6b; cursors, `copy` and cancelling: yes | look at the tables: S | `drizzle-kit push`: 2, 3, 3b, 5, S; `pull`: 2, 3, 3b, S | `migrate status`: 3, S; `db push` and `db pull`: 3, 3b, S; `migrate dev`: all of these and `CREATE DATABASE` | `update or create` and reading in pieces: yes; `lockForUpdate`: yes; `migrate:status`, `db:show`: 3, S; `migrate:rollback`: 4, 5; `migrate:fresh`: 3, 4, 5, 7, S; looking at columns: 3, S, at indexes and foreign keys: 2, 3, 3b, S | `copy`: yes; scrolling cursors: S4-2b; types of columns: S |

### Go, Rust and C#

The numbers mean the same. EF Core and Npgsql first ask for every type there is, which needs **3** and **S**. Until then open the connection without that: `UseNpgsql(url, o => o.ConfigureDataSource(d => d.ConfigureTypeLoading(t => t.EnableTypeLoading(false))))`, or the same call on Npgsql's data source. The table is for programs that do.

| | GORM 1.31 | EF Core 11 | Diesel 2.4 | sqlx 0.9 |
|---|---|---|---|---|
| make the tables (its own migrations) | 4, 7, 10c, S | 3, 4, 7, 10c, S, L, `DO` | 4, 7, 10c, F | 4, 7, 10c |
| change a table later | 3, 4, 5, S | 3, 4, 5, S, L, `DO` | 4, 5, F | 4, 5 |
| insert, with ids from the database | yes | yes | yes | yes |
| order and page | yes | yes | yes | yes |
| many-to-many | yes; adding: 6 | 3 | yes | yes |
| count | yes | yes | yes | yes |
| totals by group | 2 | 2 | 2 | 2 |
| distinct | 2 | 2, 3 | 2 | - |
| upsert | 6 | 6 | 6 | 6 |
| delete a row with its children | 7 | 7 | 7 | - |
| `exists` | - | 3 | 3 | - |
| subqueries | 3 | 3 | 3 | - |
| enum | 10c | 3, 10c, S | 10c, S | 3, 10c, S |
| cancelling | yes | yes | - | yes |
| only in some | `FOR UPDATE`: yes | related rows in a second query: yes | `FOR UPDATE`: yes; `diesel setup`: 2, 3, 3b, S and functions in PL/pgSQL | insert from arrays: 3b; `listen`: 6b; `inet`; `query!`, which checks queries while compiling: 2, 3b, 10c, S6-11 window functions, S |

The drivers pgx 5, lib/pq, Npgsql 11 with Dapper, and tokio-postgres do the rest as with Postgres: prepared statements in every mode, batches and pipelines, `COPY` in both directions, transactions, cancelling, pools, connections that the server closed, and all the fields of an error. What they still miss is `LISTEN` (**6b**), serializable transactions (S6-12), `inet`, `pg_sleep` (**F**) and, in Npgsql, `"char"` when it doesn't load types. When `LISTEN` is refused, lib/pq connects again and tries once more, without end, so set a time limit.

### What the numbers mean

- **2** S6-2 `GROUP BY` and `DISTINCT`
- **3** S6-3 subqueries, `WITH`, `UNION`, `LATERAL`; **3b** S6-3b functions in `FROM`
- **4** S6-4 indexes, which work since
- **5** S4-3d and S6-5 `ALTER TABLE`: new columns with a default, changing a type, and primary keys. The rest works since
- **6** S6-6 `ON CONFLICT`; **6b** S6-6b `LISTEN`
- **7** S6-7 foreign keys that are added by `ALTER TABLE`, which work since
- **10c** S6-10c enums
- **S** S4-3c and S6-14 system tables, which say what tables there are
- **L** S2-10d `LOCK TABLE`, `FOR UPDATE` and advisory locks, which all work since
- **F** functions that do something while a query runs. `set_config`, `pg_sleep`, advisory locks, UUIDs, `random()` and `clock_timestamp()` work since
- **`DO`** a block of PL/pgSQL, with which EF Core makes its own table on every run. That isn't planned.

Until then a step fails with an error that names what's missing, with one exception: PDO's `getColumnMeta` hides the error and leaves out the table's name, and the type's if it's one that PDO doesn't know.

`prisma migrate dev` makes a second database to try migrations in, and a Marrow server has only one.

## How it's tested

These tests run before each release, not with every commit. `scripts/compat.sh` runs all of the apps, one after the other, and ends with a short table. It fails if a step that was fine at the last release isn't any more. Those steps are in `compat/fine.txt`, and `scripts/compat.sh --remember` writes it anew.

`scripts/compat.sh NAME` builds the app in `compat/NAME`, runs it against both servers and compares what it prints, step by step. The SQL that was sent, with its answers, is in `build/compat/NAME/{stock,marrow}.sql`. Everything runs in containers without a network.

To add a library, make `compat/NAME`:

- **`Dockerfile`**, built from the folder `compat`, so it starts with `COPY NAME/..`. Pin the base image by its digest and commit the lock file.
- **The container is started three times,** with one argument. `migrate` makes the tables with the library's own tool, in the steps `migrate` and `change a table` (a second migration that adds the column `users.bio` and an index on `users.name`). `app` runs the other steps. `tools`, which may do nothing, runs what else the library's tools do, such as comparing the tables with a schema.
- **It connects** with `DATABASE_URL`, or `PGHOST`, `PGPORT`, `PGUSER`, `PGPASSWORD` and `PGDATABASE`. TLS is off.
- **Before each step** write its name to the file `$STEP_FILE`. Afterwards print `step NAME: ok` and what it found, each line with two spaces in front, or `step NAME: SQLSTATE message`. Whatever else a tool says goes to stderr. A step that fails doesn't stop the others.
- **Tables:** if they aren't all there after `migrate`, those that are get dropped and `compat/shared/tables.sql` makes them with what Marrow has today, or `compat/NAME/tables.sql` if the library needs other types. Then `compat/shared/rows.sql` fills them.
- **Rows made by `insert` and `insert many`** get their ids from the database. The other steps give theirs, so that one missing feature doesn't fail them all.

`compat/postgres-js/app.mjs` has every step. `scripts/compat.sh --schema NAME` runs the container with `schema` against stock and saves what the library's tools ask about the tables in `compat/NAME/schema-queries.sql`.
