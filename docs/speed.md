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

## Idle connections in 1 GB (2026-12-27)

Stock Postgres 19 with default settings, in a container with 1 GB and no swap, each connection having run one lookup: **383 connections**, about 1.7 MB each, then it ran out of memory and the whole server went down. Hosting providers usually allow far fewer. Our goal is 100,000.

Rerun: see the top of `spikes/idle/postgres.sh`.
