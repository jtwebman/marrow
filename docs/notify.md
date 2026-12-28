# `LISTEN` and `NOTIFY`

A session says which channels it listens to. Whoever commits a transaction with `NOTIFY` in it sends a short text to everyone who listens. Apps use it to wake up workers and to tell browsers that something changed, without asking the database again and again.

```sql
LISTEN jobs;
NOTIFY jobs, '42';                     -- or SELECT pg_notify('jobs', id::text) FROM ..
UNLISTEN jobs;                         -- or UNLISTEN *
SELECT * FROM pg_listening_channels();
SELECT pg_notification_queue_usage();  -- from 0 to 1
```

**What's promised**
- **Only what's committed.** A notification goes out once its transaction is flushed to disk. One that was rolled back, or was after a savepoint that was gone back to, is never sent. If the machine stops, nobody has heard of a commit that isn't there afterwards.
- **In the order of the commits,** the same for every listener. Within a transaction in the order they were given, and the same text on the same channel only once.
- **Whoever listens finds the change.** The change is there for every query that begins after the notification came. And whatever a query after `LISTEN` doesn't see yet will be told. So listen first, then look at what's there, then wait.
- **Between two transactions.** A session in a transaction block hears nothing until that's over. Its own notifications come too, before the server says that it's ready.
- **Never lost without a word.** A notification that a listener can't be given ends its connection (below). When it's back it looks at what's there, as at its start. Nothing is kept for those who aren't connected.

**Limits:** a channel's name has up to 63 bytes and a text up to 7999 (`22023`). `LISTEN` counts once its transaction commits.

## Slow listeners
Every notification is in memory once, until the last one who should hear it was sent it. All that wait may take a quarter of what isn't set aside for pages and the like, about an eleventh of `--memory`. If that's not enough, the listener that has the most waiting is cut off with `53200`, and so on until there's room. So a listener that doesn't read, or that stays in a transaction, never holds up a `NOTIFY` or another listener. In Postgres it does: once its 8 GB on disk are full, every `NOTIFY` fails.

One transaction may send half of that, and gets `54000` for more. Postgres has no such limit. What it's about to send counts as its own memory, and is refused with `53200` if there's none.

## How it works
- **In the transaction** (`store.Txn`, `pkg/store/notices.blood`): what it wants to say and hear, beside its row locks. So going back to a savepoint and rolling back drop it as they drop those. `pg_notify` is one of the functions that do something: it's done once for each row, whatever stops the statement.
- **At the commit** `Store.commit` takes a number, writes the commit, and posts the notifications with the place of the commit in the log. A transaction that wrote nothing gets the end of the log, because it may have seen a commit that isn't flushed yet.
- **Publishing:** what's posted goes out in the order of the places, as far as the log is flushed. Two sessions can write their commits in one order and post in the other. So one that's posted waits while a commit that took its number before that isn't posted. That takes as long as writing one record. Whoever flushes the log publishes, and so does whoever commits something that needs no flush. It doesn't matter if a session is gone by then.
- **To the listener:** publishing puts the number of the notification in the list of everyone who listens to the channel, and rings for those who weren't rung yet. So it costs what's heard, not how many sessions there are. The event loop then gives an idle connection a turn, which sends up to 64 KB at a time and goes on once the client has taken that.
- **`LISTEN` begins at its own commit:** what was posted before isn't sent, what's posted later or together with it is.

**In the library:** `Connection.heard(wait_ms)` gives the next notification, or nothing if none came in that time. One that was too slow gets `53200` there and can `LISTEN` again. `marrow shell` shows them after each statement.

## Tested
- `pkg/store/notices_tests.blood`: random sessions against a model, with commits that are flushed late, posted in another order than they were written, and never.
- `pkg/marrow/notify_tests.blood`: threads that notify and listen hear of every commit once, in order, and find its change. With random crashes and disk faults, nobody heard of a commit that isn't there afterwards.
- `pkg/front/front_tests.blood`: listeners that are idle, in a transaction, slow and gone.
- `scripts/serve-diff.sh SEED COUNT notices` lets random sessions talk to each other through Marrow and stock, and `scripts/drivers.sh` runs psycopg's and node-postgres's own ways to listen.
