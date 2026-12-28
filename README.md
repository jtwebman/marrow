# Marrow

An experimental database written in [Blood](https://github.com/anomalyco/blood). It aims to run like SQLite and speak Postgres: one file, nothing to set up, and your existing Postgres drivers just work.

> [!WARNING]
> **Not ready for real use.** There's a shell, a library and a server that run basic SQL on one table at a time, and Blood itself is pre-alpha. The file format will still change. Don't trust it with data you care about.

## What works today

```
$ marrow app.db
app=> create table t (a int primary key, b text);
CREATE TABLE
app=> insert into t values (1, 'one'), (2, 'two') returning a;
```

Tables with primary keys, unique and check rules, `SELECT` from one table with `WHERE`, `ORDER BY`, `LIMIT` and simple totals, `INSERT`, `UPDATE`, `DELETE`, `RETURNING`, and transactions with savepoints at both isolation levels. Columns can be numbers, text, dates, times, intervals, `bytea`, UUIDs and arrays of them. Also `COPY`, `SET` and, in the server, time limits. Joins, `GROUP BY`, foreign keys and indexes that aren't unique aren't there yet. `marrow serve app.db` lets programs on the same computer use the database with `psql` or an ordinary Postgres driver. psycopg and node-postgres are tested. You build it from source: `blood build marrow_app.main -o marrow`.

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

## Where it's going

1. **Speed ceiling:** time a bare Blood server against stock Postgres
2. **Storage:** pages, B+tree, write-ahead log, recovery, transactions and backups
3. **First SQL:** tables, keys, reads, writes and transactions
4. **Server:** `psql`, `pgbench` and common Postgres drivers
5. **Go/no-go:** pass every ACID test and beat stock Postgres on simple lookups, or stop and rethink
6. **Wider SQL**, then importing from Postgres, then opening it up to testers

## Read more

- **[The full plan](plan.md):** the design, the guarantees, the research behind it and the risks
- **[The backlog](BACKLOG.md):** every task, what's done and what's next
- **[Storage design](docs/storage.md):** how data stays safe through crashes
- **[Running queries](docs/queries.md):** how SQL runs on it, and where it differs from Postgres on purpose
- **[The server](docs/server.md):** what it can do, and how it works
- **[The library and the shell](docs/library.md):** how to use them
- **[Measurements](docs/speed.md):** what we've timed so far, against stock Postgres
- **[Agent guide](AGENTS.md):** Marrow is built with AI coding agents, and this is how they work on it

## License

[MIT](LICENSE). The Blood agent skill in `.claude/skills/blood` comes from the Blood project, also [MIT](.claude/skills/blood/LICENSE).
