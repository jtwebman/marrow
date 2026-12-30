"""Compares how pkg/catalog and stock Postgres show defaults, constraints and indexes. Run it through scripts/spell-diff.sh.

spell_diff.py make SEED COUNT CASES     write the chosen scripts and COUNT random expressions
spell_diff.py ask CASES ANSWERS         answer them with stock
spell_diff.py compare CASES STOCK OURS  report every difference
spell_diff.py save CASES STOCK OURS     print the scripts with stock's answers, for the repo
"""
import random
import re
import sys

import expr_diff
from expr_diff import NAMES, T, TYPES, Maker, written
from types_diff import esc, read, unesc, write

WIDE = {"ch": "char(4)", "vc": "varchar(20)", "qc": '"char"', "num": "numeric(30,9)", "iv": "interval", "ts": "timestamp(3)"}
COLUMNS = ", ".join("%s %s" % (n, WIDE.get(n, of)) for n, of in T) + ", ai int[], at text[], av varchar(5)[], js json, jb jsonb, \"select\" int, \"Odd \"\"one\" text, vn varchar"



def columns(x):
    """Those that an expression uses."""
    return ", ".join(c for c in COLUMNS.split(", ") if re.search(r"(?<!\w)%s(?!\w)" % re.escape(re.match(r'"(?:[^"]|"")*"|\w+', c)[0].strip('"')), x)) or "id int"


# Defaults, each with its column's type.
DEFAULTS = [
    ("text", ["'x'", "'it''s'", "'a\\b'", "'x'::varchar", "'x'::varchar(5)", "'x' || 'y'", "5", "''", "current_user", "session_user", "current_role", "user", "current_catalog", "current_schema", "current_user::text", "current_database()", "current_setting('x.y', true)", "version()", "null::text", "upper('x')", "now()", "now()::text", "current_date",
              "concat('a', 1, null)", "format('%s', 5)", "gen_random_uuid()", "gen_random_uuid()::text", "md5(random()::text)", "to_char(now(), 'YYYY')", "'x' collate \"C\"", "e'\\n'", "lpad('1', 5, '0')", "date '2020-01-01'", "array_to_string(array['a', 'b'], ',')", "'(a)'", "left('abc', 2)", "right('abc', 1)", "1::text", "(1)::text", "cast(1 as text)", "true", "1.5",
              "quote_literal(5)", "quote_literal('x')", "quote_nullable(null)", "'a' || 5", "5 || 'a'", "'a' || null", "replace('a', 'b', 'c')", "trim('  a ')", "btrim('  a ')", "pg_catalog.lower('A')", "text('x')", "pg_typeof(1)::text", "now()::date::text", "1::int::text", "substring('abc', 2)", "substring('abc' from 2)", "substring('abc' from 2 for 1)", "substring('abc' from 'b')", "substring('abc' similar 'a' escape '#')", "substring('abc' for 2)"]),
    ("varchar(5)", ["'x'", "'x'::text", "null", "null::text", "'abc'::varchar(5)", "'abc'::varchar(3)", "5", "current_user", "upper('x')", "'x' || 'y'", "'x'::char(3)"]),
    ("varchar", ["'x'", "'x'::text", "'x'::varchar(5)", "'x'::char(3)", "5"]),
    ("char(3)", ["'x'", "'x'::text", "null", "5", "'x'::bpchar", "'x'::varchar"]),
    ("char", ["'x'", "'x'::text"]), ("bpchar", ["'x'", "'x '"]), ("name", ["'x'", "current_user", "'x'::text"]), ("\"char\"", ["'x'", "'x'::text"]),
    ("int", ["1", "-1", "0", "+1", "- 1", "-(1)", "- - 1", "-(-(1))", "1+2", "'7'", "'-7'", "1::bigint", "1.5", "(1.5)::int", "'5'::int", "'5'::text::int", "null::int", "2147483647", "-2147483648", "1 + 2 * 3", "(1 + 2) * 3", "2 % 2", "5 / 2", "~5", "@ (-5)", "5 # 3", "5 & 3", "5 | 3", "1 << 3", "abs(-5)", "int4('5')", "int4(5.5)", "extract(epoch from now())", "extract(year from now())::int",
              "nullif(1, 2)", "coalesce(null, 1)", "coalesce(1, 2.5)", "greatest(1, 2)", "least(1, 2.5)", "case when true then 1 end", "case when true then 1 else 2 end", "case 1 when 1 then 1 when 2 then 5 else null end", "random() * 100", "floor(random() * 100)", "floor(random() * 100)::int", "length('abc')", "char_length('abc')", "(array[1, 2])[1]", "int '5'", "cast('5' as int)", "integer '5'", "1::int", "1::int::int",
              "0x1F", "1_000", "position('b' in 'abc')", "strpos('abc', 'b')", "date '2020-01-02' - date '2020-01-01'", "'a' > 'b' is null" , "octet_length('a'::bytea)"]),
    ("smallint", ["1", "-1", "'5'", "1::smallint", "1+1"]),
    ("bigint", ["1", "-1", "'5'", "5000000000", "-5000000000", "1::bigint", "-1::bigint", "(-1)::bigint", "9223372036854775807", "extract(epoch from now()) * 1000", "extract(epoch from now())::bigint", "(extract(epoch from now()) * 1000)::bigint", "1.5"]),
    ("numeric", ["0", "1.5", "-1.5", "1", "0.0", "0.00", ".5", "1e5", "1e-5", "1.5e3", "'1'", "'NaN'", "'Infinity'", "1.5::numeric(5,2)", "10000000000000000000000", "1.0 / 3", "1.5::float8", "round(1.234, 2)", "sqrt(2)", "2 ^ 3", "2.0 ^ 3"]),
    ("numeric(10,2)", ["0", "0.00", "1.5", "-1.5", "'1.5'", "null", "1", "1.234"]),
    ("float8", ["0", "1.5", "-1.5", "'1.5'", "'NaN'", "1e10", "1.5::real", "1.5::float8", "pi()", "random()", "'-0'", "1e300", "2 ^ 3", "|/ 2.0", "||/ 27"]), ("real", ["0", "1.5", "'1.1'", "1.5::float8"]),
    ("boolean", ["true", "false", "'t'", "'yes'", "not true", "1 = 1", "null::bool", "true and false", "true and false or true", "(true or false) and true", "'f'::bool", "bool 't'", "1 > 2 is true", "1 in (1, 2)", "true is not false", "1 between 0 and 2", "'a' like 'b'", "'a' ~ 'b'", "'a' in ('a', 'b')", "'a' = any ('{a,b}')", "'a' = any ('{a,b}'::text[])", "null is null", "'a' is null", "1::bool", "(1 = 1) = true"]),
    ("timestamptz", ["now()", "current_timestamp", "current_timestamp(3)", "current_timestamp(0)", "transaction_timestamp()", "statement_timestamp()", "clock_timestamp()", "localtimestamp", "now() + interval '1 day'", "now() + '1 day'", "now() + '1 day'::interval", "now() - interval '1' hour", "now() + interval '1 day' * 7", "current_date", "current_date + 1", "'2020-01-01'", "'2020-01-01 10:00+02'", "'infinity'", "'epoch'", "date_trunc('day', now())", "timezone('utc', now())",
                     "now() at time zone 'utc'", "(now() at time zone 'utc')", "now()::timestamp", "to_timestamp(0)", "now()::timestamptz(3)", "now() at local", "date_trunc('month', current_date)", "timestamptz '2020-01-01'", "current_timestamp at time zone 'UTC'"]),
    ("timestamptz(3)", ["now()", "current_timestamp", "current_timestamp(3)", "'2020-01-01'"]),
    ("timestamp", ["now()", "current_timestamp", "localtimestamp", "localtimestamp(3)", "(now() at time zone 'utc')", "timezone('utc'::text, now())", "'2020-01-01'", "'1970-01-01 00:00:00'", "current_timestamp::timestamp", "now()::timestamp(0)", "current_date"]),
    ("timestamp(3)", ["now()", "current_timestamp", "current_timestamp(3)", "'2020-01-01'", "null"]), ("timestamp(6)", ["current_timestamp"]),
    ("date", ["now()", "current_date", "current_date + 1", "current_date - 1", "'2020-01-01'", "now()::date", "('now'::text)::date", "date '2020-01-01'", "'infinity'", "make_date(2020, 1, 2)", "date(now())", "current_date - interval '1 day'"]),
    ("time", ["localtime", "localtime(2)", "'10:00'", "now()::time", "time '10:00'"]), ("time(3)", ["localtime", "'10:00'", "localtime(3)"]),
    ("interval", ["'1 day'", "interval '1 day'", "interval '1' day", "interval '1.5' day", "interval '1 day' day to second(3)", "interval(3) '1.23456 s'", "'1 day'::interval day", "('1 day'::interval)::interval day", "'1 day 2 h'::interval hour", "'00:30:00'", "make_interval(days => 10)", "make_interval(0, 0, 0, 1, hours => 5)", "make_interval()", "make_interval(1, 2)", "make_interval(secs => 1.5)", "- interval '1 day'", "null::interval day", "'1 day'::text::interval hour", "2 * interval '1 day'"]),
    ("interval day to minute", ["'1 day 10:20:30'", "'1 day'::interval", "null"]), ("interval(3)", ["'1.23456 s'"]),
    ("uuid", ["gen_random_uuid()", "'a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11'", "uuidv7()", "uuidv4()", "md5('a')::uuid", "'a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11'::text::uuid"]),
    ("json", ["'{}'", "'[]'::json", "'{\"a\": \"it''s\"}'", "json_build_object('a', 1)", "'{}'::jsonb", "to_json('a'::text)", "null::json"]),
    ("jsonb", ["'{}'", "'[]'::jsonb", "'{\"b\":1,\"a\": [1, 2]}'", "jsonb_build_object('a', 1, 'b', null)", "jsonb_build_array()", "jsonb_build_array(1, 'a', 2.5)", "'{}'::json", "jsonb_extract_path('{\"a\":1}', 'a', 'b')", "jsonb_set('{}', '{a}', '1')", "jsonb_set('{}', '{a}', '1', false)", "'{\"a\":1}'::jsonb -> 'a'", "'{\"a\":1}'::jsonb || '{}'", "'{\"a\":1}'::jsonb - 'a'", "('{\"a\":1}'::jsonb)['a']", "('{\"a\":[1]}'::jsonb)['a'][0]", "to_jsonb(1)"]),
    ("bytea", ["''", "'\\x00ff'", "'abc'", "'\\x'::bytea", "decode('00', 'hex')"]),
    ("int[]", ["'{}'", "'{1,2}'", "'{}'::int[]", "array[]::int[]", "array[1, 2]", "array[1, 2]::int[]", "array[1, 2]::bigint[]", "array['1', '2']::int[]", "array[[1, 2], [3, 4]]", "'{{1,2},{3,4}}'", "array_append(array[1], 2)", "array[1] || 2", "1 || array[1]", "array[1] || array[2]", "array[1] || null", "array[1.5, 2]", "(array[1, 2, 3])[2:3]", "(array[1, 2, 3])[:2]", "(array[1, 2, 3])[2:]", "(array[1, 2, 3])[:]", "(array[[1], [2]])[1:2][1]", "null::int[]", "array[null]::int[]", "array_fill(0, array[3])", "string_to_array('1,2', ',')::int[]", "'[2:3]={1,2}'", "array[array[]::int[]]"]),
    ("text[]", ["'{}'", "'{}'::text[]", "array[]::text[]", "array['a', 'b']", "array['a', 'b']::varchar[]", "array['a', 'b']::varchar(5)[]", "array['a', 'b']::varchar(5)[]::text[]", "'{\"a b\",c}'", "array['a', null, 'b']", "string_to_array('a,b', ',')", "array[1]::text[]", "array[current_user]"]),
    ("varchar(5)[]", ["'{a}'", "array['a']", "array['a']::varchar(5)[]", "array['a']::varchar[]", "array['a']::text[]", "null"]), ("numeric(5,2)[]", ["'{1.5}'", "array[1.5]"]), ("timestamptz[]", ["array[now()]", "'{}'"]), ("boolean[]", ["'{t,f}'", "array[true]"]),
    ("oid", ["0", "'5'", "5::oid"]), ("xid", ["'5'"]),
]
# Conditions and values over the columns.
CHECKS = """
i4 > 0
i4 > 0 and txt is not null
(i4 > 0 and i8 > 0) and nn > 0
i4 > 0 and (i8 > 0 and nn > 0)
i4 > 0 or i8 > 0 or nn > 0
i4 > 0 and i8 > 0 or nn > 0
i4 > 0 and (i8 > 0 or nn > 0)
not i4 > 0
not (i4 > 0 and b)
not b
b
b is true
b is not false and b is not unknown
b = true
i4 in (1, 2)
i4 in (1)
i4 not in (1, 2)
i4 not in (1)
i4 in (1, i8)
i4 in (1, 2, i8)
i4 in (1, 2, i8, nn)
i4 in (i8, 1, nn, 2)
i4 not in (1, 2, i8, nn)
i4 in (1, 2, i8, nn, id)
i4 in (1.5, 2)
i4 in (1, null)
i4 in ('1', '2')
i2 in (1, 2)
i8 in (1, 2)
f8 in (1, 2)
num in (1, 2.5)
txt in ('a', 'b')
vc in ('a', 'b')
vn in ('a', 'b')
ch in ('a', 'b')
bp in ('a', 'b')
nm in ('a', 'b')
vc in ('a', txt)
vc in ('a', 'b', txt)
qc in ('a', 'b')
dt in ('2020-01-01', '2020-01-02')
ts in (dt, '2020-01-02')
lower(vc) in ('a', 'b')
(i4 + 1) in (1, 2)
ai in ('{1}', '{4}')
ai not in ('{1}', '{4}')
ai in ('{1}')
ai in ('{1}', '{{1,2}}', null)
ai in ('{1}', array[i4])
ai in ('{1}', '{4}', array[i4], array[i8]::int[])
at in ('{a}', '{"b c"}')
at not in (array['x'], array[null, 'y'])
av in ('{ab}', '{}')
array[i4] in ('{1}', '{4}')
'{5}' not in (ai, '{6}', '{7}')
(ai in ('{1}', '{4}')) or b
(ai not in ('{1}', '{4}')) and b and i4 > 1
txt = 'a'
vc = 'a'
vn = 'a'
ch = 'a'
bp = 'a'
nm = 'a'
nm = txt
vc = txt
vc <> 'a' and vc != 'b'
txt like 'a%'
vc like 'a%'
ch like 'a%'
nm like 'a%'
txt not like 'a%'
txt ilike 'a%'
txt not ilike 'a%'
txt like 'a%' escape '#'
txt not like 'a%' escape '#'
by like 'a'
txt ~ '^[a-z]+$'
vc ~ '^\\d+$'
txt !~* 'x'
vc ~* 'x'
nm !~ '^pg_'
ch ~ 'x'
txt ~ vc
txt ~ any (array['a', 'b'])
txt similar to 'a%'
vc not similar to 'a%'
txt similar to 'a%' escape '#'
txt similar to vc
substring(txt from 'a') = 'x'
substring(txt, 'a') = 'x'
substring(vc similar 'a' escape '#') = 'x'
regexp_replace(txt, 'a', 'b', 'g') = 'x'
regexp_like(vc, 'a')
txt ~~ 'a'
i4 between 1 and 2
i4 not between 1 and 2
i4 between symmetric 1 and 2
i4 not between symmetric i8 and 2
(i4 + 1) between 1 and 2
(i4 + 1) between symmetric i8 + 1 and nn + 2
i4 between 1 and 2 and b
i4 is distinct from 1
i4 is not distinct from 1
i4 is distinct from null
i4 is not distinct from null
null is distinct from i4
vc is distinct from 'a'
i4 is null
i4 is not null
(i4 + 1) is null
vc is null
i4 = any (array[1, 2])
i4 = any ('{1,2}')
i4 = any (ai)
i4 <> all (ai)
i4 > any (array[1, 2])
i8 = any (ai)
i8 = any (array[1, 2])
i4 = any (array[1.5, 2])
txt = any (at)
vc = any (at)
txt = any (av)
vc = any (av)
vc = any ('{a,b}')
vc = any (array['a', 'b'])
vc::text = any (array['a', 'b']::text[])
vc::text = any (array['a', 'b']::varchar[])
vc = any (array['a'::varchar, 'b'::varchar]::text[])
((vc)::text = any ((array['a'::character varying, 'b'::character varying])::text[]))
txt like any (array['a%', 'b%'])
vc like any (array['a%', 'b%'])
txt not like all ('{a%,b%}')
nm = any (at)
i4 + 1 > i8 * 2 - 3
- i4 > + i8
-(i4 + 1) > 0
i4::text = '1'
i4::text::int = 1
i4::bigint::text = '1'
vc::text::varchar(5) = 'x'
vc::varchar = 'x'
vc::varchar(20) = 'x'
txt::varchar = 'x'
txt::varchar(5) = 'x'
ch::text = 'x'
ch::varchar = 'x'
txt::char(3) = 'x'
num::numeric(5,2) > 1
num > 1
num > 1.5
num::int > 1
f8 > 1
f8 > 1.5
r4 > 1.5
i2 > 1
i2 + 1 > 1
i2 = i8
char_length(txt) > 5
char_length(vc) > 5
length(txt) > 5 and length(txt) < 10
octet_length(txt) = 5
upper(vc) = vc
lower(txt) = txt
left(txt, 1) = 'a'
right(txt, 1) = 'a'
substring(txt, 1, 2) = 'a'
substring(txt from 1 for 2) = 'a'
substring(txt from '^a') = 'a'
substr(txt, 1) = 'a'
trim(txt) = txt
trim(both 'x' from txt) = txt
trim(leading from txt) = txt
trim(trailing 'x' from vc) = txt
btrim(txt, 'x') = txt
ltrim(txt) = txt
overlay(txt placing 'x' from 1) = 'a'
overlay(txt placing 'x' from 1 for 2) = 'a'
position('@' in txt) > 1
position('@' in vc) > 1
strpos(txt, '@') > 1
normalize(txt) = txt
normalize(txt, nfkc) = txt
txt is normalized
txt is nfc normalized
txt is not normalized
replace(vc, 'a', 'b') <> ''
txt || 'a' = 'b'
txt || vc = 'b'
vc || 'a' = 'b'
vc || vn = 'b'
txt || i4 = 'b'
i4 || txt = 'b'
i4 || 'a' = 'b'
ch || 'a' = 'b'
nm || 'a' = 'b'
txt || i4 || vc = 'b'
txt || at = at
at || txt = at
concat(txt, i4, 'x', null) = 'b'
concat_ws(',', txt, i4) = 'b'
concat_ws(',', variadic array[txt, 'a']) = 'b'
num_nulls(variadic array[i4, 1]) = 0
format('%s %s', txt, i4) = 'b'
num_nulls(txt, i4) = 1
num_nonnulls(txt, i4) = 1
num_nonnulls(i4) = 1
coalesce(i4, 1) > 0
coalesce(i4, i8, 1) > 0
coalesce(vc, 'a') = 'a'
coalesce(vc, txt, 'a') = 'a'
coalesce(txt, '') <> ''
nullif(i4, 1) is null
nullif(vc, 'a') is null
nullif(i4, 1.5) is null
greatest(i4, 1) > 0
greatest(i4, i8, 1.5) > 0
least(vc, 'a') = 'a'
case when b then i4 > 0 else i8 > 0 end
case when b then i4 > 0 end
case i4 when 1 then b when 2 then not b else true end
case i4 when 1 then b when i8 then not b end
case (i4 + 1) when 1 then b end
case vc when 'a' then b else false end
case vc when txt then b else false end
case txt when vc then b else false end
case ch when 'a' then b else false end
case 'a' when 'b' then b end
case txt when 'a' then 'x' else vc end = 'x'
case when i4 > 1 then 1.5 when i4 > 2 then 2 else null end > 0
case when b then vc end = 'x'
case when b then case i4 when 1 then 2 end else 1 end > 0
case i4 when 1.5 then b end
dt > '2020-01-01'
dt > date '2020-01-01'
dt < ts
dt < tz
ts > '2020-01-01'
ts > now()
tz > now()
tz <= current_timestamp
dt <= current_date
tm > '10:00'
iv > '1 day'
iv > interval '1' day
ts + interval '1 day' > ts
ts + '1 day' > ts
dt + 1 > dt
dt - dt > 1
dt + iv > dt
extract(year from dt) > 2000
extract(year from ts) > 2000
extract('Year' from ts) > 2000
extract(epoch from iv) > 2000
extract("a""b" from iv) > 2000
date_part('year', dt) > 2000
date_trunc('day', ts) = ts
date_trunc('day', dt) = ts
ts at time zone 'UTC' > now()
(tz at time zone 'UTC')::date = dt
tz at time zone interval '1 hour' > ts
tz at time zone vc > ts
ts at local > tz
timezone('UTC', tz) > ts
(dt, ts) overlaps (dt, ts)
(dt, iv) overlaps (dt, ts)
(ts, iv) overlaps (ts, iv)
age(ts, ts) > iv
make_interval(days => i4) > iv
make_interval(i4, weeks => i2) > iv
make_date(i4, 1, 1) > dt
u = 'a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11'
by = '\\x00'
"select" > 0
"Odd ""one" = 'x'
"Odd ""one"::varchar(5) = 'x'
ai[1] = 1
ai[1][2] = 1
ai[1:2] = ai
ai[:2] = ai
ai[1:] = ai
ai[:] = ai
ai[1:2][3] = ai
ai[i4 + 1] = 1
ai[i8::int] = 1
ai['1'] = 1
ai[null] = 1
ai[null:1] = ai
ai[1.4] = 1
(ai || 1)[1] = 1
(array[i4, nn])[1] = 1
(ai[1:2])[1] = 1
av[1] = 'x'
array[i4, i8] = array[1, 2]
array[vc, 'a'] = at
array[vc, txt] = at
array[ai, ai] = ai
ai = '{}'
ai = array[]::int[]
ai @> array[1]
at @> array['a']
at && array['a']::text[]
av = array['a']
av::text[] = at
ai::bigint[] = array[1::bigint]
ai::text = 'x'
array_length(ai, 1) > 0
cardinality(ai) > 0
array_position(at, 'x') > 0
array_position(ai, 1) > 0
array_append(ai, 1) = ai
array_append(ai, i8) is null
array_cat(ai, ai) = ai
array_remove(at, 'a') = at
array_to_string(ai, ',') = 'a'
ai || i4 = ai
i4 || ai = ai
ai || ai = ai
ai || null = ai
js ->> 'a' = 'x'
js -> 'a' ->> 'b' = 'x'
jb ->> 'a' = 'x'
jb -> 0 is null
jb #> '{a,b}' is null
jb #>> array['a', 'b'] is null
jb['a'] = '1'
jb['a']['b'] = '1'
jb[0] = '1'
jb[i4] = '1'
jb[txt] = '1'
jb[vc] = '1'
(jb -> 'a')['b'] = '1'
jb ? 'a'
jb ?& array['a']
jb @> '{"a": 1}'
jsonb_typeof(jb) = 'object'
json_typeof(js) = 'object'
jb - 'a' = '{}'
jb - array['a'] = '{}'
jb - 1 = '{}'
jsonb_extract_path_text(jb, 'a', 'b') = 'x'
jsonb_extract_path_text(jb, vc) = 'x'
jsonb_array_length(jb) > 1
jsonb_build_object('a', i4, 'b', vc) = jb
txt collate "C" = 'a'
txt = 'a' collate "C"
vc collate "C" = 'a'
nm collate "C" = 'a'
nm collate "de-x-icu" = txt
(txt || 'a') collate "C" = 'a'
(txt collate "C")::varchar(5) = 'a'
lower(txt collate "C") = 'a'
txt collate "de-x-icu" < 'a'
txt collate "default" < 'a'
array_position(at collate "C", 'a') = 1
least(txt collate "C", 'a') = 'a'
qc = 'a'
qc::text = 'a'
ob = 5
ob = i4
ob > 5
xd = '5'
xd = 5
i4 % 2 = 0
i4 ^ 2 > 0
@ i4 > 0
|/ f8 > 0
~ i4 > 0
i4 & 1 = 0
i4 # 1 = 0
i4 >> 1 = 0
i4 operator(pg_catalog.+) 1 > 0
mod(i4, 2) = 0
abs(i4) > 0
abs(vc::int) > 0
round(num, 2) = num
round(num) = num
round(f8) = f8
power(i4, 2) > 0
int4(i8) = 1
int8(i4) = 1
text(i4) = '1'
text(vc) = '1'
varchar(txt) = '1'
float8(i4) = 1
numeric(i4) = 1
timestamptz(ts) = tz
date(ts) = dt
pg_catalog.abs(i4) > 0
quote_literal(i4) = '1'
quote_literal(txt) = '1'
quote_nullable(vc) = '1'
pg_typeof(i4)::text = '1'
to_char(ts, 'YYYY') = '2020'
to_char(i4, '999') = '2020'
version() = 'x'
current_user = 'x'
current_user = nm
session_user::text = txt
current_schema = 'x'
current_schema() = 'x'
current_setting('a.b') = txt
now()::text = txt
null
null::bool
true
't'
not null
null and b
null is null
1 = null
i4 = null
'a' = 'b'
'1' = 1
concat('a', 'b') = 'c'
-1 = i4
- 1 = i4
i4 = -1
i8 = -1
num = -1.5
num = -1
num = 1e10
num = 10000000000000000000000
f8 = 'NaN'
num = 'NaN'
i4 - -1 = 0
i4 = 1::bigint
i4 = '1'::int
i4 = int '1'
txt = e'a\\nb'
txt = 'a\\b'
txt = 'O''Neil'
txt = $$x$$
txt = U&'\\0061'
array_length('1 2'::int2vector, 1) = 2
1 = any ('1 2'::int2vector)
'1 2'::int2vector = '1 2'
array_append('1 2'::oidvector, 3::oid) is null
array_remove('1 2'::oidvector, 3::oid) is null
array_position('1 2'::oidvector, 3::oid) is null
array_cat('1 2'::oidvector, '1 2'::oidvector) is null
array_ndims('1 2'::oidvector) is null
cardinality('1 2'::int2vector) is null
trim_array('1 2'::int2vector, 1) is null
array_to_string('1 2'::int2vector, ',') is null
'1 2'::int2vector @> array[1::int2]
'1 2'::oidvector && '1 2'::oidvector
'1 2'::oidvector || 1::oid is null
('1 2'::oidvector)[0] = 1
'1 2'::oidvector < '1 3'
b and (b and b) and b
(b or b) or (b or b)
((b and b) and b) and b
b and (b or b and b) or b
(i4 between 1 and 2) and b
(i4 between 1 and 2 and b) and i8 > 0
not (i4 between symmetric 1 and 2)
(i4 in (1, i8)) or b
(i4 not in (1, i8)) and b
(b and (case when b then case i4 when 1 then b else (case when b then b end) end else b and case when b then b end end))
case when case when case when case when case when case when case when case when case when case when case when case when b then b end then b end then b end then b end then b end then b end then b end then b end then b end then b end then b end then b end
case when b then array[case when b then 1 end] end = ai
coalesce(case when b then 1 end, 2) > 0
(case when b then ai end)[1] = 1
(case when b then ai end)[case when b then 1 end] = 1
upper(txt)::varchar(5) = 'x'
(ai::text)::varchar(20) = 'x'
(vc || 'a')::varchar(20) = 'x'
i4::numeric(10,2)::text = 'x'
cast(ts as date) = dt
ts::timestamp(0) = ts
tz::timestamptz(0) = tz
tm::time(0) = tm
iv::interval(0) = iv
iv::interval day = iv
(interval '1 day 2 s' day)::interval = iv
(interval '1 day 2 s' day)::interval hour = iv
interval '1 day 2 s' day = iv
array[interval '1 day' day, iv] is null
null::interval day = iv
ch::char(2) = 'x'
bp::char(4) = 'x'
('x'::char(3))::char(5) = bp
('x'::char(3))::bpchar = bp
('x'::varchar(3))::varchar = vc
('x'::varchar(3))::text = vc
1.5::numeric(5,2) = num
(1.5::numeric(5,2))::numeric = num
(1.5::numeric(5,2))::numeric(5,3) = num
""".strip("\n").split("\n")

LATER = ["random()", "current_role", "current_user", "user", "session_user", "current_catalog", "current_schema", "current_timestamp", "current_timestamp(3)", "localtimestamp", "localtimestamp(0)", "localtime", "localtime(2)", "current_date", "current_user::text || 'a'", "substring(txt similar 'a' escape '#')", "substring(vc from vn)", "txt is not nfkd normalized", "vc is normalized", "normalize(vc, nfd)", "uuidv7()",
         "current_setting('a', true)", "clock_timestamp() - now()", "to_char(tz, 'YYYY')", "pg_typeof(vc)", "current_database()", "case when current_user = 'x' then random() end", "coalesce(current_user, 'x')", "gen_random_uuid()::text", "regexp_replace(vc, 'a', 'b')", "split_part(vc, 'a', 1)", "extract(day from current_date)", "greatest(current_date, now())"]
INDEXES = ["i4", "i4 + 1", "lower(txt)", "lower(vc)", "coalesce(i4, 1)", "nullif(i4, 1)", "greatest(i4, 1)", "case when b then 1 end", "i4::text", "txt::varchar(5)", "text(i4)", "txt collate \"C\"", "lower(txt) collate \"C\"", "ai[1]", "array[i4]", "jb ->> 'a'", "(jb ->> 'a')::int", "jb['a']", "i4 is null", "i4 > 0", "i4 in (1, 2)", "ts at time zone 'UTC'", "extract(year from ts)", "date_trunc('day', ts)", "substring(txt from 1)",
           "position('a' in txt)", "trim(txt)", "(ts, ts) overlaps (ts, ts)", "txt is normalized", "normalize(txt)", "not b", "b and b", "- i4", "txt || 'a'", "txt like 'a'", "md5(txt)", "txt like 'a' escape 'b'", "int4(i8)", "abs(i4)", "overlay(txt placing 'a' from 1)", "'a'", "1", "array_append(ai, 1)", "make_interval(days => i4)", "num_nulls(i4, i8)", "jsonb_extract_path(jb, 'a')", "ai[1:2]", "\"select\"", "i4 between 1 and 2", "vc::text", "\"Odd \"\"one\"", "least(i4, 1)", "left(txt, 1)"]

CHOSEN = [
    ["create table t (a int primary key, b int not null, c text unique, d int, \"E f\" int, \"order\" int constraint \"my key\" unique, unique (a, b), unique nulls not distinct (d), constraint n unique nulls not distinct (d, \"E f\") with (fillfactor = 70), constraint c check (d > 0), check (a > 0 and b is not null))", "\\s"],
    ["create table \"T x\" (a int, \"B\" int not null, constraint \"p k\" primary key (\"B\", a) with (fillfactor = 80))", "create schema \"S 1\"", "create schema s", "create table \"S 1\".\"select\" (id int primary key, constraint nn not null id)", "create table s.t2 (id int unique, check (id > 0), check (id > s.t2.id))", "\\s"],
    ["create table t (a serial, b bigserial, c smallserial primary key, d int generated always as identity, e int generated by default as identity)", "create sequence s", "create sequence \"My Seq\"", "create schema o", "create sequence o.q", "create sequence o.\"select\"",
     "create table u (a int default nextval('s'), b bigint default nextval('s'::regclass), c int default nextval('public.s'), d int default nextval('\"My Seq\"'), e int default nextval('o.q'), f text default 'x' || nextval('s'), g int default currval('s'), h int default setval('s', 5), i int default setval('s', 5, false), j int default nextval('s') + 1, k int default nextval('s'::text), l int default nextval('s'::text::regclass), m int default nextval('o.\"select\"'), n int default pg_catalog.nextval('s'), o int default nextval('s'::varchar), p int default nextval(lower('S')))", "\\s", "drop table t", "\\s"],
    ["create table t (a int, b int generated always as (a * 2) stored, c text generated always as (a) stored)", "create table u (a int, t text, v varchar(5), b int generated always as (a * 2) stored, c numeric generated always as (a) stored, d text generated always as (upper(t)) stored, e varchar(3) generated always as (t || v) stored, f int generated always as (null) stored, g text generated always as ('x') stored, h bigint generated always as (a) stored, i text generated always as (v) stored, j boolean generated always as (a > 1) stored, k numeric(5,2) generated always as (a / 3.0) stored)", "\\s"],
]


CLASSES = ["create index i1 on t (txt text_pattern_ops, vc varchar_pattern_ops, vn varchar_ops, vc text_ops, bp bpchar_ops, bp bpchar_pattern_ops desc, i4 int4_ops, num numeric_ops)", "create index i2 on t (i4 desc, i8 nulls first, nn desc nulls last, i2 asc nulls last)", "create unique index i3 on t (i4) include (txt, \"select\") nulls not distinct with (fillfactor = 70) where i4 > 0 and txt is not null",
           "create index \"I 4\" on t (\"select\", \"Odd \"\"one\") where b", "create index i5 on t (txt collate \"C\", vc collate \"default\", (lower(txt collate \"C\")), (lower(txt)) collate \"POSIX\", (txt || 'a') collate \"C\" desc)", "create index i6 on t (((txt)) collate \"C\" text_pattern_ops)", "create index i7 on t (lower(txt), i4)", "create index i8 on t (i4) where i4 in (1, 2)",
           "create index i9 on t (i4) where case when b then i4 > 1 end", "create index i10 on t (i4) where true", "create index i11 on t (('x'))", "create index i12 on t (i4) where 't'"]


def chosen():
    out = list(CHOSEN)
    out.append(["create table t (%s)" % COLUMNS] + CLASSES + ["\\s"])
    for of, values in DEFAULTS:
        out.append(["create table d%d (a %s default %s)" % (i, of, v) for i, v in enumerate(values)] + ["\\s"])
    for i in range(0, len(CHECKS), 20):
        out.append(["create table c%d (%s, check (%s))" % (j, columns(c), c) for j, c in enumerate(CHECKS[i:i + 20])] + ["\\s"])
    out.append(["create table t (%s)" % COLUMNS] + ["\\i " + x for x in INDEXES])
    # A cast that nobody wrote shows up in some places only. What isn't supported in a table yet has its text already.
    out.append(["create table t (%s)" % COLUMNS] + ["\\c " + x for x in CHECKS + LATER])
    return out


def other_makers(r, seed, count):
    """Expressions from the questions that expr-diff.sh asks about functions, arrays and documents."""
    found = expr_diff.make_calls(seed, count) + expr_diff.questions(seed, count, len(expr_diff.ROWS)) + ["\t".join(["q", rows, esc(q)]) for rows, q in expr_diff.json_questions.questions(random.Random(seed), count)]
    out = []
    for line in found:
        f = line.split("\t")
        m = re.match(r"select (?!id from)(.*) from t$|select id from t where (.*)$", unesc(f[2]), re.S) if f[0] == "q" and len(f) == 3 else None
        if m:
            out.append(m[1] or m[2])
    r.shuffle(out)
    return out


def one(r, name):
    k, depth = r.random(), r.choice([1, 1, 2, 2, 3, 4])
    if r.random() < 0.08:
        x = listed(r)
        return "create table %s (%s, %s)" % (name, columns(x), r.choice(["check (%s)", "x bool generated always as (%s) stored"]) % x)
    maker = Maker(r, T)
    maker.wrong = 0
    of = r.choice(TYPES)
    if k < 0.4:
        x = maker.make("bool", depth)
        return "create table %s (%s, check (%s))" % (name, columns(x), x)
    to = r.choice(NAMES[of])
    if k < 0.75:
        maker.columns = []
        return "create table %s (%s %s default (%s))" % (name, "x", to, maker.make(of, depth) if r.random() < 0.9 else written(r, maker))
    x = maker.make(of, depth)
    return "create table %s (%s, x %s generated always as (%s) stored)" % (name, columns(x), to, x)


def index(r, j):
    maker = Maker(r, T)
    maker.wrong = 0
    keys = ", ".join("(%s)%s%s%s" % (maker.make(r.choice(TYPES), r.choice([1, 2, 2, 3])), r.choice(["", "", ' collate "C"']), r.choice(["", "", " desc"]), r.choice(["", "", " nulls first", " nulls last"])) for _ in range(r.choice([1, 1, 2])))
    return "create index i%d on t (%s)%s" % (j, keys, " where i4 is not null and " + maker.wrap(maker.make("bool", 2)) if r.random() < 0.4 else "")


# Arrays in IN lists, by the columns that they stand beside.
ARRAYS = {
    "ai": ["'{1,2}'", "'{}'", "'{{1,2},{3,null}}'", "'[0:1]={5,6}'", "null", "array[1, 2]", "array[i4, 1]", "array[]::int[]", "ai", "ai[1:2]", "'{4}'::int[]"],
    "at": ["'{a,\"b c\"}'", "'{}'", "null", "array['x', null]", "array[txt]", "array['x'::text]", "at", "at || 'z'::text"],
    "av": ["'{ab}'", "'{\"\",null}'", "null", "av", "array['x'::varchar]"],
}


def listed(r, depth=1):
    """`x in ('{1}', array[2])`, also in other conditions."""
    if depth and r.random() < 0.5:
        return r.choice(["(%s) or b", "not (%s)", "b and (%s)", "(%s) is not true", "case when %s then 1 end = 1", "(%s) and (%s)"]).replace("%s", "{}").format(*[listed(r, depth - 1) for _ in range(2)])
    of = r.choice(list(ARRAYS))
    left = of if r.random() < 0.8 else r.choice(ARRAYS[of])
    return "%s %sin (%s)" % (left, r.choice(["", "", "not "]), ", ".join(r.choice(ARRAYS[of]) for _ in range(r.choice([1, 2, 2, 3, 4]))))


def bare(r, others):
    if r.random() < 0.08:
        return r.choice(["\\i ", "\\c ", "\\c "]) + listed(r)
    if r.random() < 0.6 and others:
        return "\\c " + others.pop()
    maker = Maker(r, T)
    maker.wrong = 0
    return r.choice(["\\i ", "\\c ", "\\c "]) + maker.make(r.choice(TYPES), r.choice([1, 2, 2, 3, 4]))


def make(seed, count):
    r = random.Random(seed)
    expr_diff.find_exact()
    others = other_makers(r, seed, count // 2)
    scripts = chosen()
    for i in range(0, count, 20):
        if r.random() < 0.2:
            scripts.append(["create table t (%s)" % COLUMNS] + [index(r, j) for j in range(20)] + ["\\s"])
            continue
        scripts.append(["create table t (%s)" % COLUMNS] + [bare(r, others) for _ in range(20)] if r.random() < 0.6 else [one(r, "t%d" % j) for j in range(20)] + ["\\s"])
    # A sequence's name means something only in a statement that looks it up first.
    scripts = [[s for s in script if not re.match(r"\\\\[ic].*(nextval|currval|setval)", s, re.S)] for script in scripts]
    # A comment would swallow what stands behind it, and today is another day for each of the two.
    return [[s for s in script if "--" not in s and "\0" not in s and not re.search(r"'(now|today|tomorrow|yesterday)", s)] for script in scripts]


SHOW = """select t.relname, 1, a.attnum, 'column ' || a.attname || ': ' || pg_get_expr(d.adbin, d.adrelid), n.nspname from pg_attrdef d join pg_attribute a on a.attrelid = d.adrelid and a.attnum = d.adnum join pg_class t on t.oid = d.adrelid join pg_namespace n on n.oid = t.relnamespace
  union all select t.relname, 2, row_number() over (partition by t.oid order by c.conname collate "C"), 'constraint ' || c.conname || ': ' || pg_get_constraintdef(c.oid), n.nspname from pg_constraint c join pg_class t on t.oid = c.conrelid join pg_namespace n on n.oid = t.relnamespace where n.nspname !~ '^pg_' and n.nspname <> 'information_schema'
  union all select t.relname, 3, row_number() over (partition by t.oid order by x.relname collate "C"), 'index ' || x.relname || ': ' || pg_get_indexdef(i.indexrelid), n.nspname from pg_index i join pg_class x on x.oid = i.indexrelid join pg_class t on t.oid = i.indrelid join pg_namespace n on n.oid = t.relnamespace where n.nspname !~ '^pg_' and n.nspname <> 'information_schema'"""


def shown(cur, statement):
    if statement == "\\s":
        rows = cur.execute(SHOW).fetchall()
        return "\t".join(["spelled"] + sorted(esc("%s %s" % (r[0], r[3])) for r in rows))
    if statement.startswith("\\c "):
        cur.execute("alter table t add constraint c check ((%s) is not null)" % statement[3:], prepare=False)
        text = cur.execute("select pg_get_constraintdef(oid) from pg_constraint where conname = 'c'").fetchone()[0]
        cur.execute("alter table t drop constraint c")
        return "check\t" + esc(text[len("CHECK (("):-len(" IS NOT NULL))")])
    cur.execute("create index i on t ((%s))" % statement[3:], prepare=False)
    text = cur.execute("select pg_get_indexdef('i'::regclass)").fetchone()[0]
    cur.execute("drop index i")
    return "index\t" + esc(text[text.index("btree (") + 7:-1])


def ask(scripts):
    import psycopg

    conn = psycopg.connect("host=/var/run/postgresql user=postgres dbname=postgres", autocommit=True)
    cur = conn.cursor()
    cur.execute("set timezone = 'UTC'")
    out = []
    for script in scripts:
        for (schema,) in cur.execute("select nspname from pg_namespace where nspname !~ '^pg_' and nspname <> 'information_schema'").fetchall():
            cur.execute('drop schema "%s" cascade' % schema)
        cur.execute("create schema public")
        for s in script:
            try:
                if s.startswith("\\"):
                    out.append(shown(cur, s))
                else:
                    cur.execute(s, prepare=False)
                    out.append("ok")
            except psycopg.Error as e:
                out.append("\t".join(["err", e.diag.sqlstate or "", esc(e.diag.message_primary or "")]))
    return out


def by_table(answer):
    """What's shown of each table."""
    out = {}
    for item in answer.split("\t")[1:]:
        text = unesc(item)
        out.setdefault(re.match(r"(.*?) (column|constraint|index|failed)\b", text, re.S)[1], []).append(text)
    return {name: sorted(items) for name, items in out.items()}


def main():
    what, args = sys.argv[1], sys.argv[2:]
    if what == "make":
        write(args[2], [line for script in make(int(args[0]), int(args[1])) for line in ["---"] + [esc(s) for s in script]])
        return
    lines = read(args[0])
    scripts = []
    for x in lines:
        if x == "---":
            scripts.append([])
        else:
            scripts[-1].append(unesc(x))
    if what == "ask":
        write(args[1], ask(scripts))
        return
    stock, ours = read(args[1]), read(args[2])
    assert len(stock) == len(ours) == sum(map(len, scripts)), (len(stock), len(ours))
    compared = wrong = not_yet = at = 0
    refused = {}
    saved = []
    for script in scripts:
        asked, kept, gone = {}, [], set()
        for s in script:
            a, b = stock[at], ours[at]
            at += 1
            if s.startswith("\\s"):
                left, right = by_table(a), by_table(b)
                for name in left:
                    left[name] = [x for x in left[name] if not any(x.startswith("%s index %s: " % (name, g)) for g in gone)]
                for name in asked:
                    compared += 1
                    if left.get(name) != right.get(name):
                        wrong += 1
                        if wrong <= 80:
                            pairs = [(x, y) for x, y in zip(left.get(name) or [None], right.get(name) or [None]) if x != y]
                            print("%s\n  stock: %s\n  ours:  %s\n" % (asked[name], *(pairs or [(left.get(name), right.get(name))])[0]))
                kept.append((s, "\t".join(["spelled"] + sorted(esc(x) for n in left for x in left[n] if n in asked))))
            elif s.startswith("\\"):
                if a.startswith("err") or b.startswith("err"):
                    refused[b[:9] if not a.startswith("err") else "both"] = refused.get(b[:9] if not a.startswith("err") else "both", 0) + 1
                    continue
                compared += 1
                kept.append((s, a))
                if a != b:
                    wrong += 1
                    if wrong <= 80:
                        print("%s\n  stock: %s\n  ours:  %s\n" % (s, a, b))
            elif a.startswith("ok") and b.startswith("ok"):
                kept.append((s, "ok"))
                if m := re.match(r'create table (?:"[^"]*"\.|\w+\.)?("[^"]*"|\w+)', s):
                    asked[m[1].strip('"')] = s
            elif a.startswith("ok"):
                refused[b[:9]] = refused.get(b[:9], 0) + 1
                if s.startswith(("create index", "create unique")) and "t" in asked:
                    gone.add(re.match(r'create (?:unique )?index ("[^"]*"|\w+)', s)[1].strip('"'))
                not_yet += 1
                if "-v" in sys.argv:
                    print("REFUSED", s[-150:], b)
        if len(kept) > 1:
            saved.append(kept)
    if what == "save":
        for kept in saved:
            print("---")
            for s, a in kept:
                print(esc(s))
                print(a)
        return
    print("%d compared, %d differ; only stock takes %d: %s" % (compared, wrong, not_yet, refused))
    sys.exit(1 if wrong else 0)


main()
