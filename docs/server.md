# The server

```
marrow serve app.db [--port 5432] [--listen ADDRESS] [--memory MB] [--temp MB] [--reserve MB] [--connections N] [--loops N] [--collation NAME] [--tls-cert FILE --tls-key FILE [--allow-plain]]
psql -h 127.0.0.1 app
```

It makes the file if it isn't there. The defaults are port 5432, 256 MB, 10,000 connections and 4 event loops. Sorts that don't fit in memory may take 10 GB of disk (`--temp`), then they fail with `53400`. `--collation` says how a new database sorts text (`docs/collations.md`). Only programs on the same computer can connect, unless you say so with `--listen` (see [Passwords](#passwords)).

## Starting with a database directory

```
marrow serve --root ./data
psql -h 127.0.0.1 -d postgres
```

Use an existing private directory that only Marrow manages. The server opens or creates `postgres.db` and its WAL there. Before accepting clients it retries unfinished creates and drops recorded in the [maintenance catalog](storage.md#the-servers-maintenance-catalog). It leaves unregistered databases alone. Serving a file directly never runs this directory recovery, even for a file called `postgres.db`.

Connect to a ready database by name, for example with `psql -h 127.0.0.1 -d shop`. The server checks the login and `CONNECT` privilege in the selected database. A connection stays with that database until it closes. An unknown name gets `3D000`, even when a client defaults to the login name. Connecting never creates a database.

Run each database command on its own. Connecting to `postgres` works for both development and servers with stored roles. With `psql` connected as above, try this in a fresh directory.

```sql
CREATE DATABASE shop;
\connect shop
CREATE TABLE items (n integer);
INSERT INTO items VALUES (22);
SELECT current_database(), n FROM items;
\connect postgres
DROP DATABASE shop;
```

The effective role needs `CREATEDB` to create a database. The creator owns the directory entry and can drop it. Superusers can do both. The new database starts empty and has its own roles and grants. Use simple names such as `shop_test`. Marrow accepts lowercase ASCII letters, digits, underscores and hyphens, with restrictions for reserved filenames. New databases use UTF-8. The explicit `ENCODING = 'utf8'` used by Rails and the spelling `'UTF-8'` work too. Other encodings and options such as `TEMPLATE` are unsupported.

On a fresh development server, the implicit owner can also create and drop databases from an app connection. This lets Prisma create its own shadow database for `migrate dev`. If either the app database or `postgres` has stored roles, use `postgres` for database commands. For Prisma, create a separate empty shadow database there and configure `shadowDatabaseUrl` to use it. Each database has its own roles, even if the names match.

A transaction block or a multi-statement batch gets `25001`. A duplicate name gets `42P04`. Use `DROP DATABASE IF EXISTS shop` if a missing name should succeed. Close connections to the database before dropping it. With `DROP DATABASE shop WITH (FORCE)`, Marrow gives a closing connection until the next disconnect check or one-second tick to finish. A busy database still gets `55006`. Marrow never terminates another connection for a drop. You cannot drop `postgres`. Serving or opening a single file leaves database administration unavailable.

With the default limits the server can keep `postgres` and two other databases open together, for example an app and its shadow database. It divides memory, temporary space and any explicit disk reserve evenly across those three slots. Below 96 MB of memory, or with a positive temporary budget or explicit reserve under 3 MB, the server uses two slots in total. Multiple clients can use the same database. To open another database when all slots are full, the server first closes an idle child. If it is still in use, the new connection gets `53300`. To set a password before listening on other computers, use `marrow --root ./data postgres` in the shell for `postgres` and substitute each database's name for its own logins.

In root mode, run this query from any database to see the databases recorded as ready. Connect to `postgres` to look up the owners of directory entries.

```sql
SELECT oid, datname, pg_get_userbyid(datdba) AS owner, datallowconn
FROM pg_catalog.pg_database
ORDER BY datname;
```

A new root lists just `postgres`. Ready databases show `datallowconn = true`. The query skips unfinished changes and files created independently with `open_in`. In `psql`, `\l` lists the same names from any database. A repeatable-read transaction keeps its original list. Dropping and recreating the same name gives it a new OID. The current database's OID matches its entry in `postgres` and its `datid` in `pg_stat_activity`.

Grants and roles belong to individual databases. `has_database_privilege` returns `NULL` for another database's name or OID, and `\l+` shows `No Access` for its size. Looking up role names in an app database uses that app's roles. To check who can drop a database, query `postgres`.

## Checking database health

Run `SELECT * FROM pg_catalog.marrow_health` in the shell, through a Postgres driver or in the library. The view returns one row for the connected database. In directory mode the limits are that database's share of the server budgets.

```sql
SELECT datname, connections, oldest_xact_start,
       round(100.0 * memory_used_bytes / memory_limit_bytes, 1) AS memory_pct,
       memory_used_bytes, memory_fixed_bytes, memory_limit_bytes, memory_warning,
       temp_used_bytes, temp_limit_bytes,
       wal_pending_bytes, wal_stuck, wal_stopped, history_stopped
FROM marrow_health;
```

- `datname` and `datid` identify the current database. `connections` includes the connection running the query. `oldest_xact_start` includes idle transactions and can be the start of the health query itself.
- `database_bytes` counts pages in use, as `pg_database_size(current_database())` does. It excludes the WAL and temporary files. Filesystem free space is still unavailable.
- `memory_used_bytes` counts memory charged to the database, including `memory_fixed_bytes`, the amount reserved when the database opens. With a very small budget, even an idle database can reach the warning threshold. `temp_used_bytes` counts temporary blocks in use. Limits are in bytes. A limit too large for a SQL `bigint` is `NULL`.
- `wal_pending_bytes` estimates how much log data awaits a flush. `wal_stuck` means a flush failed. Check available disk space. `wal_stopped` and `history_stopped` indicate that the respective writer stopped after an error. Check the storage error before reopening the database.

At 80% of the memory budget, `memory_warning` turns true. The server logs a warning for that database and active clients receive a Postgres `WARNING` (SQLSTATE `01000`) when starting a statement. Each open database logs at most once a minute. Each connection gets at most one memory warning a minute. The flag clears as soon as a sample falls below 80%. The warning alone doesn't cancel any work.

Check for unused prepared statements and cursors, or increase `--memory` at the next restart. To suppress warnings on one connection, run `SET client_min_messages = error`. This also suppresses other warnings and notices on that connection.

Each execution takes a fresh sample. Repeated references in one statement use the same sample. Counters can change while Marrow collects them. The view does not run a corruption check or expose individual sessions' SQL.

## What works

- **Simple queries:** what `psql` sends, with any number of statements in one message. They're one transaction, as in Postgres.
- **Prepared queries,** which most drivers use: named or not, with parameters and results as text or binary, results fetched in parts, and pipelines. `PREPARE`, `EXECUTE`, `DEALLOCATE` and `DISCARD` work as SQL too (`docs/prepared.md`).
- **`LISTEN` and `NOTIFY`,** so that sessions can tell each other that something changed. A listener that's too slow is cut off, and never holds up others (`docs/notify.md`).
- **[`pg_cancel_backend(pid)`](activity.md#cancel-a-running-query)** stops a running statement on another connection to the same database. Find its PID in `pg_stat_activity`.
- **[`pg_terminate_backend(pid, timeout)`](activity.md#end-a-server-connection)** disconnects the session and releases its locks. The optional timeout controls how long the caller waits, in milliseconds.
- **Cursors:** `DECLARE`, `FETCH`, `MOVE` and `CLOSE`, also `WITH HOLD` (`docs/cursors.md`).
- **`COPY`** between a table or a query and the client, as text, CSV, binary or JSON (out only), with all of Postgres 19's options. `\copy` in `psql` and `copy()` in psycopg use it.
- **Ctrl-C** (`57014`), also while a statement waits for a row.
- **`scripts/serve-diff.sh`** asks this server and stock Postgres 19 the same random things and compares all that a client hears: rows, column names, types and sizes, tags, notices, whether a transaction is open, and errors with their code, message, detail, hint and position. Then it sends both random pipelines of prepared queries and compares every message, and random `COPY`s with good and damaged data.
- **`scripts/drivers.sh`** runs one ordinary program with psycopg and one with node-postgres on both, which must print the same.

## Passwords

A new database has no users: any program on this computer gets in, by any name. To let in others, make a user with a password, and then say on which address to listen (`*` for all):

```
marrow app.db "create user ann superuser password 'a long one'"
marrow serve app.db --listen '*'
psql "host=192.168.1.20 dbname=app user=ann"
```

- **As soon as one user has a password, everyone needs one** who connects to the server, also from this computer. A notice says so. If nobody has one any more, programs on this computer get in without, and the server won't listen beyond it: it doesn't start with `--listen`, and if it already listens, it lets nobody in.
- **Whoever can open the file can do everything**, as with SQLite: `marrow app.db` and the library ask for no password. That's also the way back in if you forget yours.
- **`CREATE`, `ALTER` and `DROP` `ROLE`, `USER` and `GROUP`** work as in Postgres, with `LOGIN`, `VALID UNTIL` and the other options, and `\password` in `psql`.
- **`CONNECTION LIMIT`** says how many sessions may log in as a user (`53300` for the next one). It doesn't hold for superusers, and isn't for those who only `SET ROLE`.
- **Settings of a user** (`ALTER ROLE app SET statement_timeout = '5s'`, also `IN DATABASE`, `ALTER ROLE ALL` and `ALTER DATABASE .. SET`) count from the next login on. What's said for the user in the database wins, then the user, then the database, then `ALL`, and what the client asks for itself comes before all of them. `RESET` and `DISCARD ALL` go back to them. `role` works too: the session then begins as that role. `pg_db_role_setting` lists them.
- **Only a `SUPERUSER` may do everything.** Others get what they're given, see [Rights](#rights).
- **The first statement about users writes down the owner** too, by the name that you're connected with. From then on, names that don't exist are refused.
- **Passwords go through SCRAM-SHA-256,** as in Postgres: neither the network nor the file has the password itself. A wrong password, a name that doesn't exist, a user without a password and one that's expired all look the same from outside (`28P01`). A login may take a minute.
- **The connection isn't encrypted unless you turn on [TLS](#tls).** Without it, everything but the password can be read, and changed, on the way.
- **Not yet, `0A000`:** passwords with letters beyond ASCII, those that are already scrambled with MD5, and `ALTER ROLE .. SET` for `session_authorization` and `transaction_read_only` and its like, which do nothing in Postgres either. Use `default_transaction_read_only`.
- **`marrow dump` leaves out users**, as `pg_dump` does, and also who owns what and the settings kept for a user or the database. It warns of that.
- **Whoever makes a table, sequence, schema or type owns it.** `OWNER TO`, `REASSIGN OWNED` and `DROP OWNED` work as in Postgres, and a user who still owns something can't be dropped (`2BP01`).
- **`SET ROLE`, `SET SESSION AUTHORIZATION`** and their `RESET`, `SET LOCAL` and `set_config` work too, and end with the transaction or savepoint as other settings do. `current_user` changes with the next statement, not within the one that calls `set_config`.
- **Users can be members of others** (`GRANT ann TO bob`, `CREATE ROLE .. IN ROLE`), with `ADMIN`, `INHERIT` and `SET` as in Postgres 19. `pg_has_role` and `pg_auth_members` tell. Two sessions that do this at once wait for each other, so they can't make a circle, which they can in Postgres.
- **`GRANT` and `REVOKE` work as in Postgres** for tables, their columns, sequences, schemas, types, domains and the database, also for `ALL TABLES IN SCHEMA`, with `WITH GRANT OPTION`, `GRANTED BY`, `CASCADE` and `PUBLIC`. So does `ALTER DEFAULT PRIVILEGES`. `relacl` and its like show the rights, and `has_table_privilege` and its like answer by them.
- **Where rights differ from Postgres:**
  - Rights on Postgres's own tables, schemas (`public` aside) and types, on functions, on system columns such as `ctid`, on a sequence's columns and on the type of a table's rows can't be changed (`0A000`).
  - If you revoke a right on a table that you may not revoke, you're warned once, not once more for each column. If you may revoke only some, `REVOKE ALL` revokes those. Postgres can refuse both with `permission denied for column "tableoid"`.
  - `ALTER DEFAULT PRIVILEGES` can leave the owner of new objects no rights at all. Postgres then gives them the usual ones.
  - All settings of a user, a database or `ALL` together take at most 64 KB (`54000`).
  - Two sessions that change the rights on one object wait for each other. In Postgres the second one can fail with `tuple concurrently updated`.
- **`scripts/grant_scripts.py`** compares all of that with stock Postgres 19: `KIND=grants scripts/sql-diff.sh 1 1500`.
- **`scripts/login-check.sh`** logs in with `psql` and psycopg, with right and wrong passwords.

## TLS

```
marrow serve app.db --listen '*' --tls-cert server.crt --tls-key server.key
psql "host=db.example.com dbname=app user=ann sslmode=verify-full sslrootcert=system"
```

The files are PEM, as OpenSSL and Let's Encrypt make them: the certificate first and then those that lead to its authority, and a key without a password.

- **It's new.** Marrow on Linux let in `psql` 19, psycopg 3, node-postgres and Npgsql with `verify-full`, from the same computer and from another, and refused them where it should. On a Mac we tried it with `psql`, on Windows only with our own tests and OpenSSL's client.
- **Know what you get.** The TLS is Blood's own. Nobody independent has checked it or the cryptography below it, and TLS code is easy to get wrong. It should keep others from reading and changing what's sent, and our tests found nothing that breaks it, but tests aren't an audit. If you need audited TLS, put a proxy that does it in front, or a tunnel such as WireGuard.
- **It's off until you give both files.** From then on **other computers must use it:** without TLS they get `28000`, `connections from other computers must use TLS`. Programs on the same computer may do without. That's stricter than Postgres, because most drivers try TLS and quietly go on without it if that fails (`sslmode=prefer`), and nobody would notice. `--allow-plain` lets them.
- **In Docker,** a program on the host that connects through a mapped port counts as another computer.
- **Use `sslmode=verify-full`.** Only then does the client check that it talks to your server. `require` encrypts too, but whoever sits between them can pretend to be the server.
- **Only TLS 1.3 works for now.** 1.2 is next. Until then these can't connect with TLS, and get the error above:
  - **.NET on Macs** (Npgsql), all versions, unless you turn on Apple's newer TLS with `DOTNET_SYSTEM_NET_SECURITY_USENETWORKFRAMEWORK=1`, which .NET 10 brought.
  - **.NET, and other programs that use the system's TLS, on Windows 10, Windows Server 2016 and Windows Server 2019.** Windows 11 and Server 2022 have 1.3.
  - **Rust programs with `native-tls`** on the same systems. Those with `rustls` work.
  - **Java 8 before 8u341,** and OpenJDK before 8u352.
  - **`psql`, psycopg and whatever else uses OpenSSL** before 1.1.1, which is from 2018.

  We took that from what the makers of these write and haven't tried each of them.
- **A login is bound to its TLS connection** (`SCRAM-SHA-256-PLUS`), as in Postgres. `psql`, psycopg and Npgsql do that by themselves, and node-postgres with `enableChannelBinding: true`. Someone in between with a certificate of their own then can't pass the login on, even with `sslmode=require`. `channel_binding=require` makes sure of it. It can't work through a proxy that ends TLS, nor with a certificate signed with Ed25519.
- **A new certificate** needs no restart: the server looks at the files every 10 seconds, and new connections get what's there. If the two don't belong together or can't be read, the log says so and the old ones stay.
- **ECDSA keys are much faster than RSA.** On our test PC a login costs the server 0.06 ms with a P-256 key, 1.8 with RSA-2048 and 13 with RSA-4096. Two threads do nothing else, so a crowd that logs in hardly holds up those who are in: while 1,000 logins came with an RSA key, 50 at a time, 99% of someone's small queries were answered within 1 ms instead of 0.4, and the slowest took 24.
- **Strangers can't take all memory:** all handshakes together get an eighth of what sessions share, and one that isn't done within a minute is ended.
- **A connection that began with TLS,** without asking first (`sslnegotiation=direct`, since Postgres 17), works too.
- **`scripts/tls-check.sh`** is what we try real clients with: it connects `psql`, psycopg, node-postgres and Npgsql with `verify-full`, from the same computer and from another, and also in ways that must fail.
- **Not there:** client certificates, and encryption with Kerberos.

### With a proxy

A proxy on the same computer can do the TLS instead, for instance [stunnel](https://www.stunnel.org), which uses OpenSSL. It also lets in clients that only know TLS 1.2. Marrow then listens on this computer only and needs no certificate:

```
marrow serve app.db --port 5433
```

```
; stunnel.conf
sslVersionMin = TLSv1.2

[marrow]
accept = 5432
connect = 127.0.0.1:5433
protocol = pgsql
cert = /etc/marrow/server.crt
key = /etc/marrow/server.key
```

- **Give your users passwords first.** Marrow sees every client as one from this computer, because that's where the proxy is, and as long as nobody has a password, it lets in all programs on this computer. Through the proxy that would be everyone.
- **Keep Marrow's own port closed to others.** Without `--listen` it is.
- **Without TLS nobody gets in:** the proxy closes the connection.
- **Not through the proxy:** channel binding (`channel_binding=require`) and TLS without asking first (`sslnegotiation=direct`).

We tried this configuration with `psql`, with TLS 1.3 and 1.2 (`scripts/tls-check.sh proxy`).

## Rights

```
create role app login password 'a long one';
grant select, insert (name, email), update (email) on users to app;
grant usage on sequence orders_id_seq to app;
```

A user that isn't a superuser may do with their own tables what they like, and with others' only what they were given. Anything else is `42501`, at the same places as in Postgres 19: for each table and column that a query reads or changes, for `COPY`, `RETURNING`, `ON CONFLICT`, `FOR UPDATE`, `TRUNCATE`, `LOCK`, sequences, schemas and types, and for everything that takes the owner.

- **A right that's taken away is gone at once,** also for prepared statements, for whoever is logged in, and in a transaction that keeps to an old snapshot. Only a cursor or a query that's half read goes on, as in Postgres. The same goes for owners, memberships and `SUPERUSER`.
- **What follows from a foreign key** (`ON DELETE CASCADE` and so on) is done with the rights of the table's owner, defaults included. Whoever deletes a row needs no right on what refers to it.
- **Errors don't tell what you may not read.** `Key (email)=(..) already exists` and `Failing row contains (..)` leave out what isn't yours to see, or all of it. That there is such a key does show, as in Postgres.
- **Everyone may read the catalog,** so table and column names, defaults and comments aren't secret, as in Postgres. Passwords (`pg_authid`) are only for superusers.
- **A user needs `CONNECT`** on the database to log in. Everyone has it until you `REVOKE CONNECT ON DATABASE app FROM PUBLIC`.
- **`PUBLIC` may use the schema `public` but not make tables there,** as in Postgres since version 15: `GRANT CREATE ON SCHEMA public TO app`.
- **`CREATEROLE`** lets a user make roles and manage those they made, but give nobody more than they have. Unlike in Postgres, **only a superuser can remove the last password**, because without any, programs on this computer get in by any name.
- **As long as nobody has a password, rights protect nothing** from programs on this computer, since they can log in by any name. The same goes for whoever can open the file: the library, `marrow app.db` and `marrow dump` are always the owner. They don't log in, so settings of a user or the database don't count there. A program that uses the library can hold itself back with `SET ROLE`.
- **Enums and domains take `USAGE`** from whoever builds on them: a column, another domain, a view with a column of one, or a check, a default, a generated column, an index, a policy or a view that names one. Reading and writing such columns, and casts in queries, take nothing, as in Postgres. Unlike there, an expression that uses an enum or a domain without naming it (`check (state = 'new')`) takes no `USAGE`.
- **Whoever owns a domain hears nothing of others' values.** If a new check fails with an error for a value in a table that they may not read, the message names only the column. Postgres shows the value.
- **A bit stricter than Postgres:** a query in `WITH` that nobody reads takes its rights too. In a transaction that keeps to an old snapshot, `USAGE` on a schema goes by that snapshot, and all else by what's true now.

### Rules about rows

A table can say which of its rows are there for whom. It's off until the table asks for it, and works as in Postgres 19:

```sql
CREATE POLICY own ON notes USING (tenant = current_setting('app.tenant')::int);
ALTER TABLE notes ENABLE ROW LEVEL SECURITY;
```

Then the app says for each request whose it is, with `SET LOCAL app.tenant = '7'` or `set_config('app.tenant', '7', true)` in its transaction, and every query finds and leaves behind only that tenant's rows. A rule finds its rows through an index like any other condition.

- **The table's owner sees every row,** which surprises people. So an app shouldn't log in as the owner, or the table needs `ALTER TABLE notes FORCE ROW LEVEL SECURITY`. Superusers and roles with `BYPASSRLS` always see every row. The library, `marrow app.db` and `marrow dump` are superusers, unless they `SET ROLE`.
- **Without a policy that lets a row through, it isn't there.** Policies are for all commands or one (`FOR SELECT`, `INSERT`, `UPDATE`, `DELETE`), for everyone or some roles (`TO`). One that fits is enough, but all that are `AS RESTRICTIVE` must hold as well. `USING` says which rows there are, and `WITH CHECK` which a command may leave behind (`42501`).
- **Someone who can run any SQL can also set `app.tenant`.** Such a rule protects against mistakes in the app's queries, not against whoever logs in with its password. For that, give each their own role and use `current_user`.
- **Nothing tells of rows that aren't there for you:** they're left out before any other condition is looked at, so `1 / x` can't fail because of them. Errors give no values from tables with rules.
- **What can't be helped, as in Postgres:** unique keys and foreign keys count every row. So `23505` or `23503` can tell that a hidden row has a key, and `ON CONFLICT DO NOTHING` does nothing because of one. Use keys that can't be guessed, or have the tenant in the key. How long a query takes can tell how many rows were passed over. `TRUNCATE` and `REFERENCES` go by rights alone.
- **`MERGE` passes over rows that aren't there for you, but fails (`42501`) for one that you may see and not change,** and so does `ON CONFLICT` with the row in the way, also with `DO SELECT`. `UPDATE` and `DELETE` pass over both. All as in Postgres.
- **`SET row_security = off`** makes it an error (`42501`) when a rule would leave rows out, for those who must be sure to get them all.
- **`COPY .. TO` goes by the rules, `COPY .. FROM` is `0A000`** if there are any for you, as in Postgres. Use `INSERT`.
- **A change of rules, roles or memberships counts at once,** also for prepared statements. In a transaction that keeps to an old snapshot (`REPEATABLE READ` or `SERIALIZABLE`), a table whose rules changed since gives `40001`. Postgres would put the new rules on the old rows.
- **Not yet:** a query, a sequence, a whole row as a value (`ROW(a, b)`, `t.*`), or a name as `regclass` in a rule.

### For whoever adds a feature

Forgetting a check should be a refusal and not a hole, so there are few places to ask:

- **A new kind of statement** goes into `guard_of`, and a function that asks the session into `fee_of` (`pkg/run/guards.blood`). They have no `_`, so it doesn't compile without. What nobody has thought through is `.Shut`: `0A000` for all but superusers.
- **A query's tables** become a `Need` each (`pkg/run/needs.blood`): what's read through `Sources`, and what's changed through `CheckedStatement.need`, which has no `_` either. Columns are noted where names are bound (`Binder.note_read`), so whatever turns a name into a column must go through there. A statement that changes a table in a new way says in `need` what that takes.
- **`Need.reader`** is the view that reads the table, if there is one: then the rights of the view's owner count, unless it has `security_invoker`. For the view itself those of whoever runs the query do.
- **A plan is checked each time that it runs,** unless nothing in the catalog has changed since the last time. Don't keep an answer about rights anywhere else.
- **Changes to the catalog** ask in `pkg/catalog/guard.blood` before they lock anything. `Change.plan` refuses a statement of a user that isn't a superuser if it asked nothing.
- **An error that shows a row's values** fills in `expr.Error.telling`, which says what one must be allowed to read for that, and in `message` what to say instead if the message itself shows one.
- **Whatever plans a way to a table's rows** calls `Setting.must_be_ruled` (`pkg/run/ruled.blood`), which fails if the table has rules that nobody added. New rows go by `Target.guards`. Then add statements to `SPYING` in `pkg/marrow/rows_tests.blood`, which runs each with and without hidden rows and wants the same answer, and to `scripts/rule_scripts.py`.
- **Then add the statement to `WAYS_IN` or `OWNERS_ONLY`** in `pkg/marrow/rights_tests.blood`, which tries it without each of its rights, and to `scripts/grant_scripts.py`, which compares it with stock.

## What doesn't yet

- **`COPY` with files or programs on the server:** `42501`, as for a Postgres user without special rights. Encodings other than UTF-8 are `0A000`.
- **`WHERE CURRENT OF`** a cursor: `0A000`.
- **Parameters of types we don't have,** such as `point`: `0A000`.
- **`SET`, `SHOW` and `RESET`** work as in Postgres, with `SET LOCAL`, savepoints and rollback, and clients are told of changes. A client can also give them at its login, in `options=-c name=value` (libpq's `PGOPTIONS`). `pkg/settings/known.blood` lists every setting. These do something: `application_name`, `client_min_messages`, `DateStyle` (ISO only), `TimeZone`, `IntervalStyle` (all four), `search_path`, `extra_float_digits` (1 to 3) and the `default_transaction_` ones. Hints for the planner, `work_mem` and `synchronous_commit` are taken and change nothing: commits are always flushed. The timeouts are below. Those that would change an answer or a promise, such as `client_encoding` and `bytea_output`, only take the value they have, and anything else is `0A000`. `SHOW ALL` and `pg_settings` list those that Marrow knows. An `UPDATE` of `pg_settings` is refused.
  - **`IntervalStyle`** changes how intervals are shown, and `sql_standard` also how `'-1 2:03'` is read: the minus counts for all of it. A default, a check, a view or an index keeps its intervals as text and is always read as in the style `postgres`, so while `sql_standard` is set, a definition with an interval that would mean something else later is `0A000`. Write a sign before each part.
- **`\d` in `psql`**, which needs Postgres's catalog tables.

## Good to know

- **A file is one database,** named like the file: `app` for `/data/app.db`. A client that names none asks for one named after its user, and gets it too. Any other name is `3D000`.
- **To stop it,** press Ctrl-C or send it `SIGTERM`, as `kill` and Docker do. Clients get `57P01`, and commits that are under way are finished and confirmed first. Statements that still run are undone. That takes a few seconds at most. If it's killed outright, or stopped on Windows, where Blood can't hand us the signal in a usable way yet, nothing committed is lost either: the next start picks up the log.
- **A query that's half read** keeps showing what was there when it began, also after the same transaction changes it, and takes hardly any memory. Stock refuses to drop a table while a query on it is half read; here the table goes, and the query goes on with its old rows.
- **You don't need `VACUUM`:** old rows are cleaned up all the time, and the room of deleted ones goes to new ones. A crash, or rolling back a very big load, can leave pages nearly empty though, and `VACUUM` makes their room free for other tables.
  - It reads the whole table and its indexes, or all tables that you may vacuum. Others can read and change them meanwhile. Whoever wants to change a table's definition or lock it waits for a moment at most, and then it goes on.
  - The file doesn't get smaller, as in Postgres. `VACUUM FULL` and `VERBOSE` are `0A000`.
- **`ANALYZE`** checks its options and tables as Postgres does and then has nothing to do, because there are no statistics yet.
- **Taking only part of the rows** of an `UPDATE .. RETURNING` and changing the same rows again in one pipeline works. Stock leaves them alone the second time.
- **Some mistakes are told a little later:** stock works out `1 / 0` when a query is bound, we do when it runs. If it needs no parameter for that, we tell when the query is parsed. That a prepared query now gives other columns is told when it's described or run.
- **A full disk** stops only what needs more room (`53100`). Some room is set aside for deletes, commits and rollbacks, in proportion to the database, and it's used only then. `--reserve` sets about how many MB that is. With 0 nothing is set aside, and a full disk stops all changes until there's room. Whatever the setting, nothing committed is lost, reading goes on, and so does everything else once there's room.
- **A commit that meets a full disk** can fail with `08007`: it isn't known yet whether it will last. It will as soon as there's room, unless the server ends before that. So look before you do it again.
- **The log says that the disk is full** before the first change is refused (with `--reserve 0` when it is), and then at most every 10 minutes. A warning while there's still plenty of time is built in too, but waits for a way to ask how much of the disk is free, which Blood doesn't have yet.
- **Past the limit** a client gets `53300`, and if memory runs out, `53200`.

### Memory

`--memory` is what the server may use: pages, sessions, rows, values, sorts, locks and messages ask for it first. What doesn't fit fails with `53200` for that client only.

- **A statement pays before it starts:** for its plan and for all that running it takes, whatever its rows are like. If that isn't there, it gets `53200` at once and has done nothing. That's about 25 KB for a simple `GROUP BY` and 115 KB for a join of five tables by their keys.
- **What it asks for later** is for its rows: sorts, groups, joins that hold rows, values of 512 bytes and more, and rows of more than about 1 KB on their way from step to step. So a big `SELECT` can still get `53200` halfway. `ROLLBACK` can't, and neither can a `COMMIT` because of the foreign keys it checks: that's paid when the row changes. Only a `COMMIT` that must keep the rest of a `WITH HOLD` cursor's rows still runs a query, and undoes everything if there's no memory for it.
- **A 32nd of `--memory` is set aside for starting statements,** so small ones can start while big ones use the rest. It comes out of the page cache, which has about 4.5 MB of 13, 27.6 of 64 and 115 of 256. In 0.2.0 it was 4.8, 29.6 and 123. What queries can have is the same as before.
- **So give the computer or container a quarter more than `--memory`,** and at least 32 MB more. The worst we could make, with every client in a transaction and in the middle of a query until no more fit, was 74 MB with `--memory 64` (15 to 50 clients) and 257 with `--memory 256` (68 to 225 clients). 12 MB of that are the program's own file. It probably stayed that low because what's set aside for old versions and the log is rarely all in use, so don't count on it.
- **A client that's connected takes about 1 KB of it,** and 28 KB more while its transaction is open, plus what that does. Without room for them it gets `53200`.
- **Linux shows more than `--memory`,** because it also counts the parts of the program's own file that are in memory, about 12 MB. It drops those when it needs room.
- **Marrow doesn't check yet how much the computer or container has.** On Linux the system ends the whole process when memory runs out, at the start or later: it's gone without a message from us, with exit code 137 (`Killed` in a shell, `OOMKilled` in Docker). What was committed is still there afterwards.
- **Set two variables on Linux,** or the process can take more than that:

  ```sh
  MALLOC_MMAP_THRESHOLD_=131072 MALLOC_TRIM_THRESHOLD_=131072 marrow serve app.db --memory 256
  ```

  The C library otherwise keeps freed memory for each thread, in our tests up to 65 MB more than `--memory 256`. With them the same load stayed below 200 MB.
- **A row can be as long as there's memory for it.** It's sent in pieces, and its values are dropped as they go out. A constant takes twice its size, because the plan has it too. So does a row of a `UNION ALL`, which its part and the whole query both hold for a moment. With `--memory 256` a row of 10 MB works and one of 40 MB of constants gets `53200`. With 2,048 a row of 200 MB arrives.
- **A message that's too long** for the memory that's left is skipped and gets `53200`. The connection goes on.

### Time limits

`transaction_timeout`, `statement_timeout`, `lock_timeout`, `idle_in_transaction_session_timeout` and `idle_session_timeout` work as in Postgres, with the same errors: the ones for statements and locks fail the statement, and the others close the connection. What's different:

- **A transaction has 10 minutes** unless the client says otherwise, busy or idle. `set transaction_timeout to 0` takes the limit away. Loads and changes to tables get 10 more minutes whenever they get further.
- **No limit is forgotten.** Stock drops them all after an error, also when the transaction goes on from a savepoint, and doesn't look while a `COPY` waits for its client or a client doesn't read its answer. Here time is up when it's up. A client that doesn't read is cut off without a word.
- **A limit set in a transaction** replaces the usual one from then on, but not one that the client chose earlier. As in Postgres, that one stays until the transaction ends, or until it's set to 0. A snapshot that was already taken keeps its own 10 minutes, and then reading with it fails with `72000`.
- **The error doesn't say what it waited for,** where stock adds a `CONTEXT` for locks.

### Clients that vanish

If a client's computer or network goes away without closing the connection, the server notices **after two minutes** of silence, closes the connection and frees its locks. It asks a client that's idle for a minute whether it's still there, and again every 10 seconds. After 6 questions without an answer it's gone. That also keeps routers and load balancers from forgetting a connection that's only idle.

`tcp_keepalives_idle`, `tcp_keepalives_interval`, `tcp_keepalives_count` and `tcp_user_timeout` change this as in Postgres, for a session or with `ALTER ROLE ALL SET tcp_keepalives_idle = '10min'` for all. 0 is the system's own value. What's different:

- **The usual values are 60 seconds, 10 seconds and 6,** which is much shorter than Postgres. It takes the system's own, about two hours on Linux. So a laptop or phone that sleeps for three minutes loses its connection, and an open transaction with it. If that's a problem for you, set `tcp_keepalives_idle` higher as above, or to 0 for all three to have it as Postgres does.
- **`SHOW` gives what was set,** so 0 stays 0. Postgres shows what the system makes of it.
- **More than 32,767 seconds or 127 questions** is an error. Postgres takes it, and the system then ignores it.
- **If the client vanishes while an answer is on its way,** the system decides how long it tries, on Linux about 15 minutes. A transaction still ends at `transaction_timeout`. `tcp_user_timeout` makes that shorter. It's off, because on Linux it would also end a client that takes a long time over what it has got before it reads on.
- **In the library** there's no connection, so only 0 can be set.
- **Not tried yet with a whole server:** so far we've cut the network only in a test of the part of Blood that this uses. In Marrow we've tested that the settings reach the connection.

### COPY

- **It takes little memory,** whatever its size. Only a row that isn't complete yet is held, and that's limited by the statement's memory (`53200`).
- **It's all or nothing.** If the data has a mistake, or the client goes away, nothing of it stays. `ON_ERROR ignore` leaves out rows with values that can't be read.
- **A load can take as long as it likes,** as long as data comes at least every 10 minutes. While it waits for its client, it holds no snapshot, so it keeps no old rows alive. In `REPEATABLE READ` and `SERIALIZABLE` it does, and that lasts 10 minutes. `COPY .. TO` is a query like any other.
- **`FREEZE`** is checked as in Postgres and changes nothing, because rows here have nothing to freeze.
- **When data has two mistakes,** we tell of the first. Stock sometimes tells of a later one, because it reads ahead and adds up to 1,000 rows at once.

## How it works

`pkg/server` moves bytes, `pkg/wire` reads and writes messages, `pkg/session` runs statements in steps that never wait, and `pkg/front` joins them.

- **An event loop never waits.** A statement that needs the disk, a flush or someone else's row is set aside, and a helper thread's `Bell` brings it back. A long one stops every few hundred rows so that others get a turn.
- **Between transactions a connection is only a seat:** its user, its settings and where it is in the protocol. To run something it gets a chair, with everything a transaction needs. A loop has as many chairs as were in use at once, and keeps 8 spare.
- **`COPY .. FROM` is an `INSERT` whose rows come from `pkg/copy`,** which is fed with the client's bytes in pieces of any size. When it runs out, the statement stops with `Wants`, and the loop goes on once more bytes are there. `COPY .. TO` is an ordinary query whose rows are written another way.
- **A client that leaves in the middle** is rolled back, even when that takes a while and the connection is long gone.
- **A slow client** has at most about 128 KB of answers waiting. Its statement goes on once they're gone.
- **The key for Ctrl-C** is worked out from the connection's number and a secret made at the start, so nothing is stored for it.
