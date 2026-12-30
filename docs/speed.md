# Speed and memory, measured

Everything here ran on one PC: an i9-12900K with 4 CPUs given to Docker, Linux 6.6 (WSL2), Postgres 19.0 and Blood 0.0.25. The load generator shares those CPUs with the server.

## The most a Blood server could do (2026-12-27)

`spikes/ceiling` answers every query with the same row and does no SQL or storage work. Its lead over Postgres is all the time we have for both. Postgres runs a real lookup by key in a 1,000,000-row table held in memory. Both run `pgbench` with the same script over TCP. Numbers are thousands of queries a second, at least two runs of 4 to 6 seconds each, more at 8 clients.

| Queries | Clients | Postgres 19 | Blood, 1 thread | Blood, 2 threads | Blood, 4 threads |
|---|---|---|---|---|---|
| Simple | 1 | 15.1, 15.2 | 27.8, 27.7 | 27.8, 29.9 | 28.1, 27.6 |
| Simple | 8 | 127 to 150 | 130 to 131 | 184 to 365 | 297 to 387 |
| Simple | 32 | 122, 123 | 198, 200 | 430, 434 | 484, 460 |
| Prepared | 1 | 20.7, 20.6 | 27.9, 27.1 | 27.9, 27.4 | 27.9, 27.7 |
| Prepared | 8 | 243 to 251 | 126 to 130 | 190 to 366 | 319 to 414 |
| Prepared | 32 | 191 to 205 | 190 to 202 | 422 to 462 | 430 to 459 |

Server CPU per query at 32 clients: Postgres 27 us simple and 16 us prepared, Blood 3.3 to 5.2 us.

- **One thread isn't enough:** doing nothing at all, it only ties Postgres on prepared queries at 32 clients and loses at 8.
- **With one client there's little to win:** most of the time is the network round trip. We have about 12 us of server CPU per prepared lookup before we're slower than Postgres.
- **The 2- and 4-thread rows at 8 clients aren't steady.** They jump between a slow and a fast state, even with connections shared out evenly. We don't know why yet. The other rows repeat within 10%.

Rerun: `docker run --rm -v .../spikes/ceiling:/src:ro --entrypoint bash marrow-dev /src/bench.sh 4`

## How threads can share B+tree pages (2026-12-27)

`spikes/latch` looks up random keys in a 3-level tree of 2,097,152 keys, all in memory. Millions of lookups a second, two runs.

| How | 1 thread | 2 threads | 4 threads |
|---|---|---|---|
| One lock for the tree | 3.7, 3.6 | 2.1, 2.3 | 1.3, 1.3 |
| A lock on every page | 3.9, 3.8 | 4.8, 4.6 | 3.7, 3.6 |
| Each thread keeps copies of the upper pages and checks a version number; only the leaf is locked | 4.0, 4.1 | 8.4, 8.1 | 16.0, 15.7 |

This is read-only. Writes that split pages will make threads refetch copies, which isn't measured yet.

## Page size (2026-12-27)

`apps/treebench`: the real B+tree without a log, 1,000,000 rows of 108 bytes, one thread unless it says four. Thousands a second; two rounds, taken in turns. Other work was running on the PC, so compare the rows with each other, not with other tables. Bytes are exact.

| Page | Keys | Memory | Look up | On 4 threads | Read each | Update | Written each | File |
|---|---|---|---|---|---|---|---|---|
| 4 KB | in order | 512 MB | 1543, 1573 | 6244, 6361 | 0 | 291, 300 | 2,222 B | 119 MB |
| 8 KB | in order | 512 MB | 1851, 1779 | 7979, 7573 | 0 | 443, 341 | 2,591 B | 115 MB |
| 16 KB | in order | 512 MB | 1769, 1766 | 8363, 7704 | 0 | 504, 493 | 2,630 B | 113 MB |
| 4 KB | random | 512 MB | 1355, 1355 | 5832, 5544 | 0 | 225, 221 | 2,674 B | 169 MB |
| 8 KB | random | 512 MB | 2041, 1729 | 8394, 7972 | 0 | 341, 305 | 3,445 B | 164 MB |
| 16 KB | random | 512 MB | 2013, 2080 | 9064, 9199 | 0 | 392, 398 | 3,721 B | 163 MB |
| 4 KB | random | 32 MB | 314, 318 | | 3,551 B | 122, 122 | 4,131 B | |
| 8 KB | random | 32 MB | 272, 271 | | 6,905 B | 120, 116 | 8,006 B | |
| 16 KB | random | 32 MB | 176, 192 | | 13,626 B | 89, 84 | 15,622 B | |

- **8 KB stays the default.** In memory it's as fast as 16 KB and 20 to 40% faster than 4 KB. Past memory it's within 15% of 4 KB, where 16 KB is 30% slower and moves twice the bytes.
- **With 32 MB, reads came from the system's file cache,** so a real disk's delay isn't in these numbers. The bytes are.
- **Updates write a checkpoint every 50,000 changes,** and nothing is flushed for each one: this isn't a commit rate.

Rerun: `treebench FOLDER PAGE_SIZE MEMORY_MB ROWS`.

## Backups (2026-12-27)

`scripts/backup-bench.sh`: a backup to a file on the same disk, with its flush, against `cp` and `sync` of the same database file. Rows of 1,000 bytes put in at random, 64 MB of memory for the store, on a Docker volume (ext4). "Cached" means the whole file was in Linux's file cache. "Not cached" means it was dropped from there first; Windows may still have had some of it. They took turns, and from the second run on also at going first. MB/s is the median, with the lowest and highest.

| Database | Rounds | `cp` | Backup | Backup against `cp`, median (mean) |
|---|---|---|---|---|
| 4.1 GB, cached | 4 + 6 | 950 (392 to 1,124) | 833 (478 to 1,351) | 88% (101%) |
| 2.0 GB, cached | 20 | 876 (489 to 1,552) | 804 (653 to 1,671) | 92% (98%) |
| 4.1 GB, not cached | 4 + 6 | 455 (335 to 730) | 546 (431 to 888) | 120% (121%) |

- **Per megabyte it's about as fast as `cp`.** From disk it beats the goal of 90%. From the cache it's right at the goal, and the runs vary too much to say which side of it. Other work started on the PC during the 20 rounds.
- **It's done sooner,** because it leaves out the file's free space: 3.3 GB instead of 4.1, in 4.0 s instead of 4.3 cached, and 6.1 s instead of 9.0 not cached.
- **What we add is small.** Reading 1.3 GB and checking every page took about 0.24 s of the 1.6, or 5.5 GB/s on one thread. The rest is writing and flushing.
- **Changes slow down while it runs.** With one thread changing random rows and flushing every hundred, ten backups ran at 542 to 1,210 MB/s, and nine of the ten cut the changes to between 32 and 81% of what they were just before. In the other they went up. Both flush to the same disk. We didn't measure how much a plain `cp` would do, nor a backup that's slowed down on purpose.
- **Memory:** at most 5.5 MB more than before, and the backup had asked the budget for 5.5 MB.
- Opening the 3.3 GB backup took 0.7 s, and all 2,000,000 rows were there.

Rerun: `DOCKER_ARGS="-v /bench" scripts/linux.sh scripts/backup-bench.sh 2000000 64 6`, or `800000 64 20 warm` for the second row.

## Idle connections in 1 GB (2026-12-27)

Stock Postgres 19 with default settings, in a container with 1 GB and no swap, each connection having run one lookup: **383 connections**, about 1.7 MB each, then it ran out of memory and the whole server went down. Hosting providers usually allow far fewer. Our goal is 100,000.

Rerun: see the top of `spikes/idle/postgres.sh`.

### What our event loops need (2026-12-27)

`apps/idlebench`: the real event loops of `pkg/server` on 3 threads, with an engine that only echoes. **There's no login, SQL or session state yet**, so this is the floor, not a result for Marrow. Client and server share a machine, so the kernel's part is halved.

| Idle connections | Server, each | Kernel, each | All of them |
|---|---|---|---|
| 10,000 | 105 bytes | 3.2 KB | 31 MB |
| 100,000, three runs | 73 to 75 bytes | 2.7 to 2.8 KB | 261, 266 and 276 MB |

With 100,000 open, a client that sends 100 bytes at a time gets its answer in 37 us, or about 100 us at the 99th percentile. All 100,000 connected in 2.2 seconds. That leaves about 7.5 KB of a 1 GB machine for each connection's session, Marrow's cache and the system together.

"Kernel" is what the whole machine lost, less the two programs. What Linux counts for the container alone is 4 to 15% lower.

Rerun: `DOCKER_ARGS="--ulimit nofile=300000:300000" scripts/linux.sh bash -c 'blood pkg fetch; blood build idlebench.main -o /tmp/ib; /tmp/ib 7001 3 200000 & sleep 1; python3 scripts/idle.py 7001 100000 $!'`

### Clients that logged in (2026-12-27, one run, other work on the machine)

The real server. Each client logs in, looks up one row and then sits there. `scripts/idle-1gb.sh 100000 640` gives the server a container with 1 GB and no swap, and the clients containers of their own.

- **100,000 clients: 581 MB of the 1,024 used**, with `--memory 640`. The next client gets `53300`. All 100,000 then asked again and got the right row.
- The server itself takes about 1.15 KB for each, the kernel about 2.9 KB for the server's end (`scripts/idle.py`, which looks at the whole machine).
- With `--memory 256`, 100,000 don't fit in the budget, and clients past it get `53300`.

Not yet measured: a whole virtual machine with 1 GB, which also counts what the kernel leaves out of a container's sum, and a second run on a quiet machine.

## Queries through the library (2026-12-27)

`apps/querybench`: 100,000 rows of about 100 bytes, all in memory, parsing and planning included, no network. Thousands a second. **Other work was running,** so these are rough and will be measured again.

| Query | 1 thread | 4 threads |
|---|---|---|
| Look up by key, plans not kept | 157 | 514 |
| Look up by key | 511, 450 | 1,844, 1,855 |
| 100 rows in key order | 26.6, 25.0 | 96.7, 95.0 |
| Sum over all rows | 0.114 | 0.452 |
| Update one row, flushed to disk each time | 0.284 | 0.682 |
| Insert one row, flushed to disk each time | 0.397 | 0.601 |

A lookup by key takes 21,195 instructions, and took 85,749 when its text was parsed and planned each time (Callgrind, 10,000 lookups).

Rerun: `querybench FOLDER [SECONDS [PART [COUNT]]]`.

## Sorting (2026-12-27)

`apps/sortbench`: rows of about 110 bytes, one thread, through the library, which also reads the pages and temporary blocks itself. "Before" kept every row in memory as it was. Before and after took turns, 2 seconds each: 8 rounds for the first two rows and 5 for the others. Millions of rows a second, the median with the lowest and highest. **Other work was running,** and the disk is a Docker container's own.

| Query | Before | Now |
|---|---|---|
| 5 rows | 1.26 (1.05 to 1.28) | 1.29 (1.00 to 1.34) |
| 100 rows | 2.67 (2.52 to 2.73) | 2.63 (2.11 to 2.67) |
| First 10 of 100,000 | 4.91 (4.42 to 5.00) | 5.19 (4.93 to 5.33) |
| All 100,000, by a number | 1.10 (0.87 to 1.26) | 2.28 (2.20 to 2.36) |
| All 100,000, by a text that's always the same, then the number | 0.53 (0.51 to 0.58) | 1.60 (1.56 to 1.63) |
| 400,000 rows with a tenth of the memory they need | `53200` | 1.73 (1.62 to 1.83) |

- **The last row uses the temporary file:** about 44 MB of rows with a share of 4.5 MB. The database has 18 MB in all.
- **The file is never flushed,** so its blocks mostly came from the system's file cache. A slow disk without memory to spare would show more.

Rerun: `sortbench FOLDER [SECONDS [PART [COUNT]]]`.

## Marrow 0.2.0 beside Postgres 19 (2026-12-30)

`scripts/race-sample.sh`: a server each, over TCP, with `pgbench` and prepared statements, up to 1 GB of memory for the cache (Postgres) or for everything (Marrow), all rows in memory, full durability and the same disk. 200,000 people and 400,000 orders. Two runs with three rounds of 6 seconds each, in turns. The numbers are queries a second, the middle of the six rounds:

| Query | Clients | Postgres 19 | Marrow 0.2.0 | Postgres is faster by |
|---|---|---|---|---|
| Look up by key | 1 | 22,173 | 13,975 | 1.6 times |
| Look up by key | 16 | 226,928 | 57,091 | 4.0 times |
| 100 rows in key order | 1 | 15,580 | 9,027 | 1.7 times |
| 100 rows in key order | 16 | 107,894 | 44,429 | 2.4 times |
| One person's orders (join) | 1 | 18,629 | 11,999 | 1.6 times |
| One person's orders (join) | 16 | 154,887 | 57,491 | 2.7 times |
| Update a row, flushed | 1 | 598 | 345 | 1.7 times |
| Update a row, flushed | 16 | 5,027 | 3,019 | 1.7 times |
| `GROUP BY` over 200,000 rows | 1 | 93.2 | 10.7 | 8.7 times |
| Join of 400,000 and 200,000 rows, grouped | 1 | 20.0 | 1.9 | 10 times |
| First 10 by a number without an index | 1 | 111 | 21.4 | 5.2 times |
| `LIKE '%99%'` over 200,000 rows | 1 | 95.3 | 28.3 | 3.4 times |

- **Postgres is faster at all of them.** With single rows and short lists it's 1.6 to 4 times, and 3 to 10 times where a query reads whole tables. Little has been tuned in Marrow yet, by choice: first everything works.
- **Furthest behind:** big joins and `GROUP BY`. Postgres may also spread such a query over several CPUs, with its usual settings. Marrow runs each query on one.
- **Many clients at once** gain less than in Postgres: from 1 to 16 clients, lookups by key get 4 times faster here and 10 times there.
- **Loading the 600,000 rows** took 1.9 seconds, and 0.8 in Postgres.
- **Memory afterwards:** 535 MB, and 110 MB for all of Postgres's processes together, each allowed 1 GB. We haven't looked into why yet. This one is from a single short run after the others, and shared memory is counted once.
- **How sure this is:** nothing else of ours ran, but the PC had other programs open. The rounds of one query differ by 2 to 23%, mostly by less than 10. It's one PC and one small set of data that fits in memory, so it says nothing of other machines or bigger data.

An earlier look on 2026-12-28, on a machine that was far too busy, showed Postgres ahead by 2 to 5 times at most things.

Rerun, on a quiet machine: `DOCKER_ARGS="-v /bench" scripts/linux.sh scripts/race-sample.sh 6 3`.
