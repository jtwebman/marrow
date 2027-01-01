# Checking SQL before you run it

`marrow lint` reads SQL from files or standard input. It never executes the statements, opens a database, or edits the input. You can check a migration before you have a database to run it on.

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

A comment cannot hide a syntax error or a statement Marrow doesn't support. The linter continues at the next statement boundary when the lexer can find one. An unclosed quote or comment can hide the remaining boundaries.

## Using it in CI

| Exit status | Meaning |
|---|---|
| 0 | All input parsed. Warnings are allowed unless you pass `--strict`. |
| 1 | A statement failed to parse, used unsupported SQL, or triggered a warning under `--strict`. |
| 2 | A command option or input was invalid, unreadable, or missing. |

`--json` writes one array to standard output across all files. A clean run produces `[]`. Each finding includes `file`, `line`, `column`, `severity`, `rule`, `sqlstate`, `message` and `hint`. The SQLSTATE is null for warnings and file errors. `--strict` changes the exit status and preserves each warning's severity.

Use UTF-8 SQL files. Pass `--` before a filename starting with a dash. Use `-` once to include standard input. Shell commands and inline `COPY` data aren't SQL statements. The checks do not resolve table names, column types or permissions, and cannot tell whether a `WHERE` clause actually selects every row.
