# What works with which library

Small apps made with the libraries people use, run against stock Postgres 19 and Marrow. Each has the same blog tables (users, posts, tags, comments) and the same steps, so you can see whether your stack works.

## What works

**Development build, January 1, 2027.** Laravel 13 matched PostgreSQL 19 on all 59 steps. Both `artisan db:show` runs succeeded. The new test opened an extra connection and verified that `db:show --json` reported exactly one more. All 32 connection and object browser queries from pgAdmin 4 version 9.20 also matched, including the two flags from `pg_stat_gssapi`. This check runs the SQL from pgAdmin's driver and templates.

With [a root server](server.md#starting-with-a-database-directory), EF Core 11 deleted its idle database and recreated the blog schema. `EnsureDeletedAsync()` returned true, then two calls to `EnsureCreatedAsync()` returned true and false. Prisma applied three migrations in both configurations. It created and removed its own shadow database on a fresh server and also worked with a separate `shadowDatabaseUrl`. Use the latter if the app database or `postgres` has stored roles.

Django 6.1.4 created a test database, applied migrations, wrote and read a row, then removed the test database. Rails Active Record 8.1.4.1 created a database with `ENCODING = 'utf8'`, wrote and read a record, and dropped the database.

Npgsql 11 with Dapper reported all three isolation levels correctly and reused a connection after a failed serializable commit. With tokio-postgres 0.7.19 a serializable transaction counted the rows in `tags` and committed. Four psycopg connections retried on `40001` and recorded all 56 successive counts exactly once, including after restart.

These are focused development checks. The comparison tables below are from the earlier run.

**Development build, December 30, 2026.** The focused EF Core run matched PostgreSQL 19 on 44 of 45 steps. Both migration APIs worked, including rolling back a migration and running the same idempotent script twice. The remaining step uses `EnsureDeleted()`, which requires `DROP DATABASE`. The results below describe the earlier driver comparison.

Tested on 2026-12-30 with Marrow 0.2.0 (`a49a6122`). Diesel, Prisma and sqlx were tested again later that day on `main`. A step counts when the program printed the same with both servers. Steps that read the tables, such as `prisma db pull`, print all that they read.

| | version | steps the same | what fails |
|---|---|---|---|
| Diesel | 2.4 | 44 of 45 | `diesel setup` in a new project |
| Drizzle on node-postgres | 0.45 | 41 of 41 | |
| Drizzle on postgres.js | 0.45 | 39 of 39 | |
| GORM | 1.31 | 42 of 42 | |
| Kysely | 0.29 | 37 of 37 | |
| PHP PDO | 8.5 | 30 of 30 | |
| postgres.js | 4.4 | 34 of 34 | |
| lib/pq | 1.12 | 24 of 24 | |
| pgx | 5.14 | 45 of 46 | composite types and ranges |
| Laravel | 13 | 56 of 58 | `db:show` |
| Npgsql with Dapper | 11 | 51 of 53 | serializable transactions, composite types and ranges |
| Prisma | 7.10 | 45 of 47 | `migrate dev` without a shadow database of its own |
| tokio-postgres | 0.7 | 23 of 25 | serializable transactions, composite types and ranges |
| sqlx | 0.9 | 42 of 43 | composite types and ranges. With 0.2.0 also `query!`, `sqlx prepare` and `describe` |
| Entity Framework Core | 11 | 32 of 44 | its migrations, and what builds on them |

So with all of them you can read, filter, sort, page, join, group, insert, upsert, update and delete, with transactions, enums, dates, JSON and arrays, and all but Entity Framework Core make and change their own tables.

The 23 steps that fail have five causes: `DO` and functions in PL/pgSQL (12 steps), composite types and ranges (4), `CREATE` and `DROP DATABASE` (3), serializable transactions (2) and `pg_stat_activity` (2). None of them differs only in words.

## What doesn't, and what to do instead

- **Entity Framework Core on 0.2.0** stops at a PL/pgSQL `DO` block in `dotnet ef database update` and `Migrate()`. Development builds now support [anonymous blocks](plpgsql.md). The driver results above predate this change. On 0.2.0, `EnsureCreated()` makes the tables in an empty database and `dotnet ef dbcontext scaffold` writes classes for existing tables. With tables from `EnsureCreated()`, the 30 other steps of the app give the same as Postgres, enums too. `EnsureCreated()` doesn't change existing tables. `EnsureDeleted()` requires `DROP DATABASE`.
- **sqlx with Marrow 0.2: `query!` and its relatives can't check queries against Marrow,** and `cargo sqlx prepare` and `describe` fail, because they need `EXPLAIN` of a prepared statement. On `main` they work. Queries without the macros work: `query`, `query_as` with a struct, `query_scalar`. The macros work too if a Postgres server checks them: make the tables there, run `cargo sqlx prepare` against it, build with `SQLX_OFFLINE=true`, and run the program against Marrow.
- **Prisma: `prisma migrate dev` needs a second Marrow.** It tries migrations in a database of their own, the shadow database, which it can't make by itself because a Marrow server has only one. Start one more server for it, with a file that holds nothing else, since Prisma empties it each time:

  ```
  marrow serve shadow.db --port 5433
  ```

  and tell Prisma in `prisma.config.ts`:

  ```ts
  datasource: {
    url: process.env.DATABASE_URL,
    shadowDatabaseUrl: 'postgres://postgres@localhost:5433/shadow',
  },
  ```

  Then `migrate dev` makes and applies migrations, and `migrate diff --from-migrations` works, as with Postgres. `migrate deploy`, `migrate status`, `migrate reset`, `db push` and `db pull` need no second one.
- **Diesel** 2.4.1 successfully ran `diesel setup` in a fresh project on the development build. Keep the initial migration. It defines two [PL/pgSQL functions](plpgsql.md) for `updated_at`. Attaching and firing triggers is still pending.
- **Laravel** 13 can count open connections through [`pg_stat_activity`](activity.md) on development builds. `php artisan db:show --counts` lists table row counts. The connection total may differ between servers because PostgreSQL also lists its background processes.
- Development builds support [serializable transactions](queries.md#serializable-transactions). A writer can receive `40001` at commit if another writer committed after its first query, even on unrelated tables. Retry the whole transaction.
- **Postgres's `pg_dump` can't read from Marrow.** It stops at a system table that we don't have. `marrow dump` writes the whole database as SQL, and `marrow load` reads it. Postgres can read it too, as long as it has nothing that only Marrow takes.
- Development builds support [named composites](types.md#composite-types), [built-in ranges](types.md#built-in-ranges) and [custom ranges](types.md#custom-ranges). The shared `place` and `stretch` example and the captured type queries from pgx, Npgsql, tokio-postgres and SQLx have passed focused checks. The table above reports the last full driver comparison.

Tools that read tables or columns without `ORDER BY` can list them in another order than with Postgres, which promises none either.

## What else can start

A quick look at more libraries and tools: each connects the way it does by itself, makes a table, puts a row in, reads it and lists the tables and their columns, beside stock Postgres. A few also change a table or run a migration. **Nothing else was tried,** so "yes" says that you can start with one, not that all of it works. Tested on 2026-12-30 with `main`, and with the branch for 0.2.1 (`4e639a1e`), which gave the same. 0.2.0 is older.

| | starts | with 0.2.0 |
|---|---|---|
| Ruby on Rails (ActiveRecord 8.1) | yes, but loading a `schema.rb` made with Postgres fails: delete its line `enable_extension "pg_catalog.plpgsql"` | couldn't connect |
| Hibernate 7.1, and so Spring Boot with JPA | yes | couldn't connect |
| Django 6.1 | yes | yes |
| SQLAlchemy 2.1 with psycopg or psycopg2 | yes | yes, but it couldn't list a table's columns |
| SQLAlchemy 2.1 with asyncpg | yes | couldn't connect |
| pandas 3.1 | yes | yes |
| peewee 4.5 | yes | yes |
| JDBC (pgjdbc 42.7), also with HikariCP | yes | yes, but no primary keys (`getPrimaryKeys`) |
| Flyway 11 | yes | yes |
| Liquibase 4.33 | yes | no |
| TypeORM 1.1, Knex 3.3, Objection 4.4 | yes | yes |
| Sequelize 6 | yes | yes, but `sync({ alter: true })` failed |
| MikroORM 7.2 | yes | yes, but it couldn't compare tables |
| Doctrine (DBAL 4, ORM 3, Migrations 3) | yes | yes |
| Sequel 5 | yes | yes |
| Ecto 3 and Postgrex | yes | not tried |
| DBeaver's questions | yes | no list of settings, and a table's indexes failed |
| pgAdmin's questions | yes, all 32 matched on the development build | no |

These checks run queries taken from the DBeaver and pgAdmin sources. Testing the graphical applications is still pending.

## How it's tested

These tests run before each release, not with every commit. `scripts/compat.sh` runs all of the apps, one after the other, and ends with a short table. It fails if a step that was fine at the last release isn't any more. Those steps are in `compat/fine.txt`, and `scripts/compat.sh --remember` writes it anew.

`scripts/first.sh` takes the quick look, also before each release, with the programs in `compat/first`. It fails if a step differs that isn't in `compat/first/known.txt`.

`scripts/compat.sh NAME` builds the app in `compat/NAME`, runs it against both servers and compares what it prints, step by step. The SQL that was sent, with its answers, is in `build/compat/NAME/{stock,marrow}.sql`. A line with `ROWS` names a query that gave another number of rows, even if the step is the same. Everything runs in containers without a network.

To add a library, make `compat/NAME`:

- **`Dockerfile`**, built from the folder `compat`, so it starts with `COPY NAME/..`. Pin the base image by its digest and commit the lock file.
- **The container is started four times,** with one argument. `migrate` makes the tables with the library's own tool, in the steps `migrate` and `change a table` (a second migration that adds the column `users.bio` and an index on `users.name`). `app` runs the other steps. `tools`, which may do nothing, runs what else the library's tools do, such as comparing the tables with a schema. `schema`, which may do nothing too and starts with an empty database, runs the tools that read the tables. They must print what they read: that a tool didn't fail says little.
- **It connects** with `DATABASE_URL`, or `PGHOST`, `PGPORT`, `PGUSER`, `PGPASSWORD` and `PGDATABASE`. TLS is off.
- **Before each step** write its name to the file `$STEP_FILE`. Afterwards print `step NAME: ok` and what it found, each line with two spaces in front, or `step NAME: SQLSTATE message`. Whatever else a tool says goes to stderr. A step that fails doesn't stop the others.
- **Tables:** if they aren't all there after `migrate`, those that are get dropped and `compat/shared/tables.sql` makes them with what Marrow has today, or `compat/NAME/tables.sql` if the library needs other types. Then `compat/shared/rows.sql` fills them.
- **Rows made by `insert` and `insert many`** get their ids from the database. The other steps give theirs, so that one missing feature doesn't fail them all.

`compat/postgres-js/app.mjs` has every step. `scripts/compat.sh --schema NAME` runs only `schema`, against stock, and saves what the library's tools ask about the tables in `compat/NAME/schema-queries.sql`.
