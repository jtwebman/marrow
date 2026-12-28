"""Scripts for sql_diff.py about regular expressions in queries: some chosen ones, and random ones."""
import are_diff
from are_diff import lit

ROWS = [
    "create table t (id int primary key, a text, b varchar(20), c char(4), n name, p text)",
    "insert into t values (1, 'pg_class', 'abcabc', 'ab', 'pg_toast', '^a'), (2, 'users', 'ABC', 'b', 'Users', 'b+'), (3, '', '', '', '', ''), (4, null, null, null, null, null), (5, 'Ébène été', 'a.b-c', 'é', 'été', '\\w'), (6, e'line\\nbreak', 'x1y22z', '12', 'a1', '('), (7, repeat('ab', 4000) || 'c', 'c', 'c', 'c', '(a|b)*c')",
]
OPERATORS = ["~", "~*", "!~", "!~*"]

CHOSEN = [
    ROWS + ["select id from t where %s %s %s order by id" % (x, op, p) for op in OPERATORS for x in ("a", "b", "c", "n") for p in ("'^pg_'", "'b'", "'^$'")]
    + ["select id, a ~ p from t where id <> 6 order by id", "select id, a ~ p from t order by id", "select id, 'abc' ~ p, 'abc' !~* p from t where p <> '(' order by id", "select id, b ~ c::text, n ~ b, c ~ b from t order by id"]
    + ["select id from t where a ~ '('", "select id from t where id = 1 and a ~ 'a{2,1}'", "select 'a' ~ 'a{2,1}'", "select 'a' ~ null, null ~ 'a', null ~ null", "select a ~ null from t where id = 1", "select 1 ~ 'a'", "select 'a' ~ 1", "select 'abc' ~ 'B', 'abc' ~* 'B', 'abc' !~ 'B', 'abc' !~* 'B'"]
    + ["select id from t where a ~ any (array['^pg', 'rs$']) order by id", "select id from t where a !~ all (array['^pg', 'rs$', '^$']) order by id", "select id from t where id < 6 and a ~* any (array[p, 'RS']) order by id", "select id from t where not a ~ 'b' order by id", "select id from t where a ~ 'pg' or b ~ 'x' order by id"],
    ROWS + ["select id from t where a similar to 'pg%' order by id", "select id from t where a not similar to 'pg#_%' escape '#' order by id", "select id from t where b similar to '(abc)+|x_y_*z' order by id", "select id from t where a similar to p and id < 3", "select 'a' similar to null, null similar to 'a', 'a' similar to 'a' escape null",
            "select 'a%' similar to 'a#%' escape '#', 'a%' similar to 'a\\%', 'a\\%' similar to 'a\\%' escape ''", "select 'a' similar to 'b' escape 'cc'", "select substring('foobar' similar '%#\"o_b#\"%' escape '#')", "select substring('foobar' similar '#\"o_b#\"%' escape '#')",
            "select id, substring(b similar 'a#\"%#\"c' escape '#') from t order by id", "select substring('foobar', '%#\"o_b#\"%', '#')", "select substring('a' similar 'a' escape null), substring(null similar 'a' escape '#'), substring('a' similar null escape '#')",
            "select substring('a' similar '#\"#\"#\"' escape '#')", "select id, substring(a from '_(.*)'), substring(b from 'b.'), substring(n from '^.') from t order by id", "select similar_to_escape('a%'), similar_to_escape('a%', '#'), similar_escape('a%', null), similar_to_escape('a', null)"],
    ROWS + ["select id, regexp_replace(b, 'b(.)', '<\\1\\&>'), regexp_replace(b, 'b', 'x', 'gi'), regexp_replace(b, '[a-c]', '', 2), regexp_replace(b, '[a-c]', '-', 2, 2), regexp_replace(b, 'B', '-', 1, 0, 'i') from t order by id",
            "select id, regexp_match(b, '(.)(b)?'), regexp_match(b, 'B', 'i'), (regexp_match(b, '(.)(.)'))[2] from t order by id", "select id, regexp_like(b, 'B'), regexp_like(b, 'B', 'i') from t order by id",
            "select id, regexp_count(b, 'b'), regexp_count(b, 'b', 3), regexp_count(b, 'B', 1, 'i') from t order by id", "select id, regexp_instr(b, 'b'), regexp_instr(b, 'b', 3), regexp_instr(b, '.', 1, 2), regexp_instr(b, 'b', 1, 1, 1), regexp_instr(b, 'B(C)', 1, 1, 0, 'i', 1) from t order by id",
            "select id, regexp_substr(b, 'b.'), regexp_substr(b, '.', 2), regexp_substr(b, '.', 1, 3), regexp_substr(b, 'B.', 1, 1, 'i'), regexp_substr(b, 'B(.)', 1, 1, 'i', 1) from t order by id", "select id, regexp_split_to_array(b, 'b'), regexp_split_to_array(b, ''), regexp_split_to_array(b, 'B', 'i') from t order by id",
            "select regexp_replace('a', 'a', 'b', '1')", "select regexp_replace('a', 'a', 'b', 0)", "select regexp_count('a', 'a', 0)", "select regexp_match('a', 'a', 'g')", "select regexp_like('a', 'a', 'z')", "select regexp_instr('a', 'a', 1, 1, 2)", "select regexp_count(string => 'aba', pattern => 'a')", "select regexp_replace('a', 'a')",
            "select length(regexp_replace(a, 'a', 'xyz', 'g')), regexp_count(a, 'ab'), cardinality(regexp_split_to_array(a, 'b')) from t where id = 7", "select sum(regexp_count(b, '[a-c]')), max(regexp_replace(a, '.*_', '')) from t", "select regexp_replace(b, '\\d', '#', 'g') as r, count(*) from t group by 1 order by 1 nulls first"],
    ["create table u (a text primary key check (a ~ '^[a-z]+$'), b text generated always as (regexp_replace(a, '^.', 'X')) stored, c text default regexp_replace('abc', 'b', 'x') check (c !~ '^z' and c not similar to 'q%'))", "insert into u (a) values ('abc'), ('b')", "insert into u (a) values ('Abc')", "insert into u values ('c', default, 'zz')", "insert into u values ('c', default, 'qq')",
     "create index on u (substring(a from '.$'))", "create unique index on u (regexp_replace(a, '[aeiou]', '', 'g')) where a ~ 'b'", "insert into u (a) values ('ab')", "insert into u (a) values ('xyz')", "select * from u where substring(a from '.$') = 'c'", "select * from u where regexp_replace(a, '[aeiou]', '', 'g') = 'bc' and a ~ 'b'", "update u set a = regexp_replace(a, '^', 'w') where a ~ '^x' returning *", "update u set a = regexp_replace(a, '$', '1')", "delete from u where a ~ c returning a", "delete from u where a similar to '%z' returning a", "select * from u order by a"],
    ROWS + ["select regexp_matches('foobarbequebaz', 'ba.', 'g')", "select regexp_matches('foobarbequebaz', '(ba)(.)')", "select * from regexp_matches('foobarbequebaz', '(b)(e)?', 'g') with ordinality", "select * from regexp_split_to_table('a,b,,c', ',') with ordinality as x(piece, n)", "select regexp_split_to_table('hello world', '\\s+')", "select regexp_split_to_table('abc', '')", "select regexp_split_to_table('abc', 'b', 'g')", "select regexp_matches('abc', '(')", "select regexp_matches('abc', 'b', 'z')", "select regexp_matches(null, 'a'), 1", "select regexp_matches('a', null, 'g'), 1",
            "select id, regexp_matches(b, '[a-z]', 'g') from t order by id, 2", "select id, regexp_split_to_table(b, '[^a-z]+', 'i') from t order by id, 2", "select id, m, n from t, regexp_matches(b, '(.)(.)', 'g') with ordinality as r(m, n) order by id, n", "select id, p.x from t left join lateral regexp_split_to_table(b, c::text) p(x) on true order by id, x", "select id, m[1] from t cross join lateral regexp_matches(b, p, 'g') m where id < 6 order by id, m",
            "select id, regexp_matches(b, p, 'g') from t order by id", "select id, regexp_matches(b, '.', 'g'), regexp_split_to_table(b, 'b') from t order by id limit 9", "select count(*) from t, regexp_split_to_table(a, 'b') x", "select count(*), max(length(x[1])) from t, regexp_matches(a, '(a+)|(b+)', 'g') x", "select word, count(*) from regexp_split_to_table('a b a c a b', ' ') word group by word order by 2 desc, 1", "select array(select regexp_split_to_table('c b a', ' ') order by 1)",
            "select id from t where b in (select regexp_split_to_table('abcabc;ABC', ';')) order by id", "select id from t where regexp_matches(b, 'a') is not null", "select regexp_matches(b collate \"C\", '\\w+', 'g') from t order by id limit 3", "select regexp_matches(string => 'abc', pattern => 'b')", "insert into t (id, a) select 100 + n, x from regexp_split_to_table('x y z', ' ') with ordinality r(x, n) returning id, a", "select * from rows from (regexp_split_to_table('a b c', ' '), regexp_matches('xyz', '.', 'g'), generate_series(1, 2))"],
    ROWS + ["select x.id, y.id from t x join t y on x.b ~ y.c::text order by 1, 2", "select x.id, y.id from t x left join t y on x.b = y.b and y.a ~ 'u' order by 1, 2", "select id from t where exists (select 1 from t y where y.id < t.id and t.b ~ y.b) order by id", "select a ~ 'u', count(*), array_agg(id order by id) from t group by a ~ 'u' order by 1 nulls first", "select id from t order by b ~ 'a' nulls first, id",
            "select id from t where case when id <> 6 then a ~ p else true end order by id", "select count(*) filter (where a ~ 'u') from t", "with x as (select * from t where a !~ '^pg_') select id from x where b ~* 'a' order by id", "select id from t where a ~ 'e' union select id from t where b ~ 'b' order by id", "values ('a' ~ 'a'), ('b' ~ 'a')", "select id from t limit length(regexp_replace('abc', 'c', ''))"],
    ["create table t (a text collate \"C\" primary key, b text)", "insert into t values ('é1', 'é1'), ('É', 'É'), ('z', 'z')", "select a ~ '^\\w+$', b ~ '^\\w+$', a ~* 'É', b ~* 'É', a ~ '[[:alpha:]]', b collate \"C\" ~ '[[:alpha:]]' from t order by a", "select regexp_replace(a, '\\w', '-', 'g'), regexp_replace(b, '\\w', '-', 'g') from t order by a", "select a similar to '[[:alpha:]]%', b similar to '[[:alpha:]]%' from t order by a"],
]


def pattern(r):
    if r.random() < 0.15:
        return r.choice(are_diff.HARD)[0]
    p = are_diff.Maker(r, r.random() < 0.2, r.random() < 0.2).pattern(r.choice([0, 1, 1, 2, 2]))
    return are_diff.mangled(r, p) if r.random() < 0.05 else p


def similar(r):
    return "".join(r.choice(["a", "b", "c", "%", "_", "|", "*", "+", "?", "(a|b)", "[ab]", "[^a]", "#%", "é", "{2}", "."]) for _ in range(r.randint(0, 5)))


def flags(r):
    return lit(r.choice(["", "i", "n", "x", "p", "w", "in", "c", "g"]) if r.random() < 0.95 else "z")


def call(r):
    """Something with a pattern, and whether it's a condition."""
    x = r.choice(["a", "a", "b", "coalesce(a, b)", "a || b"])
    p = lit(pattern(r)) if r.random() < 0.85 else "p"
    k = r.random()
    if k < 0.45:
        return "%s %s %s" % (x, r.choice(OPERATORS), p), True
    if k < 0.55:
        return "%s %ssimilar to %s%s" % (x, r.choice(["", "not "]), lit(similar(r)), r.choice(["", "", " escape '#'"])), True
    start = r.choice([1, 1, 1, 2, 3, 9])
    nth = r.choice([0, 1, 1, 2, 3])
    return r.choice([
        "regexp_like(%s, %s, %s)" % (x, p, flags(r)), "regexp_replace(%s, %s, %s)" % (x, p, lit(r.choice(["", "x", "<\\1>", "\\&\\&"]))), "regexp_replace(%s, %s, '-', %s)" % (x, p, flags(r)), "regexp_replace(%s, %s, '\\1', %d, %d)" % (x, p, start, nth),
        "regexp_match(%s, %s)" % (x, p), "regexp_match(%s, %s, %s)" % (x, p, flags(r)), "regexp_count(%s, %s, %d)" % (x, p, start), "regexp_instr(%s, %s, %d, %d, %d)" % (x, p, start, nth, r.choice([0, 1])), "regexp_substr(%s, %s, %d, %d)" % (x, p, start, nth),
        "regexp_split_to_array(%s, %s)" % (x, p), "substring(%s from %s)" % (x, p), "substring(%s similar %s escape '#')" % (x, lit("%s#\"%s#\"%s" % (similar(r), similar(r), similar(r)))),
    ]), False


def script(r):
    out = ["create table t (id int primary key, a text%s, b varchar%s, p text)" % (r.choice(["", "", ' collate "C"']), r.choice(["", " not null default 'ab'"]))]
    for i in range(r.randint(2, 7)):
        words = [lit(are_diff.text_for(r, pattern(r))) if r.random() < 0.9 else r.choice(["null", "''", "repeat('ab', 3000)"]) for _ in range(2)]
        out.append("insert into t values (%d, %s, coalesce(%s, ''), %s)" % (i, words[0], words[1], lit(pattern(r)) if r.random() < 0.9 else "null"))
    if r.random() < 0.2:
        out.append("create index on t (%s)" % call(r)[0].replace(" p", " 'a'").join(["(", ")"]))
    for _ in range(r.randint(4, 9)):
        c, is_condition = call(r)
        k = r.random()
        if r.random() < 0.15:
            f = r.choice(["regexp_matches(%s, %s, 'g')", "regexp_matches(%s, %s)", "regexp_split_to_table(%s, %s)", "regexp_split_to_table(%s, %s, 'i')"]) % (r.choice(["a", "b"]), lit(pattern(r)) if r.random() < 0.8 else "p")
            out.append(r.choice(["select id, %s from t order by id, 2 limit 50", "select id, x, n from t, %s with ordinality r(x, n) order by id, n limit 50", "select x, count(*) from t, %s x group by x order by 2 desc, 1 limit 50"]) % f)
            continue
        if k < 0.4:
            out.append("select id, %s from t order by id" % c)
        elif k < 0.8:
            out.append("select id from t where %s order by id" % (c if is_condition else "%s is not null" % c))
        elif k < 0.9:
            out.append("select %s as x, count(*) from t group by 1 order by 1 nulls first" % c)
        else:
            other = call(r)
            out.append("select x.id, y.id from t x join t y on x.id <> y.id and %s order by 1, 2" % (("x.a ~ y.b") if r.random() < 0.3 else "(x.id + y.id) %% 2 = 0 and x.b %s %s" % (r.choice(OPERATORS), lit(pattern(r)))))
    if r.random() < 0.3:
        out += ["update t set b = regexp_replace(b, %s, 'x', 'g') where a ~ %s" % (lit(pattern(r)), lit(pattern(r))), "select * from t order by id"]
    return out
