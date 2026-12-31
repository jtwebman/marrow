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

## How it works
Each session has a place in `pkg/store/roster.blood`, in one of 64 parts with a lock for each. It writes there when it begins with a query, when it's done and when it begins or ends to wait, which is a copy of a few hundred bytes. The views copy all of it as a statement begins (`pkg/run/session_views.blood`), after asking for the memory. A place counts as shared memory, and so does the text once there is some.
