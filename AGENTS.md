# Marrow: agent guide

Marrow is a new database written in **Blood** (anomalyco/blood). It runs like SQLite (one file, nothing to set up, usable as a library) and speaks the Postgres protocol, SQL and types, so existing Postgres drivers work. It isn't a port of anything.

- `plan.md`: goals and decisions. Don't change a decision the user made without asking them.
- `BACKLOG.md`: the source of truth for what's done, in progress and next.

## When the user says "go"
1. Read `plan.md` and `BACKLOG.md`. Then, once a day, check for a newer Blood (see **Upgrading**) and move to it before starting other work.
2. Finish anything marked `doing` first. Otherwise take the first task under **What comes first** whose `deps` are all `done`, then the top `todo` one, and set it to `doing`.
3. Do it until its **done when** holds and the tests that reach it pass. Then set it to `done`, add a one-line note on what landed and what the next task must know, and commit. In the backlog a finished task is one line under **Done**: move what the next ones must know to where they'll read it.
4. Carry on with the next task. **Don't stop unless the user says so** (their call, 2026-12-27). At a decision, pick the best option from the evidence, record it with the reason in `plan.md`, tell the user, and keep going. Only something that can't be undone or goes outside this repo waits for them: write it under `## Questions` in the backlog and work on something else.
5. Found new work? Add a task. Split tasks that are too big instead of half-finishing them.

Report to the user in plain words: what works now, what you measured, what's next. Say so if something failed or wasn't tested.

## Rules that don't bend
- **No shortcuts.** Do it the correct, best way even when that takes much longer. Weeks of tests, fuzzing and fixing are expected. No stubs passed off as done, no weakened or skipped tests, no "good enough for now" in a design. A task whose tests are thin isn't done.
- **NO WORKAROUNDS FOR BLOOD. FIX BLOOD.** (The user's order, said twice, 2026-12-27.) When Blood refuses right code, compiles it wrongly, crashes, is slow or lacks something, stop and fix that in our fork first, as under **Bugs in Blood** below. Never reshape Marrow's code, design or tests to get past it, not even "for now", and never just write a note or a task about it. This goes for sub-agents too: put it in every brief.
- **ACID first.** Never trade it for speed. "Committed" is sent only after the data is flushed. Benchmarks run with full durability on.
- **Think of who builds with it** (the user's test, 2026-12-27): why have a database, what's built with it, and what would most software engineers expect? That decides what comes first and what a default should be. Sorting is the example: people want it right for their language, and an app can't do it without fetching every row.
- **Like Postgres, not a copy of it** (the user's call, 2026-12-27). What must match: what drivers, ORMs and the usual tools rely on, right answers, and SQLSTATEs. What needn't: exact words, which of two mistakes is told first, odd corners. Don't spend time or speed on those: teach the comparison to pass over them, and note in the docs what a user could notice. A "done when" that says "the same as stock" means this.
- **Never a wrong answer.** SQL, types, isolation levels or options we don't support get a clear Postgres-style error with the right SQLSTATE. Never ignore or weaken them silently.
- **Expected problems are `fails`, not traps:** bad input, overflow, full disk, damaged file, low memory. A trap ends the whole process, so use checked access (`get_view`, not `v[i]`) on anything from the network, SQL or disk. Trap on purpose only when an internal rule is broken.
- **No `std.Unsafe`, no FFI** in Marrow's own packages.
- **Every storage change is tested with simulated crashes and failed flushes.** Every parser of outside bytes has a fuzz test.
- **Measure before claiming speed.** Same machine, same script, at least two runs, stock Postgres 19 beside it.
- **Outside sources:** Ferrogres and Postgres are references to read, not to translate line by line.
- **Git:** `main` is the dev branch, not a release (the user's call, 2026-12-29). Merge and push to it several times a day: each piece that works by itself, not each finished task. **Bugs may go into `main`** and are fixed there. Nothing waits on another branch for Linux, the Mac, a comparison with stock or a full run. Helpers push to `main` themselves, never with force. A release gets a branch of its own, `release/0.2.0`, and is tested and fixed there, with the fixes merged back. The repo (`jtwebman/marrow`) is **public**, so never commit secrets, personal details or anything from another private project. Don't publish a release or force-push unless the user asks. Keep `README.md` honest about what works. License is MIT; only take code from sources that allow that, and keep their notices.

## Blood
Pinned to **a commit of Blood's `dev` with our own fixes** (`scripts/blood.pin`), which calls itself 0.0.28 as the last release does. That release is only needed to build ours. It's pre-alpha and changes almost daily, so your memory of it is probably wrong. Load the `blood` skill in `.claude/skills/blood/SKILL.md` before writing any Blood, and use `blood guide [topic]` (language, ownership, effects, testing, concurrency, traps, perf, packages) and `blood map --sig std/bytes.blood` for exact signatures.

- **Loop:** `blood check`, `blood test`, then `blood lint` at the end. Fuzz with `blood test --fuzz 30s TARGET`. Profile with `blood profile`.
- **FEATURES FIRST, NO BIG TEST RUNS** (the user's order, 2026-12-30): finish every feature in `BACKLOG.md` before testing starts, and no release until then. Until the user says that testing starts, run no whole test files of packages, full sets, fuzzing, comparisons or benchmarks, on any machine. Only the few tests right around a change, by name (`blood test FILE -k TEXT`), to see that it does what it should. One feature at a time, built by the main agent, no helpers side by side: build it, `blood check`, `blood lint`, then one sub-agent reads the change (it runs no tests), fix what it finds, merge to `main`, and go on with the next. A finished feature's status is `built`, with a line on what hasn't been tested. This goes before every other rule here about tests, "done when" included, and belongs in every helper's brief.
- **Testing rhythm, once testing has started** (the user's call, 2026-12-28): **merge to `main` and push often; test heavily for releases, not for merges.** Before a push: `blood check`, and the tests that reach what changed, a few minutes at most. Everything else runs after the push. Heavy testing comes before each release, on its branch: the full set on all machines, long fuzzing, long random crash runs, and other people's libraries (`scripts/drivers.sh`, `scripts/compat.sh`). In between, a full set may run in the background now and then; nobody waits for it, and what it finds is fixed next. A task is `done` when its own tests pass.
- **Upgrading** (the user's idea, 2026-12-28): we follow Blood's `dev`, not its releases. About once a day, but not while Marrow is being released:
  1. **Take a commit whose tests passed:** `gh run list -R anomalyco/blood -b dev -w ci`. Read what `releases/` and `releases/migrations/` say about everything since the last one.
  2. **Move our fixes onto it** in a clone of the fork: `git -c rerere.enabled=true rebase --onto NEW OLD` in a new branch, where `scripts/blood.pin` says what OLD was. Drop those that `dev` has by now: each of our tests that passes without its fix shows one. Where theirs and ours meet, understand both.
  3. **Test it:** it builds itself, and Blood's tests that our fixes reach (`compiler/check`, `own`, `prove` and every test file we changed) pass on Linux with Clang 23, not as root. What fails must fail on plain `dev` too. A compiler can't read another version's store, so give each one its own `--db`.
  4. **Join it to the fork's `marrow`** without force, so that older pins stay there: `git merge -s ours origin/marrow`, then push it as `marrow` and put that commit in `scripts/blood.pin`. The `rev` of `tls`, `pg` and `crypto` in every `package.blood` is the same commit (`git grep` the old one), so change it too and run `blood pkg lock`. Those three come from the fork because a release's copies lack our TLS fixes.
  5. **Fix what breaks in Marrow,** run its tests on Windows and Linux, recheck "Things that already bit us" below, and commit all that by itself.
  6. **When there's a new release,** change its number too (`git grep` the old one: `workspace.blood`, `docker/Dockerfile`, `docs/building.md`), run `blood pkg update`, install it here and on the Mac (`~/.local/blood`), and take the new `skills/blood` as `.claude/skills/blood/`, with `std.sig` and `pkg.sig` from `bdev gen-std-sig std` and `bdev gen-std-sig pkg`.
  7. **If `dev` has a bug that stops us,** fix it as under **Bugs in Blood**, and stay put only until that's done.
- **Bugs in Blood: fix them, no workarounds.** As soon as one shows up, before going on with what hit it: 1. keep the code that shows it as it is. 2. Make a small program that shows it on their newest `dev`. 3. Find the cause and fix it, with a test in Blood's own suite, on a branch of the user's fork (`jtwebman/blood`) in a clone of its own, never in `../blood`. 4. Open an issue at `anomalyco/blood` with the small program and a link to the diff. 5. Put the fix on the fork's `marrow` branch, change the pin, build Marrow with that, and go on with the code as it was first written. If it turns out that Blood is right and our code is wrong, say so and why. **No pull requests:** they don't take them from outside. First search their issues and `dev`, in case it's known or fixed. When their `dev` has one, drop ours.
- **Compiler source and docs:** `../blood`. That checkout is newer than our pin, so read files with `git show COMMIT:path`; `scripts/blood.pin` says which.

### Write it the Blood way
- **Few comments.** Let names, types and tests explain the code. Comment only what a reader can't see there: why something surprising is needed, or a rule another file relies on. No comments that restate the code, and one-line docs only on public items whose name isn't enough.
- Files, network, clock and randomness come in through `needs { std.sys.Fs }` and so on, so tests can swap in `std.sys.MemFs`, a test clock or a file system that fails on purpose. Use our own `service` with a `layer` when we need a seam.
- Keep `caps` as small as possible: SQL and wire parsing need none.
- Errors are enums in `fails { .. }`, passed on with `?`.
- Tests sit beside the code in `*_tests.blood`. Prefer `verify.property` and `verify.spec` models for storage and transactions.

### Things that already bit us
What's here is how Blood is meant to work, or a bug that S0-B still has to fix. Don't add a way round a bug to this list: fix the bug.

- Fields in `package.blood` are separated by newlines or commas, never spaces.
- `std.os.Fd` is `linear`: it must be closed or handed over on every path, including when `?` fails.
- Closures: `{ x => .. }` straight into a call. Stored closures can't capture. Callback types can't have `needs`. Parenthesised parameters need `-> R`.
- `test_caps` only covers `provide` written directly in a `test` block, not in a helper. A service named in a layer or `needs` can't reach a callback.
- `std.sys.Fs.write_atomic` doesn't flush, so a crash can lose or tear the file.
- `[a, b]` is a fixed array. Write `let xs: Vec<u64> = [..]` to push to it.
- Tests that take a `std.Tape` run only in the slow VM. Use `faultdisk.random` for volume.
- `Clone` is automatic, so deriving it is an error. Structs over 64 bytes shouldn't be `Copy`.
- Another file, even a test beside it, can't call a `priv` method or a method of a `priv` type. The error only says there's no such method.
- `str.push_byte` traps on bytes of 128 or more. Build a `Vec<u8>` and convert it.
- `blood test` runs a `(seed, mut t: std.Tape)` test only 8 times, in the slow VM. Add a `verify.property` with many trials, which runs natively.
- `std.tasks.par_map` and `par_map_dynamic` never run more jobs at once than there are CPUs, even if all of them wait. Jobs that wait for each other, and threads that stay, need `for_n_bounded(n, n) { i => .. }`, which goes up to 64 (`spikes/threads`). To check: `scripts/linux.sh taskset -c 0 ..`.
- Even then, a thread beyond the number of CPUs doesn't **start** until one that runs waits, so busy ones can keep it out for ever. Call `crew.Crew.gather` first in each. After that the operating system shares the CPUs out fairly.
- `priv fn T.f` is visible only in its own file, but a plain `priv fn` is visible in the whole namespace.
- A view returned from a function counts as borrowing every argument. Take the slice again before changing the page.
- A method named `copy` can't be declared.
- Helpers share one scratch folder. Give each its own uniquely named folder there, keep scripts in it too, and delete only that one. One helper ran another's script of the same name and changed its files.
- Don't run two `blood build`s in one workspace at the same time.
- `Map` and `Set` can be slowed down by hostile keys. Use `std.SecureMap` for anything a client controls.
- Keep `.with { .. }` blocks short and do the work in a function: `x.with { mut b => try s.work(mut b, ..) }`.
- `try` wraps one failure type. For several, give the result a type: `let x: Option<T> = try f()`.
- `region`, `move` and `test` are keywords, also in patterns. A pattern can't bind `mut`.
- `x is .A | .B` doesn't look inside an `Option`. Write `.Some(.A | .B)`.
- Type and function names are unique in the whole namespace, test files included, even when `priv`.
- After `errdefer x.close()`, `x` can't move while a `?` may still follow. Split the function.
- `dbg(x)` returns its argument, so write `let _ = dbg(x)`.
- Closures with typed parameters and a return type can't be stored. Use a named function.
- Passing a list literal as a `[X]` moves elements that can't be copied. Bind it to a name first.
- `sql.Ast.position` walks the whole query, so call it only for errors.
- `blood test --seeds START:COUNT` runs only seeded tests and skips the others. With it, the time limit must name the test: `--timeout "store.the test's name=300"`; a bare number is refused, so read the output, not just the exit code of a pipe.
- A second `blood test` in the same checkout cancels the first (`superseded`), and the first can still exit 0. Run long ones in a clone of their own.
- A `Waker` mustn't be used while holding a lock. Take a `share()` of it inside, and wake outside.
- `scripts/check.sh` runs the tests twice, unoptimised and as a release is built (`blood test --release`), and takes minutes.
- Data races: `DOCKER_ARGS="--security-opt seccomp=unconfined" scripts/linux.sh bash -c 'blood pkg fetch; blood test pkg/store/isolation_tests.blood --tsan --seeds 1:8 --timeout "store.NAME=500"'`.
- `blood test` remembers what passed. `BLOOD_NO_VERDICT_CACHE=1` runs it again anyway.
- `refused` in the tests' results is never fine: read that count too.
- `blood lint` exits 1 for a warning, which fails the full set. Advice doesn't.
- `??` binds looser than `==`, so write `(a ?? b) == c`.
- `dbg` shows nothing for a test that passes, or that runs out of time.
- A struct literal in the header of `if`, `while` or `match` doesn't parse. Bind it first.
- Methods of a trait can't have `needs`. Pass in what they would ask for, such as the time.
- `e: Error => ..` in a `catch` takes every failure of that type whole. Don't take one apart to build it again: a field added later gets lost.
- The simulated network takes any amount at once, so it can't show that a slow client holds memory.
- `std.BTreeMap` is another way out for keys that clients choose: it doesn't hash them.
- To handle one failure type of several: `try { .. } catch { expr.Error { .. } => .., e => fail e }`.
- `std.bytes.utf8_step` returns how far to step, not the new place.
- `.clone()` on a `view` gives another view: use `.to_owned()`. On a `str` or a slice of one it's `.clone()`.
- A pattern binding is a copy, so changing it doesn't change what was matched. Take the value out with `std.mem.take` first.
- An empty `std.BTreeMap` is about 170 bytes. Where there are many, keep a `Vec` of none or one.
- Failing to get memory traps (`arena_out_of_memory`, exit 101) and can't be caught, so check the memory budget before allocating.
- **Never start over after a stop** (`docs/queries.md`). Work that needs two pages or old versions, and begins again after fetching each, can go on for ever. Keep your place.
- A pattern can't compare with a variable, and it can't change what it binds: `std.mem.take` the value, change it and put it back.
- To give back a linear value that something else borrowed, borrow it in a function of its own.
- `LenderKilled` means that something changed while a `view` of it was still read. Changing another field, or what the view's owner was only borrowed from, is fine.
- `s[a..b]` of a `str` is a view in some places and not in others. `.clone()` it to keep it.
- Clock and randomness layers can only be provided in a `test` or `main`. Helpers take `needs`.
- `text.lines()` drops `\r` too.
- `std.test.assert_eq` prints only its label, so put what you want to see in there.
- A list literal of numbers needs a typed `let` or a suffix before it's indexed, and byte strings of different lengths in one list need `Vec<[u8]>`.
- `x.slice_mut(..)[0] = b` is refused. Bind the slice first.
- What holds a `str` can't derive `Copy`. A borrowed `str` parameter needs `.clone()` to go into a struct, also inside `==` with a list.
- `Vec.remove(i)` fails with `NotFound`, so it needs `try`.
- Lossy text from bytes is `std.text.from_utf8_lossy(bytes)`, lower case for ASCII is `std.text.ascii_lower_str`.
- A `verify.property` closure must return `true`.
- In the simulated network, `NetFaults { eagain_one_in: 1 }` is the way to a client that doesn't read. The clock stands still while a socket is ready.
- An enum that derives `Copy` can't hold a `Vec`.
- `for_n_bounded` closures can't capture `std.sys.Signals`, but they can its `poll_fd(..).raw_fd()`.
- A `const` list of tuples can't hold slices (`Vec<(str, [u64])>`): give it `Vec<(str, Vec<u64>)>`.
- `faultdisk`'s `.DiskFull` lasts until the file is reopened, even after `disarm`.
- A random test that also checks it tried enough should run until it has. A fixed number of rounds fails on rare seeds.
- To compare small costs on a busy machine, build with `--release --symbols` and count instructions with Callgrind, minus a run of one statement.
- `dbg` prints nothing in `blood test --release`. Use `std.test.fail_msg`.
- A struct with `priv` fields can't be built with a literal outside its package.
- Two `scripts/linux.sh` runs from one checkout cancel each other too. Copy the sources to a folder of their own for each.
- `a ?? b is .X` reads as `a ?? (b is .X)`. Write `(a ?? b) is .X`.
- `faultdisk.Control.arm` counts from the moment it's armed, and `.ReadError` also hits plain opens and flushes of a folder.
- `for x in move xs` hands over the elements.
- `std.perf.heap_bytes` is all that was ever allocated, not what's in use.
- `std.text.reserve` before every append makes it quadratic.
- A test that only looks for `53200` doesn't show that the memory was counted before it was taken. Check what was allocated too.
- An unoptimised build gives every branch of a function its own place on the stack, so split functions that call themselves for each level of a query.
- Time things in Docker with a monotonic clock. The wall clock there jumps by seconds.
- Two containers from one checkout cancel each other's tests, and stopping `linux.sh` leaves its container running.
- Blood's docs say its ownership checker still accepts some unsafe programs, and its crypto and TLS are unaudited.

### Useful facts, measured on 0.0.25
- Checksums on one core of this PC, 16 KB pages: `xxh64` about 14 GB/s, `crc32c` 6.5, `blake3` 3.8.
- `std.os.preallocate` reserves disk space but needs `std.os.Libc`. We found no built-in way to read free disk space or a container's memory limit.
- `std.sys.Poll` is epoll on Linux and WSAPoll on Windows. `std.sys.Uring.open` returns `.None` where io_uring is blocked, as Docker often does.
- `std.tasks.PoolTasks` gives real threads. There's `Mutex`, `Atomic`, `Shared` and `Channel`; we found no read-write lock.
- Worth reading: `pkg/kv` (WAL, torn writes, snapshots), `pkg/bsqlite` (pages, B-tree, SQL), `pkg/pg` (Postgres messages and value formats, client side) and `skills/blood/examples/kqueue_server.blood` (event loop).

## This computer
- Windows 11, 4 CPUs in Docker. Blood on Windows is experimental: use it for quick checks and tests, but **judge speed and durability on Linux**.
- Git Bash may not find Blood: `export PATH="$PATH:$(cygpath "$LOCALAPPDATA")/Programs/Blood/bin"`.
- **Blood with our fixes:** `export PATH="$(scripts/blood.sh):$PATH"`. It builds the first time. `scripts/blood.pin` says which commit of the fork.
- Linux box: `scripts/box.sh` builds it, also as `marrow-dev`. It has our Blood, Clang, stock Postgres 19, `psql`, `pgbench` and psycopg.
- Mac (ARM): `scripts/mac.sh [command..]` runs the checks there over SSH. `scripts/arm.sh` runs them on ARM Linux, in Docker there. The full set is `scripts/check.sh`, `scripts/linux.sh`, `scripts/mac.sh` and, before a release, `scripts/arm.sh`. Nothing runs on GitHub (the user's call). If the Mac is asleep or away, say so and carry on.
- Mounting a folder from Git Bash: `MSYS_NO_PATHCONV=1 docker run --rm -v "C:/Users/jtweb/projects/marrow:/src:ro" marrow-dev ..`. Copy sources off the mount before building, because it's slow.
- One benchmark at a time, with nothing else running. Give scripts a way to run one part, so each piece takes about a minute. Stop only containers and processes you started.

## Neighbours (read only, never change them)
- `../ferrogres`: the user's Postgres 19 in Rust. Reuse ideas from `crates/parser`, and run `crates/difftest` (`qfuzz --a HOST:PORT --b HOST:PORT`) to compare Marrow with stock Postgres.
- `../blood`: Blood's source. `../bune`: a UI library port, unrelated.
