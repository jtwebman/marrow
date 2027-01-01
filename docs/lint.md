# Checking SQL before you run it

`marrow lint` reads SQL from files or standard input. It never executes the statements or edits the input. By default it checks the SQL without opening a database. You can check a migration before you have a database to run it on.

```sh
marrow lint migrations/001.sql migrations/002.sql
marrow lint --strict migration.sql
marrow lint --json - < migration.sql
```

A finding points to the file, line and column. Lines and columns start at one and count characters. A tab counts as one character. With standard input the filename is `-`.

For example, save this as `migration.sql`.

```sql
UPDATE tasks SET archived = true;
SELECT * FROM tasks WHERE owner = NULL;
```

The first warning points to `tasks` on line 1. Use a filter such as `WHERE completed_at IS NOT NULL` to narrow the change. The second points to the comparison on line 2. Use `owner IS NULL` to find unassigned tasks.

## Checking names and types

If `app.db` already contains a table `tasks(id int, done bool)`, try

```sh
marrow lint --db app.db queries.sql
```

```sql
SELECT id FROM tasks WHERE id = $1;
SELECT title FROM tasks;
UPDATE tasks SET done = true WHERE id = $1;
```

The first and last statements pass. The middle one has a `bind` error at `title` with SQLSTATE `42703`. The check uses the same name resolution and type inference as a prepared statement, including for parameters. It never asks you for parameter values.

The command opens an existing database file directly. Close other programs using the file first. A missing file gives exit status 2 and stays missing. Normal recovery can run when a file is opened.

Each statement sees the schema already in the database. For example, adding a column in the script won't make that column available to a later query. Use this mode for queries against an existing schema. Check migrations without `--db` when they depend on earlier changes in the script.

Marrow checks names and types for queries, `INSERT`, `UPDATE`, `DELETE`, `MERGE` and the query in `CREATE TABLE AS` or `SELECT INTO`. Other statements, including utility commands and `AS EXECUTE`, get the file-only checks. Linting cannot check runtime values, permissions or which rows a filter will select.

From Blood, call `db.lint(script)?` on an open database. It uses a separate connection for the check and returns the findings as a list. Call `sql.lint(script)` for the file-only checks.

## Rules

| Warning | Example | What to check |
|---|---|---|
| `update-without-where` | `UPDATE tasks SET archived = true` | Should every row change? |
| `delete-without-where` | `DELETE FROM tasks` | Should every row be removed? |
| `null-comparison` | `owner = NULL` or `NULL <> owner` | Use `IS NULL` or `IS NOT NULL` for a null test. |
| `limit-without-order` | `SELECT * FROM tasks LIMIT 10` | Add a stable `ORDER BY` if it matters which ten rows you get. |

The linter checks the parsed SQL, including nested queries and data-changing `WITH` clauses. It ignores SQL inside strings and comments. It leaves `LIMIT ALL` and `LIMIT 0` alone.

To suppress a warning, put a line comment naming its rule immediately before the statement. It applies to that statement only. Use one leading line comment per rule.

```sql
-- Clear the staging table between imports.
-- marrow-lint ignore delete-without-where
DELETE FROM staging;
```

A comment cannot hide a syntax error, a name or type error, or a statement Marrow doesn't support. The linter continues at the next statement boundary when the lexer can find one. An unclosed quote or comment can hide the remaining boundaries.

## Using it in CI

| Exit status | Meaning |
|---|---|
| 0 | All input parsed. Warnings are allowed unless you pass `--strict`. |
| 1 | A statement failed to parse or bind, used unsupported SQL, or triggered a warning under `--strict`. |
| 2 | An option or input was invalid, unreadable or missing, or Marrow couldn't open the database. |

`--json` writes one array to standard output across all files. A clean run produces `[]`. Each finding includes `file`, `line`, `column`, `severity`, `rule`, `sqlstate`, `message` and `hint`. The SQLSTATE is null for warnings and file errors. `--strict` changes the exit status and preserves each warning's severity.

Use UTF-8 SQL files. Pass `--` before a filename starting with a dash. Use `-` once to include standard input. Shell commands and inline `COPY` data aren't SQL statements.
