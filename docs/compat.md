# What works with which library

Small apps made with the libraries people use, run against stock Postgres 19 and Marrow. Each has the same blog tables (users, posts, tags, comments) and the same steps, so you can see whether your stack works.

## How it's tested

`scripts/compat.sh NAME` builds the app in `compat/NAME`, runs it against both servers and compares what it prints, step by step. The SQL that was sent, with its answers, is in `build/compat/NAME/{stock,marrow}.sql`. Everything runs in containers without a network.

To add a library, make `compat/NAME`:

- **`Dockerfile`**, built from the folder `compat`, so it starts with `COPY NAME/..`. Pin the base image by its digest and commit the lock file.
- **The container is started three times,** with one argument. `migrate` makes the tables with the library's own tool, in the steps `migrate` and `change a table` (a second migration that adds the column `users.bio` and an index on `users.name`). `app` runs the other steps. `tools`, which may do nothing, runs what else the library's tools do, such as comparing the tables with a schema.
- **It connects** with `DATABASE_URL`, or `PGHOST`, `PGPORT`, `PGUSER`, `PGPASSWORD` and `PGDATABASE`. TLS is off.
- **Before each step** write its name to the file `$STEP_FILE`. Afterwards print `step NAME: ok` and what it found, each line with two spaces in front, or `step NAME: SQLSTATE message`. Whatever else a tool says goes to stderr. A step that fails doesn't stop the others.
- **Tables:** if they aren't there after `migrate`, `compat/shared/tables.sql` makes them with what Marrow has today, or `compat/NAME/tables.sql` if the library needs other types. Then `compat/shared/rows.sql` fills them.
- **Rows made by `insert` and `insert many`** get their ids from the database. The other steps give theirs, so that one missing feature doesn't fail them all.

`compat/postgres-js/app.mjs` has every step. `scripts/compat.sh --schema NAME` runs the container with `schema` against stock and saves what the library's tools ask about the tables in `compat/NAME/schema-queries.sql`.
