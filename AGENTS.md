# Marrow: agent guide

Marrow is a new database written in **Blood** (anomalyco/blood). It runs like SQLite (one file, nothing to set up, usable as a library) and speaks the Postgres protocol, SQL and types, so existing Postgres drivers work. It isn't a port of anything.

- `plan.md`: goals and decisions. Don't change a decision without asking the user.
- `BACKLOG.md`: the source of truth for what's done, in progress and next.

## When the user says "go"
1. Read `plan.md` and `BACKLOG.md`.
2. Finish anything marked `doing` first. Otherwise take the top `todo` task whose `deps` are all `done`, and set it to `doing`.
3. Do it until its **done when** holds and the checks pass. Then set it to `done`, add a one-line note on what landed and what the next task must know, and commit.
4. Carry on with the next task. Stop at a task marked **STOP**, or when you need a decision from the user: write it under `## Questions` in the backlog and work on something else if you can.
5. Found new work? Add a task. Split tasks that are too big instead of half-finishing them.

Report to the user in plain words: what works now, what you measured, what's next. Say so if something failed or wasn't tested.

## Rules that don't bend
- **ACID first.** Never trade it for speed. "Committed" is sent only after the data is flushed. Benchmarks run with full durability on.
- **Never a wrong answer.** SQL, types, isolation levels or options we don't support get a clear Postgres-style error with the right SQLSTATE. Never ignore or weaken them silently.
- **Expected problems are `fails`, not traps:** bad input, overflow, full disk, damaged file, low memory. A trap ends the whole process, so use checked access (`get_view`, not `v[i]`) on anything from the network, SQL or disk. Trap on purpose only when an internal rule is broken.
- **No `std.Unsafe`, no FFI** in Marrow's own packages.
- **Every storage change is tested with simulated crashes and failed flushes.** Every parser of outside bytes has a fuzz test.
- **Measure before claiming speed.** Same machine, same script, at least two runs, stock Postgres 19 beside it.
- **Outside sources:** Ferrogres and Postgres are references to read, not to translate line by line.
- **Git:** commit to `main` and push after each finished task. The repo (`jtwebman/marrow`) is **public**, so never commit secrets, personal details or anything from another private project. Don't publish a release or force-push unless the user asks. Keep `README.md` honest about what works. License is MIT; only take code from sources that allow that, and keep their notices.

## Blood
Pinned to **0.0.25**. It's pre-alpha and changes almost daily, so your memory of it is probably wrong. Load the `blood` skill in `.claude/skills/blood/SKILL.md` before writing any Blood, and use `blood guide [topic]` (language, ownership, effects, testing, concurrency, traps, perf, packages) and `blood map --sig std/bytes.blood` for exact signatures.

- **Loop:** `blood check`, `blood test`, then `blood lint` at the end. Fuzz with `blood test --fuzz 30s TARGET`. Profile with `blood profile`.
- **Upgrading:** its own task. Read the release's `UPGRADE.md`, change the pin everywhere (including `docker/Dockerfile`), replace `.claude/skills/blood/` with the copy from the new install, and rerun everything.
- **Compiler source and docs:** `../blood`. That checkout is newer than our pin, so read files with `git show v0.0.25:path`.

### Write it the Blood way
- Files, network, clock and randomness come in through `needs { std.sys.Fs }` and so on, so tests can swap in `std.sys.MemFs`, a test clock or a file system that fails on purpose. Use our own `service` with a `layer` when we need a seam.
- Keep `caps` as small as possible: SQL and wire parsing need none.
- Errors are enums in `fails { .. }`, passed on with `?`.
- Tests sit beside the code in `*_tests.blood`. Prefer `verify.property` and `verify.spec` models for storage and transactions.

### Things that already bit us
- Fields in `package.blood` are separated by newlines or commas, never spaces.
- `std.os.Fd` is `linear`: it must be closed or handed over on every path, including when `?` fails.
- Closures: `{ x => .. }` straight into a call. Stored closures can't capture. Callback types can't have `needs`. Parenthesised parameters need `-> R`.
- Don't run two `blood build`s in one workspace at the same time.
- `Map` and `Set` can be slowed down by hostile keys. Use `std.SecureMap` for anything a client controls.
- Failing to get memory traps (`arena_out_of_memory`, exit 101) and can't be caught, so check the memory budget before allocating.
- Blood's docs say its ownership checker still accepts some unsafe programs, and its crypto and TLS are unaudited.

### Useful facts, checked on 0.0.25
- Checksums on one core of this PC, 16 KB pages: `xxh64` about 14 GB/s, `crc32c` 6.5, `blake3` 3.8.
- `std.os.preallocate` reserves disk space but needs `std.os.Libc`. We found no built-in way to read free disk space or a container's memory limit.
- `std.sys.Poll` is epoll on Linux and WSAPoll on Windows. `std.sys.Uring.open` returns `.None` where io_uring is blocked, as Docker often does.
- `std.tasks.PoolTasks` gives real threads. There's `Mutex`, `Atomic`, `Shared` and `Channel`; we found no read-write lock.
- Worth reading: `pkg/kv` (WAL, torn writes, snapshots), `pkg/bsqlite` (pages, B-tree, SQL), `pkg/pg` (Postgres messages and value formats, client side) and `skills/blood/examples/kqueue_server.blood` (event loop).

## This computer
- Windows 11, 4 CPUs in Docker. Blood on Windows is experimental: use it for quick checks and tests, but **judge speed and durability on Linux**.
- Git Bash may not find Blood: `export PATH="$PATH:$(cygpath "$LOCALAPPDATA")/Programs/Blood/bin"`.
- Linux box: `docker build -t marrow-dev docker`. It has Blood, Clang, stock Postgres 19, `psql`, `pgbench` and psycopg.
- Mounting a folder from Git Bash: `MSYS_NO_PATHCONV=1 docker run --rm -v "C:/Users/jtweb/projects/marrow:/src:ro" marrow-dev ..`. Copy sources off the mount before building, because it's slow.
- One benchmark at a time, with nothing else running. Stop only containers and processes you started.

## Neighbours (read only, never change them)
- `../ferrogres`: the user's Postgres 19 in Rust. Reuse ideas from `crates/parser`, and run `crates/difftest` (`qfuzz --a HOST:PORT --b HOST:PORT`) to compare Marrow with stock Postgres.
- `../blood`: Blood's source. `../bune`: a UI library port, unrelated.
