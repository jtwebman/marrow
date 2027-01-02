# System tables

Tools find out what tables there are by asking Postgres's own tables: `pg_class`, `pg_attribute`, `pg_index` and so on. Marrow has them too, but stores none of them. Each row is made from Marrow's own catalog when a query reads it, so they can't disagree with the tables they describe, and they show what the transaction asking would see.

## What's there

- About the database's own objects: `pg_class`, `pg_attribute`, `pg_index`, `pg_constraint`, `pg_attrdef`, `pg_sequence`, `pg_enum`, `pg_depend`, `pg_policy`, `pg_namespace`, `pg_database`, `pg_authid` and `pg_collation`.
- `pg_proc` includes this database's stored functions and procedures. `pg_get_functiondef(oid)`, `pg_get_function_arguments(oid)` and `pg_get_function_result(oid)` describe them. `pg_type` includes enums, domains and their arrays. `pg_am` and `pg_opclass` are the same in every database.
- Always empty, because Marrow has no such things yet: `pg_trigger`, `pg_inherits` and others.
- The views `pg_tables`, `pg_indexes`, `pg_sequences`, `pg_roles`, `pg_user`, `pg_views`, `pg_policies`, `pg_stat_user_tables`, `pg_settings`, `pg_stat_activity` (`docs/activity.md`) and others, and those of `information_schema` that tools ask for: `tables`, `columns`, `table_constraints`, `key_column_usage`, `referential_constraints`, `views`, `view_column_usage`, `table_privileges`, `applicable_roles` and more. As in Postgres, those of `information_schema` show each user only what they own or have some right on, and a view's definition only to its owner. `information_schema.routines` and `information_schema.triggers` remain empty. Use `pg_proc` for stored functions and procedures.
- Functions that give such rows: `pg_get_keywords()`, `pg_show_all_settings()`, `pg_available_extensions()` and `information_schema._pg_expandarray()`, which JDBC's driver uses to list a primary key.
- Any other system table or view gets `0A000`.

## How it works

- `scripts/system-tables.sh` writes `pkg/catalog/stock_tables.blood` from stock Postgres: the columns of each table, and the rows that never change.
- `catalog.SystemScan` (`pkg/catalog/system_scan.blood`) goes through the catalog one object at a time and makes its rows (`system_rows.blood`). It keeps its place, so when it has to wait for a page or an old version, it goes on from there.
- A system view is a query over the system tables, as in Postgres. We wrote ours in `pkg/catalog/system_views.sql`. `scripts/system-tables.sh views` runs each of them in stock, stops if one gives other rows than stock's own view, and writes `stock_views.blood` with stock's names and types of the columns.
- A statement that names a view gets the view's query as if it stood there in parentheses. The names in it are looked up on their own, so a table or a `WITH` query called `pg_class` doesn't change what `pg_tables` shows. Views can be made of views, up to 32 deep, and a statement can read 256 of them.
- To the rest of a query, a system table is like a query in `FROM`: a step that gives rows, which are then filtered, joined and sorted as always.
- `WHERE attrelid = 'users'::regclass` and its like read just that one table (`Table.numbered`). A join on such a number reads the system table once, and not once for each row.
- Memory is counted before it's used, also what it takes to write out a default or a condition.

## What differs from Postgres

- Nobody can change them. `INSERT`, `UPDATE` and `DELETE` get `42501`, where Postgres lets a superuser break the database, and has other codes for its views.
- `information_schema` gives its columns' plain types (`varchar`, `int4`, `name`), which is also what a client of Postgres is told, and not the domains `sql_identifier` and so on.
- Numbers of objects differ. Those of Postgres's own tables, types and functions are the same.
- Columns for things that Marrow doesn't have are 0, null or false: sizes in pages, toast tables and `relfrozenxid`. `reltuples` is -1, "not counted".
- `regproc` knows the built-in functions that types and casts are made of, such as `array_in`. Other functions, such as `now`, are `0A000` as a `regproc`.
- The type of a table's or view's rows has the same number as the table itself (`pg_class.reltype` is `pg_class.oid`), where Postgres gives it one of its own. It has no array type: its `typarray` is 0, and an array of a table's rows is a `record[]`.
- `adbin`, `conbin`, `indexprs`, `indpred`, `polqual` and `polwithcheck` hold the expression as SQL, and not Postgres's inner form. `pg_get_expr` gives the same text as in Postgres.
- `pg_get_constraintdef(oid, true)` and `pg_get_indexdef(oid, 0, true)` give the same text as without `true`. Postgres leaves out some parentheses there.
- `conpfeqop`, `conppeqop` and `conffeqop`, the operators that a foreign key compares with, are null, because there's no `pg_operator`. Postgres keeps foreign keys with triggers, and we don't, so `pg_trigger` has none, but `relhastriggers` is true for both tables as in Postgres.
- `ctid`, `xmin` and the other hidden columns aren't there, apart from `tableoid`, which queries can read. `pg_attribute` doesn't list any of them.
- `pg_settings` lists only what Marrow knows. `source` is `session`, `client`, `user` or `default`, and there's no file to name.
- `pg_cast` has the casts between types that Marrow has.
- The size functions (`pg_table_size`, `pg_total_relation_size` and the others) count our pages. That's exact for small tables. For big ones they look at up to a few hundred pages and work out the rest, so the answer can be some percent off. A primary key's index has no size of its own, because the table is stored in its order. System tables have none either.
- `relowner`, `nspowner`, `typowner` and `pg_auth_members` are real. So are `relacl`, `attacl`, `nspacl`, `typacl`, `datacl` and `pg_default_acl`, but their type is `text[]`, not `aclitem[]`, and there's no `aclexplode` yet. `has_table_privilege` and its like go by them, and are always true for a superuser.
- `has_function_privilege` takes a function's number, not yet its signature as text.
- A view that reads one field of a whole row, `(t).a`, needs all of `t`'s columns here, so none of them can be dropped. In Postgres it needs `a`.
- `pg_depend` has what belongs to tables, indexes, constraints, defaults and sequences, and not what an expression needs.
