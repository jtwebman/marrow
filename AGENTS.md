# Marrow: agent guide

Marrow is a new database written in **Blood** (anomalyco/blood). It runs like SQLite (one file, nothing to set up, usable as a library) and speaks the Postgres protocol, SQL and types, so existing Postgres drivers work. It isn't a port of anything.

- `plan.md`: goals and decisions. Don't change a decision the user made without asking them.
- `BACKLOG.md`: the source of truth for what's done, in progress and next.

**Do the hard, right thing. Reject workarounds, embrace the pain, and fix root causes.** Keep cold bug fixes simple. Make the code fast before reaching for caching, timeouts, limits or caps. Keep resource budgets, cancellation and durability guarantees intact.

On hot paths and at scale, push to the limits of physics. Estimate the hardware ceiling from bytes moved and bandwidth, cycles per operation, available cores or the time budget. Measure a representative baseline, profile the bottleneck and iterate toward that ceiling. Keep only measured gains. Record the workload, hardware, before and after results and any remaining gap.

Before 1.0.0, use fresh databases for incompatible development changes. Record changes to the on-disk layout in `BACKLOG.md`. Review and bump format numbers only when preparing a requested release.

Fix Blood bugs in our fork, never work around them in Marrow. Add a regression test to Blood, put the fix on a branch of the fork and make another branch with the same fix on the latest Blood release. Write up the issue with a reproducer and a link to the diff. No PRs. Check for updates hourly. Prepare upgrades separately with our fixes, dropping each patch when its regression test passes with the upstream fix. Keep the compiler pin and package revisions together.

Work on one feature at a time. Keep commits small. Read `.claude/skills/blood/SKILL.md` before writing Blood. Use the pinned compiler.

- Run `blood check` and `blood lint` on the changed sources and tests, then `blood test FILE -k NAME`. The optional `python scripts/dev.py FILE -k NAME` runs those steps together. Add a regression test for a bug and a focused crash or failed flush test for a durability change. Record any gaps.
- Continuous fuzzing runs independently in its own checkout. Check `python scripts/watch.py status` for failures. Confirmed data loss, corruption and wrong answers take priority. Never weaken durability, ignore unsupported SQL or skip a failing check.
- Reserve `scripts/check.sh`, full platform runs and complete driver comparisons for release work. Never publish a release unless the user asks. See `docs/building.md`.
