# Backlog

What's done and what's next. How to work through it: `AGENTS.md`. Why we're doing it: `plan.md`.
Status is `todo`, `doing` (begun), `built` (on `main` and through `blood check`, not tested yet), `done` or `blocked (why)`. Task IDs start with their step in `plan.md`. Later steps are rough on purpose; split them when we get there. A finished task becomes one line under **Done**.

## Where we are (2027-01-02)
- **Blood 0.0.30** The compiler and fork packages use [marrow-v0.0.30](https://github.com/jtwebman/blood/commit/f2d0631461a821e8bb73b659f08dd12f1fbb3d89). All 16 open reports still reproduce on the official release. The 12 standalone compiler examples failed as reported. The other four failed their regression tests for native array reads (#9609), recursive views (#10653), certificate loading (#13084) and server alerts (#13240). The same reports reproduce on upstream `dev` at `bc566140f` and pass with the fork. At `1fb791159`, the 12 standalone examples gave the same diagnostics as `5ac55a73a`. The native array and recursive view regressions still fail. This development recheck covered 14 of 16 reports. No patch removed. Direct lint on the carried Blood changes still reports 24 existing warnings. The fork's comparison with the previous pin found no new diagnostics.
- **Development resumed.** Focused checks during development and a separate continuous tester. Data loss, corruption or wrong answers take priority. No release requested.
- **Released** 0.0.1 and 0.2.0. The fix for 0.2.0 losing rows during certain concurrent schema changes and repeatable reads is on `main`. No further release has been requested.
- **On local `main` since 0.2.0** Named composite types, built-in and custom ranges, PL/pgSQL blocks, stored SQL and PL/pgSQL routines, named databases in the shell and library, TLS 1.3, `EXPLAIN`, activity views, keepalive, memory reserved before a statement starts, unique keys held at the row, and `IGNORE NULLS` for window functions.
- **In local integration** TLS 1.2 remains on `integrate/claude`. The original `with-composite` worktree retains its uncommitted work.

## What comes first
**Development order (2026-12-30).** Finish one change at a time, including its focused tests. After the work already begun, prioritize multiple databases (S6-14f), memory and disk limits (S4-1p, S2-8e, S4-4), then serializable transactions (S6-12). Continue with the remaining items below.
1. **What's begun** Finish validating S6-13e and S6-10h. Use fresh test databases for incompatible development builds. Keep Blood upgrades on a separate branch.
2. **Types** Verify the four S6-10h driver steps during release testing.
3. **Functions and tools:** S6-14k, S6-14h, S6-14i.
4. **Types:** S6-10f, S6-10d.
5. **Who may see what:** S6-13g, S6-13b, S6-13c, S6-13f.
6. **Search:** S6-15, S6-16, S6-17, S6-18, S6-14b.
7. **SQL, tables made for a job, and tools:** S6-3s, S4-2e, S6-18b, S6-21, S6-22, S6-19, S6-20, S6-23.
8. **The rest of step 6,** in the order below.

What decides the order (the user, 2026-12-27): why does anyone have a database, what do they build with it, and what would most software engineers expect? Not Postgres's list of features.

## Continuous checks
Use `python scripts/watch.py status` to see the running batch and any failure reports. Each incident needs a replay or a small reproducer. Fix confirmed correctness failures first. See [the workflow](docs/building.md#continuous-testing).

- 2027-01-02. The recovery batch in slot 3404 exceeded the worker's 600-second limit. The timeout record didn't retain the seed. A fresh run of the embedded crash and disk fault test passed with seed 20270102. The exact timed-out case remains unverified.
- The schema crash test timed out with seed 985656755 on `7ca620e2` and with seed 1975119998 on `9600f5c1`. Both passed on replay on `b91d465d`, including the checks for committed changes and index contents. Fresh recovery and schema crash batches also passed on `ac3e12f8` with seeds 977188425 and 799592642 respectively.
- Recovery seed 86233898 timed out on `618439b2` and passed on replay with the server changes on January 2. Starting with `9600f5c1`, the worker keeps the command and seed in the history on timeout and saves the first failure if its replay times out. Four focused worker tests passed. The live process will pick this up on its next restart.
- Full-disk deletion seed 1867087976 reached Blood's 30-second case limit on `b91d465d`. The worker couldn't reproduce the timeout. The same seed passed a focused native replay on that commit with the default time limit, including all four restarts and reuse of the freed space.
- Fixed seed 873102557. Scalar `json_populate_record` and `jsonb_populate_record` return one typed composite, including beside a set-returning function. The PostgreSQL 19 replay had no differing scripts in 235 statements.
- The related `json_populate_recordset` and `jsonb_populate_recordset` now keep the records' fields in the SELECT list and subqueries. Tests cover a second set-returning function, inherited values, nulls and domain checks.
- Fixed seed 667592362. `pg_get_expr` preserves whole-row and explicit `ROW` null tests in policies. The PostgreSQL 19 replay matched in 364 statements.

PostgreSQL 19 comparisons on 2026-12-31 reproduced two timing differences. Both have focused tests in `apps/sql_diff` and remain visible to the worker.
- Seed 528839456 inserts a self-reference while a separate unique key on the parent changes. PostgreSQL waits. Marrow lets the insert proceed when the referenced primary key stays put. `foreign_wait_tests.blood` covers commit and rollback when the referenced key moves too.
- Seed 576004920 has an unordered upsert. One input order causes a deadlock and the other completes. `upsert_wait_tests.blood` checks the two explicit orders and the resumed query. Keep comparing the unordered case.

## What every new feature needs
What finished tasks left for those that come after them:
- **A new kind of thing in the catalog** isn't done before `marrow dump` writes it (`pkg/marrow/dump.blood`, `pkg/catalog/script.blood`) and `marrow schema` shows it (`Outline`, `Subject` and the JSON in `pkg/catalog/outline.blood`). Types come after sequences in a dump.
- **Rights:** `docs/server.md` says what a new statement or function has to do (`Need`, `guard_of`, `fee_of`). It belongs in `pkg/marrow/rights_tests.blood` and `scripts/grant_scripts.py` too. Whatever reads rows goes by the rules about rows, and whatever asks something of the session says so in its plan.
- **Memory is counted before it's taken:** a line in `calls.room` for a function, `heft`, `weight`, `text_room`, `width`, `longest_key` and `stored_room` for a type, `Step.weight` and `Plan.room` for a step. What can be refused without harm is taken as `.Elastic`.
- **As text:** a new step or expression needs its words in `pkg/run/explain.blood` or `pkg/expr/told.blood`, or `EXPLAIN` shows `?`. An operator needs its name in `operator_name`, and an expression a case in `Tree.pieces` (`pkg/expr/spelled.blood`).
- **Lists to add to:** `ROW_SOURCES` for functions that give rows, `calls.SOURCES` for all.
- **Values of enums and domains:** an enum's value is the place of its label, so what turns it into text needs `types.Env.enums`. Records and domains are checked in `RowsCall.sure`, and `Env.know` and `Chores.know_types` learn types for rows.
- **Queries that nest:** what calls itself for each level belongs in `scripts/stack.py`.

## Before a release
Along with the full checks in `docs/building.md`, run the following once a release is requested.
- What's under **Built** and **Begun** below, each with its own list.
- `main` as a whole: the parts passed their own tests before they were joined, some on older commits.
- `scripts/compat.sh` with all 15 setups, and `scripts/first.sh`.
- The saved answers made again with `scripts/sql-diff.sh 2 80 save`, then compared.

## Begun

### S6-13e TLS
- status: doing (TLS 1.3 on `main`, optional 1.2 on `integrate/claude`)
- deps: S6-13
- decided (2026-12-30): Blood's own, off until there's a certificate (`plan.md`, "Decided without asking"), and with TLS 1.2, which we add to it.
- built (2026-12-30): TLS 1.3 in the event loop, with channel binding (`docs/server.md`). `scripts/tls-check.sh` on Linux: `psql`, psycopg, node-postgres and Npgsql with `verify-full`, with an ECDSA and an RSA key, and what must fail does. 1,000 logins with an RSA key, 50 at once, held up others by a millisecond at most in 99% of cases. Not tested again since it was joined with the rest of `main`.
- left: `integrate/claude` aligns `scripts/blood.pin` and the dependencies at `47dcbe86b`. TLS 1.2 remains opt-in with `--tls-min 1.2`. Before changing that default check Blood's TLS and HTTP tests, Linux, OpenSSL, BoringSSL and .NET on macOS.
- done when: `psql`, psycopg, node-postgres and Npgsql connect with `sslmode=verify-full`, also with TLS 1.2, and a client that can't is told why. 1,000 logins at once with an RSA key don't hold up others.

### S6-10h Composite types and ranges
- status: doing (named composites, built-in ranges and custom ranges implemented, driver validation pending)
- deps: S6-10
- do: finish validating named composites with drivers and add ranges, including `CREATE TYPE .. AS RANGE`.
- done when: the step "composite types and ranges" of `compat/pgx`, `npgsql`, `tokio-postgres` and `sqlx` gives the same as stock, and random values do too.
- progress (2026-12-31) Integrated the named type and dump work separately from TLS. Added nested field targets in `INSERT`, `UPDATE` and `ON CONFLICT`, including array elements. Fixed missing row OIDs in library output and a planner crash building a row from constants. Checked catalog attributes, domain checks, same-build reopening, definitions and both `COPY` formats.
- **Recovery** The focused test in `pkg/marrow/row_type_tests.blood` interrupts a sequence of create, add attribute with an update, and cascading drop. It compares the catalog, table and transaction marker after reopening. The object counter test in `pkg/store/trees_tests.blood` checks replay across the reserved block and exhaustion.
- **Custom ranges (2027-01-01)** Added `CREATE TYPE .. AS RANGE` for 19 built-in subtypes, both constructor overloads and the matching `pg_range`, `pg_type` and `pg_proc` entries. `marrow schema` and `marrow_find` now distinguish composites, ranges and enums. Collatable subtypes, user-defined subtypes and extra range options are unsupported. The driver example in `compat/shared/own-shapes.sql`, captured metadata queries and simulated text and binary binds worked. A dump rebuilt the renamed type, its comment, the view and column default in a fresh database. Leave the four full driver checks for release testing.
- **Range comparisons** PostgreSQL 19 gave byte-identical answers on 2,773 statements with `scripts/sql_diff.py make 20270101 240 FILE ranges` and 6,267 more with seed 754323 and count 540. The first run exposed exact `range_cmp` return values for small integers, raw bytes, UUIDs and network addresses. The fixed run includes a focused regression in `pkg/types/ranges_tests.blood`.
- **Custom range storage (2027-01-01)** The reserved range and array blocks begin at 0x50000000 and 0x58000000. Five bits of each place select a stable built-in subtype and 22 identify the place within that subtype. The subtype list in `pkg/types/numbers.blood` is append-only. Custom ranges use the existing bound layout without integer or date canonicalization. Extra key bytes can also restore floating negative zero and interval representations. Temporary sort records use tag 38 for arrays of custom ranges. Catalog type rows use kind 3 and carry the name, array name and stamp. The range number identifies its subtype. Use fresh files and leave format 8 unchanged.
- **Built-in ranges (2027-01-01)** Added int4range, int8range, numrange, daterange, tsrange and tstzrange, their arrays and pg_range entries. Stored ranges carry a flags byte, a little-endian 32-bit lower length when both bounds exist, and the present bounds in stored form. Sort keys retain inclusivity and use the row's extra bytes for numeric display scales. Temporary sort records use tag 37 and the range OID. Use fresh development files. Leave format 8 unchanged pending release review.
- **Array output (2027-01-01)** `array_send` uses the wire encoder, including element OIDs, lower bounds and nulls. A separate PostgreSQL 19 comparison covered 34 array statements and 125 statements with ranges in arrays, domains, composites, joins, JSON and prepared queries.
- **Custom range recovery** The focused sweep in `pkg/marrow/range_recovery_tests.blood` interrupted creation, rename with a dependent update, and cascading drop. After reopening, the range and array entries, both constructors and the stored values matched the transaction marker.
- **Range recovery (2027-01-01)** The tests in `pkg/marrow/range_tests.blood` check same-build reopening, fragmented text, CSV and binary `COPY`, and a primary key update interrupted by a crash or disk error. Recovery must return the original pair or the committed pair, including the scales of both numeric bounds.
- **SQL (2027-01-01)** Constructors, bounds, comparisons, containment, overlap, adjacency, union, intersection, difference and `range_merge`. PostgreSQL 19 agreed on 3,285 focused statements and 1,989 more from `scripts/sql_diff.py make 20270101 180 FILE ranges`. Multiranges and GiST indexes remain unsupported.
- **Release review** The catalog adds attribute records, links from row types to tables and a row type number on each table. Named values retain attribute positions. Composite types reserve numbers from 2^30 to 2^31 − 1 formerly available to enums and domains. Review format numbers when preparing a requested release. During development use fresh files and leave format 8 unchanged.
- Remaining checks on new databases
  - Fuzz the binary and the text form of rows for a long time, with rows in arrays in rows: nesting has an end, and memory is counted before it is taken.
  - SQL tests now cover an occupied composite ID, lookup after reopening and `54000` when object IDs run out, with updates still working. Exercise exhaustion of the entire composite search window separately.
  - Numbers of types are given again only after all others: two that make types at once never get the same one, a crash or a rollback neither loses a place nor gives it twice, kept plans, prepared statements and cursors never take a new type for an old one with its number, and an older snapshot never sees the new one.
  - Extend recovery coverage to other attribute changes, nested dependencies and additional fault modes. Compare random statements against stock. Reserve full package and driver runs for release work.

## Built, not tested yet

### S4-1o Notice clients that vanished
- status: built
- deps: S4-1
- found (2026-12-29): the server never turns on TCP keepalive, as Postgres always does. A client whose computer or network goes away in a transaction keeps its locks until `transaction_timeout` ends it, 10 minutes unless set otherwise; that works, also with a client that's really gone (measured with a limit of 4 s: free after 4.1 s at most). Outside a transaction nothing ends its connection, so it takes one of the `--connections` until the server stops, unless `idle_session_timeout` is set. macOS also loses the news of some ordinary leaves: 21 of 400 in plain Python without Marrow, when a client closed with data still on its way. Linux lost none of 400.
- do: `SO_KEEPALIVE` on each connection, and `tcp_keepalives_idle`, `_interval`, `_count` and `tcp_user_timeout` as in Postgres. Blood's `std.sys.Net` can't set these, so that comes first, in Blood.
- done when: a client whose packets are dropped (a firewall rule in the Linux box) is gone after the time that was set, and its locks with it.
- built (2026-12-30): keepalive on every connection, the four settings, `docs/server.md`, and `scripts/vanish.sh`, which cuts a client's network. The network was only cut in a test of Blood's part so far. Left: run that script, and `scripts/system-tables.sh`, because stock's descriptions of the four settings in `pkg/settings/about.blood` were written by hand.

### S4-1p Statements pay before they start
- status: built
- deps: S0-I
- why: `memory_mb` and `--memory` count rows, values, sorts, locks and messages, but not what running a statement takes itself: its steps, its machines for expressions and its rows on the way. `docs/server.md` and `docs/library.md` say how far that goes, with the numbers from `apps/crowdbench`.
- how: a statement already pays for its plan just before it starts, and gives that back at its end, or its cursor's. `Plan.room` (`pkg/run/working.blood`) says how many bytes running the plan takes, by its steps and the types of its columns, and goes into the same payment. Without the memory it's `53200` at once. Nobody waits, so there's nothing to hold while waiting, no circle and no one passed over.
- why not the wait (2026-12-30): a first version, the branch `statement-room`, let go of its plan and snapshot, rested up to 65 times and began again. Some tests took minutes with it. The reason was a rule, not the rests: a waiting statement asked to leave a tenth of the memory free, and with an idle transaction that held 4,000 row locks a tenth never was. One round of 300 jobs took 30 to 74 seconds with that rule and 54 to 71 ms without it.
- to show, each with a test:
  - **What worked goes on working** in the same memory. If a statement is refused now that wasn't, a part set aside for running statements comes first.
  - **Never refused halfway:** `COMMIT`, `ROLLBACK`, `CLOSE`, a cursor's next `FETCH`, foreign keys and deferred checks at commit use what was paid before.
  - **What it costs:** an idle connection costs exactly what it did (100,000 of them is a goal), every way out gives everything back, a join or deep view pays by its scans, and the instructions of `select 1`, a lookup, a change and a join are measured before and after.
  - **After a refusal** the connection works.
- done when: those hold, `crowdbench 13`, `16`, `64` and `256` pass and run in `scripts/check.sh` (the process stays within the limit, and no connection takes more than it pays for, also with a query over 300 columns), and the docs say again that the limit is for everything. An early version took 70 KB for each connection with 256 MB and paid 46. Averaging another way is only right if you can say what those 24 KB are.
- built (2026-12-30): a statement pays for its plan and its room in one go, out of a 32nd of the limit that's set aside for that and comes out of the page cache, or out of ordinary memory. Batches between steps start at 4 KB, and a deferred check is paid when the row changes. `pkg/marrow/paying_tests.blood` has a test for each point above but the instructions, and `apps/sql_diff/room_tests.blood` limits what running 17 queries may cost. Tests that measure a query's memory leave that room out. On Windows all tests passed with main up to bd3111ec, and none was refused.
- not tested or measured, because all testing waits until the features are finished (the user's call, 2026-12-30):
  - **`crowdbench` hasn't run once with this,** so whether the process stays within the limit isn't known, nor whether as many connections get in as with 0.2.1. The docs still say to leave a quarter more. Its step in `scripts/check.sh` has never run. The 24 KB for each connection aren't explained.
  - **Instructions:** `select 1` takes 29,839 instead of 28,108, 6% more, measured once. Find out why. A lookup, a change, rows, an insert and a join weren't counted, and what an idle connection of the server costs wasn't measured.
  - **Linux and the Mac:** no tests at all with this. `membench` and `stack.py` neither.
  - **With TLS and keepalive** (7903a3e0) it's only been through `blood check`.
  - **The sizes of the page cache** in `docs/server.md` are worked out, not measured.
  - **Not counted, as far as reading the code shows:** the list of changed tables in `pkg/store/changing.blood` (up to 4,096 entries), and the key and index entry that a foreign key check holds while it goes from an index to the row (`Keep.follow` in `pkg/run/bonds.blood`, about 2 KB at most).

### S6-14c `EXPLAIN`, also of a prepared statement and as JSON
- status: built
- deps: S6-14
- do: `EXPLAIN` of our own plans as text and with `FORMAT JSON`, also `EXPLAIN .. EXECUTE name(..)`. About 4 to 6 days for a person. A plan is compiled programs and places of columns, so nothing keeps what a column is called or how an expression was written: each kind of step (`pkg/run/steps.blood`) and each statement that changes rows needs its output as text.
- note: sqlx sends `EXPLAIN (VERBOSE, FORMAT JSON) EXECUTE sqlx_s_1(NULL, NULL)` for `query!`, `cargo sqlx prepare` and `describe`, and gives up when it fails. It reads `Join Type`, `Parent Relationship`, `Output` and `Plans`: a column of the top `Output` may be null if the same text is in the `Output` of a `Full` join or of the `Inner` child under a `Left` or `Right` one. An `Output` that's wrong or left out makes it say "never null" of a column that can be, so don't answer for some kinds of statements only.
- landed: `docs/explain.md`. `scripts/explain-diff.sh SEED COUNT [KIND]` turns the plans of random queries back into queries and compares the rows. No costs, since we don't work any out, and no `ANALYZE` (S6-14j). A new kind of step or expression needs its text in `pkg/run/explain.blood` or `pkg/expr/told.blood`, or it shows as `?`, which that script reports.
- **not tested (2026-12-30, testing waits until all features are written):**
  - `apps/sql_diff`: 127 of 130 tests passed on an older commit. The other three check how much memory a join takes, and plans are bigger now (`run.Plan` 4,288 bytes, `run.Step` 1,280). Their limits in `join_tests.blood` were raised to match, but the tests weren't run again. The limit of "a join by key reads the whole table once that's cheaper" is the one to look at: it now allows for a plan, which is our guess at why it failed.
  - Not run on this commit: `pkg/calls`, `blood lint`, Linux, the Mac, `scripts/explain-diff.sh`, `scripts/compat.sh sqlx` and fuzzing. Before main was merged in, about 28,000 random plans matched and 42 of sqlx's 43 steps did.
- done when: sqlx's steps "describe" and "queries checked while compiling" (`compat/sqlx`) give the same as stock, also for left, right and full joins, and random plans show each step's columns as they are.

## Step 0: setup, releases and Blood

### S0-L A smaller program
- status: todo
- deps: S0-K
- found (2026-12-29): the Windows program has 12.7 MB (6.2 zipped), 6.5 around 0.0.1. Machine code went from 4.3 to 9.7 MB, and tables of languages and time zones from 2.2 to 2.9. SQLite has 1.6 MB, and the `postgres` program 11 MB of the 48 that Postgres installs.
- do: find what the code is made of, by function, and what's there many times: generic code made anew for each type, functions copied into their callers, and drops and clones of big enums. Fix in Blood what belongs there. Measure what the library adds to a small app, too.
- done when: `docs/speed.md` says where the bytes go, what can go without losing speed is gone, and the full set says when the program grows by more than a tenth.

### S0-H The Windows installer waits for other programs
- status: todo
- deps: S0-D
- found (2026-12-27): removing Marrow took 78 seconds on a PC with many programs open. Probably `SetEnvironmentVariable`, which tells every window that the PATH changed and waits for those that are slow to answer.
- do: find out where the time goes. If that's it, tell the others without waiting for them. Also try the installer with PowerShell 7, which this PC doesn't have, now that GitHub doesn't.
- done when: installing and removing take a few seconds on the same PC, and a new terminal finds `marrow`.

### S0-M Random tests that spend their time beside the query
- status: todo
- deps: S6-3i
- do: make the helper work in `apps/sql_diff` cheaper. `Crowd.shake` does some of what helper threads do after every stop, and with 0 bytes of memory for sorts there's a stop for each block of the temporary file. In a profile of one slow query of seed 750002, 87% of the time went there and 11% to the query. `History.spill` alone took about half: it locks every slot, also when there's hardly anything to spill.
- done when: seed 750020 of `long values that steps hand on are the ones that short ones would be` takes less than 100 s on a quiet machine, and the helper work still comes after stops of every kind, at odd moments. A test shows that, or fewer stops with helper work would only look faster.
- to know: until then run random seeds of `apps/sql_diff` with `BLOOD_TEST_TIMEOUT_MS=400000`, as `scripts/check.sh` does with `--timeout 400`. With the usual 30 s some run out of time.
- note: measured 2026-12-29 in the Linux box with nothing of ours beside it, about 20 s of building included: 750020 254 s, 750002 71 s, seed 1 23 s.

### S0-J Reading through what a call returned copies nothing
- status: todo
- note: not in 0.2.0, so that S0-K measures without it and the difference shows. The branch passes all of Blood's plan tests, and its own fail with the old rule. Still to run: the rest of the ownership set, and the new compiler building itself.
- deps: S0-C
- do: in Blood, `rows(x)[i] == "y"`, `rows(x)[i].name.len()` and `whole(r).name.len()` each copied the whole text, and `.clone()` of one copied it twice, on 0.0.26 too. Our branch `lend-through-calls` lends them instead. Left: a list inside what the call returned (`whole(r).cells[0].len()`), where nothing proves yet that the list stays as it is between fetching the element and its use.
- done when: none of these copies, reads that need their copy still have it, both are tested in Blood's suite, there's an issue with the diff, the fix is on the fork's `marrow` branch, and Marrow's queries are measured before and after.

### S0-P Say `pub` where we mean it
- status: todo
- deps: S0-O
- do: Blood plans that a name without `pub` can only be seen in its own package, and a field without it only in its own namespace. They have been marking their own code for weeks (`skills/blood/references/language.md`). Mark ours before it comes: `pub` on what another package uses, `priv` on what only its file uses, as today.
- done when: nothing that another package uses lacks `pub`, and a check that finds such a name is part of `scripts/check.sh`.

### S0-B Fix what we worked around in Blood
- status: todo
- deps: S0-C
- Recheck the old `BorrowedDef` and `BorrowedReturn` examples against the current release. Distinguish language rules from compiler defects. See Blood issues #1342, #787, #3566 and #518.
- The `f32` printing workaround was removed in `83f7b661`. The `calls.owned` helper was removed in `32bdd880`. Constant array indexing still needs our fix for #9609 on 0.0.30.
- The option parser finishes reading a type before borrowing the syntax tree. Blood 0.0.30 deliberately rejects overlapping borrows of that kind (upstream `fd5c117b8`).
- done when: each one has a small program that shows it on the newest release, and is either fixed and reported with the diff, with our workaround taken out, or struck off with the reason.

## Step 2: storage

### S2-10e `FOR UPDATE` on system tables
- status: todo
- deps: S2-10c
- note: `0A000` today. We know of no app or tool that does it, and in Postgres only a superuser may.
- do: hold rows that are made up while they're read, which have no tree and no key that `Store.hold_row` could use.
- done when: the scripts of `KIND=locks` have it, and agree with stock.

### S2-10f A fair line for advisory locks
- status: todo
- deps: S2-10b
- do: `pkg/store/advisory.blood` remembers only one waiter that wants a lock alone (`wants`), so of several any can get it next, and one of them may never. Keep them in the order they came, as `Lock.line` in `pkg/store/locks.blood` does for tables.
- done when: a test shows the order, the model in its tests knows the line, and `KIND=advice` agrees with stock also on who gets a freed lock first.

### S2-10g A fair line for tables
- status: todo
- deps: S2-10b
- note: Only the strong ways to hold a table line up (`Hold.has_line`, `pkg/store/locks.blood`). So a `TRUNCATE` that came later can go before an `INSERT` that waited longer for the same table, and one after the other could keep it waiting for ever. The answers are right either way. Stock serves them in the order they came ("Two transactions wait for the same key or table" in `docs/queries.md`). Found with `KIND=foreign`, seed 14001.
- do: whoever waits longest goes first, also with the weaker ways to hold a table. Those that go together may go at once, and who waits only for their turn must still not make a deadlock (S2-10b). Do it together with S2-10f if they can share the line.
- done when: the model in `pkg/store/locks_tests.blood` knows the order for all eight ways, a threaded test shows that a writer gets its turn beside a stream of `TRUNCATE`s, the comparison no longer passes over who goes first for a table (`two_were_let_go`, `scripts/sql_diff.py`), and the docs say so.

### S2-8e Warn by free disk space
- status: todo
- deps: S0-B
- do: `std.sys.Fs` can't tell how much room is left on a disk ([anomalyco/blood#2996](https://github.com/anomalyco/blood/issues/2996), which supersedes #3692). Add it in our fork, and warn once less than a settable part is free.
- done when: the server warns before a file can't grow, tested with a pretend disk that fills up, on Windows, Linux and the Mac.

### S2-8h A big rollback reads the disk once for each row
- status: todo
- deps: S2-8f
- do: once a transaction's old versions are only on disk, a session asks a reader for each one (`Desk.ask` with `.Old`), and that opens the file every time. Rolling back a delete of 80,000 rows with two indexes took 60 s with the default memory and 1.6 s with 1000 MB on Windows, 3 to 5 s and 0.2 to 2 s on Linux (2026-12-29). `Near` already does this for the sweeper. A reader could keep one too, but only read more than one row if whoever asks goes backwards through the file: readers of a snapshot need single rows from anywhere. Its memory is taken from the budget. S2-8i probably has the same cause: a file that's opened anew for each block or old version. Look at both together. S2-8k is the same for queries.
- done when: that rollback takes at most twice as long as with enough memory, and single old rows are read as fast as before.

### S2-8i Temporary and history files are slow on Windows
- status: todo (the first speed task for Windows)
- deps: S2-8
- do: keep a handle open for the temporary file (`Temp.carry_out`) and for each history file, instead of opening them for every block or old version. On Windows each opening after a write costs milliseconds, probably because what scans files for viruses looks at the whole file again; that wasn't checked with it off. S2-8h (rolling back a big change) probably has the same cause: undoing 80,000 deletes took 60 s on Windows and 3.3 s on Linux, and it opens the history file for each old version. Look at both together. S2-8k (long queries) gains from it too.
- to know: Blood opens files on Windows so that they can still be deleted, and on NTFS the name is gone at once. Where a disk can't do that, such as exFAT, the name stays until the last handle is closed, so making a file of the same name again could fail. On every system a deleted file keeps its disk space until then, so close the handle before deleting, or space that was given back isn't there. `trim_temp` may cut through the same handle, but no helper may be writing past the end at that time (`TempList.cut` sees to that; history has `cut_history`). A handle that failed must be opened again.
- done when: a sort of 18 MB with little memory takes about as long on Windows as on Linux, files are deleted and cut as before on Windows and Linux, also while a helper writes and when the database closes, and the tests with crashes and full disks pass.
- note: measured 2026-12-29 on this PC. A `GROUP BY` on 864 rows with texts of 9,000 characters takes 4.2 s, of which the processor works 0.8 s; on Linux 0.17 s, stock Postgres there 0.08 s. Without Marrow, 18 MB in blocks of 64 KB: 1.2 to 1.5 s when the file is opened for each, 0.01 s with one handle.

### S2-8m Open a database whose log lost a region's headers
- status: todo
- deps: none
- note: builds from `main` between 0.0.1 and 0.2.0 could lose both headers of the region where the log starts, by a kill or a failed flush while closing and then a power cut. No release can (R56 in `docs/storage.md`). The database is then refused with "the database's log is missing", though all batches are still there: shown for all 86 cases that the test "a region that was copied while the file was cut .." finds in the code before the fix (2026-12-29).
- do: each batch says which place in the log it is, which epoch and which database, so a region without headers can be known by its batches. Do it only where it's sure: every batch from the checkpoint on is there, in one epoch, and nothing contradicts it. Otherwise refuse as now, but tell a log that's there without its start from one that's missing or another database's.
- done when: those 86 cases open with every commit, a foreign, cut or older log is still refused, and the fuzz tests of opening cover it.

### S2-8k A long query beside many writers reads several old versions at once
- status: todo
- deps: S2-8h
- do: a query that needs a row as it was goes back through its old versions, and once they're only on disk it stops and asks for each one by itself. What others commit meanwhile gives the rows it hasn't got to yet more versions, so a long query beside writers that never pause falls further and further behind. It keeps its place and does end. Find a way to get more with one read: the versions of a row that lie in the same block, those of the next rows on the page, or a short cut past versions that no snapshot needs any more. S2-8h (a rollback reads one at a time too) and S2-8i (the file is opened for each) are of the same family: look at the three together, handles first.
- measured (2026-12-29, `apps/sql_diff/moment_tests.blood`, seed 3, pages of 4 KB, 64 of them in memory, history spilled often): `select count(*), sum(v)` of 1,024 rows stops 106 times when nothing is committed meanwhile, 1,267 times with 40 commits. Reading all rows: 3,678 times with 40 commits, 1,126 with 7. With a commit after every third stop and no limit it hadn't ended after 966 commits and 3,040 stops. This counts stops with a very small memory: it says nothing yet about time with real settings, so measure that first.
- done when: `docs/speed.md` has a long query beside eight writers with the default memory, before and after and beside stock; the count above with 40 commits stops at most a third as often; and single old rows are read as fast as before.

### S2-9b Backups that get along
- status: todo
- deps: S2-9, S4-1, step 6
- do: a speed limit for backups, because changes fell to 32 to 81% of their speed during one; measure what a plain `cp` does to them. A `marrow verify` command that reads every page of a database or backup and names the table a damaged page belongs to. A test of R27 with threads that are stopped at chosen places.
- done when: the slowdown with and without the limit is in `docs/speed.md`, and R27's test fails without R27.

## Step 3: first SQL

### S3-4g Rows of a `UNION ALL` that are held twice
- status: todo
- deps: S4-2b
- note: measured with 2 loops and 14 MB: one query may use about 13.62 MB of that, and row 18 of a `UNION ALL` of growing rows took 870 KB, counted once in its part and once in the whole query. So the biggest row that fits is half as big as without the `UNION ALL`. It's no leak: both are given back with the row. `docs/server.md` says so.
- do: hand a part's batch on to the whole query as it is, instead of copying each row, where the part's columns have the types of the whole and nothing else is worked out.
- done when: a test shows that a `UNION ALL` sends rows as long as its part alone can, and `KIND=ask` and `KIND=rows` agree with stock.

### S3-6g Long lists take less memory
- status: todo
- deps: none
- note: measured on the Mac, optimised, idle, with the default memory (2026-12-29). `a IN ($1, ..)` with 32,767 parameters took 23 to 30 MB and 0.7 to 0.8 s, and with as many literals 24 to 38 MB and 0.03 to 0.2 s. 65,535 and 100,000 gave `53200`. `= ANY($1)` with 100,000 took 20 to 36 MB. The tree needs 40 bytes for each element, 80 with the room that its lists grow by, plus the text. But `parse_within` reckons `TOKEN_COST` (256 bytes) for each token before it reads, so 512 for an element and its comma. That's 33.5 MB for 65,535 elements, about all that one client may take there.
- do: a price for each kind of token, still held to the worst case by the tests in `pkg/sql/limits_tests.blood`; a comma can't add as much as a name. Measure what the finished plan takes for each element, which isn't known yet. Measure why a parameter takes about 20 µs, up to ten times as long as a literal.
- done when: 65,535 parameters, the most that the protocol allows, work on an idle server with the default memory, and the notes say what they take.

### S3-6d More memory asked for than there is
- status: todo
- deps: none
- note: found by giving every option its largest values (2026-12-29). With `--memory 65536` on a computer with 2 GB, Linux ends the server at the start (exit 137) and nothing says why. With 4096 it starts and is ended once it's used. Nothing committed is lost. The docs say to give it less. Blood has no way to ask how much memory there is, nor a container's limit (anomalyco/blood#5755).
- do: ask for it in our fork's std on Linux (the container's limit too), macOS and Windows. Refuse to start with more than that, in `marrow serve` and in the library, and say both numbers.
- done when: tests in a container with a limit, and one on each system, show the message instead of an end without a word.

### S3-6e Old names of languages
- status: todo
- deps: none
- note: `--collation iw` is refused as unknown since 0.2.0, and so are `in` and `mo`. ICU takes them for `he`, `id` and `ro`, their names today.
- do: take CLDR's list of language aliases into `pkg/collate` with the other data, and look a name up there before it's refused. Say the new name in the catalog.
- done when: every alias in that list that stock Postgres 19 accepts sorts here as it does there, and a test goes over the whole list.

### S3-6f Two untyped literals in an `IN` list with arrays
- status: todo
- deps: none
- do: `SELECT '{1}' IN ('{ 1 }', ARRAY[2])` is true here and false in stock. If the left side and an item are both literals without a type, stock compares those two as text and only the others as arrays; we take the type that the whole list has in common. Found on 2026-12-30 with 6,000 random lists: only then do they differ. A column, a typed value or a parameter on the left and lists of single values are the same as in stock.
- done when: those two are compared as text, also in definitions, or `docs/` says what we do and why.

### S3-6b Plans for queries with other literals
- status: todo
- deps: S3-6, S4-1, step 6
- do: `where a = 5` and `where a = 6` have different texts, so each is planned anew. Drivers that send parameters don't need this, `pgbench` in simple mode does. Look a query up by its shape, with its literals as parameters, where that can't change the answer or an error (`LIMIT`, `'now'`, types that follow from a literal's size, positions in errors). Measure with the server first whether it's worth it.
- done when: the comparison with stock runs through it, and its gain is in `docs/speed.md`, or a note there says why it isn't worth it.

## Step 4: server

### S4-3k The right error for a parameter that nobody gave
- status: todo
- deps: S4-1
- found (2026-12-29): a simple query with `$1` whose text a driver has also prepared gets `08P01` and not `42P02`. The message is from `Run.new` in `pkg/run/statement.blood`.
- done when: both ways of asking give `42P02`, with a test over the protocol.

### S4-1k Smaller errors
- status: todo
- deps: S6-3, S6-4, S6-8
- do: every `?` keeps room on the stack for a whole `expr.Error`, about 150 bytes, and an unoptimised build keeps it for each branch, so deep expressions need far more stack than they should (`Folder.fold` and `Builder.emit` were split for that). Keep the detail, hint, context and what it's about in a list of none or one. Then look at the largest frames again: `objdump`, and the first subtraction from the stack pointer.
- done when: an `Error` takes 80 bytes or less, the same nested queries need at most half as much stack, and all tests pass.

### S4-1n Fair memory in the library
- status: todo
- deps: S4-1f
- do: the server counts what each client has (`Store.begin_turn`), but connections of the library (`pkg/marrow`) don't, so there one connection can still take nearly everything in small pieces. Give each a tab as well. They can be used from any thread, so they need a place of their own instead of a loop's.
- done when: a small query works beside greedy connections in one process, tested as in `pkg/store/tab_tests.blood`.

### S4-1q Memory of an event loop that isn't counted
- status: todo
- deps: S4-1p
- do: each loop of the server has a worker, a batch and lists that nobody pays for, about 590 KB by estimate, so 2.3 MB with four. Take it from the budget at the start and refuse to start without it. Also: `news` of a library connection (up to 64 KB) is uncounted for a moment, `ask` makes a new batch each time, and the weight of a plan is a little under what it takes.
- done when: `membench` with `--loops 16` stays within the limit.

### S4-1r Library connections that share what's idle
- status: todo
- deps: S4-1p
- do: each connection has a worker, a batch and a place for plans of its own, about 90 KB while it does nothing. Let a few be made and lent to whoever runs a statement, as the server's loops do. Plans of the same text could then be shared too.
- done when: an idle connection takes a few KB, a pool of 64 in 13 MB works, and a lookup takes no more instructions than now.

### S4-1t Sorts go to disk sooner when many connections are open
- status: todo
- deps: S4-1p
- why: a sort of 3,000 rows takes 774 KB while it fits in memory, and 199 KB once it has gone to disk. Sorts may use three quarters of what's free when the database opens, whoever comes first, and keep it until they're read to the end. About 11 get the big share at 64 MB, and then those who come later are refused. Up to 605aada8 about 8 did, because plans and row batches lay in those three quarters too. So a sort should look at how many connections are open, or give memory back when others need it.
- found (2026-12-30), perhaps the same cause, not proven: with 13 MB and seven busy library connections, one that connects late gets `53200` more often since 6f10a3b6, in 178 of 600 rounds on Linux, and in 96 of 600 on 605aada8. It gets in a moment later. It isn't the 784 bytes that a connection pays more, nor the second try for memory that 605aada8 had. Now and then the log showed up to 150 KB on nobody's account: find out whether that's only the moment between taking and noting it. Should `connect` wait a little before it gives up?
- done when: with 64 MB and 3,000 rows each, at least as many library connections get in with a half-read sort as before 6f10a3b6 (27, now 23), one sort alone is as fast as now, what connections keep only to be faster still isn't why anyone is refused, and the late connection is explained.

### S4-1s Freeing memory never needs memory
- status: todo
- deps: none
- do: after many rollbacks in a short time, `Db.connect` can be refused though a flush would free enough, because it can't write (it has no `std.sys.Fs`). Statements do flush first. Let connecting do so too, which changes its signature. And with nothing at all left for queries, one of nine `DELETE`s at the same moment got `53200` (2026-12-30, 13 MB), though what it deletes may free some: `Store.lock` asks for the table's lock with `.Ordinary`, and finding the rows takes a little too. Rollbacks and commits all work then.
- done when: a test that rolls back until memory is short can always connect, and one that deletes with nothing left for queries always can.

### S4-1l Memory limits without settings
- status: todo
- deps: S4-1f
- do: on Linux the memory limit holds only with two `MALLOC_` variables set (`docs/server.md`), because glibc keeps freed blocks for each thread; without them it went 65 MB over. Blood has no way to set that from a program: add it in our fork and offer it.
- done when: the container test passes without them.

### S4-1m `jsonb` that isn't rebuilt for every read
- status: todo
- deps: S4-1f
- do: `Value.from_stored` checks and rebuilds a whole `jsonb` each time a row is read. Check it once, when it's stored, or read from it in place.
- done when: `d ->> 'k'` on a 100 KB document costs in step with the part it reads.

### S4-2d ORMs and frameworks
- status: todo, again after each task that it waits for
- deps: S4-2c
- note: the user's wish (2026-12-27): Drizzle, Prisma, Kysely, Laravel, and what Go, Rust and C# programmers use. Someone offered to test Drizzle (issue 1); the user would rather we do it ourselves.
- do: the same small app (users, posts, tags, comments) in Drizzle, Prisma, Kysely, Laravel's Eloquent, GORM, Diesel and Entity Framework Core, with Dapper beside it, made the way each one's own guide says: its migrations, inserts that return ids, related rows, paging, search, totals by group, upserts, transactions. A step that fails doesn't stop the others. `docs/compat.md` says which steps work in each, and for the others the SQL that was sent and the task that brings it.
- landed: `scripts/compat.sh` runs the 15 setups, those of S4-2c too, and `docs/compat.md` has the results: 581 of 608 steps are the same as with stock.
- Pending the next full comparison, the affected steps cover S6-14d and S6-14g (12), S6-10h (4), S6-14f (3) and S6-12 (2). The serializable checks passed separately with Npgsql and tokio-postgres. Laravel 13 matched all 59 steps separately, including both `db:show` runs and the new connection count check.
- also: open pgAdmin and DBeaver themselves. So far we only asked what they ask.
- done when: every step of every app gives the same as with stock.

### S4-2f Rails and Django
- status: todo
- deps: S4-2d
- why: **no Rails program could even connect with 0.2.0.** Rails 8.1 sends `SET intervalstyle = iso_8601` on every connection, which is `0A000`, and then `SHOW max_identifier_length`, which we don't know. Found on 2026-12-30, while trying its test run.
- landed 2026-12-30: `IntervalStyle` with all four styles and `max_identifier_length`. Rails 8.1 and Django 6.1 connect and do what `scripts/first.sh` tries.
- do: both as setups of `compat/`, with the same steps as the others and their own migrations. A `schema.rb` that was made with Postgres has `enable_extension "pg_catalog.plpgsql"`, which is right to answer once S6-14d is done.
- done when: `scripts/compat.sh rails django` gives the same as stock, apart from what's in `docs/compat.md` with the task that brings it.

### S4-2e `WHERE CURRENT OF`
- status: todo
- deps: S4-2b
- do: `UPDATE` and `DELETE .. WHERE CURRENT OF` a cursor, for simple queries on one table. The cursor must know which row it's at, and the row must still be the one that it showed, or nothing is changed. It's `0A000` until then. Few programs use it: PL/pgSQL does most.
- done when: random scripts give the same as stock.

### S4-3c4 What tools ask at every start is quick
- status: todo
- deps: S4-3c
- do: `information_schema.columns` takes about 33 ms with 40 tables and 40 views (21 before it asked who may see what), because it goes through every column of the system tables even if the query wants one schema, and asks for rights row by row. `column_privileges` allocates 48 MB for everything. ORMs ask both at every start. Look up the schema or table first, and work out a table's rights once.
- done when: both are measured beside stock, `columns` of one schema doesn't read the others, and `KIND=system` still gives the same as stock for every kind of user.

### S4-3c5 A table that's named often is held once while a statement is planned
- status: todo
- deps: S4-3c4
- do: planning may take 1 MB when others hold everything, and `information_schema.columns` with four more of its views joined to it (`key_column_usage`, `table_constraints`, `referential_constraints`, `constraint_column_usage`) counts 920 KB before the binder has even begun: 600 KB for system tables, 256 KB for the five views' queries, 64 KB for their columns. The five name system tables 33 times, 10 different ones, and each mention has a table of its own, counted four times (`Sources.to_plan`): 6 times `pg_constraint` at 7 KB, 5 times `pg_class` at 8.5 KB, 12 times `pg_namespace` at 1.3 KB. Hold each once and let the mentions share it. So it's refused with `53200` on a full server with 64 MB or 256 MB, though it works on an idle one with 16 MB.
- measured 2026-12-29: `select count(*) from information_schema.columns` takes 512 KB at its peak: 138 KB for the tables and the view's query, 61 KB for its plan and 312 KB while it runs. Joining `pg_attribute` to `pg_class` takes 170 KB of that last kind and reading either alone almost none, so look at what a join asks for before it has rows. Which part of a join that is hasn't been traced.
- done when: that query works with 1 MB for planning, and a test asks it with nothing left for big statements. What a join of two small tables takes is explained, and less if it isn't needed.

### S4-3 `pgbench`
- status: todo
- note: `VACUUM` and `ANALYZE` are there (`pkg/run/tidy.blood`).
- deps: S4-3a, S4-3b, S4-3c, S4-3d
- do: `VACUUM` and `ANALYZE` of tables, checked like Postgres does but with nothing to do, because old rows are cleaned all the time and there are no statistics; `VACUUM FULL` is refused.
- done when: `pgbench -i` and its built-in tests run unchanged, in all three query modes.

### S4-4 Behave when things run low
- status: doing
- deps: S4-1, S2-8b
- `pg_catalog.marrow_health` samples the connected database once per statement. It reports memory and temporary space usage and limits, database size, connected sessions, the oldest transaction, pending WAL bytes and stalled or stopped writers. No on-disk change.
- With psycopg 3, a prepared query counted one, two and one connections as a second client came and went. An idle transaction was visible until rollback. With 195 prepared statements, the view remained readable above 90% of a 32 MB budget. After `DEALLOCATE ALL`, usage returned to within 1 KB of the starting value. A scrollable cursor used 6,193,152 temporary bytes and rollback freed all of them.
- At 80% of a database's memory budget, `marrow_health.memory_warning` is true. The server logs it once a minute per open database at most. Active clients receive a Postgres warning (`01000`) at most once a minute per connection, subject to `client_min_messages`. `memory_fixed_bytes` shows how much was reserved at open.
- With psycopg 3, 226 prepared statements in a child took usage above 90% of 32 MB. Only the child logged a warning. Two clients each got one warning, a quiet connection got none and `DEALLOCATE ALL` cleared the flag. A 16 MB database still under pressure warned on the first statement and again after 61 seconds.
- The memory warning checks passed on Windows (20 focused tests) and Linux (18). These include 13 MB databases that warn on the first statement. The PL/pgSQL tests check that initial warning before comparing the exact notices from each block.
- The remaining work includes disk free space and warnings (S2-8e), damage reporting, the 85/90/95% actions in `plan.md` and spare admin connections.
- done when: floods of connections, tiny memory and a full disk give the right errors, and it recovers by itself.

### S4-5 Prove ACID on the real server
- status: todo
- deps: S4-3
- do: kill the server at random during heavy concurrent writes, over and over, and check every confirmed commit and the isolation rules.
- done when: a one-hour run on Linux finds nothing.

### S4-6 Compare answers with Postgres
- status: todo
- deps: S4-3
- do: run Ferrogres's `qfuzz` with stock Postgres as A and Marrow as B, limited to SQL we support.
- done when: a long run shows no wrong answers. Every mismatch found becomes a test.

### S4-3c3 System tables looked up for each row
- status: todo
- deps: S4-3c
- do: a join with `pg_attribute` or `pg_class` by number, or a subquery that depends on the row outside, reads the whole system table once, or once for each row. With thousands of tables, look the object up by its number, and find `relname = '..'` by name.
- done when: `\d` of one table takes as long with 10,000 tables as with 10.

### S4-1j Cleaning that meets a damaged page
- status: todo
- deps: S4-1i
- do: cleaning up after a commit that needs a page damaged for good waits for the next opening. Find out what it does while the database is open, and test it.
- done when: one damaged page costs only its own rows and room, and cleaning goes on with everything else.

### S4-1b Many connections
- status: todo
- deps: S4-1, step 6
- note: a rollback of many changes, a big sort in memory and a checkpoint still hold up their loop or thread until they're done. Blood tells the number of CPUs only through FFI, so `--loops` is an option. What a seat and a chair cost (`SEAT_COST`, `CHAIR_COST` in `pkg/front`) is a guess to be measured.
- found: 100,000 clients that logged in fit in a 1 GB container (`docs/speed.md`; a VM and a quiet machine are missing). 10,000 clients of `pgbench` that read work without errors. When each changes a row in a transaction, with `--memory 512`, thousands get `53200` and a few `72000` (`snapshot too old`), so measure what a chair really takes and let work wait for memory instead of failing.
- also: when a statement has to wait (`Next.Park`), what its pipeline answered so far goes out in a send of its own, so a prepared commit costs two sends and wakes the client twice. Keeping it in `Conn` until the next answer, as stock does, should save that. Measure it.
- do: one event loop per core, and queries that wait (row lock, commit flush, slow client) set aside without blocking their loop.
- done when: 100,000 idle connections stay open in a machine or VM limited to 1 GB with no swap (stock Postgres: 383), and still answer queries; memory per connection, kernel included, is in `docs/speed.md`; 10,000 active clients work without errors; the next connection past the limit gets `53300`; and one stuck client or lock never delays the others. A container's own memory count leaves out most socket memory, so measure the whole machine.

## Step 6: wider SQL
Before step 5, because everything should work before we test connections and speed (the user's call).

### S6-8d The rest of collations
- status: todo
- deps: S6-8c, S6-4
- do: `CREATE COLLATION` and `DROP COLLATION`, `COLLATE` in `CREATE INDEX`, `pg_collation_for`, `pg_unicode_fast`.
- done when: random texts and rules give the same as stock with ICU, apart from differences between Unicode versions.

### S6-3f The rest of `WITH`
- status: todo
- deps: S6-3c
- do: 1. `WITH RECURSIVE` with `UNION` puts the hashes of the rows it has seen in the temporary file when they don't fit in memory (`Seen` in `pkg/run/recur.blood`), so that a graph with a hundred million nodes can be walked. 2. A query that's read once is put in place wherever that is, not only in the `FROM` beside its `WITH`: less to copy, and columns that nobody reads aren't worked out. 3. `SEARCH` and `CYCLE`, which need rows as values. 4. Finding what a name in a `WITH` means looks at all queries of the statement (`Ast.with_named`): 1,000 of them take 0.3 seconds.
- done when: walking such a graph with 64 MB gives what a walk in a program does, and random ones give the same as stock.

### S6-3m What's left of rows as values
- status: todo
- deps: S6-3h
- checked: whole-row equality now refuses a field such as `json` when comparison reaches it. Two diagnostics still name different types from PostgreSQL 19. Given `d(id int, k json)`, `array[d] = array[d]` names `json` instead of `d`, and `d < d` names `d` instead of `json`. Both report 42883.
- do: whole rows of `old` and `new` in `RETURNING`, `name(t)` as another way to write `t.name`, `UNION` and `CASE` of rows whose fields have different types, sorting rows by another collation, rows made in definitions (`Part.is_kept`: their shapes must be numbered with the statement's, and dumps must write them), and the whole row of a full join that's inside another outer join. Each gets `0A000` or, for `name(t)`, `42883` until then. Columns that hold rows need types that people make (`CREATE TYPE .. AS (..)`), so they aren't part of this.
- also (from S6-3i): each step that has a row at hand holds a copy of its long values, 0.6 to 1.6 MB more for an array of 300 KB. Less needs values that several rows share, or working out before a join what needs one side only.
- done when: `KIND=whole` asks for them too and gives the same as stock.

### S6-3p Memory for queries that nest deep
- status: todo
- deps: S6-3
- do: each query and step gives those inside it a share of its own share of the memory (`Reader.set_up`, `Merger.new`), so little is left after many levels, though nobody uses what was set aside. With the default memory and tables of two rows, `EXCEPT` with a `LIMIT` gets `53200` between 60 and 70 levels, `EXCEPT` alone between 80 and 90, and a `UNION ALL` in which every level casts another column before 60. The stack would let the first two go to 104 and 176 (`pkg/run/stack.blood`). Share it out by who needs it at once.
- done when: each shape in `scripts/stack.py` gets its answer on a server with the default memory, at the limit that the script finds, and no statement takes more than its limit.

### S6-3r A domain's name in errors from inside WITH
- status: todo
- deps: none
- found (2026-12-29): for a generated column, `with w as (insert ..)` says `domain public.d does not allow null values` where the same insert alone says `domain d`, as stock does. `Client.know_types` gives only the statement's own table the names that the session sees, not the ones that a `WITH` changes. Nothing else differs.
- done when: both say the same.

### S6-10i What stock treats otherwise beside a domain or an array of one
- status: todo
- deps: none
- found (2026-12-30), both beside arrays of a domain `num` over `int`: 1. a foreign key from an `int[]` to a `num[]` key is taken, where stock says `42804`. 2. a literal beside such an array is read as its base type, so `n || '{-1}'` gives an `integer[]`, and `n <> '{-1}'` compares, where stock says `23514` because -1 breaks the domain's check. Since 2026-12-30 a literal that the domain takes has its length and precision (`Binder.fit_bare`), so only what's refused is left. In a definition it's shown as the domain's array if the domain takes it, and else as the base type (`Binder.takes_literal`), so it means the same after a dump. Nothing wrong gets stored: `pkg/marrow/domain_tests.blood` tries `INSERT`, `UPDATE`, `ON CONFLICT`, `MERGE`, `COPY`, defaults and generated columns. 3. a literal beside a plain column of a domain, only in `lag` and `lead`: `lag(n, 1, '1.25')` gives 1.25 for a `numeric(4,1)`, stock 1.3. 4. after `ALTER COLUMN .. TYPE text[]` of an array of a domain over `varchar(5)`, a check with `CASE` or `COALESCE` and a literal no longer refuses values longer than 5, where stock casts them to the old domain (`22001`). 5. a value whose type is the array below, beside one of the domain's array: another column, or a parameter that the client declares as `varchar[]` or `int[]`. With `COALESCE`, `CASE`, `GREATEST` and `LEAST` stock makes it the domain's array and so refuses what breaks its rules; ours stays the array below. `=` and `NULLIF` stock refuses (`42883`), and we compare. 6. a parameter whose type a cast says first, and that then stands bare beside an array of a domain: with `a word3[]` over `varchar(3)`, `select $1::varchar, array_append(a, $1) from t` and 'abcd' gives `22001`, and over `numeric(4,1)` it rounds. In stock the first use decides, so `$1` is a `varchar` and nothing is cut. `Binder.is_bare` only leaves out the node with the cast itself (`Level.cast`), also when it plans again.
- done when: all do as stock, and a database that has such a definition from before still opens, dumps and loads.

### S6-3q Two gaps in counting how deep a query nests
- status: todo
- deps: none
- found (2026-12-29, reading badcf51c): neither can end the server in an optimised build.
  1. `GROUPING SETS` inside each other aren't counted on the way to a view (`Binder.sets_of`). 23 views with 230 levels each stayed under 4 MB of the 8. Unoptimised it wasn't measured.
  2. `CREATE VIEW` checks how deep the text is, but not the plan. 32 views on each other with five `UNION .. LIMIT` in each can be made, and the upper 12 then give `54001` when they're read.
- done when: the first counts, with a shape in `scripts/stack.py`, and `CREATE VIEW` refuses what nobody could read.

### S6-3j An `IN` that can't be a join, over many rows
- status: todo
- deps: S6-3e
- found (2026-12-28): below an `OR`, or among the outputs, `x IN (SELECT ..)` keeps all that the query gives in memory, as an array that's put in order (`Machine.look_through` and `order_rows`, `pkg/expr/machine.blood`), and fails with `53200` if that's too much. In the Linux box with the settings it has by default, `SELECT count(*) FROM a WHERE id < 0 OR k IN (SELECT k FROM b)` failed for a million rows, and `(k, id) IN (SELECT k, id FROM b WHERE id < 200000)` for 200,000. It says so within half a second, and nothing is wrong afterwards, but stock answers. Rows of 300 bytes in the query take about 2 KB of memory each.
- do: work the condition out in a join that keeps every left row and says whether it matched (a mark), with the nulls of `IN` and `NOT IN`, so that it's hashed and goes to the temporary file like any other. The `OR` then reads the mark. For outputs too. What's left in memory should take about what its values do.
- done when: both queries above answer in about the time of the same `IN` without `OR`, within a join's memory, and random ones give the same rows as stock.

### S6-3k Conditions into queries that lock rows
- status: todo
- deps: S6-3e
- do: a condition around a query in `FROM` goes into it also if it locks rows, as in Postgres, which then locks only the rows that meet it (the table of differences in `docs/queries.md` has it). It can make an outer join in there a plain one too: today `FOR UPDATE` of a query over one with `ORDER BY` and a left join is refused with `0A000` where stock isn't (`KIND=locks scripts/sql-diff.sh 31 600`, the one that differs).
- done when: random queries with several clients lock the same rows as stock, and its row in the table of differences is gone.

### S6-3l Aggregates and the query around them
- status: todo
- deps: S6-3e
- do: what S6-3e left over: queries in expressions whose aggregates belong to the query around them (`SELECT (SELECT sum(t.a)) FROM t`).
- done when: random ones give the same as stock.

### S6-3s `CREATE TABLE .. AS` and `SELECT INTO`
- status: in progress
- deps: S6-3
- done: [`CREATE TABLE [IF NOT EXISTS] t [(names)] AS query [WITH [NO] DATA]`](docs/table-as.md) for permanent tables, including `VALUES`, `WITH` and parameters. The definition and rows share a transaction. The existing table and row formats are unchanged.
- checked: PostgreSQL 19 and Marrow agreed on the tags, column names, types, type modifiers, collations and results of 72 generated queries. The tests cover rollback after a partial write, failed and skipped queries, permissions and crash recovery. The saved two-step `MERGE` script now uses its real source table.
- done: `SELECT .. INTO [TABLE] t` also creates a permanent table, including a query with `WITH` or a set operation. The same 72 generated queries matched PostgreSQL 19 here too. A nested destination fails before it can create a table.
- done: `CREATE TABLE .. AS EXECUTE` uses a prepared `SELECT` or `VALUES`. A prepared write isn't a valid source. As in PostgreSQL 19, an existing destination with `IF NOT EXISTS` skips the arguments. A prepared statement with `WITH NO DATA` still runs any data-changing `WITH` clauses.
- checked: 72 prepared queries matched PostgreSQL 19 on the command tags, column metadata and result rows. psycopg 3 also prepared a statement through the wire protocol that SQL `CREATE TABLE AS EXECUTE` used.
- difference: plans are generic. For `PREPARE q(int) AS SELECT 1/$1 AS n`, `CREATE TABLE t AS EXECUTE q(0) WITH NO DATA` gives an empty table, as with PostgreSQL's `force_generic_plan`. A custom plan can fail while computing the constant (22012).
- done: `EXPLAIN` for `CREATE TABLE AS`, `AS EXECUTE` and `SELECT INTO` gives the source plan, including in read-only transactions. Checked text, JSON, existing destinations and prepared calls. No table is created, no rows change and no sequence advances.
- left: temporary tables.
- done when: random queries made into tables give the same columns, types, collations and rows as stock, also with a crash in the middle.

### S6-4c An index for text that begins with something
- status: todo
- deps: S6-4, S4-3i
- do: `name LIKE 'abc%'`, `name ~ '^abc'` and `starts_with(name, 'abc')` read only that part of an index whose order allows it (the "C" collation). `are.Regex.fixed_prefix` gives the text for a pattern. Decide what happens with other collations: Postgres needs an index with `text_pattern_ops` there.
- done when: the same random queries give the same rows with and without such an index, and a search for a prefix in a big table reads only a few pages.

### S6-10g `inet` in a network by an index
- status: todo
- deps: S6-10e
- note: `a << '10/8'` and `a <<= '10/8'` read every row. Postgres turns them into a range of the index and checks what it finds.
- do: the same in `pkg/expr/pin.blood`: from the network itself up to the last address in it, for `inet` and `cidr` columns, with the network known only when the query runs too.
- done when: such a query finds its rows by the index, agrees with stock in `KIND=networks`, and reads no more than what's in the network.

### S6-8f The rest of sequences and generated columns
- status: todo
- deps: S6-8
- do: `VIRTUAL` generated columns, which a column without either word is in Postgres 18 and later, `nextval` in `CHECK`, reading a sequence like a table (`SELECT last_value FROM s`, which some tools do), `ALTER SEQUENCE .. RENAME TO`, `SET SCHEMA` and `OWNER TO`, and temporary sequences once there are temporary tables.
- done when: scripts with them give the same as stock.

### S6-9c Names of objects as constants in a view
- status: todo
- deps: S6-9
- do: `'people'::regclass` and the like in a view's query, a default and a check. They're `0A000` in a view, because the name would mean another object once that's renamed. Keep the object's number, write today's name in dumps, and let the object need the view.
- done when: `KIND=views` has them, with renames, and nothing differs from stock.

### S6-8g Which number a row takes first
- status: todo
- deps: S6-8
- note: found by random scripts, 2026-12-28, and older than JSON as rows. Stock works out a row's values from left to right and an identity number where its column stands, but after a value that fails. Here the row has taken its number by then, so a failed `INSERT` leaves a gap that stock doesn't have:
  ```sql
  CREATE TABLE t (k int UNIQUE, a int GENERATED ALWAYS AS IDENTITY, b serial, w text DEFAULT 'w');
  CREATE SEQUENCE q CYCLE;
  INSERT INTO t (a, b, w) VALUES (DEFAULT, DEFAULT, DEFAULT), (DEFAULT, currval('q'), DEFAULT) RETURNING *;  -- 55000 in both
  INSERT INTO t (w) OVERRIDING SYSTEM VALUE VALUES ('v') RETURNING *;  -- stock: a = 2, b = 2; Marrow: a = 3, b = 2
  ```
- do: find stock's order for one row and for several, with defaults, identity and `serial`, and take numbers in the same one. Gaps are allowed in both, so this is no wrong answer, only a difference that random scripts keep meeting. If the right order costs speed, write it down in `docs/queries.md` and teach the comparison instead.
- done when: this script gives the same as stock, or the docs say why not, and random scripts with failing defaults show no difference.

### S6-10f `time with time zone`
- status: todo
- deps: S6-10
- note: Postgres's own manual advises against the type, so few use it. Until then it's `0A000`.
- do: the type `timetz` with its text and binary forms, casts, operators, `AT TIME ZONE`, `extract` and `date_part`, in keys, arrays and `COPY`, and `current_time`.
- done when: `scripts/types-diff.sh` and `scripts/expr-diff.sh` cover it and match stock.

### S6-10d The rest of JSON
- status: doing
- deps: S6-10b, S6-2, S6-4
- done: `json_agg`, `jsonb_agg`, `json_object_agg` and `jsonb_object_agg` collect rows. [JSON functions that give rows](docs/queries.md#functions-that-give-rows) work in `FROM` and the select list.
- done: [Write through `jsonb` subscripts](docs/json.md#changing-one-part-of-a-document) in `INSERT` and `UPDATE`. A missing path can create objects and arrays. Gaps in arrays count against the memory budget. The stored layout is unchanged.
- checked: 628 writes matched PostgreSQL 19 on values, errors and stored rows, also after restart. Four psycopg clients made 48 prepared changes to different keys of one document. A 2,000-row update followed by ordered `jsonb_agg` gave 200 groups, and rollback to a savepoint restored the original counts.
- done: [`IS [NOT] JSON`](docs/json.md#validating-an-import) for text, UTF-8 bytea, json and jsonb, with `VALUE`, `OBJECT`, `ARRAY`, `SCALAR` and `WITH` or `WITHOUT UNIQUE KEYS`. The unique check compares decoded names within each object.
- checked: 4,800 predicate results on 400 inputs, 300 generated expressions and 21 input-type cases matched PostgreSQL 19. From 10,000 mixed input rows, a filtered table, a view and a constrained import each kept 2,000 matching objects after restart. The partial index and its predicate reopened too.
- done: [`JSON_ARRAY` and `JSON_OBJECT`](docs/json.md#building-a-document) take expressions, including `FORMAT JSON`, with `NULL ON NULL` or `ABSENT ON NULL`, `RETURNING` and optional unique keys for objects. The existing array forms of `json_object` still work.
- checked: 1,720 value, type, output name and error comparisons matched PostgreSQL 19. A 2,000-row view and table retained their documents after reopening, and 60 prepared executions returned nested JSON. A duplicate key rolled back a multi-row write. The stored layout is unchanged.
- done: [`JSON_ARRAY(query)`](docs/json.md#building-an-array-from-a-query) collects a single column in query order, skipping SQL nulls and returning `[]` for no rows. Supports correlated queries, `FORMAT JSON` and `RETURNING`.
- checked: 460 queries matched PostgreSQL 19. A view and a table returned 101 documents from 5,000 rows before and after reopening. Prepared calls collected up to 16,000 rows. After three memory refusals the same prepared statement still returned smaller results. The stored layout is unchanged.
- done: [`JSON` and `JSON_SCALAR`](docs/json.md#reading-a-document-or-quoting-a-value) parse input documents and convert SQL values to JSON. `JSON` checks UTF-8 bytea and can reject duplicate keys in nested objects. `marrow guide json` includes the type and the constructor.
- checked: 1,372 queries matched PostgreSQL 19. The command line, guide and linter handled both functions. Views and tables preserved 5,000 text and UTF-8 bytea inputs after reopening. A constraint recreated from its definition still rejected duplicate keys. The stored layout is unchanged.
- left: input encoding errors for unsupported UTF-16 and UTF-32 are raised at binding, even for an empty query where PostgreSQL can return `[]`.
- done: [`JSON_ARRAYAGG` and `JSON_OBJECTAGG`](docs/json.md#building-one-document-per-group) with null policies, `FORMAT JSON`, `RETURNING`, filters and window frames. Arrays accept an internal `ORDER BY`. Objects can require unique keys. The four Postgres `json[b]_object_agg_unique[_strict]` aggregates work too.
- fixed: a full aggregate buffer could grow to append the final bracket and allocate again to trim. The collector now allocates the final size once. The 1,000-seed allocation regression, a full 64 KiB JSON buffer and a group of 4,000 omitted unique keys passed on Windows and Linux.
- checked: 1,872 queries matched PostgreSQL 19. A view and a table grouped 10,000 tasks into 100 documents, with identical results after reopening. Checked 250 sliding windows, prepared queries, duplicate-key rollback and recovery after four memory refusals. The stored layout is unchanged.
- left: add `jsonpath` with its functions and operators, the remaining SQL/JSON functions and `JSON_TABLE`. Support reading one field of a long value without reading the rest (`Finder` in `pkg/types/jsonb`) and indexing `@>` and `?`. Use `Containment.step` where a query must be cancellable.
- done when: each gives the same as stock for random documents, and reading one field of a 10 MB document reads only the pages it needs.

### S6-13f The rest about roles
- status: todo
- deps: S6-13d
- note: the views `pg_roles`, `pg_user`, `pg_shadow` and `pg_group` are there (S6-14).
- do: `GRANT` on system tables and their views, which is `0A000` now; pgbouncer is often given `pg_shadow`. `information_schema` shows a user who isn't a superuser only what they have a right to. `\du`. Postgres's own roles, such as `pg_read_all_data` and `pg_database_owner`: granting one now says that the role doesn't exist. `ALTER DATABASE .. OWNER TO`.
- done when: `\du` works for every user, and scripts with these say the same as stock.

### S6-13g TLS keys leave no copies in memory
- status: todo
- deps: S6-13e
- do: Blood wipes the keys of a connection where they are, but a move can leave the bytes at the old place on the stack. A review saw such copies in the compiled code of the TLS 1.2 server, on the way of a handshake that succeeds and in `srv12_abort`, and TLS 1.3 in the same package is written the same way. Nobody gets in through that alone: it takes a second bug that shows memory, and then the connection's data can be read. Keep the secrets of a handshake and of a session in one allocation that moves only as a pointer, so that one wipe reaches all of them, for 1.2 and 1.3. Fix it in our fork, with an issue at `anomalyco/blood`.
- done when: a test looks through the stack and the heap after handshakes that succeed, fail and are given up, and finds none of the keys. The optimised code was looked at too. Logins cost no more than before.

### S6-13b What's left of rules about rows
- status: todo
- deps: S6-9
- landed: `CREATE POLICY` and everything that goes by it (`docs/server.md`, "Rules about rows"; `pkg/catalog/ruled.blood`, `pkg/run/ruled.blood`). `pkg/marrow/rows_tests.blood` runs statements with and without hidden rows, where any difference is a leak.
- do: queries in rules, also in what a new row must hold to, with the tables' numbers as views have them; whole rows as values in rules (they need one list of shapes for the statement and its rules, and a way to write them in dumps); and rules on tables that a view reads, which `Setting.must_be_ruled` refuses until then.
- done when: with random rules, roles and queries (`KIND=rules scripts/sql-diff.sh`), each client gets exactly what a query with the rule written out by hand gives, and changes only what it may.

### S6-13c Request context: which user and which trace a query is for
- status: todo
- deps: S4-2
- note: the user's wish (2026-12-27): programs connect as one database user for all their own users, so a database can't say who a query is for. It's for logs, tracing and security (S6-13b).
- do: a user id, a trace id and any labels, which belong to one transaction and are gone after it, so that a connection from a pool never carries one user's over to the next. Set by `SET LOCAL app.user_id`, by connection parameters, and by comments as OpenTelemetry's libraries write them (sqlcommenter, W3C `traceparent`), without another trip to the server. Comments aren't part of the key of a kept plan. Shown in the slow query log, in errors in the log, in `pg_stat_activity` and with who waits for whom. Rules read it with `current_setting`. A comment counts only for logs, never for security: who can add to the SQL can add a comment. Look at a signed token that the database checks itself and that holds until the transaction ends, so that even an SQL injection can't become someone else. Limits for its size, and what's in it is cleaned before it's logged.
- then: spans for OpenTelemetry (waiting, reading, committing), if they cost nothing when nobody asks; and an audit trail of who changed which row, without triggers.
- done when: psycopg, node-postgres and an ORM with OpenTelemetry show up in the log with their users and traces, with no change to the program but its settings; a random mix of users over few connections never sees another's context; and it's measured that queries without one are as fast as before.

### S6-14j `EXPLAIN ANALYZE`
- status: todo
- deps: S6-14c
- do: run the statement and say of each step how many rows it gave, how often it ran and how long it took, with pages read and what went to the temporary file for `BUFFERS`. Also `SUMMARY`, `SETTINGS`, `MEMORY`, `WAL` and `SERIALIZE`. `docs/explain.md` has what works without.
- note: a statement that isn't explained mustn't get slower by it.
- done when: on random queries the rows of each step are those that its query gives (`scripts/explain-diff.sh` makes it), a statement that changes rows does so, and `pgbench` runs as many instructions as before.

### S6-14h Triggers
- status: todo
- deps: S6-14g
- do: the third part: `CREATE TRIGGER` before and after, for each row or statement, with `NEW`, `OLD`, `WHEN`, `UPDATE OF` and `TG_OP` and its like, `ALTER TABLE .. DISABLE TRIGGER`, and `INSTEAD OF` for views. A statement stops halfway, lets the function run and goes on from its place. `NEW` and `OLD` are whole rows, as in S6-10h.
- done when: a trigger made by `diesel_manage_updated_at` sets the column, random triggers on random changes, also with foreign keys, `ON CONFLICT` and `MERGE`, give the same as stock, and one that sets itself off without end is an error and not a crash.

### S6-14i Functions anywhere in a query
- status: todo
- deps: S6-14g
- do: the fourth part: functions of your own in any expression, in defaults, checks, indexes and rules about rows as far as Postgres allows it, and those that give rows (`RETURNS SETOF`, `RETURNS TABLE`, `RETURN NEXT`, `RETURN QUERY`).
- done when: random queries that call random functions give the same as stock, one that waits or never ends holds up nobody else, and a query without them is as fast as before.

### S6-14f `CREATE DATABASE` and `DROP DATABASE`
- status: doing
- deps: S6-14
- decided (2026-12-30) one file and WAL per database, with an explicit server root. Keep standalone mode. See [the design](plan.md#several-databases-in-one-directory).
- built: `marrow --root DIR NAME` and `marrow.open_in` open independent stores. Focused tests cover two databases with the same table, rollback, reopening, file names and orphaned logs.
- Development layout (2026-12-31). Both checksummed headers now bind a root database ID to the filename at offset 1200. No permanent `.db-id` file. Standalone headers use a zero length. Restore binds a portable backup to its destination. Use fresh roots and review the format number only at release.
- Named databases normally leave just the data file and WAL after close. Spare history moves into the data file after the last checkpoint. Focused tests cover a full disk before and after close, a failed reserve write or flush, rollback and power loss. Recovery and low space can leave history files beside the pair.
- Creation and backup hold the temporary file lock while handling the WAL and cleanup. A named create retry can finish a complete, verified staging file and empty WAL. Tests cover a competing creator, mismatched files, failed flushes and a second power cut. Incomplete pairs stay untouched.
- `has_database_privilege` checks the selected database OID before granting privileges, including for superusers. Tests use independent grants in two databases.
- A named database rejects a WAL with a valid region header from another database before recovery writes. The same check applies when opening the full path. A torn header can still be recovered from the other copy.
- Named history, redo and temporary files include the database ID. Opening and restoring reject stale names and links before cleanup. Interrupted restores verify both WAL and history. Development roots with the previous temporary filenames require fresh files. No format bump.
- Automatic disk reserves can share growth limits across a fixed number of open databases. Each keeps its minimum for writes, deletes and rollback.
- The maintenance catalog now has a row per child name at key prefix 18. It stores the 64-bit file ID, owner and building, ready or dropping state in the ordinary catalog tree and WAL. DROP ROLE waits for changes to finish and cannot remove the owner during cleanup. Focused tests cover power loss after each state change, name reuse and concurrent owner removal. No format bump.
- Development layout (2027-01-01). Each maintenance catalog row at prefix 18 now has a fifth field for the child's SQL OID. Creation assigns it once. A retry uses the existing OID and a new database under a reused name gets a new OID. File checks still use all 64 bits of the file ID. Use a fresh development root. No format bump.
- `pkg/session/databases.blood` opens `postgres` and a bounded set of other databases on demand. Each selection looks up the name in the maintenance catalog and checks the file ID before recovery. A failed commit flush blocks selection of the affected child until the log is durable. Internal tests cover restart, live connections during drop, independent `CONNECT` rights, shared limits, queued work, rollback and backups.
- The internal root helper creates children under the shared limits, flushes the building record before touching files and checks the ID and stamp on explicit retry. It handles interruptions before staging, at a complete staged pair and after publication. It checkpoints the new catalog before committing ready. An incomplete or unrelated pair remains unavailable.
- The internal drop helper checks the idle pair and keeps the data file locked across the dropping commit and both removals. It makes the WAL removal durable before removing the data file and clears the catalog row last. A retry requires the same ID and owner. Tests cover failed catalog and directory flushes, name reuse, and real file locks and WAL replacement on Windows and Linux.
- An internal recovery pass processes one catalog entry per call, releases the maintenance snapshot before opening a child and reports per-name failures. A restart test includes a broken staged file, a drop, a create and a ready database with overlapping name prefixes.
- Drops now recheck history, redo and temporary files named for the locked database ID and flush their removal before deleting the WAL. Tests cover replacement, links, stale IDs and restart after a failed removal or flush. Sidecars without the pair still block cleanup.
- `marrow serve --root DIR` keeps `postgres.db` locked and reserves one child slot for startup recovery. It reports each failed child and stops on a damaged directory key. Tests cover power loss, both kinds of failure, conflicting options and the username fallback in standalone mode.
- The running server retains the directory and its memory reservation after recovery. The helper can select a committed child without taking the maintenance writer. Tests cover a recovered child's idle lock, reopening after shutdown and a local retry after refused public startup.
- The directory helper queues catalog reads at the maintenance desk and checks committed state again when woken. It holds no snapshot or connection slot while waiting. Tests cover cancellation during a shared read, creation before retry and a failed read of a missing name.
- Cached statements now match the database name, file ID and WAL epoch. A shared plan cache could read the wrong column in another child. Tests cover different column orders and reopening the same file after column renames.
- Catalog readers and cached table definitions now check the file ID and WAL epoch. Tests cover opposite `LOGIN` settings at identical snapshots, matching table numbers and stamps in different files, and system table collations.
- Each open database counts server connections by login role. Admission checks the file ID and WAL epoch and returns the role slot if listing the session fails. Tests cover equal role numbers in postgres and a child, reopening and low memory.
- Root logins check the database name, file ID and WAL epoch before looking up roles, resuming a catalog read or admitting the connection. Tests cover a mismatched name, another store, reopening and cleanup of a pending login on its original desk.
- Directory lookups keep the requested name and the maintenance file ID and WAL epoch across waits. Tests cover two roots with the same connection number, reopening and late wakes after cancellation or successful selection.
- `DROP ROLE` checks all requested owners in one maintenance catalog scan, yielding every 256 entries and keeping at most 100 database names. A 257-entry test covers resumption, role order, omitted counts and dropping a role with no databases.
- Shared workers now match the file ID and WAL epoch before reusing old rows, nearby history or a paused lookup. Tests reproduce a wrong row at the same history address in two epochs and a skipped leaf in another database with the same snapshot.
- Statements, cancellations and rollback steps now check the session's selected database. Tests reproduce a shop query returning a row from postgres and a pending login accepting cancellation on the wrong desk.
- Disconnects check the session's database before releasing its login slot, locks, listeners or activity row. Tests cover matching role and roster numbers in two databases, a stale disconnect after reopening and slot reuse before rollback finishes.
- A shared worker now checks the file ID and WAL epoch before reusing or retiring a history writer. Tests cover identical block addresses, the delete reserve in a smaller store and recovery after a power cut with an unfinished update.
- The server and library check the session's database before taking notifications from its queue. A test reuses a session number in postgres and a child, reopens the child and checks that a stale read leaves both messages in order.
- Idle updates to `pg_stat_activity` check the database name, file ID and WAL epoch before changing a roster slot or consuming pending settings. A test reuses the slot across databases and a reopen, preserving a row wait and an `application_name` change.
- When a server chair changes database or WAL epoch, it drops cached foreign keys and plans and returns the memory to the original store. A test uses matching constraint numbers with opposite primary key orders and checks both stores' memory budgets.
- Reopening a named database with `--reserve 0` now releases the spare history space left in the data file at close. A test checks the file length and the committed row after a failed truncate and a power cut just after truncation.
- With shared automatic reserves, a closed database keeps at most its delete reserve and one ordinary history block. A test compares file sizes with single-store mode and checks that a delete committed after reopening on a full disk survives power loss.
- If the disk fills while moving spare history into a named database at close, Marrow returns the partial extension and keeps the history files. A test covers immediate space reuse and power loss with or without a failed truncate.
- After the final checkpoint, Marrow trims the WAL before moving spare history into the data file. A full-disk test covers reuse of that space, a failed WAL truncate and power loss immediately after truncation.
- Fixed a history filename that could make recovery write two unreadable headers. File numbers must leave room for their successor in the checkpoint. Tests cover refusal before writes, WAL and backup records, and reading the last committed row after exhaustion and power loss.
- Transaction numbers now leave room for the next number in both checkpoint headers. Exhaustion returns `54000`. Tests cover WAL and checkpoint list validation and reading the last committed value in a named database after two power cuts.
- Fixed WAL epoch wraparound that hid flushed rows after a power cut. At the last opening count, reopening and physical backups fail with `54000`. Tests cover recovery from the WAL and checkpoint, refusal before writes and a named restore that leaves the backup intact.
- Named recovery uses one locked root listing for history and redo. Restore uses one listing at inspection and another before unpacking. Crash tests count the scans and check cleanup and recovered rows. Each `Fs.list` still reads the whole directory.
- Closing a database frees its unused temporary file before the final checkpoint so a named database can reuse the space for history. Tests cover outstanding calls, a full disk, failed removal and power loss.
- When all child slots are busy, the directory helper refuses opens, creates and creation retries with `53300` before listing the root. A test counts listings and checks that a failed file inspection leaves the idle child open.
- Fresh child creation lists the root twice, down from three times. It checks for conflicts before committing the building row and again before creating files. Only retries can resume an existing pair. Tests count listings on success and failed commit and check name conflicts and reopening after power loss.
- Fixed an overflow after flushing the first header copy. Opens and checkpoints require two write numbers up front (`54000`). Tests cover refusal before writes, restoring committed rows from a backup after the last pair and rejecting a backup whose write counter was not reset.
- A replaced `postgres.db-wal` could leave a child deleted without its drop recorded in the visible WAL. The directory helper now checks both maintenance file identities before opening or changing child files. A test replaces each with an identical copy and checks refusal without writes, interrupted cleanup and recovery after power loss.
- Fixed a final checkpoint that could trim the WAL after a named database file was replaced, leaving the visible pair unable to reopen. Tests cover replacement of either file, a failed identity check after both headers were flushed, and recovery of committed rows after power loss.
- Fixed lost commits after replacement of a named database's WAL. Group commits check both file identities before writing and after flushing, before readers see the changes. Power-cut tests cover replacement of either file and a failed check after a successful flush.
- The directory helper rechecks the maintenance and child files before reusing an open store or closing it for a drop. Tests replace data files and WALs with identical copies and check connection counts, refusal without writes or directory scans, and recovery of a committed row after power loss.
- Fixed a named database overwriting or removing another file at its temporary path after open. Tests cover a name taken before the first write, links, an identical replacement, trimming, close and retry after a failed identity check.
- The directory checks both files before evicting an idle child. Tests cover identical replacements, refusing opens and creates without a root scan, choosing another idle slot after a failed check and recovering a committed row after power loss.
- With `--reserve 0`, named databases now create history files exclusively on first spill and check their identity on retry, flush and cleanup. Tests reproduce deletion of an unrelated file without a spill, overwrites, replacement after running out of space and power loss after retrying a failed directory flush.
- Named databases now create history reserves exclusively and check file IDs before growing, spilling, flushing, trimming or removing them. Spare reuse checks both names. Tests cover occupied paths, links, identical replacements, a full disk and undo after a failed directory flush, retry and power loss.
- Named recovery creates redo files exclusively and checks file IDs before reading, writing or removing them. Tests cover occupied paths, links, identical replacements, a full disk, failed cleanup and undo after power loss during replay.
- Fixed replay overwriting a history file that appeared after the root scan. Named recovery checks the scanned file IDs before reading, writing or recycling history. Tests cover replacement, links, removal, truncation and undo after power loss during a history write.
- Named restore creates the temporary WAL exclusively and checks file IDs before reuse, rename and header writes. Tests cover occupied paths, identical replacements and a failed WAL flush followed by retry and power loss.
- Fixed named restore overwriting history files that appeared after the root scan. It creates new files exclusively and checks IDs and lengths on reopen and before writing the headers. Tests cover identical replacements, truncation and a failed history flush followed by retry and power loss.
- Fixed named restore publishing headers after the WAL was shortened in place. Tests truncate the backup, staged WAL and final WAL and check that the backup survives power loss after a rejected WAL.
- Fixed named recovery deleting temporary files that appeared or changed after the root scan. A power-cut test checks committed rows, late arrivals, identical replacements, extra hard links, file growth and failed identity checks or removals.
- Named recovery rechecks the exact data and WAL lengths before writing. A creation retry also checks the WAL length before publishing. Tests cover one-byte changes, a resized but valid empty WAL and committed rows after power loss.
- Named drops stop if the data file or WAL changes length after inspection. Tests cover one-byte changes in either direction before sidecar cleanup and a retry after a power cut between WAL and data file removal.
- Named databases now stop writes if the open WAL shrinks below its known length. This prevents a commit or reserve extension from hiding a missing batch. Power-cut tests cover a lost insert before commit and one-byte truncation after growth with and without reserves.
- Blood 0.0.30 deliberately makes unpinned linear handles portable but not shareable (`compiler/own/types_tests.blood`). A child `House` is linear. Handing it to the loops through `Shared.new<House>` would require `Shareable`.
- The December EF Core comparison matched PostgreSQL on 44 of 45 steps. On January 1, with a root server and a fresh database, the remaining `EnsureDeletedAsync()` step returned true and `EnsureCreatedAsync()` returned true then false. A full comparison awaits release testing.
- In root mode, `pg_database` on `postgres` lists the local database and ready children from a single snapshot. It reports the recorded owner and OID. Child grants stay local and `datallowconn` is true for ready children. Standalone files still show only their own row.
- A simulated listener and a live Windows listener with `psql` 17.2 listed ready children, including a creation finished during startup. Serving the same file directly showed only its own row. Focused tests cover name reuse, owner lookup, privileges, a power cut and a scan that pauses after 256 pending entries while another transaction changes the directory.
- Root connections select a registered database before login. One directory helper opens and retires children and runs their disk work off the event loops. Clients can share a child while postgres stays open. If all child slots are in use, a different child gets 53300. With psql 17.2 on Windows, mixed clients read different values from identically named tables before and after restart. Disconnect rolled back an update. A busy child stayed open and an idle child could be replaced and reopened.
- `CREATE DATABASE`, `DROP DATABASE` and `DROP DATABASE IF EXISTS` are available on `postgres` with `marrow serve --root`. The writer checks the effective role and runs the same durable changes used in recovery. The parser refuses unsupported options. No change to the on-disk layout.
- With 96 MB or more, the listener reserves two child slots so migrations can open an app and a shadow database at once. Small positive temporary or reserve budgets retain one child slot.
- On Windows, psql 17.2 checked independent tables, ownership after SET ROLE, busy drops with and without FORCE, name reuse and two restarts. Prisma applied three migrations with a configured shadow database and again with automatic creation and removal. A forced drop retries once on disconnect or the next tick, still refusing active users.
- App connections can issue database commands as the implicit owner if neither the app nor `postgres` has stored roles. Otherwise use `postgres`. Rails created a database with explicit UTF-8 encoding, wrote and read a row and dropped it. Django migrated, used and removed a test database while keeping the app database.
- A child reports its directory OID in `pg_database`, `pg_stat_activity`, settings, privilege checks and `pg_database_size`. Local grants keep their original keys. No on-disk change.
- A root connection sees ready names in `pg_database` even while connected to an app. The directory writer shares the names, OIDs and owner numbers after flush. The maintenance memory budget covers the list and old entries needed by child snapshots. Checks cover repeatable read, reuse of a dropped name, failed flush and restart. No on-disk change.
- With psql 17.2 and psycopg 3, a child listed the same databases through ten create and drop cycles, eviction and restart. An open cursor kept its original list while the next execution of a prepared statement saw the new names. A user with local grants saw the directory and only the local privileges.
- Filesystem scan limits and accounting for disk space held by idle stores are still pending.
- done when: cross-database isolation and recovery tests pass, and Prisma, EF Core, Django and Rails can create and remove test databases on one server.

### S6-14k `pg_cancel_backend` and `pg_terminate_backend`
- status: doing
- deps: S6-14e
- do: stop another session's query, or the session, by its number in `pg_stat_activity`. Superusers may stop anyone. Other roles need the privileges of the target's login role.
- 2027-01-02. [`pg_cancel_backend`](docs/activity.md#cancel-a-running-query) checks the effective role, marks only the current statement and wakes the connection through the server or library bell. A reused roster slot cannot receive its predecessor's cancellation. No change to the on-disk layout.
- Verified on the pinned Blood 0.0.30 compiler. Four roster tests, two library cancellation tests and one simulated server test passed. They cover missing and idle PIDs, self-cancellation, grant and revoke, SET ROLE, a sleeping thread, a paused fetch, advisory lock waits and rollback of partial COPY input. The focused Linux activity comparison against PostgreSQL 19 canceled 24 waiting clients in one query on each server. All received `57014`, rolled back and kept the same PID.
- [`pg_terminate_backend(pid, timeout)`](docs/activity.md#end-a-server-connection) uses the same role checks on the server. A positive timeout waits for rollback, lock release and departure. After a timeout the caller gets false and a warning, and the disconnect request stays in effect. An omitted or zero timeout returns as soon as the request is sent. No on-disk change.
- On pinned Blood 0.0.30, the roster test passed for multiple waiters, withdrawal, memory accounting and PID reuse. Both simulated server tests passed. They cover role checks, a client that has never run a query, self-termination, rollback and lock release, sleep and advisory lock waits. With a commit flush held back, cancellation returned true and a 10 ms termination wait expired. The commit finished, the next statement in the same message never ran and the client received `57P01`.
- `marrow guide pg_cancel_backend` and `marrow guide pg_terminate_backend` show signatures, permissions and prepared examples. All three offline guide tests passed. PostgreSQL 19 checked separately for permission errors, invalid arguments, termination by an authorized role and self-termination.
- The focused Linux activity comparison passed against PostgreSQL 19. On each server the observer disconnected 24 idle transactions in a single query. All 24 calls with a positive timeout returned true, all 24 PIDs disappeared from `pg_stat_activity` and the observer immediately acquired the exclusive lock.
- left: the embedded library still reports `0A000` for termination. An idle or paused connection owns its transaction between API calls. Make it possible to roll that work back and release locks without waiting for the application to call again. Cover active queries, sleeps, lock waits and commits too. Marrow does not have the predefined role `pg_signal_backend`.
- why: whoever sees a query that hangs, or a forgotten transaction that holds a lock, wants to end it. Test runners do it to all others before they drop a database.
- done when: both do in the server and in the library what they do in stock, for a session that's idle, runs, waits for a lock, sleeps or commits, and nobody can stop whom they mayn't.

### S6-14b `ltree`: paths in a tree
- status: todo
- deps: S6-4, S4-3g
- note: the user's wish (2026-12-27); they wrote "ptree", read as `ltree`.
- do: `ltree`, `lquery` and `ltxtquery` as in Postgres's own extension, with their operators and functions, and `create extension ltree` accepted. A plain index finds all below a path by its start; decide whether `lquery` needs one of its own.
- done when: random paths and queries give the same as stock with the extension.

### S6-15 Search by words, with BM25
- status: todo
- deps: S6-4, S6-10
- note: the user's idea (2026-12-27); what it covers is in `plan.md`.
- do: first a short design in `docs/search.md`: how the index is written (names from extensions people know, such as `using bm25`), its layout on our pages, how totals that BM25 needs stay right with many transactions and old snapshots, and how updates stay cheap. Then tokenizers (Unicode words, stems for the common languages, n-grams, Chinese and Japanese), several columns with weights, phrases, prefixes, typing mistakes, the best N without scoring everything, and highlighting.
- done when: rankings equal a simple model that scores every row, on several threads and through crashes; a search in a transaction finds exactly the rows its snapshot shows; and every reader of bytes has a fuzz test.

### S6-16 Search by meaning, with vectors
- status: todo
- deps: S6-4, S4-3g
- do: `vector(n)`, half precision and sparse vectors with `pgvector`'s text and binary forms, operators and functions. Exact search first, then an index for the nearest ones that takes changes and rollbacks, with `WHERE` conditions that don't lose results. Look at the choices (HNSW, IVF, graphs on disk) for a database much bigger than memory, and write the decision down.
- done when: `pgvector`'s clients for Python and Node work unchanged, exact search equals `pgvector`'s, and the share of true nearest ones that the index finds is measured and tested.

### S6-17 Both searches in one query
- status: todo
- deps: S6-15, S6-16
- do: merge the rankings (reciprocal rank fusion and weights), a function that cuts long texts into pieces by tokens, and a whole example program.
- done when: the example searches real documents by words, by meaning and by both.

### S6-18 Postgres's own text search
- status: todo
- deps: S6-15
- do: `tsvector`, `tsquery`, `to_tsvector`, `ts_rank`, `@@`, configurations and `GIN` indexes for them, on S6-15's parts.
- done when: random texts and queries give the same as stock.

### S6-21 Tables made for time series
- status: todo
- deps: S6-2, S6-4, S6-10
- note: the user's idea (2026-12-27): choices at `CREATE TABLE` that make a table better at one job than Postgres is.
- do: first look at how others do it (TimescaleDB, ClickHouse, DuckDB, InfluxDB, SQLite's own tricks) and write the design down: the options in `WITH (..)`, blocks of rows by time, when a block is turned into columns and compressed, late and changed rows, isolation, recovery, backups, and what it costs. Then build it: appending in blocks, a smallest and largest value for each block so that a query skips most of them, compression made for times, numbers and repeated text, and `time_bucket`. Split it once the design is there.
- done when: the storage tests with crashes, random changes and model checks run on such tables too, every query gives the same rows as on an ordinary table, and both are measured side by side: rows written each second, size on disk, and a day's average over a year of data.

### S6-22 Rollups that keep themselves up to date
- status: todo
- deps: S6-21, S6-9
- note: also useful for ordinary tables: counts and sums are slow in Postgres because it reads every row.
- do: a summary by hour or day that's changed in the same transaction as the rows, so it's never stale or wrong after a rollback. Choose how it's written, starting from `CREATE MATERIALIZED VIEW .. WITH (..)`. Many writers that change one group mustn't wait for each other until commit. Late rows, changed and deleted rows, and keeping rows for 90 days but their summary for ever.
- done when: with random changes, rollbacks, crashes and many writers, the summary always equals the query it stands for.

### S6-18b Databases in memory
- status: todo
- deps: S4-1f
- note: the user's idea (2026-12-27), see `plan.md`. `std.sys.MemFs` won't do as it is: each close goes through every handle that was ever opened.
- do: a layer for `std.sys.Fs` that keeps files as blocks in memory and counts them in the budget. `:memory:` for the library, the shell and `marrow serve`; each `open` gets its own. The docs explain how a Blood program puts in storage of its own.
- done when: the library's and server's tests also run on it, a full one gives `53100` or `53200` and goes on, and closing it gives all of its memory back.

### S6-23 `mlib`: Marrow inside programs in other languages
- status: todo
- deps: S0-D, S6-18b, S4-3c
- note: the user's idea (2026-12-27), "a mlib like pglib to do the same thing". Today only Blood programs can use Marrow without a server. PGlite does this for Postgres in JavaScript, and bloodgres aims at it too.
- do: a small C interface (open, close, query with values, prepare, step, cancel, the last error with its SQLSTATE) in a package of its own, built with `blood build --emit cdylib` and `staticlib` and a generated header. A second entry takes and gives Postgres's wire messages, as PGlite does, so that existing drivers and ORMs run on it without a socket. Then packages: npm (Node first, the browser with the WebAssembly work under "Later") and Python. Ours has what PGlite doesn't: many connections at once, and no Postgres inside.
- rule: `@export` counts as FFI. The engine's packages stay without it; only this one has it, and no `std.Unsafe` where Blood lets us do without. A mistake inside must come back as an error, not end the caller's process: Blood's libraries return zero after a trap, so test that with a program that makes one happen.
- done when: the same tests as the Blood library's pass from C, Node and Python on all three systems, memory is given back on close (address sanitizer), and wrong use (null, a closed handle, two threads) gets an error.

### S6-19 `marrow lint`
- status: doing
- deps: S6-14, S6-18b
- note: the user's wish (2026-12-27); what these tools are is in `plan.md`.
- done: [`marrow lint`](docs/lint.md) checks SQL files and standard input without executing anything. It reports syntax and unsupported statements, unfiltered updates and deletes, comparisons with NULL and row limits without ORDER BY. Leading line comments can silence one named warning for a statement. `--strict` and `--json` work together.
- done: `marrow lint --db FILE` and `Db.lint` check queries and row changes against the current schema using the same name and type checking as a prepared statement. The SQL is never executed. Schema changes in the input don't affect later statements. In 300 prepared statements, all SQLSTATEs and reported character positions matched PostgreSQL 19. A separate run recovered after all 500 errors in a 1,001-statement script.
- done: [`not-in-null`](docs/lint.md#why-a-null-changes-not-in) points at a literal SQL null in a `NOT IN` list, one-column `VALUES` or a constant `SELECT`, including casts. PostgreSQL 19 confirmed the behavior of all seven examples.
- left: check migrations on an empty in-memory database. Add rules for nullable columns in `NOT IN` queries, joins without conditions, casts that prevent index use, unindexed foreign keys, timestamps that need time zones and changes that lock out others. Each rule needs a name, examples and a way to silence it. `--fix` only where the meaning stays the same.
- done when: each rule has tests for what it finds and what it must leave alone, `--fix` never changes an answer in random tests, and it exits 1 only for what's surely wrong unless asked to be strict.

### S6-20 `marrow docs` and `marrow guide`
- status: doing
- deps: S6-14
- done: [`marrow docs FILE`](docs/library.md#documenting-a-database) and `Connection.docs` write tables, views, types, keys, references and comments as Markdown or JSON from one catalog query. No row samples are included.
- done: [`marrow guide`](docs/library.md#offline-sql-help) and `marrow.guide` give offline help in text or JSON. Type names, aliases, arrays and capabilities come from the binder and type table. All 22 SQL topics have examples run as tests in empty databases, including the SQL/JSON constructors and aggregates. The first line of `marrow schema` points to the type guide.
- done: `marrow guide functions` and `marrow guide function NAME` check signatures from the binder's own function table using typed calls, including aggregates, windows and set returns.
- done: `psql` shows column comments in `\d+` and table comments in `\dt+`, including after reopening a database. `pg_relation_is_publishable` reports which kinds of relations qualify. Marrow has no logical replication. `regclass` resolves named composite types in search path order.
- checked: `psql` 17 displayed the primary key, referencing foreign key and comments. All 45 queries from `psql` 19 for two tables, a view, a composite type, an index and a sequence worked before and after reopening. With partitioned tables unsupported, `pg_partition_ancestors` has no rows and `pg_partition_root` returns NULL.
- left: check coverage for functions that need a specific type or call context. Add further statements and notes on what Marrow refuses or does differently from PostgreSQL.
- done when: every example in the guide is run as a test, and every function and type the binder knows is in it.

### S6-9d Check options of views whose condition has a query
- status: todo
- deps: S6-9b
- do: `WITH CHECK OPTION`, and `ON CONFLICT DO UPDATE`, on a view whose `WHERE` has a query. They're `0A000`.
- done when: `KIND=through scripts/sql-diff.sh` has them and agrees with stock.

## Step 5: connections, speed and go/no-go

### S5-1 Race stock Postgres **DECISION**
- status: todo
- deps: S3-6, S4-4, S4-5, S4-6, S2-9, step 6
- found (2026-12-28, a rough sample on a busy machine, `docs/speed.md`): stock is 2 to 5 times faster at nearly everything. Look first at a small join by key (0.7 ms) and at a lookup over the network (0.1 ms, where the library needs 2 us): both are what every app does most.
- found (2026-12-30, 0.2.0 on a quiet machine, `docs/speed.md`): big joins (10 times slower) and `GROUP BY` (9 times) are furthest behind. Lookups gain only 4 times from 1 to 16 clients where Postgres gains 10, and we hold 535 MB where Postgres holds 110.
- do: run every ACID and low-resource test, then `pgbench` lookups and writes at 1, 8 and 32 clients with full durability on, against stock Postgres 19.
- done when: the results are in `docs/speed.md`, and the choice to carry on or tune more is in `plan.md`.

## Later
- **S7 Moving in:** `marrow import postgres://...`.
- **Linux on ARM:** build and test in an ARM container (the Mac has Docker), before any claim that it works there. Then a 64-bit Raspberry Pi: a Pi 5 should run the normal build, a Pi 3 or 4 needs `BLOOD_CPU=generic`, and SD cards are a hard test of flushing. 32-bit boards are out, because Blood doesn't support them.
- **Connection race:** before claiming more than "far more than stock Postgres", hold idle connections in 1 GB on other SQL databases and on Postgres behind PgBouncer, measured the same way.
- **S8 Testers:** downloads, a "what works" page, a one-command bug report and long comparison runs.
- **In a browser** (the user's idea, `plan.md`): first try a WebAssembly build of the library with files in memory (S6-18b), to see what doesn't build and how big it is. Then storage in OPFS and IndexedDB, in a package of its own because it needs JavaScript calls.
- **Temporary files on a slow disk:** measure reading ahead and block sizes (S3-4d reads and writes one block at a time).
- **Ideas:** time travel, backups of only what changed, page compression and grouped writes, automatic restart, and one crash per query once [Blood issue 3113](https://github.com/anomalyco/blood/issues/3113) lands.

## Done

One line each. What was done, measured and decided stands in full in this file as it was at commit 7d78f54c (`git show 7d78f54c:BACKLOG.md`), and how things work is in `docs/`.

**Setup, releases and Blood**
- S0-D Release 0.0.1
- S0-I Release 0.2.0
- S0-K Say how fast we are
- S0-E `marrow dump` and `marrow load`
- S0-F The site at marrowdb.com
- S0-1 Project skeleton
- S0-C Build with our own fixes to Blood
- S0-G Blood refuses a step that calls back into `Work.step`
- S0-N Put the next stage back as it was first written
- S0-O Follow Blood's `dev`

**Speed ceiling**
- S1-1 Time a bare Blood server against stock Postgres
- S1-2 One thread or many? **DECISION**

**Storage**
- S2-1 Storage design
- S2-2 Model-check the design
- S2-3 A file system that fails on purpose
- S2-4 File and pages
- S2-5a Inside a tree page
- S2-5b B+tree
- S2-6a Log every change and replay it
- S2-6b Undo what didn't commit
- S2-7 Transactions and history
- S2-8 Memory budget
- S2-8b Disk reserve
- S2-8d Replay looked for old versions that were gone
- S2-9 Backup
- S2-10 Row locks without a change
- S2-10c `FOR UPDATE` that reaches into queries in `FROM`
- S2-10d `LOCK TABLE`
- S2-10b Tables: lining up without a deadlock
- S2-8c Small databases that start small, and a warning before the disk is full
- S2-8f Pages that stay nearly empty
- S2-8g Test-only page map and slot checks after writes, at checkpoints and on open. `scripts/slot_check.py` selects all 149 seeded cases across four packages. Focused runs passed with seeds 9, 37 and 101. Seed 101 caught all three map write guards removed together.
- S2-8j `Store.trace` that knows the transaction's own changes
- S2-8l An update sees that a unique key is held before it changes the row
- S2-8n Repeatable read checks definition locks before writing. Unchanged tables and changes undone at savepoints no longer force retries. A new schema outside the snapshot gives `40001`. The 4,096-entry list reserves 256 KiB and retains the latest position on overflow even if commits report out of order.

**First SQL**
- S3-1a Values
- S3-1b Row format
- S3-2 SQL parser
- S3-3 Catalog and table changes
- S3-4a Expressions
- S3-4 Run queries
- S3-4d Rows that don't fit in memory
- S3-4e `RETURNING`
- S3-5 Library and shell
- S3-6 Fast lookups
- S3-4f Half-read queries that must be held
- S3-6c Several keys at once

**Server**
- S4-1h A rollback that can't go on
- S4-1i Rollbacks that can't go on, with real threads
- S4-0 Event loops
- S4-0b Helper threads
- S4-1 Simple queries
- S4-1f Memory of computed values
- S4-1g Rows whose primary key changes while someone waits for them
- S4-3e `COPY` in the library
- S4-1c `SET`, `SHOW` and `RESET`
- S4-1d Time limits
- S4-1e Gaps in tables and the server
- S4-2 Prepared queries and binary values
- S4-2c Drivers of other languages
- S4-2g The quick look: which libraries can start at all
- S4-2b `PREPARE`, `DECLARE` and `DISCARD`
- S4-3a `char(n)`
- S4-3b `COPY`
- S4-3f The types of system tables
- S4-3h Ordinary functions
- S4-3i Regular expressions
- S4-3j Formatting numbers and dates
- S4-3g Arrays
- S4-3c The first system tables
- S4-3c1 Definitions as text, as tools read them
- S4-3d `ALTER TABLE .. ADD PRIMARY KEY`
- S4-3c2 `pg_get_constraintdef` and `pg_get_indexdef` in SQL

**Wider SQL**
- S6-14e [Session activity](docs/activity.md) with `pg_stat_activity`, `pg_stat_ssl` and `pg_stat_gssapi`. PostgreSQL 19 matched for 24 clients across five states, 59 Laravel steps and 32 pgAdmin queries. The library concurrency and server visibility tests passed. `marrow guide pg_stat_activity` and `marrow guide marrow_health` show runnable queries.
- S6-14d [Anonymous PL/pgSQL blocks](docs/plpgsql.md) with savepoints, dynamic SQL and cancellation. The PostgreSQL 19 comparison passed on 721 statements in 35 scripts, including random cases. EF Core migrations and two runs of the idempotent script match.
- S6-14g [Stored functions and procedures](docs/plpgsql.md) in SQL and PL/pgSQL with standalone calls, overloads, `EXECUTE` rights, `pg_proc`, dump/restore and routine signatures in `marrow schema` and `marrow docs`. PostgreSQL 19 matched on 5,020 routine statements and 37 statements exercising grants and invoker rights. A fresh Diesel 2.4.1 project applied its initial migration. Text, JSON and Markdown descriptions of 512 overloaded functions matched after dump and restore. Development catalog key 19 holds each routine by object number. Key 20 maps schema, name and input type numbers to that object. Use fresh databases and review format 8 at release time. Trigger definitions can be stored. S6-14h covers firing them.
- S6-10a Time zones by name
- S6-8c Text in the order of a language
- S6-1 Joins
- S6-2 Grouping
- S6-3 Subqueries and set operations
- S6-3c `WITH`
- S6-3d Queries in statements that change rows
- S6-3e Fast subqueries
- S6-3b Functions that give rows
- S6-3g JSON as rows of a table
- S6-3h Whole rows as values
- S6-3n A query mustn't fail because there was more memory
- S6-3o Views that a statement names more than once
- S6-3i Long values that a join hands on
- S6-4 Indexes that aren't unique
- S6-4b What the indexes' work left over
- S6-5 `ALTER TABLE` and `COMMENT`
- S6-5d `current_user` and its like in defaults
- S6-6 `ON CONFLICT`
- S6-6c `ON CONFLICT DO SELECT`
- S6-6d `MERGE`
- S6-6e `LISTEN` and `NOTIFY`
- S6-8e Functions that do something
- S6-10e `inet`, `cidr` and `macaddr`
- S6-7 Foreign keys
- S6-8 Sequences, `serial`, identity and generated columns
- S6-8b UUIDs
- S6-9 Views
- S6-9b Changing rows through a view
- S6-10 Dates, times, intervals and bytes
- S6-10c Enums and domains
- S6-10b `json` and `jsonb`
- S6-11 Window functions
- S6-11b `IGNORE NULLS` for the five offset and value functions, and queues for moving `min` and `max`. A missing candidate still requires a scan when the queue fills or a value weighs more than 512 bytes. See [window functions](docs/queries.md#window-functions). PostgreSQL 19 matched 914 null-handling statements, 922 moving aggregate statements including Swedish ordering, and 1,515 of 1,517 general window statements. Both differences use the unsupported aggregate `rank`.
- S6-12 [Serializable transactions](docs/queries.md#serializable-transactions). Writers validate against all previous commits in this database, including unflushed ones. Retry on `40001`. Tested write skew, recovery and random four-thread histories. No on-disk change.
- S6-13 Users and passwords
- S6-13d Owners, `GRANT` and `REVOKE`
- S6-14 System tables for ORMs and `\d`, `EXPLAIN`
- S6-20b `marrow schema`, for people and for AI
