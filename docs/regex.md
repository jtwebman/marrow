# Regular expressions

`pkg/are` finds the matches Postgres finds, with the captures Postgres gives (manual, section 9.7.3). It's our own engine. Only the rules that decide which match wins come from Postgres's source.

## How it works
1. **Parse** (`lexer.blood`, `parser.blood`): a pattern becomes a tree, without recursion, so deep nesting is fine.
2. **Plan** (`plan.blood`): which parts prefer the longest match and which the shortest, and what has to be taken apart for the captures.
3. **Compile** (`colors.blood`, `compile.blood`): characters that no set tells apart share a color. The whole pattern is one graph of states, and each part of the plan is a piece of it.
4. **Match** (`cache.blood`, `scan.blood`, `matcher.blood`): it runs all states at once and remembers each set of states and where a character leads, so most characters cost one lookup. One pass finds the earliest place where a match ends, then it looks for the start and the real end.
5. **Take apart** (`dissect.blood`): for captures. Where to split comes from one pass backward and one forward. Only parts with back references are tried one possibility at a time.

Lookarounds are worked out once for the whole text, as one bit for each place.

## In SQL
`~`, `~*`, `!~`, `!~*` (also with `ANY` and `ALL`), `SIMILAR TO`, `substring(x FROM p)`, `substring(x SIMILAR p ESCAPE e)`, `regexp_like`, `regexp_count`, `regexp_instr`, `regexp_substr`, `regexp_match`, `regexp_matches`, `regexp_replace`, `regexp_split_to_array` and `regexp_split_to_table` work wherever Postgres takes them, also in `CHECK`, generated columns and indexes.

- **A constant pattern is compiled once,** when the statement is planned, and is kept with its plan. Other patterns are compiled when a row needs them. Each place in a query keeps the last 32 it used, or fewer if they take more than 1 MB together (`pkg/calls/search.blood`).
- **Memory is asked for first.** The compiler, the matcher and the answers say what they lack, the statement borrows it, and they go on from there. If there isn't that much, it's `53200`. A matcher keeps up to 256 KB of sets of states and starts afresh when they're full, so most long texts need little.
- **Slow ones stop in between.** After about a million characters of work a search lets others have a turn, and the statement can be cancelled there. Only compiling can't stop.
- **`regexp_matches` and `regexp_split_to_table` find one match for each row that's read,** so `LIMIT` ends the search.

## API
- `Flags.parse(options)` reads the options the functions take and says if `g` was one. `Flags.operator(any_case)` is for `~` and `~*`. Set `ascii` for the "C" collation and `captures` to false if nobody needs groups.
- `compile(pattern, flags, most)` gives a `Regex`, or nothing if that takes more than `most` bytes. `likely_room(pattern)` is a good first try. A `Regex` never changes, so rows and threads can share it. `size()` is how many bytes it takes.
- `Matcher.new(regex, allowed)` is work space for one thread. `open(text)`, then `seek(text, byte)` and `step(regex, text, work)` until there's a `Match` or none, then `span(group)`. After `Unfinished` call `step` again. After `Lacks(bytes)` do that too, once `allow` has given it more. `rest()` lets go of what a long text took. `Matches` goes over all matches.
- `Call` does what the SQL functions do, in the same steps. With `Want.Each` and `Want.Pieces` it gives one answer after another.
- `similar_to_escape` translates `SIMILAR TO`. `fixed_prefix` gives the text every match must begin with, for an index. Nothing uses that yet.
- `bad_parameter` and `not_global` make the errors for wrong arguments. The caller checks those first: numbers, then flags, then the pattern.

## Limits
- A pattern can be 1 MB long and have 100,000 states and 32,767 colors. More is `2201B`, "regular expression is too complex" or "too many colors".
- `compile` can't stop halfway. The limits keep it short: the worst patterns we tried took about 0.15 seconds in an optimised build.
- Work is counted in characters, and `step` stops after about as many as it's given. Without back references the time for one match grows at most with the square of the text's length. With them it can be exponential, as in Postgres, but `step` still returns.

## Differences from Postgres
- Our limits aren't at the same sizes, and are mostly wider. Some patterns with many nested bounds that Postgres refuses work here.
- A group with a small upper bound and a minimum of 0, such as `(a|bc){0,5}`, needs a byte of memory for each byte of its match, so with little memory it can fail on a very long text where Postgres succeeds.
- A wrong constant pattern is an error once a row gets to it. Postgres also tells about it when none does.
- `~ '^abc'` doesn't use an index yet.
- The caller has to pass valid UTF-8. The engine doesn't check it.

## Testing
`scripts/are-diff.sh SEED COUNT` asks stock Postgres and us the same random questions. `own FOLDER` uses the patterns of Postgres's own tests, and `chars` tries every character with every class and any case. `apps/are_diff/stock.txt` has some of stock's answers for the normal tests. The unit, property, fuzz and hostile-pattern tests are beside the code. `KIND=regex scripts/sql-diff.sh SEED COUNT` asks both in SQL.
