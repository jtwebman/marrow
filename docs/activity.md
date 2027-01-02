# Who is connected: `pg_stat_activity`

One row for each session, as in Postgres: who it is, where it comes from, what it's doing or did last, and what it waits for. Tools count connections with it, and it shows which query hangs and why.

```sql
SELECT pid, usename, application_name, state, wait_event_type, wait_event, now() - query_start AS since, query
FROM pg_stat_activity WHERE state <> 'idle' ORDER BY query_start;
```

- **`state`** is `active`, `idle`, `idle in transaction`, or `idle in transaction (aborted)` when only a rollback helps.
- **`query`** is what runs, or ran last, up to 1,023 bytes. A transaction that was left open holds locks and old versions of rows, and this shows by whom.
- **Rights:** superusers see everything. Everyone else sees themselves and the roles that they're a member of. Of the others they only see that they're there, with `<insufficient privilege>` as the query. Postgres's role `pg_read_all_stats` doesn't exist yet.
- **`pg_stat_ssl`** says who uses [TLS](server.md#tls) and how it's encrypted, for those whose queries you may see. `pg_stat_gssapi` always says no.
- **In the library,** the connections of the program are in it as well, without an address and with -1 as their port, as Postgres shows those that come through a Unix socket.

## Find a waiting query

Run `marrow guide pg_stat_activity` for a query that lists open transactions and running statements in order of transaction start time. Run the SQL through a connection to the same database as the application. The query includes your monitoring connection.

For an overview, `marrow guide marrow_health` shows how to compare memory and temporary file usage with their limits. Both guide commands work offline.

## Cancel a running query

Check the PID, application name and SQL in `pg_stat_activity` first. From a second connection to the same database, replace `1234` with the PID you just checked.

```sql
SELECT pg_cancel_backend(pid)
FROM pg_stat_activity
WHERE pid = 1234 AND state = 'active' AND pid <> pg_backend_pid();
```

The query returns no rows if the session has gone idle or disconnected before the activity sample. A direct call to `pg_cancel_backend(1234)` returns false with a warning for a missing PID. It returns true when the request is accepted, even if the session is idle or already committing. A cancel never carries over to the next statement.

The canceled statement reports SQLSTATE `57014`. The connection stays open. In an explicit transaction, roll back before continuing. Canceling an idle session won't release locks held by its open transaction.

Your current role needs the privileges of the target connection's login role. Only superusers can cancel a superuser's query. Marrow doesn't have the predefined `pg_signal_backend` role. Use `marrow guide pg_cancel_backend` for the signature and a prepared statement example.

## End a server connection

Use `pg_terminate_backend` to disconnect a client, for example when a forgotten transaction is holding locks. This rolls back uncommitted work and releases the connection's locks. A commit already being flushed finishes first. The disconnected client receives SQLSTATE `57P01` if it can still read the server's reply.

Check the PID in `pg_stat_activity` before using it. This example waits up to five seconds for an idle transaction to close. Replace `1234` with the PID you checked.

```sql
SELECT pg_terminate_backend(pid, 5000)
FROM pg_stat_activity
WHERE pid = 1234 AND state = 'idle in transaction';
```

With a positive timeout in milliseconds, true confirms that the session has left. If the wait expires, the function returns false with a warning. The request to disconnect remains in effect. Omitting the timeout or using zero returns true as soon as the server sends the request. A negative timeout raises `22003`. A missing PID returns false with a warning.

The same role checks apply as for cancellation. Only connections to the same database can be targeted. The embedded library currently returns `0A000` for termination. Use `pg_cancel_backend` to interrupt a library query. Run `marrow guide pg_terminate_backend` for a prepared statement example.

## What a session waits for
| `wait_event_type` | `wait_event` | It waits for |
|---|---|---|
| `Client` | `ClientRead` | its client: it's idle, or in a `COPY` that needs data |
| `Lock` | `transactionid` | another transaction, which changed or holds a row that it wants |
| `Lock` | `relation`, `advisory` | a table, or an advisory lock |
| `Timeout` | `PgSleep` | `pg_sleep` |
| `IO` | `WalSync` | its commit, or someone else's, to be safe on disk |
| `IO` | `DataFileRead`, `DataFileWrite` | pages from the disk, or room for them in memory or on the disk |
| `IO` | `BufFile` | the temporary file |
| `IPC` | `Memory` | others to give memory back |

## What's different
- **Only sessions.** Postgres has rows for its background processes as well. Marrow has threads for that, which aren't listed.
- `backend_xmin` and `query_id` are always null. `xact_start` shows who keeps old versions.
- Each query sees how things are when it begins. In Postgres all queries of one transaction see the same.
- A client that doesn't take its rows is `active` without a wait. Postgres says `ClientWrite`.

## Testing concurrent clients

Run `scripts/serve-diff.sh 7 1 activity` to check the same 24 clients against PostgreSQL 19 and Marrow. A separate connection observes them before and during a transaction, while waiting for an advisory lock, after the lock is released and after rollback. Each observation checks the process ID, application name, state, wait event, query text, transaction status and the corresponding rows in the SSL and GSSAPI views.

The clients wait on the lock again. The observer cancels all 24 queries in one statement while still holding the lock. The test checks that every client receives `57014`, rolls back and runs another query with the same PID.

Finally, all 24 clients hold a shared advisory lock in open transactions. The observer verifies that it can't take the exclusive lock, then calls `pg_terminate_backend` for those PIDs in one statement. As soon as the statement succeeds, the clients must be gone from `pg_stat_activity` and the exclusive lock must be available.

## How it works
Each session has a place in `pkg/store/roster.blood`, in one of 64 parts with a lock for each. It writes there when it begins with a query, when it's done and when it begins or ends to wait, which is a copy of a few hundred bytes. The views copy all of it as a statement begins (`pkg/run/session_views.blood`), after asking for the memory. A place counts as shared memory, and so does the text once there is some.
