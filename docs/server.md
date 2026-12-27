# The server

```
marrow serve app.db [--port 5432] [--memory MB] [--connections N] [--loops N]
psql -h 127.0.0.1 app
```

It makes the file if it isn't there. The defaults are port 5432, 256 MB, 10,000 connections and 4 event loops. Only programs on the same computer can connect, because nobody has to give a password yet, and the user name is taken as it's said.

## What works

- **Simple queries:** what `psql` sends, with any number of statements in one message. They're one transaction, as in Postgres.
- **Ctrl-C** (`57014`), also while a statement waits for a row.
- **`scripts/serve-diff.sh`** asks this server and stock Postgres 19 the same random things and compares all that a client hears: rows, column names, types and sizes, tags, notices, whether a transaction is open, and errors with their code, message, detail, hint and position.

## What doesn't yet

- **Prepared queries**, which most drivers use: `0A000` (S4-2). So is `COPY` (S4-3).
- **`SET` and `SHOW`.** At login, `application_name`, `client_encoding` (UTF-8 only), `DateStyle` (ISO only), `TimeZone` (fixed offsets and rules, no names like `Europe/Paris`) and `extra_float_digits` (1 to 3) work. Anything else is refused with `0A000`.
- **`\d` in `psql`**, which needs Postgres's catalog tables.
- **Which table a column came from** isn't told: those fields are 0.

## Good to know

- **A file is one database,** named like the file: `app` for `/data/app.db`. A client that names none asks for one named after its user, and gets it too. Any other name is `3D000`.
- **To stop it, end the process** (Ctrl-C, `kill`). There's no tidying up at the end, and nothing committed is lost: the next start picks up the log. In Docker, use `--init`, or a stop takes 10 seconds.
- **A statement can read for 10 minutes** with one snapshot, then it fails with `72000`.
- **Past the limit** a client gets `53300`, and if memory runs out, `53200`.

## How it works

`pkg/server` moves bytes, `pkg/wire` reads and writes messages, `pkg/session` runs statements in steps that never wait, and `pkg/front` joins them.

- **An event loop never waits.** A statement that needs the disk, a flush or someone else's row is set aside, and a helper thread's `Bell` brings it back. A long one stops every few hundred rows so that others get a turn.
- **Between transactions a connection is only a seat:** its user, its settings and where it is in the protocol. To run something it gets a chair, with everything a transaction needs. A loop has as many chairs as were in use at once, and keeps 8 spare.
- **A client that leaves in the middle** is rolled back, even when that takes a while and the connection is long gone.
- **A slow client** has at most about 128 KB of answers waiting. Its statement goes on once they're gone.
- **The key for Ctrl-C** is worked out from the connection's number and a secret made at the start, so nothing is stored for it.
