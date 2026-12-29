# How text is sorted

A new database sorts text the way people expect: `apple`, `Banana`, `cherry`, `Émile`, and not capitals first and accents last. That's
Unicode's order with CLDR's changes, which suits nearly every language, and it's built in: `pkg/collate` makes the same order on every
computer. One that's made with `"C"` sorts by bytes.

## What can be asked for

- **The whole database,** when it's made: `marrow.Options { collation: "sv" }`, `marrow --collation sv app.db` or
  `marrow serve app.db --collation sv`. It takes `unicode` (the default), `C`, a language as ICU names it (`de`, `de-AT`, `zh-Hant`), and
  ICU's options (`und-u-kn` sorts `file2` before `file10`). A language that Unicode doesn't know, such as `xx` or `english`, is refused. (0.0.1 took any name and sorted by `unicode`. `marrow load` does the same with a dump of such a database, and says so.) A database keeps what it was made with, and doesn't open if it's asked for
  another.
- **A column:** `name text COLLATE "sv-x-icu"`. Its keys sort that way too.
- **A key of an index:** `CREATE INDEX ON t (name COLLATE "C")`. Without a COLLATE it sorts like the column or expression, and with `text_pattern_ops` by bytes.
- **A place in a query:** `ORDER BY name COLLATE "C"`.
- **The names are Postgres's:** `C`, `POSIX`, `ucs_basic`, `pg_c_utf8`, `unicode`, `default`, and one like `de-AT-x-icu` for each place that CLDR
  has. `pg_unicode_fast` is `0A000`.
- **The type `name`** always sorts by bytes, as `name` columns do in Postgres. COLLATE makes a name text first. (Text that's cast to `name`
  keeps its collation in Postgres.)
- `CREATE COLLATION` isn't there yet.

## From the catalog to a comparison

| What | Where | When |
|---|---|---|
| `types.Collation` | A column, an expression, the catalog | Schema, name, language, and whether only the same bytes are equal |
| `types.TextOrder` | A plan, a sort, an index's key | Made from a `Collation` once for each plan. It has the tables, so a comparison looks nothing up |

The binder first gives everything a type. Then `pkg/expr/collation.blood` goes over the nodes once and works out which collation counts
where, by Postgres's rules: a COLLATE wins, then a column with a collation of its own, then the database's default. Two that disagree are
an error only where something is compared or sorted. Each comparison keeps the number of its order in the plan, and 0 is for bytes.

**Two texts are equal only if their bytes are.** So `=`, `<>`, `IN` and `DISTINCT FROM` compare bytes in every collation but the ones made
with `deterministic = false`, and cost what they always did. Texts that a language can't tell apart still have a fixed order, so sorting
the same rows twice gives the same answer: those in plain ASCII first, then by bytes.

`types.Value.compare`, `push_key`, `KeyReader.next` and the aggregates all take a `TextOrder`. There's no shorter form that sorts by
bytes, so code that forgets about collations doesn't compile.

## What's in a key

A key's bytes sort like its values. For a text in the order of a language that's its weights from `pkg/collate`, then:

- `0` if the text is plain: ASCII, and each character has weights of its own. The text is read back from the weights.
- `1`, the text as it is in a key by bytes, and after its `0` the length of that part. The weights of `é` and of `e` with a loose accent
  are the same, so here the text itself has to be there too.
- `0` if the collation isn't deterministic. The key says only what's equal, so the row keeps the text, and reading the text means reading
  the row.

| Text | By bytes | By language |
|---|---|---|
| `a` | 3 | 6 |
| `Hamburg` | 9 | 13 |
| `someone@example.com` | 21 | 25 |
| `The quick brown fox jumps over the lazy dog` | 45 | 49 |
| `Müller` | 9 | 23 |
| `naïve café` | 14 | 33 |
| `москва` | 14 | 26 |
| `日本語` | 11 | 25 |

These are bytes with the one that says it isn't null. So plain text takes 4 bytes more, and other text about twice as much. A key can
have at most an eighth of a page, 1,014 bytes with the usual 8 KB pages. The longest text that fits in an index is then
about 1,000 characters of ordinary English, 600 bytes of Russian or Japanese, and 400 bytes if every letter has an accent. By bytes it's 1,000
bytes of anything. Longer text gets `54000` as ever, and `COLLATE "C"` on the column gives the old limit back.

A key that only had weights would be smaller, but then an index would have to read the row to show a name, or to check that it's the
right one. `SELECT name .. ORDER BY name LIMIT 20` would read 20 more pages. A key that always had the text would be simpler, and make the
usual ASCII text twice as big.

## In the file

The file's header says which language the default goes by, and the version of the tables that say how languages sort
(`types.LANGUAGES`). Marrow refuses a file whose version isn't the one it has (`0A000`), before it changes anything, because its indexes would be out of order. So
nobody's index goes wrong without anyone knowing, as happens to Postgres when the system's libraries are updated. New tables need
either a dump, as any new format does until 1.0, or a way to rebuild indexes.

## Joins

Two texts are equal only if their bytes are, so joins match rows by their bytes in every collation: those keys are shorter and quicker
to make.

## Indexes

- **A key of a table or an index finds the rows for `=` whatever its collation is,** as long as `=` compares bytes. For `<` and the like, and for
  `ORDER BY`, both must sort alike.
- **A partial index's condition follows from a query's** only if both compare in the same order. `name = 'x'` says all there is to know about
  `name`, so there the order of the index's condition is the one that counts.
