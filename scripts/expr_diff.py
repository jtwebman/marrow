"""Compares pkg/expr with stock Postgres. Run it through scripts/expr-diff.sh.

expr_diff.py make SEED COUNT CASES     write random queries over a few rows
expr_diff.py functions SEED COUNT CASES  write random calls of every function and operator we have
expr_diff.py arrays SEED COUNT CASES   write random queries with arrays
expr_diff.py json SEED COUNT CASES     write random queries with json and jsonb
expr_diff.py patterns SEED COUNT CASES  write random calls of to_char, to_number, to_timestamp and to_date
expr_diff.py ask CASES ANSWERS         answer them with stock
expr_diff.py compare CASES STOCK OURS  report every difference
expr_diff.py sample COUNT CASES STOCK OURS
                                       print at most COUNT queries of each sort with stock's answers, for the repo
"""
import math
import random
import re
import sys
from collections import Counter

import json_questions
import pattern_questions
from array_questions import questions
from types_diff import ARRAY_OID, OID, esc, lit, named, read, unesc, write

T = [("id", "int4"), ("i2", "int2"), ("i4", "int4"), ("i8", "int8"), ("f8", "float8"), ("num", "numeric"), ("txt", "text"), ("vc", "varchar"),
     ("b", "bool"), ("ts", "timestamp"), ("tz", "timestamptz"), ("u", "uuid"), ("ch", "bpchar"), ("bp", "bpchar"), ("r4", "float4"), ("ob", "oid"),
     ("nm", "name"), ("qc", "char"), ("xd", "xid"), ("dt", "date"), ("tm", "time"), ("iv", "interval"), ("by", "bytea"), ("ip", "inet"), ("nt", "cidr"),
     ("mc", "macaddr"), ("m8", "macaddr8"), ("nn", "int4")]
O = [("id", "int4"), ("k", "text"), ("flag", "bool")]
NULL = "<null>"
ROWS = [
    ["1", "0", "0", "0", "0", "0", "", "", "f", "2000-01-01 00:00:00", "2000-01-01 00:00:00+00", "00000000-0000-0000-0000-000000000000", "    ", "", "0", "0", "", "z", "0", "2000-01-01", "00:00:00", "00:00:00", "", "0.0.0.0", "0.0.0.0/0", "00:00:00:00:00:00", "00:00:00:00:00:00:00:00", "0"],
    ["2", "1", "1", "1", "1", "1.0", "a", "a", "t", "2020-02-29 12:34:56.789", "2020-02-29 12:34:56.789+00", "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11", "a   ", "a", "1", "1", "a", "a", "1", "2020-02-29", "12:34:56.789", "1 day", "a", "1.2.3.4", "1.2.3.0/24", "08:00:2b:01:02:03", "08:00:2b:ff:fe:01:02:03", "1"],
    ["3"] + [NULL] * 26 + ["2"],
    ["4", "-1", "-1", "-1", "-1.5", "-1.50", "abc", "abc", "t", "1999-12-31 23:59:59.999999", "2000-01-01 00:00:00+00", "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11", "abc ", "abc", "-1.5", "4294967295", "abc", "-", "3", "1999-12-31", "23:59:59.999999", "-1 mon +2 days -03:04:05.6", "\\x00ff", "1.2.3.4/24", "1.2.3.4", "08:00:2b:01:02:04", "08:00:2b:01:02:03:04:05", "-1"],
    ["5", "32767", "2147483647", "9223372036854775807", "Infinity", "NaN", "a%b_c\\d", "A%_\\", "f", "infinity", "-infinity", "ffffffff-ffff-ffff-ffff-ffffffffffff", "a%  ", "a%b_c\\d ", "Infinity", "2147483648", "a%b_c\\d", "%", "4294967295", "infinity", "24:00:00", "infinity", "\\xdeadbeef00", "::1", "::/0", "ff:ff:ff:ff:ff:ff", "ff:ff:ff:ff:ff:ff:ff:ff", "2147483647"],
    ["6", "-32768", "-2147483648", "-9223372036854775808", "-Infinity", "-Infinity", "42", "42", NULL, "-infinity", "infinity", NULL, "42  ", "42    ", "-Infinity", "42", "42", "4", NULL, "-infinity", "01:02:03", "-infinity", "42", "255.255.255.255", "10.0.0.0/8", NULL, NULL, "-2147483648"],
    ["7", "2", NULL, "2147483648", "1e308", "12345678901234567890.123456789", "héllo", "日本", "t", "294276-12-31 23:59:59", "294276-12-31 23:59:59+00", NULL, "日本  ", "abc  ", "3.4028235e+38", "2147483647", "héllo", "\\101", "7", "5874897-12-31", "10:00:00", "1 year 2 mons 3 days 04:05:06", "\\xe6", "2001:db8::1/32", "2001:db8::/32", "08:00:2b:00:00:00", NULL, "3"],
    ["8", NULL, "2", "32768", "0.1", "0.00", "ABC", " a ", "f", "2020-03-08 02:30:00", "2020-03-08 07:30:00+00", "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a12", " a  ", " a ", "0.1", "7", NULL, " ", "2", "2020-03-08", "02:30:00", "30 days", "abc", "1.2.200.4/16", NULL, "00:00:00:00:00:01", "02:00:00:00:00:00:00:01", "2"],
    ["9", "3", "32768", NULL, "NaN", "2.5", "true", "t", NULL, NULL, "2020-01-01 10:00:00+00", NULL, "t   ", "true ", "NaN", "3", "true", "t", "3", "2020-01-01", NULL, "1 mon", NULL, NULL, "1.2.0.0/16", "01:02:03:04:05:06", "01:02:03:ff:fe:04:05:06", "0"],
    ["10", "7", "7", "7", "2.5", NULL, NULL, "x", "t", "2020-01-01 00:00:00", NULL, "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11", "a\t  ", NULL, NULL, NULL, "x", NULL, "7", NULL, "10:00:00", "24:00:00", "\\x616263", "::ffff:1.2.3.4", "::ffff:1.2.3.4", "aa:bb:cc:dd:ee:ff", "aa:bb:cc:dd:ee:ff:00:11", "7"],
]
OTHERS = [["7", "abc", "t"]]
SAMPLES = {
    "bool": ["t", "f", NULL], "int2": ["0", "1", "-1", "32767", NULL], "int4": ["0", "1", "2", "-1", "2147483647", "-2147483648", NULL],
    "int8": ["0", "1", "9223372036854775807", "2147483648", NULL], "float8": ["0", "1.5", "NaN", "1e308", NULL], "numeric": ["0", "1.0", "2.50", "NaN", NULL],
    "text": ["", "a", "abc", "a%", "42", NULL], "varchar": ["a", "abc", NULL], "bpchar": ["a", "a  ", "abc ", "42 ", "", NULL], "timestamp": ["2020-01-01 00:00:00", "infinity", NULL],
    "timestamptz": ["2020-01-01 00:00:00+00", "-infinity", NULL], "uuid": ["a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11", NULL],
    "float4": ["0", "1.5", "0.1", "NaN", "3e38", NULL], "oid": ["0", "1", "2147483648", "4294967295", NULL], "name": ["", "a", "abc", "42", NULL], "char": ["a", "4", NULL],
    "xid": ["0", "1", "4294967295", NULL], "date": ["2020-01-01", "infinity", "2020-02-29", NULL], "time": ["00:00:00", "12:34:56.789", "24:00:00", NULL],
    "interval": ["00:00:00", "1 mon", "-1 days +02:00:00", "infinity", NULL], "bytea": ["", "\\x00ff", "abc", NULL],
    "inet": ["1.2.3.4", "1.2.3.4/24", "::1", NULL], "cidr": ["1.2.3.0/24", "10.0.0.0/8", "::/0", NULL], "macaddr": ["08:00:2b:01:02:03", "00:00:00:00:00:00", NULL], "macaddr8": ["08:00:2b:ff:fe:01:02:03", "01:02:03:04:05:06:07:08", NULL],
}
# No empty "char": stock makes a zero byte of it when it's cast to bpchar, and types_diff.py covers it.
LITERALS = {
    "bool": "t f true no on 1 x".split() + ["", " yes "], "int2": "0 1 -1 32767 32768 x".split(), "int4": "0 1 2 -1 7 2147483647 2147483648 1.5 x 0x10 1_000".split(),
    "int8": "0 1 9223372036854775807 9223372036854775808 x".split(), "float8": "0 1.5 -1 1e308 1e309 NaN inf x".split(),
    "numeric": "0 1 1.0 -1.50 1e5 0.001 NaN Infinity x 1..2".split(), "text": ["", "a", "abc", "A%", "%b%", "a_c", "\\", "a\\", "%\\", "héllo", "h_llo", "42", "true", "1.5"],
    "varchar": ["", "a", "abc", "abcdef", "abc   ", "abcde   "], "bpchar": ["", "a", "a ", "a   ", "abc ", "42 ", "a%", " a", "abcdef", "abc   "], "timestamp": ["2020-01-01", "2020-02-30", "infinity", "2020-02-29 12:34:56.789", "epoch", "x", "294276-12-31 23:59:59"],
    "timestamptz": ["2020-01-01", "2020-01-01 10:00+00", "-infinity", "2020-13-01", "epoch", "x", "4714-11-24 00:00:00+00 BC"],
    "uuid": ["a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11", "A0EEBC99-9C0B-4EF8-BB6D-6BB9BD380A11", "x"],
    "float4": "0 1.5 -1 0.1 16777217 1e38 NaN inf 1e39 x".split(), "oid": "0 1 7 010 0x1F -1 2147483648 4294967295 4294967296 x".split(), "xid": "0 1 7 4294967295 4294967296 x".split(),
    "name": ["", "a", "abc", "a%", "42", "true", "a" * 70, "x" * 62 + "é"], "char": ["a", "abc", "4", "\\101", "%", " "],
    "date": ["2020-01-01", "2020-02-29", "1999-12-31", "0044-03-15 BC", "infinity", "-infinity", "20200131", "Jan 5, 2021", "J2451545", "5874897-12-31", "2020-02-30", "x"],
    "time": ["00:00", "12:34:56.789", "24:00:00", "23:59:59.999999", "04:05 PM", "010203", "2020-01-01 10:20", "25:00", "x"],
    "interval": ["1 day", "1 mon", "1 year 2 mons 3 days 04:05:06.789", "-1 day +02:00", "P1Y2M3DT4H5M6S", "1-2", "3 4:05", "90 minutes", "1.5 months", "2 weeks ago", "30 days", "24:00", "infinity", "-infinity", "0", "178956970 years", "x"],
    "bytea": ["", "a", "abc", "\\x00ff", "\\xdeadbeef", "\\000\\377a", "a%", "\\x616263", "\\x0g", "\\9"],
    "inet": ["1.2.3.4", "1.2.3.4/24", "1.2.3.0/24", "1.2.3.5", "10/8", "0/0", "255.255.255.255", "1.2.3.4/33", "::", "::1", "::1/64", "::/0", "2001:db8::1/32", "::ffff:1.2.3.4", "ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff", "x"],
    "cidr": ["1.2.3.4", "1.2.3.0/24", "1.2.3", "1.2/16", "10", "0/0", "224", "1.2.3.4/24", "::", "::1", "::/0", "2001:db8::/32", "1:2::/33", "1:0:0:4::/64", "::ffff:1.2.0.0/112", "x"],
    "macaddr": ["08:00:2b:01:02:03", "08-00-2b-01-02-03", "08002b010203", "8:0:2b:1:2:3", "ff:ff:ff:ff:ff:ff", "00:00:00:00:00:00", "0800.2b01.0203", "1:2:3:4:5:600", "x"],
    "macaddr8": ["08:00:2b:01:02:03", "08:00:2b:ff:fe:01:02:03", "01:02:03:04:05:06:07:08", "01020304.05060708", "ff:ff:ff:ff:ff:ff:ff:ff", "00:00:00:00:00:00:00:00", "8:0:2b:1:2:3", "x"],
}
NAMES = dict(bool=["bool", "boolean"], int2=["int2", "smallint"], int4=["int", "int4", "integer"], int8=["bigint", "int8"], float8=["float8", "double precision", "float"],
             numeric=["numeric", "numeric(5,2)", "numeric(3)", "decimal(38,10)", "numeric(4,-2)"], text=["text"], varchar=["varchar", "varchar(3)", "varchar(5)", "character varying"],
             bpchar=["bpchar", "char(4)", "char(2)", "char", "character(3)", "character", "pg_catalog.bpchar"], timestamp=["timestamp", "timestamp(0)", "timestamp(3)", "timestamp without time zone"], timestamptz=["timestamptz", "timestamptz(0)", "timestamp with time zone"], uuid=["uuid"],
             float4=["float4", "real", "float(1)", "float(24)"], oid=["oid", "pg_catalog.oid"], name=["name"], char=['"char"', "pg_catalog.char"], xid=["xid"], date=["date"], time=["time", "time(0)", "time(3)", "time without time zone"],
             interval=["interval", "interval(0)", "interval day", "interval year to month", "interval hour to second(2)", "interval minute"], bytea=["bytea"], inet=["inet"], cidr=["cidr"], macaddr=["macaddr"], macaddr8=["macaddr8"])
TYPES = list(NAMES)
WHOLE = ["int2", "int4", "int8"]
NUMBERS = WHOLE + ["numeric", "float8", "float4"]
TIMES = ["timestamp", "timestamptz", "date"]
TEXTS = ["text", "varchar", "bpchar", "name"]
OTHERWISE = {"oid": ["oid", "oid", "int4", "int8", "int2"], "char": ["char", "char", "text"], "xid": ["xid", "xid", "int4"], "time": ["time", "time", "time", "interval"], "interval": ["interval", "interval", "interval", "time"],
             "inet": ["inet", "inet", "cidr"], "cidr": ["cidr", "cidr", "inet"], "macaddr": ["macaddr", "macaddr", "macaddr8"], "macaddr8": ["macaddr8", "macaddr8", "macaddr"]}
KINDS = [r"\binet\b", r"\bcidr\b", r"\bmacaddr8?\b", "double precision", "timestamp with(?:out)? time zone", "time without time zone", "interval", "bytea", r"\bdate\b", "character varying", "character", "integer", "bigint", "smallint", "numeric", "text", "boolean", "uuid", "unknown", r"\breal\b", r"\boid\b", r"\bname\b", r"\bxid\b"]
COMPARE = ["=", "<>", "!=", "<", "<=", ">", ">="]


# Queries that random ones seldom make, mostly about what runs first: a row whose first condition is false
# never gets to the mistake in the second.
CHOSEN = [(rows, q, []) for rows in ("all",) for q in [
    "select id from t where 1/i4 = 5 and id in (100, 101, 102)", "select id from t where 1/i4 + 1 = 5 and id in (100, 101, 102, 103, 104, 105, 106, 107, 108, 109)",
    "select id from t where 1/i4 = 5 and id in (100, 101, 102, 103, 104)", "select id from t where 1/i4 + 1 = 5 and id in (100, 101, 102, 103, 104, 105, 106, 107)",
    "select id from t where 1/i4 + 1 + 1 + 1 = 5 and case id + 1 when 100 then true when 101 then true when 102 then true else false end",
    "select id from t where 1/i4 + 1 + 1 = 5 and case id + 1 when 100 then true when 101 then true when 102 then true else false end",
    "select id from t where 1/i4 + 1 + 1 + 1 + 1 + 1 = 5 and (id + 1) between symmetric 100 and 101", "select id from t where 1/i4 + 1 = 5 and (id + 1) between symmetric 100 and 101",
    "select id from t where id::numeric(5,2) = 500 and 1/i4 = 5", "select id from t where 1/i4 = 5 and id::numeric = 500", "select id from t where id::text = 'x' and 1/i4 = 5",
    "select id from t where 1/i4 = 5 and id + 1 > 100", "select id from t where 1/i4 = 5 and id + 1 = 100", "select id from t where id + 1 = 100 and 1/i4 = 5", "select id from t where 1/i4 > 5 and id + 1 > 100",
    "select id from t where (id < 100 and 1/i4 = 5) or id < 100", "select id from t where (id > 100 and 1/i4 = 5) or (id > 100 and i2 = 1)",
    "select id from t where (id > 100 or 1/i4 = 5) and not (1/i4 = 5 or b)", "select id from t where b and (1/i4 + 1) between symmetric 0 and 5",
    "select id from t where (cast((num || 'abc') || txt as boolean)) and ((u > u) or (((-2147483648) || '') in (null, txt, (i8 || vc))) or (null >= u) or b)",
    "select id from t where not (1/i4 = 5 or id < 100)", "select id from t where not (id between 1 and 100 and 1/i4 = 5)", "select id from t where 1/i4 = 5 and null",
    "select id from t where ts in ('2000-01-01 01:00'::timestamptz, '2000-01-01'::timestamptz, 'infinity'::timestamptz, null)", "select id from t where ts in ('2000-01-01'::timestamptz, '2020-01-01'::timestamptz)", "select id from t where ts not in ('2000-01-01'::timestamptz, null)",
    "select id from t where ts < 'infinity'::timestamptz", "select id from t where ts > '-infinity'::timestamptz", "select id from t where tz in ('2020-03-08 02:30'::timestamp, '2020-03-08 03:00'::timestamp)", "select id from t where tz in (ts, '2020-01-01')",
    "select id from t where '4714-11-24 BC'::timestamp > '-infinity'::timestamptz", "select id from t where '4714-11-24 BC'::timestamp = '-infinity'::timestamptz",
    "select id from t where '294276-12-31 23:59:59'::timestamp < 'infinity'::timestamptz", "select id from t where '294276-12-31 23:59:59'::timestamp = 'infinity'::timestamptz",
    "select id from t limit null offset 3", "select sum(count(i4) + count(i2)) from t", "select count(%s) from t" % ", ".join(["1"] * 101), "select count(%s) from t" % ", ".join(["1"] * 100),
    "select sum(1/i4) + null from t", "select count(*) + null, sum(i2) from t", "select sum(i4) filter (where i4 > 0), count(i4) filter (where b), count(*) filter (where i2 > 0) from t",
    "select sum(1/i4) filter (where i4 <> 0) from t", "select max(txt), min(vc), max(ts), min(tz), avg(num) from t where id < 5", "select sum(i8) from t", "select sum(i4) from t", "select avg(i8) from t",
]] + [(5, q, []) for q in [
    "select i8 % (-1), i4 % (-1), i2 % (-1) from t", "select i8 / (-1) from t", "select i2 / (-1)::int2 from t", "select - i8 from t", "select - i4 from t", "select - i2 from t"
]] + [(1, q, []) for q in [
    "select greatest(1.0, 1.00), least(1.00, 1.0), greatest(1.00, 1.0), greatest(num, 1), greatest(1, num), least(num, 1.000) from t", "select r3.t.id from t x", "select x.id from t x", "select '\\' like 'x\\' escape 'x' from t",
    "select 'x' like 'xx' escape 'x', 'a%' like 'ax%' escape 'x', 'ab' like 'ax%' escape 'x', '%' like '%%' escape '%' from t",
    *("select %s from t, o" % e for e in ["flak", "kk", "idd", "o.idd", "o.i9", "o.nux", "t.flag", "o.nn", "id", "flagxxx", "flagxxxx", "flagxx", "fla", "fl", "txtk", "nm", "o.num", "o.numm", "o.kkk", "t.kk", "i", "ii", "q.id", "o.txxt", "iddd", "u9", "i45"]),
    *("select %s from t x, o" % e for e in ["t.id", "x.flax", "x.flag", "o.vcc", "xx.id", "flax", "idd", "t.nope", "o.ts", "o.tsz", "x.nun"]), "select t.id from o", "select r3.t.id from t, o", "select o.id from t", "select r3.o.idd from t, o",
    "select '4714-11-24 BC'::timestamp < '2020-01-01'::timestamptz, '4714-11-24 BC'::timestamp > '2020-01-01'::timestamptz from t",
    "select '294276-12-31 23:59:59'::timestamp > '2020-01-01'::timestamptz, '294276-12-31 23:59:59'::timestamp < '2020-01-01'::timestamptz from t",
    "select nn is not distinct from null and 1/0 = 1 from t", "select nn is not distinct from null::int4 and 1/0 = 1 from t", "select null::int4 is distinct from nn or 1/0 = 1 from t", "select o.idd from o, t longname", "select null is not distinct from nn and 1/0 = 1 from t", "select nn is distinct from null or 1/0 = 1 from t",
    "select nullif(nn, null) is null and 1/0 = 1 from t", "select nullif(nn, 1) is null and 1/0 = 1 from t", "select ((b is null) is not true) is null and 1/0 = 1 from t", "select coalesce(b is null, 1/0 = 1) from t",
    "select greatest(nn, i4) is null and 1/0 = 1 from t", "select case when b then 1 else 2 end is null and 1/0 = 1 from t", "select case when b then 1 else i4 end is null and 1/0 = 1 from t",
    "select '2020-01-01'::timestamp < '2020-01-01'::timestamptz from t", "select '2020-01-01'::timestamp in ('2020-01-01'::timestamptz, '2021-01-01') from t", "select '2020-01-01'::timestamp = '2020-01-01'::timestamptz from t",
    "select '2020-01-01 12:00'::timestamp::timestamptz, '2020-01-01 12:00'::timestamptz::timestamp, '2020-01-01 12:00'::timestamptz::text from t",
    "select 1.0-- 5 from t", "select 1 @ 2 from t", "select || 'a' from t", "select ~~ 'a' from t", "select nn is distinct from id, nn is not distinct from id, nn is distinct from null, null is distinct from nn, null is not distinct from i4 from t",
]] + [(1, "select %s from t" % e, []) for e in [
    "coalesce(null::varchar(5))", "coalesce(null::varchar(5), null)", "coalesce(null::varchar(5), null::varchar(5))", "greatest(null::varchar(5))", "greatest(null::varchar(5), null::varchar(5))", "nullif(null::varchar(5), 'x')",
    "case when b then null::varchar(5) else null::varchar(5) end", "case when true then null::varchar(5) end", "case when false then 'a'::varchar(5) else null::varchar(5) end", "null::varchar(5)", "null::varchar(5) || null", "- (null::numeric(5,2))",
    "coalesce(coalesce(null::varchar(5)), 'abc'::varchar(5))", "coalesce(null::varchar(5), 'abc'::varchar(5))", "greatest(null::varchar(5), 'abc'::varchar(5))", "case when b then coalesce(null::varchar(5)) else 'abc'::varchar(5) end",
    "vc", "coalesce(vc, null)", "coalesce(vc, vc, null)", "coalesce(vc, vc)", "coalesce(vc, 'x'::varchar(5), null)", "coalesce(vc, 'x'::varchar(6), null)", "case when true then vc else null end",
    "case when b then vc when false then null else vc end", "case when b then vc end", "greatest(vc, vc)", "greatest(vc, null)", "nullif(vc, 'x')", "vc::varchar", "vc::varchar(5)", "'abc'::varchar(3)::varchar",
    "nullif(num::numeric(5,2), null)", "nullif(num::numeric(5,2), 1)", "greatest(1::numeric(5,2), 1.5::numeric(5,2))", "coalesce(coalesce(vc, null), vc)", "cast(cast(u as varchar(5)) as text) || '|'",
    "ch", "bp", "ch::bpchar", "ch::char(4)", "ch::char(6)", "ch::char(2)", "bp::char(4)", "ch::text || '|'", "ch::varchar || '|'", "ch::varchar(2)", "vc::bpchar", "txt::bpchar", "txt::char(4)", "(txt || '  ')::bpchar", "(txt || '  ')::bpchar::text || '|'",
    "ch || '|'", "'|' || ch", "ch || ch || '|'", "ch || 1", "1 || ch || '|'", "ch || bp || vc", "coalesce(ch, vc)", "coalesce(vc, ch)", "coalesce(txt, ch)", "coalesce(ch, txt)", "coalesce(ch, 'x')", "coalesce(ch, ch)", "coalesce(ch, bp)", "greatest(ch, bp)", "least(bp, ch)",
    "ch = bp", "ch = vc", "vc = ch", "ch = txt", "txt = ch", "ch = 'a'", "ch = 'a '", "ch = 'a'::text", "ch = 'a '::text", "ch = 'a '::varchar", "bp = 'a  '", "bp like 'a'", "ch like 'a'", "ch like 'a   '", "ch like 'a%'", "ch::text like 'a'", "ch ilike 'A   '", "ch not like txt",
    "ch in ('a', 'b')", "ch in ('a ', txt)", "ch in ('a '::text, 'b')", "txt in (ch, 'a ')", "nullif(ch, 'a')", "nullif(bp, 'a ')", "ch is distinct from 'a'", "ch is not distinct from bp", "case ch when 'a' then 1 when txt then 2 end", "case when b then ch else txt end",
    "greatest('a '::bpchar, 'a'), greatest('a'::bpchar, 'a '), least('a '::bpchar, 'a'), least('a'::bpchar, 'a ')", "'a\t'::bpchar < 'a'", "'a\t'::bpchar < 'a '::text", "'a'::bpchar < 'a\t'", "'a!'::bpchar > 'a '", "char 'abc  ' || '|', char 'abc  '", "char(2) 'abc'", "char(2) 'ab  '", "bpchar 'ab  '", "'ab'::char", "'ab'::character", "cast('ab' as char)",
    "null::char", "null::bpchar", "null::char(4)", "'x'::char(0)", "'x'::char(10485761)", "'x'::bpchar(0)", "'x'::bpchar(3)", "'x'::char(-1)", "'x'::bpchar(1, 2)", "'x'::char(3)[]", "'x'::nchar(3)", "'x'::national character(3)",
    "i4::char(4)", "i4::char(1)", "i4::bpchar", "b::char(3)", "b::char(5)", "b::bpchar", "u::char(8)", "num::char(4)", "ts::char(10)", "ch::int", "ch::bool", "ch::numeric", "ch::uuid", "ch::timestamp", "'1   '::bpchar::int", "' 1.5 '::char(6)::numeric",
    "ch + 1", "- ch", "ch < 1", "ch = i4", "ch and true", "not ch", "sum(ch)", "avg(bp)", "min(ch), max(bp)", "count(ch)", "like_escape(ch, 'x')", "ch like bp escape 'a'",
    "coalesce(txt, 'x')::bpchar is null and 1/0 = 1", "coalesce(coalesce(txt, 'x')::bpchar, (1/0)::text)", "coalesce(coalesce(bp, 'x')::text, (1/0)::text)", "coalesce(coalesce(txt, 'x')::char(3), (1/0)::text)",
]] + [("all", q, []) for q in [
    "select min(bp), max(bp), min(ch), max(ch) from t", "select max(ch), max(bp) || '|' from t where id < 5", "select max(txt::bpchar), min(vc::bpchar) from t", "select count(ch), count(bp) from t where bp = ch",
    *("select id from t where 1/i4 = 5 and %s" % c for c in ["ch = 'zz'", "ch > 'zz'", "txt::bpchar > 'zz'", "txt::bpchar = 'zz'", "ch::text = 'zz'", "ch::text > 'zz'", "ch::varchar > 'zz'", "ch > 'zz'::text", "ch::char(2) > 'zz'", "txt::char(2) > 'zz'", "b::bpchar > 'zz'", "id::bpchar = 'zz'", "ch || 'x' = 'zz'", "ch::bpchar > 'zz'", "ch like 'zz'"]),
    *("select id from t where 1/i4 + 1 = 5 and %s" % c for c in ["txt::bpchar > 'zz'", "ch::text > 'zz'", "ch::varchar > 'zz'", "ch::char(2) > 'zz'", "txt::char(2) > 'zz'", "b::bpchar > 'zz'", "ch::bool"]),
    "select id from t where txt::bpchar = 'a '", "select id from t where txt::bpchar >= 'a ' and txt::bpchar <= 'a '", "select id from t where vc::bpchar = ' a'", "select id from t where ch = 'a'", "select id from t where ch >= 'a' and ch <= 'a '", "select id from t where ch between 'a' and 'abc'", "select id from t where ch = 'a '::text", "select id from t where 'a ' = bp",
]] + [("1", q, []) for q in [
    *("select %s from t" % x for x in [
        "r4 + 1", "r4 + r4", "r4 + f8", "r4 + 1.5", "r4 * i8", "r4 % r4", "-r4", "+r4", "r4 = 0.1", "0.1::real = 0.1", "0.1::real = 0.1::real", "0.1::real::float8", "0.1::real::numeric", "1.5::float(24)", "1.5::float(25)",
        "16777217::real", "16777217::real::int", "1e10::real::int", "1e39::float8::real", "1e-50::float8::real", "3e38::real + 3e38::real", "1e-30::real * 1e-30::real", "1::real / 0", "1::real / 0::real", "real '1.5'", "'1e39'::real",
        "coalesce(r4, 2.5)", "coalesce(r4, f8)", "coalesce(i4, r4)", "greatest(r4, 1)", "least(r4, num)", "nullif(r4, 1)", "case when b then r4 else 1 end", "case when b then r4 else f8 end", "r4 in (1, 2.5)", "r4 || 'x'",
        "ob = 1", "ob = 1::int8", "ob = '1'", "ob < 5", "ob = -1", "ob = 5000000000", "ob + 1", "-ob", "ob || 'x'", "ob::int4", "ob::int8", "ob::int2", "ob::numeric", "ob::text", "4294967295::oid::int4", "(-1)::int4::oid", "(-1)::int8::oid", "'-1'::oid",
        "70000::int2::oid", "coalesce(ob, 1)", "coalesce(1, ob)", "coalesce(ob, 1::int8)", "coalesce(ob, 1.5)", "greatest(ob, -1)", "ob in (1, 2, 3)", "ob in (1, -1::int8)", "nullif(ob, 1)", "ob between 0 and 5", "ob between symmetric 5 and 0", "ob = i2", "ob = r4",
        "nm = 'a'", "nm = txt", "nm = vc", "nm = bp", "nm || 'x'", "nm || nm", "'x' || nm", "nm || 1", "nm like 'a%'", "nm ilike 'A%'", "nm like nm", "nm < 'b'", "nm::varchar(1)", "nm::char(3)", "nm::int", "7::name", "true::name", "ts::name", "coalesce(nm, 'x')",
        "coalesce(nm, txt)", "coalesce(txt, nm)", "coalesce(nm, vc)", "greatest(nm, 'b')", "greatest(nm, txt)", "case when b then nm else 'x'::text end", "nm in ('a', 'b')", "nm in ('a', 'b'::text)", "name 'abc'", "'a'::name(3)", "'%s'::name" % ("x" * 80), "'%s'::name = '%s'" % ("x" * 80, "x" * 80),
        "qc = 'a'", "qc = 'abc'", "qc = txt", "qc = nm", "qc || 'b'", "qc || 1", "qc || qc", "qc like 'a'", "qc::int", "97::\"char\"", "200::\"char\"", "97::int8::\"char\"", "qc::text", "qc::varchar", "qc::char", "qc::name", "'abc'::text::\"char\"", "qc < 'b'", "coalesce(qc, 'x')",
        "coalesce(qc, txt)", "greatest(qc, 'b')", "qc in ('a', 'r')", "\"char\" 'x'", "'x'::pg_catalog.char", "'x'::\"char\"(1)", "true::\"char\"",
        "xd = 1", "xd = '1'", "xd <> 2", "1 = xd", "xd = 1::int8", "xd < 5", "xd = xd", "xd::text", "xd::int", "1::xid", "'1'::text::xid", "greatest(xd, xd)", "coalesce(xd, '3')", "coalesce(xd, 3)", "nullif(xd, 1)", "nullif(xd, '1')", "xd in (1, 2)", "xd in ('1', '2')", "xd is distinct from 1",
        "xd between 1 and 2", "xd || 'x'", "xd = ob", "-xd"]),
]] + [("all", q, []) for q in [
    "select sum(r4), avg(r4) from t where id < 5", "select min(r4), max(r4) from t", "select max(ob), min(ob) from t", "select sum(ob) from t", "select avg(ob) from t", "select max(nm), min(nm) from t", "select sum(nm) from t",
    "select abs(sum(i4)) from t", "select abs(sum(i4)), i4 from t", "select sum(abs(sum(i4))) from t", "select lower(max(txt)), abs(1) from t", "select int4(sum(i4)) from t", "select abs(i4) from t having abs(1) = 1", "select abs(max(i4)) + i4 from t",
    "select id from t where 1/i4 = 1 and bit_length(txt) = 8", "select id from t where 1/i4 = 1 and quote_literal(i4) = '1'", "select id from t where 1/i4 = 1 and lpad(txt, 3) = 'x'", "select id from t where 1/i4 = 1 and round(num) = 1", "select id from t where 1/i4 = 1 and log(num) = 1",
    "select id from t where 1/i4 = 1 and lower(upper(txt)) = 'x'", "select lower(nm), upper(nm), initcap(nm) from t where id = 7", "select lower('É'::name), lower('É'::text::name), lower('É' || nm), upper(coalesce(txt, nm)), upper(coalesce(nm, txt)) from t where id = 7",
    "select nm ilike 'HÉLLO', txt ilike 'HÉLLO', txt ilike nm, txt ilike 'H_LLO', nm::text ilike 'HÉLLO', txt not ilike 'hÉ%' from t where id = 7", "select abs(distinct i4) from t", "select abs(*) from t", "select abs(i4 order by i4) from t", "select abs(i4) filter (where b) from t",
    "select now() is null, transaction_timestamp() is null from t", "select row_number() from t", "select int4('1'), text(null), uuid(null), text(5), name(5) from t where id = 1", "select int4('x') from t", "select uuid(5) from t", "select date(5) from t", "select nope('x') from t", "select abs() from t", "select abs(1, 2) from t",
    "select max(qc), min(qc) from t", "select max(xd) from t", "select count(xd), count(qc), count(nm) from t", "select sum(1e38::real) from t", "select avg(0.1::real), sum(0.1::real) from t",
    *("select id from t where 1/i4 = 5 and %s" % c for c in ["ob = 77", "ob = 77::int8", "i4::oid = 77", "ob::int4 = 77", "nm = 'zz'", "nm::text = 'zz'", "nm = 'zz'::text", "qc = 'z'", "qc::text = 'z'", "xd = 77", "r4 = 77", "r4 = 77.0::float8", "r4::float8 > 1e300", "txt::name = 'zz'", "nm like 'zz%'"]),
    *("select id from t where 1/i4 + 1 = 5 and %s" % c for c in ["i4::oid > 4294967294", "ob::int4 > 2147483646", "i8::oid = 77", "nm::text > 'zz'", "txt::name > 'zz'", "qc::text > 'zz'", "i4::name = 'zz'", "nm::varchar > 'zz'", "nm::bpchar > 'zz'", "r4::float8 = 77", "ob::int8 = 77"]),
]] + [(rows, q, params) for rows, q, params in [
    *(("1", "select %s from t" % c, ["- 1"]) for c in ["int4($1)", "text($1)", "bool($1)", "uuid($1)", "oid($1)", '"char"($1)', "name($1)", "float4($1)", "abs($1)", "lower($1)", "length($1)", "concat($1)", "quote_literal($1)", "num_nulls($1)", "sqrt($1)", "round($1)", "abs($1::int)"]),
    ("1", "select ob = $1, nm = $2, qc = $3, xd = $4, r4 = $5 from t", ["- 1", "- 1", "- 1", "- 1", "- 1"]), ("1", "select $1 + r4, $2::oid, $3::real from t", ["- 1", "- 1", "- 1"]), ("1", "select $1 = 1, $2 = 1, $3 || 'x', $4 || 'x' from t", ["oid 1", "xid 1", "name 1", "char 1"]),
    ("all", "select id from t where ((txt || txt) = ('-1' || $2)) and (($2 || '42')::boolean) and (not ($1::boolean))", ["- 5", "timestamp 54"]),
    ("0", "select id from t where b and 1/$1 = 1", ["- 0"]), ("0", "select id from t where b and 1/i4 = $1", ["- 1"]), ("all", "select id from t where 1/i4 = 1 and $1 + 1 between symmetric 5 and 6", ["- 1"]),
    ("all", "select id from t where i4 in ($1, $2, 3)", ["- 1", "- 6"]), ("all", "select id from t where i4 not in ($1, $2, 3)", ["- 1", "- 6"]), ("all", "select id from t where i4 not in ($1, $2, 3)", ["- 1", "- 2"]),
    ("1", "select null is distinct from $1 from t", ["- 0"]), ("1", "select $1 is distinct from null from t", ["- 0"]), ("1", "select $1 is not null from t", ["int4 0"]),
    ("all", "select id from t where cast($1 as bigint)", ["- 1"]), ("1", "select $1 = 1 and $1 = 'x'::text from t", ["- 1"]), ("1", "select $1, $2 from t", ["- 1", "int8 1"]), ("1", "select $2 + 1 from t", ["- 1", "- 1"]),
    ("1", "select ch = $1, $2 || ch, ch like $3 from t", ["- 1", "- 1", "- 1"]), ("1", "select $1::bpchar, $2::char(4), $3::text || '|' from t", ["- 1", "bpchar 1", "bpchar 1"]), ("1", "select $1 || '|', $1 = 'a', $1 from t", ["bpchar 1"]), ("1", "select $1 || 'a', $2 || i4 from t", ["- 1", "- 1"]), ("1", "select $1 in ($2, 1), $2 from t", ["- 1", "- 1"]), ("1", "select $1 in ($1, $2), $2 in (i8, $2) from t", ["- 1", "- 1"]),
]]


class Maker:
    def __init__(self, r, columns, params=0, aggregates=False):
        self.r, self.columns, self.params, self.aggregates = r, columns, params, aggregates
        self.wrong = r.choice([0, 0, 0.02, 0.1])

    def chance(self, p):
        return self.r.random() < p

    def near(self, t):
        """A type that often goes with t."""
        group = NUMBERS if t in NUMBERS else TIMES if t in TIMES else TEXTS if t in TEXTS else OTHERWISE.get(t, [t])
        return self.r.choice(TYPES) if self.chance(self.wrong) else self.r.choice(group)

    def column(self, t):
        r = self.r
        fits = [n for n, of in self.columns if of == t]
        if self.chance(self.wrong / 4):
            return r.choice(["nope", "t.nope", "x.id", "public.t.id", "r3.t.id", "nowhere.t.id", "txtt", "I4", '"I4"', "nmu", "o.id", "ctid", "t", "t.t", "a.b.c.d", "pg_catalog.t.id"])
        return r.choice(fits) if fits else self.literal(t)

    def literal(self, t):
        r = self.r
        k = r.random()
        if k < 0.12:
            return "null"
        if t == "bool" and k < 0.6:
            return r.choice(["true", "false"])
        if t == "int4" and k < 0.75:
            return r.choice(["0", "1", "2", "-1", "7", "1000", "2147483647", "-2147483648", "32768"])
        if t == "int8" and k < 0.6:
            return r.choice(["2147483648", "9223372036854775807", "-9223372036854775808", "3000000000"])
        if t in ("numeric", "float8", "float4") and k < 0.6:
            return r.choice(["1.0", "0.5", "2.50", "1e10", "9223372036854775808", "0.0", "-1.5", ".1", "1e-20", "123456789.987654321"])
        word = lit(r.choice(LITERALS[t]) if self.chance(0.15 + self.wrong) else r.choice(LITERALS[t][:-2] if t not in ("text", "name", "char") else LITERALS[t]))
        if k < 0.85:
            return word
        if k < 0.9 and t in ("int4", "bool", "text", "numeric", "bpchar"):
            return "%s %s" % (r.choice([n for n in NAMES[t] if "(" not in n]), word)
        return "%s::%s" % (word, r.choice(NAMES[t]))

    def leaf(self, t):
        if self.params and self.chance(0.5):
            return "$%d" % self.r.randint(1, self.params) + (("::" + self.r.choice(NAMES[t])) if self.chance(0.1) else "")
        return self.column(t) if self.chance(0.65) else self.literal(t)

    def wrap(self, s):
        return s if re.fullmatch(r"[\w.$]+|'[^']*'|\([^()]*\)", s) else "(%s)" % s

    def make(self, t, depth):
        r = self.r
        if self.chance(self.wrong):
            t = r.choice(TYPES)
        if depth <= 0 or self.chance(0.15):
            return self.leaf(t)
        if self.aggregates and self.chance(0.2):
            return self.aggregate(t, depth - 1)
        sub = lambda of=t: self.wrap(self.make(of, depth - 1))
        k = r.random()
        if k < 0.07:
            return "case %s%s end" % (" ".join("when %s then %s" % (self.make("bool", depth - 1), self.make(self.near(t), depth - 1)) for _ in range(r.randint(1, 3))),
                                      " else " + self.make(self.near(t), depth - 1) if self.chance(0.7) else "")
        if k < 0.12:
            of = r.choice(TYPES)
            return "case %s %s%s end" % (self.make(of, depth - 1), " ".join("when %s then %s" % (self.make(self.near(of), depth - 1), self.make(self.near(t), depth - 1)) for _ in range(r.randint(1, 3))),
                                         " else " + self.make(self.near(t), depth - 1) if self.chance(0.7) else "")
        if k < 0.17:
            return "coalesce(%s)" % ", ".join(self.make(self.near(t), depth - 1) for _ in range(r.randint(1, 3)))
        if k < 0.2:
            return "%s(%s)" % (r.choice(["greatest", "least"]), ", ".join(self.make(self.near(t), depth - 1) for _ in range(r.randint(1, 3))))
        if k < 0.23:
            return "nullif(%s, %s)" % (self.make(t, depth - 1), self.make(self.near(t), depth - 1))
        if k < 0.3:
            of = r.choice(NUMBERS if t in NUMBERS else TYPES if t in TEXTS else TIMES + TEXTS if t in TIMES else TEXTS + ["int4"] if t == "bool" else WHOLE + ["text"] if t == "oid" else TEXTS + ["int4"] if t == "char" else TEXTS) if self.chance(0.9) else r.choice(TYPES)
            name = r.choice(NAMES[t])
            if self.chance(self.wrong / 4):
                name = r.choice(["foo", "public.int4", "int4(3)", "nowhere.foo", "numeric(0)", "numeric(1,2000)", "varchar(0)", "date", "pg_catalog.int4", "timestamp(9)", "numeric(a)", "text[]", "oid(3)", "float(0)", "float(54)", "float(25)", "name(3)", "real[]", "cid", "foo[]"])
            return "cast(%s as %s)" % (self.make(of, depth - 1), name) if self.chance(0.5) else "%s::%s" % (sub(of), name)
        if self.chance(0.12):
            fits = EXACT.get(t)
            if fits:
                name, takes, _, variadic = r.choice(fits)
                if variadic:
                    takes = takes[:-1] + [r.choice(TYPES) for _ in range(r.randint(0, 3))]
                small = name in ("repeat", "lpad", "rpad", "factorial")
                return "%s(%s)" % (name, ", ".join(argument(r, self, of, name, j) if small or self.chance(0.4) else self.make(of if of in TYPES else r.choice(TYPES), depth - 1) for j, of in enumerate(takes)))
        if self.chance(self.wrong / 4):
            return r.choice(["foo(%s)", "count(%s)", "lower(%s)", "max(%s)", "abs(%s)", "now(%s)", "int4(%s)", "%s between 1 and 2", "row(%s)", "array[%s]", "@ %s", "sum(distinct %s)", "nowhere.f(%s)",
                             "%s collate \"C\"", "%s operator(pg_catalog.+) 1", "%s operator(public.+) 1", "%s operator(nowhere.+) 1", "%s ^ 2", "%s ~ 'a'", "~ %s", "%s similar to 'a'", "(%s).x", "%s[1]",
                             "%s = any (array[1])", "%s in (select 1)", "%s && 1", "now(*)", "count()", "count(*)", "coalesce(default, %s)"]).replace("%s", sub())
        if t == "bool":
            return self.condition(depth, sub)
        if t in NUMBERS:
            if self.chance(0.12):
                return r.choice("+-") + " " + sub()
            return "%s %s %s" % (sub(self.near(t)), r.choice("++--**//%"), sub(self.near(t)))
        if t in TEXTS:
            a, b = (t, r.choice(TYPES)) if self.chance(0.4) else ("text", "text")
            if self.chance(0.5):
                a, b = b, a
            return "%s || %s" % (sub(a), sub(b))
        if t == "timestamptz" and self.chance(0.1):
            return r.choice(["least(now(), '2001-01-01')", "nullif(now(), current_timestamp)", "least(current_timestamp(0), '2001-01-01')", "least(transaction_timestamp(), localtimestamp, '1999-01-01 00:00')"])
        return self.leaf(t)

    def condition(self, depth, sub):
        r = self.r
        maybe = lambda: "not " if self.chance(0.35) else ""
        k = r.random()
        if k < 0.22:
            op = r.choice([" and ", " or "])
            return op.join(sub() for _ in range(r.randint(2, 4)))
        if k < 0.3:
            return "not " + sub()
        if k < 0.36:
            return "%s is %s%s" % (sub(), maybe(), r.choice(["true", "false", "unknown"]))
        of = r.choice(TYPES)
        if k < 0.44:
            return "%s is %snull" % (sub(of), maybe())
        if k < 0.5:
            return "%s is %sdistinct from %s" % (sub(of), maybe(), sub(self.near(of)))
        if k < 0.6:
            n = r.choice([1, 2, 3, 4, 8, 9, 12]) if self.chance(0.5) else r.randint(1, 3)
            return "%s %sin (%s)" % (sub(of), maybe(), ", ".join(self.leaf(self.near(of)) if n > 3 or self.chance(0.6) else sub(self.near(of)) for _ in range(n)))
        if k < 0.7:
            return "%s %sbetween %s%s and %s" % (sub(of), maybe(), r.choice(["", "", "symmetric "]), sub(self.near(of)), sub(self.near(of)))
        if k < 0.78:
            tail = " escape " + r.choice(["'\\'", "''", "'x'", "'%'", "'ab'", "'é'", "null", sub("text")]) if self.chance(0.3) else ""
            if self.chance(0.5):
                p = lit(r.choice(PATTERNS)) if self.chance(0.8) else sub("text")
                return "%s %s %s" % (sub(self.near("text")), r.choice(["~", "~*", "!~", "!~*"]), p) if self.chance(0.8) else "%s %ssimilar to %s%s" % (sub(self.near("text")), maybe(), p, tail)
            return "%s %s%s %s%s" % (sub(self.near("text")), maybe(), r.choice(["like", "ilike"]), sub("text"), tail)
        return "%s %s %s" % (sub(of), r.choice(COMPARE), sub(self.near(of)))

    def aggregate(self, t, depth):
        r = self.r
        self.aggregates = self.chance(self.wrong / 2)
        k = r.random()
        tail = " filter (where %s)" % self.make("bool", depth) if self.chance(0.2) else ""
        if t in ("int4", "int8") and k < 0.4:
            s = r.choice(["count(*)", "count(%s)" % self.make(r.choice(TYPES), depth)])
        elif t in NUMBERS and k < 0.8:
            s = "%s(%s)" % (r.choice(["sum", "avg"]), self.make(r.choice(NUMBERS), depth))
        else:
            s = "%s(%s)" % (r.choice(["min", "max"]), self.make(t, depth))
        self.aggregates = True
        return s + tail


# What isn't exact: stock takes these from the C library, and ours may differ in the last digits.
# `date_part` of an interval adds up floats in stock, and gives the nearest one here.
ROUGH = ("date_part sin cos tan cot asin acos atan sinh cosh tanh asinh acosh atanh atan2 sind cosd tand cotd asind acosd atand atan2d exp ln log log10 pow power dexp dpow dlog1 dlog10 "
         "cbrt dcbrt erf erfc degrees radians ^ ||/").split()
SPECIAL = {
    "format": ["%s", "%s %s", "%I", "%L", "%-5s|", "%5s|", "%2$s %1$s", "%*s|", "%1$*2$s", "%%", "%", "%x", "%5", "%0$s", "%-*s|", "%3$s", "%é", "%*1s", "%99999999999s", "a%sb%Ic"],
    "unistr": ["\\0061b", "\\+000061", "\\u0061", "\\U00000061", "\\\\", "\\", "\\zz", "\\d83d\\de00", "\\d83d", "\\0000", "\\u12", "é\\00e9"],
}
PARTS = ["year", "month", "day", "hour", "minute", "second", "epoch", "dow", "doy", "week", "quarter", "isoyear", "isodow", "century", "decade", "millennium", "millisecond", "microseconds", "julian", "timezone", "timezone_hour", "timezone_minute", "YEARS", "mons", "min", "h", "", "x"]
ZONES = ["UTC", "+05:30", "-3", "EST5EDT,M3.2.0,M11.1.0", "<+0530>-5:30", "15", "-08:00:30", "nowhere/x", "Europe/Paris", "america/New_York", "MSK", "Europe/Moscow", "Australia/Lord_Howe", "LMT", "Africa/Casablanca"]
SPECIAL.update({n: PARTS for n in ("date_part", "date_trunc", "extract")})
SPECIAL.update(timezone=ZONES)
SPECIAL_AT = {("encode", 1): ["hex", "base64", "escape", "HEX", "base64url", "base32hex", "x", ""], ("decode", 1): ["hex", "base64", "escape", "Base64", "base64url", "base32hex", "x"],
              ("decode", 0): ["", "00ff", "0g", "YWJj", "YWI=", "YQ==", "YQ", "a b\n", "\\000abc", "\\\\", "DEADbeef", "123", "-_-_", "CPNMU===", "cpnmu", "!"], ("date_trunc", 2): ZONES, ("date_add", 2): ZONES, ("date_subtract", 2): ZONES,
              ("convert_from", 1): ["UTF8", "utf-8", "LATIN1", "SQL_ASCII", "x"], ("convert_to", 1): ["UTF8", "latin1", "iso88591", "x"], ("convert", 1): ["UTF8", "LATIN1"], ("convert", 2): ["UTF8", "LATIN1", "x"]}
PATTERNS = ["", "a", "^a", "b$", "^$", "a|b", "[a-c]+", "(a)(b)?", "\\w+", "\\d", "[[:alpha:]]", "^.{2}", "(", "a{2,1}", "\\s", "(a|b)*c", "(.)\\1", "A", "é", "%", "a%", "_b", "#\"a#\""]
for name, last in (("regexp_like", 2), ("regexp_match", 2), ("regexp_count", 3), ("regexp_instr", 5), ("regexp_substr", 4), ("regexp_split_to_array", 2), ("regexp_replace", 3), ("regexp_replace", 5), ("substring", 9), ("~", 9), ("~*", 9), ("!~", 9), ("!~*", 9)):
    SPECIAL_AT[name, 1] = PATTERNS
    SPECIAL_AT[name, last] = ["", "i", "g", "gi", "n", "x", "z", "c", "1"]
SPECIAL_AT["regexp_replace", 2] = ["", "x", "<\\1>", "\\&", "\\", "\\9"]
YEARS = [2020, 2021, 1999, 1, 0, -1, -44, 4713, -4714, 5874897, 5874898, 294276, 294277, 2147483647]
# Calls with a syntax of their own, or with named arguments.
WRITTEN = ["NET << NET", "NET <<= NET", "NET >> NET", "NET >>= NET", "NET && NET", "NET + INT", "INT + NET", "NET - INT", "NET - NET", "NET & NET", "NET | NET", "~ NET", "MAC & MAC", "MAC | MAC", "~ MAC", "set_masklen(NET, INT)", "inet_merge(NET, NET)",
           "abbrev(NET)", "text(NET)", "NET || NET", "NET + (INT)::bigint", "NET = NET", "MAC < MAC", "NET << 'x'", "'1.2.3.4' << NET", "NET - '1.2.3.4'", "inet(NET)", "cidr(NET)", "macaddr(MAC)", "macaddr8(MAC)", "trunc(MAC)",
           "extract(PART from TIMEISH)", "extract('PART' from TIMEISH)", "TIMEISH at time zone ZONE", "TIMEISH at time zone INTERVAL", "TIMEISH at local", "(DATE, DATE) overlaps (DATE, INTERVAL)", "(TIMEISH, INTERVAL) overlaps (TIMEISH, TIMEISH)", "(TIME, TIME) overlaps (TIME, INTERVAL)",
           "make_interval(days => INT)", "make_interval(INT, INT, hours => INT, secs => FLOAT)", "make_interval(weeks => INT, mins => INT)", "make_interval(day => INT)", "make_interval(years => INT, INT)", "make_interval(years => INT, years => INT)", "make_interval(INT, years => INT)", "make_interval()",
           "make_interval(INT, INT, INT, INT, INT, INT, FLOAT)", "abs(x => INT)", "substring(BYTEA from INT for INT)", "substring(BYTEA from INT)", "position(BYTEA in BYTEA)", "overlay(BYTEA placing BYTEA from INT for INT)", "overlay(BYTEA placing BYTEA from INT)", "trim(both BYTEA from BYTEA)", "trim(leading BYTEA from BYTEA)",
           "TIMEISH + INTERVAL", "TIMEISH - INTERVAL", "TIMEISH - TIMEISH", "INTERVAL + TIMEISH", "DATE + INT", "DATE - INT", "DATE + TIME", "DATE - DATE", "TIME - TIME", "INTERVAL * FLOAT", "FLOAT * INTERVAL", "INTERVAL / FLOAT", "- INTERVAL", "INTERVAL * INT", "BYTEA || BYTEA", "BYTEA like BYTEA", "BYTEA not like BYTEA",
           "current_date is null", "localtime is null", "current_date - current_date", "current_date = now()::date", "localtime(0) = localtime(0)", "pg_typeof(current_date)::text", "TIMEISH + 'TEXTISH'", "'TEXTISH' + TIMEISH", "TIMEISH - 'TEXTISH'", "TIME + DATE", "date_trunc('PART', TIMEISH)", "date_bin(INTERVAL, TIMEISH, TIMEISH)", "age(TIMEISH, TIMEISH)", "substring('foobar' from 'o(.)')", "substring('foobar' similar 'f#\"%#\"r' escape '#')", "'abc' similar to 'a%'", "'abc' not similar to '_b_' escape '#'"]
SHAPES = ["", "a", "abc", "ABC abc", "héllo wörld", "日本語", "  a b  ", "abcabcabc", "a,b,,c", "ǅ ß ŉ İ", "O'Neil", "a\\b", "%s", "MiXed_Case-3rd o'clock", "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", "😀a", "\t x \n", "bc", ",", "b", "xyz", "select", "é", "ΑΣ ας Σ", "ǆ ﬁ", "ÀÉÎ x"]
COUNTS = [0, 1, 2, 3, 4, 5, 7, 10, 31, 32, 63, 64, 65, 100, 1000, -1, -2, -3, -5, -100, 97, 233, 26085, 55296, 57344, 1114111, 1114112, 2147483647, -2147483648]
WIDE = [2147483648, 4294967296, 9223372036854775807, -9223372036854775808, 9223372036854775806, 1000000007, -6700417, 48, 18]
NUMERICS = ["0", "1", "-1", "2", "0.5", "-0.5", "1.5", "2.5", "-2.5", "10", "100", "0.1", "0.001", "123.456", "-123.456", "1.2500", "9999.9999", "1e10", "1e-10", "1e100", "1e-100", "12345678901234567890.123456789", "3.00", "0.00",
            "99999999999999999999", "2.718281828459045", "0.9999999999", "1.0000000001", "-7", "7.5", "1e200", "6e3", "-6000", "5e2", "NaN", "Infinity", "-Infinity", "0.000000000000000123", "144", "1e-20", "15241578750190521"]
FLOATS = ["0", "-0", "1", "-1", "0.5", "-0.5", "0.25", "1.5", "2.5", "-2.5", "3.5", "30", "45", "60", "90", "120", "135", "180", "270", "360", "-30", "-90", "-405", "1000", "1e10", "1e-10", "1e300", "-1e300", "1e-300", "5e-324", "1.7976931348623157e308",
          "NaN", "Infinity", "-Infinity", "0.1", "0.7071067811865476", "0.8660254037844386", "2.718281828459045", "3.141592653589793", "709.7", "710", "-745", "-746", "20", "1e22", "123456.789", "0.49999999999999994", "2", "8", "27", "-27", "100"]


def ours():
    """The functions and operators we have: a name, what it takes, and what it gives."""
    text = open("pkg/expr/catalog.blood", encoding="utf-8").read()
    # Those that ask about the database have none to ask here.
    have = set(re.findall(r'\("([^"]+)", \.(?!Asks)', open("pkg/calls/calls.blood", encoding="utf-8").read()))
    codes = re.search(r'OURS = "(.*?)"', open("scripts/expr_catalog.py", encoding="utf-8").read())[1].split()[:-2]
    kinds = [m for m in re.findall(r'TypeInfo \{ name: "((?:[^"\\]|\\.)*)"', text)]
    named_code = lambda c: codes[int(c)] if int(c) < len(codes) else kinds[int(c)] if int(c) < len(kinds) else ""
    functions = []
    for line in re.search(r'const FUNCTIONS: str = """\n(.*?)\n    """', text, re.S)[1].splitlines():
        name, flags, result, args, variadic, _, _, source = line.split()
        if source in have and flags[0] == "f":
            takes = [] if args == "-" else [named_code(a) for a in args.split(",")]
            functions.append((name, takes, named_code(result), variadic != "-"))
    names = [(m[0], int(m[1])) for m in re.findall(r'Named \{ name: "((?:[^"\\]|\\.)*)", first: (\d+) \}', text)]
    operators = [(name, None, None, None) for name, _ in names if name not in ("||", "~~", "~~*", "!~~", "!~~*")]
    return functions, operators


def is_todays(f):
    """`age(x)` counts from today, and the two sides have different clocks."""
    return f[0] == "age" and len(f[1]) == 1


def argument(r, m, t, name, place):
    if t in ("any", "anyelement") or t not in TYPES:
        t = r.choice(TYPES)
    k = r.random()
    if k < 0.03:
        return "null"
    if k < 0.06:
        return "null::" + named(t)
    if k < 0.12:
        return m.wrap(m.make(r.choice(TYPES) if r.random() < 0.3 else t, 1))
    if k < 0.25:
        return m.column(t)
    bare = r.random() < 0.3
    if (name, place) in SPECIAL_AT and (t in TEXTS or not name.startswith("regexp_")):
        s = lit(r.choice(SPECIAL_AT[name, place]))
    elif name.startswith("make_") and place == 0 and t == "int4":
        return "(%d)" % r.choice(YEARS)
    elif t in TEXTS:
        s = lit(r.choice(SPECIAL[name]) if name in SPECIAL and place == 0 else r.choice(SHAPES))
    elif t in ("int2", "int4", "int8"):
        n = r.choice(COUNTS + (WIDE * 3 if t == "int8" else []))
        return "(%d)::%s" % (n, t) if not bare and t != "int4" else "(%d)" % n if n < 0 else str(n)
    elif t == "numeric":
        s = lit(r.choice(NUMERICS) if r.random() < 0.7 else "%s%d.%d" % (r.choice(["", "-"]), r.randrange(10 ** r.randint(1, 25)), r.randrange(10 ** r.randint(1, 25))))
    elif t in ("float8", "float4"):
        s = lit(r.choice(FLOATS) if r.random() < 0.7 else repr(r.choice([r.uniform(-1, 1), r.uniform(-720, 720), math.exp(r.uniform(-700, 700))])))
        if t == "float4" and abs(float(s.strip("'"))) > 3e38 or t == "float4" and 0 < abs(float(s.strip("'"))) < 1e-37:
            s = "'1.5'"
    else:
        s = lit(r.choice(LITERALS[t]))
    return s if bare else "%s::%s" % (s, named(t))


def written(r, m):
    small = lambda: str(r.choice([0, 1, 2, 3, 12, 29, 31, 59, 60, 100, 2147483647])) if r.random() < 0.8 else "(-%d)" % r.choice([1, 2, 30, 2147483648])
    makes = {"PART": lambda: r.choice([p for p in PARTS if p]), "TIMEISH": lambda: argument(r, m, r.choice(["timestamp", "timestamptz", "date", "date", "time", "interval"]), "", 0), "TIME": lambda: argument(r, m, "time", "", 0),
             "DATE": lambda: argument(r, m, "date", "", 0), "INTERVAL": lambda: argument(r, m, "interval", "", 0), "ZONE": lambda: lit(r.choice(ZONES)), "INT": small, "FLOAT": lambda: argument(r, m, "float8", "", 0),
             "NET": lambda: argument(r, m, r.choice(["inet", "inet", "cidr"]), "", 0), "MAC": lambda: argument(r, m, r.choice(["macaddr", "macaddr8"]), "", 0),
             "BYTEA": lambda: argument(r, m, "bytea", "", 0), "TEXTISH": lambda: r.choice(LITERALS["interval"] + LITERALS["date"])}
    return re.sub(r"[A-Z]{3,}", lambda x: makes[x[0]](), r.choice(WRITTEN))


EXACT = {}


def find_exact():
    for f in ours()[0]:
        if f[0] not in ROUGH and not is_todays(f):
            EXACT.setdefault(f[2], []).append(f)


def make_calls(seed, count):
    r = random.Random(seed)
    functions, operators = ours()
    functions = [f for f in functions if not is_todays(f)]
    names = sorted({f[0] for f in functions})
    out = [q for q in make(0, 0) if not q.startswith("q\t")]
    for i in range(count):
        m = Maker(r, T)
        m.wrong = 0
        row = r.randrange(len(ROWS))
        if r.random() < 0.25:
            call = written(r, m)
        elif r.random() < 0.2:
            op = r.choice(operators)[0]
            t = r.choice(NUMBERS + ["text", r.choice(TYPES)])
            left = argument(r, m, t, op, 1) + " " if r.random() < 0.75 else ""
            call = "%s%s %s" % (left, op, argument(r, m, m.near(t) if r.random() < 0.7 else r.choice(["int4", t]), op, 1))
        else:
            name = r.choice(names)
            _, takes, _, variadic = r.choice([f for f in functions if f[0] == name])
            if variadic:
                takes = takes[:-1] + [r.choice(TYPES) for _ in range(r.randint(0, 5))]
            if r.random() < 0.05:
                takes = [r.choice(TYPES) for _ in range(r.randint(0, 4))]
            shown = "pg_catalog." + name if r.random() < 0.03 else name
            call = "%s(%s)" % (shown, ", ".join(argument(r, m, t, name, j) for j, t in enumerate(takes)))
        k = r.random()
        if k < 0.9:
            query = "select %s from t" % call
        elif k < 0.95:
            query = "select id from t where %s is not null" % call
        else:
            query = "select id from t where %s = %s" % (call, call)
        out.append("\t".join(["q", str(row), esc(query)]))
    return out


def same_but_rounding(query, stock, ours):
    """Is the only difference in the last digits, in a query with something that isn't exact?"""
    if not any(re.search(r"(?<!\w)%s\(" % w if w[0].isalpha() else re.escape(w), query) for w in ROUGH):
        return False
    a, b = stock.split("\t"), ours.split("\t")
    if len(a) != len(b) or a[:1] != ["ok"] or b[:1] != ["ok"]:
        return False
    for x, y in zip(a, b):
        if x != y:
            try:
                x, y = float(x), float(y)
            except ValueError:
                return False
            if not math.isclose(x, y, rel_tol=1e-14, abs_tol=1e-300):
                return False
    return True


def mangled(r, query):
    """The query with a word of its expression taken out, doubled, or swapped for another."""
    m = re.match(r"(select id from t where |select |values )(.*?)( from t.*)?$", query, re.S)
    if not m:
        return query
    before, query, after = m[1], m[2], m[3] or ""
    words = re.findall(r"'[^']*'|[\w.$]+|::|[^\w\s]+|\s+", query)
    for _ in range(r.randint(1, 2)):
        i, j = r.randrange(len(words)), r.randrange(len(words))
        words[i] = r.choice(["", words[i] + " " + words[i], words[j]])
    return before + "".join(words) + after


def make(seed, count):
    find_exact()
    r = random.Random(seed)
    out = []
    ask = lambda *a: out.append("\t".join([a[0]] + [esc(str(x)) for x in a[1:]]))
    for row in ROWS:
        ask("row", "t", *row)
    for row in OTHERS:
        ask("row", "o", *row)
    for t, values in SAMPLES.items():
        ask("sample", t, *values)
    # No question asks for one, but stock can take a parameter for it, as in `$1 - 'a'::text`.
    for t in ("json", "jsonb"):
        ask("sample", t, '{"a": 1, "b": [1.0, null]}', "[]", '"a"')
    for zone in ("EST5EDT4,M3.2.0,M11.1.0", "<+0530>-5:30"):
        ask("zone", zone)
        for rows, query, params in CHOSEN:
            ask("q", rows, query, *params)
    chosen = len(out)
    for i in range(count):
        if i % 400 == 0:
            ask("zone", r.choice(["UTC", "UTC", "EST5EDT4,M3.2.0,M11.1.0", "<+0530>-5:30"]))
        row = r.randrange(len(ROWS))
        depth = r.choice([1, 1, 2, 2, 3, 4])
        k = r.random()
        t = r.choice(TYPES + ["bool"] * 6)
        if k < 0.35:
            ask("q", row, "select %s from t" % Maker(r, T).make(t, depth))
        elif k < 0.52:
            m = Maker(r, T)
            conditions = r.choice([" and ", " and ", " or "]).join(m.wrap(m.make("bool", depth - 1)) for _ in range(r.choice([1, 2, 3])))
            ask("q", "all", "select id from t where %s" % conditions)
        elif k < 0.7:
            n = r.randint(1, 3)
            m = Maker(r, T, n)
            types = ["%s %d" % (r.choice(["-", "-", "-", r.choice(TYPES)]), r.randrange(60)) for _ in range(n)]
            if r.random() < 0.6:
                ask("q", row, "select %s from t" % ", ".join(m.make(r.choice(TYPES), depth) for _ in range(r.randint(1, 2))), *types)
            else:
                ask("q", "all", "select id from t where %s" % m.make("bool", depth), *types)
        elif k < 0.82:
            m = Maker(r, T, 0, True)
            having = " having " + m.make("bool", depth) if r.random() < 0.15 else ""
            ask("q", r.choice(["all", "none", row, row]), "select %s from t%s" % (", ".join(m.make(r.choice(NUMBERS + TYPES), depth) for _ in range(r.randint(1, 2))), having))
        elif k < 0.9:
            c, of = r.choice(T[1:-1])
            m = Maker(r, T)
            ask("q", row, "update t set %s = %s returning %s" % (c, m.make(of if r.random() < 0.6 else r.choice(TYPES), depth), c))
        elif k < 0.92:
            m = Maker(r, [])
            tail = " limit %s" % m.make(r.choice(["int8", "int4", "int2", "text"]), depth - 1)
            if r.random() < 0.4:
                tail = " offset %s%s" % (m.make("int8", depth - 1), tail)
            ask("q", "all", "select id from t" + tail)
        elif k < 0.94:
            m = Maker(r, [("x." + n, of) for n, of in T] + [("o." + n, of) for n, of in O] + T[1:-1] + O[1:] + [("t.id", "int4"), ("id", "int4")])
            ask("q", row, "select %s from t%s, o" % (m.make(t, depth), r.choice([" x", " x", "", " as txt"])))
        elif k < 0.96:
            m = Maker(r, [])
            of = r.choice(TYPES)
            ask("q", "none", "values %s" % ", ".join("(%s)" % m.make(m.near(of), depth - 1) for _ in range(r.randint(1, 4))))
        elif k < 0.98:
            of = r.choice(TYPES)
            name = r.choice(NAMES[of])
            ask("q", "none", "create table x (a int, d %s default %s)" % (name, "(%s)" % Maker(r, [("a", "int4")] if r.random() < 0.1 else []).make(of, depth)))
        else:
            columns = r.sample(T, 5)
            m = Maker(r, columns)
            ask("q", "none", "create table x (%s, check (%s))" % (", ".join("%s %s" % (n, named(of)) for n, of in columns), m.make("bool", depth)))
    for i, q in enumerate(out):
        if i >= chosen and q.startswith("q\t") and "$" not in q and r.random() < 0.04:
            f = q.split("\t")
            out[i] = "\t".join([f[0], f[1], esc(mangled(r, unesc(f[2])))])
    # Every row's table is in a schema of its own.
    return [re.sub(r"\br3\.t\b", "r%s.t" % q.split("\t")[1], q) for q in out]


class Stock:
    def __init__(self):
        import psycopg
        self.pq = psycopg.pq
        self.conn = self.pq.PGconn.connect(b"host=127.0.0.1 user=postgres dbname=postgres client_encoding=UTF8")
        assert self.conn.status == self.pq.ConnStatus.OK, self.conn.error_message
        self.conn.notice_handler = None
        self.tables = {"all": [], "none": []}
        self.names = {str(v): k for k, v in {**OID, **ARRAY_OID, "record": 2249}.items()}
        self.must("set plan_cache_mode = force_generic_plan")
        self.must("set timezone = 'UTC'")
        self.samples = {}
        self.schema = None

    def must(self, sql):
        r = self.conn.exec_(sql.encode())
        if r.status not in (self.pq.ExecStatus.TUPLES_OK, self.pq.ExecStatus.COMMAND_OK):
            raise SystemExit("%s: %s" % (sql, r.error_message))
        return r

    def failed(self, r):
        if r.status in (self.pq.ExecStatus.TUPLES_OK, self.pq.ExecStatus.COMMAND_OK):
            return None
        D = self.pq.DiagnosticField
        get = lambda f: (r.error_field(f) or b"").decode("utf8", "replace")
        return "err\t" + "\t".join(esc(get(x)) for x in (D.SQLSTATE, D.MESSAGE_PRIMARY, D.MESSAGE_DETAIL, D.MESSAGE_HINT)) + "\t" + (get(D.STATEMENT_POSITION) or "0")

    def fill(self):
        """Every row in a schema of its own, and all of them together."""
        rows, self.rows = self.rows, None
        columns = lambda cs: ", ".join("%s %s%s" % (n, {"vc": "varchar(5)", "ch": "char(4)"}.get(n, named(of)), " not null" if n == "nn" or n == "id" and cs is T else "") for n, of in cs)
        values = lambda row: "(%s)" % ", ".join("null" if v == NULL else lit(v) for v in row)
        for name, some in [("all", rows["t"]), ("none", [])] + [(str(i), [row]) for i, row in enumerate(rows["t"])]:
            self.must('drop schema if exists "r%s" cascade' % name)
            self.must('create schema "r%s"' % name)
            for table, cs, given in (("t", T, some), ("o", O, rows["o"])):
                self.must('create table "r%s".%s (%s)' % (name, table, columns(cs)))
                if given:
                    self.must('insert into "r%s".%s values %s' % (name, table, ", ".join(map(values, given))))
        self.must("analyze")
        # A whole row of a table has the table's own type.
        r = self.must("select t.oid, t.typarray from pg_type t join pg_class c on c.oid = t.typrelid where c.relkind = 'r' and c.relnamespace::regnamespace::text ~ '^\"?r'")
        for i in range(r.ntuples):
            self.names.update({r.get_value(i, 0).decode(): "record", r.get_value(i, 1).decode(): "_record"})

    rows = {"t": [], "o": []}

    def answer(self, q):
        f = [unesc(x) for x in q.split("\t")]
        if f[0] == "row":
            self.rows[f[1]].append(f[2:])
            return "ok"
        if f[0] == "sample":
            self.samples[f[1]] = f[2:]
            return "ok"
        if f[0] == "zone":
            self.must("set timezone = " + lit(f[1]))
            return "ok"
        if self.rows:
            zone = self.must("show timezone").get_value(0, 0).decode()
            self.must("set timezone = 'UTC'")
            self.fill()
            self.must("set timezone = " + lit(zone))
        if self.schema != f[1]:
            self.schema = f[1]
            self.must('set search_path = "r%s"' % f[1])
        writes = not f[2].startswith(("select", "values"))
        if writes:
            self.must("begin")
        try:
            return self.query(f[2], f[3:])
        finally:
            if writes:
                self.must("rollback")

    def query(self, sql, params):
        given, params = params, ""
        if given:
            oids = [0 if p.startswith("-") else OID[p.split(" ")[0]] for p in given]
            r = self.conn.prepare(b"", sql.encode(), oids)
            if self.failed(r):
                return self.failed(r)
            r = self.conn.describe_prepared(b"")
            types = [self.names.get(str(r.param_type(i)), "?") for i in range(r.nparams)]
            some = lambda t, i: self.samples[t][i % len(self.samples[t])] if t in self.samples else NULL
            values = [some(t, int(p.split(" ")[1])) for t, p in zip(types, given)]
            r = self.conn.exec_prepared(b"", [None if v == NULL else v.encode() for v in values])
            params = ",".join(types)
        else:
            r = self.conn.exec_(sql.encode())
        if self.failed(r):
            return self.failed(r)
        if sql.startswith("create"):
            if " default " not in sql:
                return "ok"
            r = self.conn.exec_(b"insert into x default values returning d")
            if self.failed(r):
                return self.failed(r)
            return "ok\t" + self.value(r, 0, 0)
        out = ["ok", params] + ["%s/%d" % (self.names.get(str(r.ftype(i)), "?"), r.fmod(i)) for i in range(r.nfields)]
        out += [self.value(r, i, j) for i in range(r.ntuples) for j in range(r.nfields)]
        return "\t".join(out)

    def value(self, r, i, j):
        v = r.get_value(i, j)
        # Half a character, which stock makes of a "char" cast to bpchar.
        return NULL if v is None else esc(v.decode("utf8", "replace"))


def compare(cases, stock, ours):
    assert len(cases) == len(stock) == len(ours), (len(cases), len(stock), len(ours))
    seen, bad, reasons = Counter(), [], Counter()
    zone = ""
    for q, s, o in zip(cases, stock, ours):
        f = q.split("\t")
        if f[0] == "zone":
            zone = f[1]
        if f[0] != "q":
            continue
        kind = s.split("\t")[1] if s.startswith("err") else "ok"
        if o.startswith("err\t0A000\t") and "not supported yet" in o:
            seen["refused"] += 1
            reasons[re.sub(r"\S* (.) \S*$", r"\1", o.split("\t")[2])[:60]] += 1
        else:
            seen[kind] += 1
            if s != o and s.startswith("err") and o.startswith("err") and s.split("\t")[1] == o.split("\t")[1]:
                seen["the same SQLSTATE in other words"] += 1
            elif s != o and o.startswith("err\t42883\tcould not identify a comparison function for type xid"):
                seen["refused before any row is read"] += 1
            elif s.startswith("ok") and o.startswith("err\t22003\tresult is out of range") and "ffff:ffff" in f[2] and (" - " in f[2] or "inetmi(" in f[2]):
                seen["a distance too great for bigint, which stock gets wrong"] += 1
            elif s.startswith("err\t22P05\t") and o.startswith("err\t22023\t") and "key must not be null" in o:
                seen["the first of two mistakes in an object's keys and values"] += 1
            elif s.startswith("err\t2201B\t") and o.startswith("ok") and re.search(r" (or|and|case|when) ", f[2]):
                seen["a bad pattern that no row gets to, which stock reads for its plan"] += 1
            elif s.startswith("err\t22") and o.startswith("err\t22") and re.search(r" (or|and) ", f[2]):
                seen["the first of two mistakes in conditions"] += 1
            elif s.startswith("ok") and o.startswith("err\t22008\ttimestamp out of range") and "overlaps(" in f[2] and " and " in f[2]:
                seen["a mistake in a condition that stock checks last"] += 1
            elif s.startswith("ok") and o.startswith("err\t22P02\tinvalid input syntax for type macaddr") and "macaddr" in f[2]:
                seen["a card address that only C's sscanf takes"] += 1
            elif s.startswith("err\t22") and o.startswith("ok") and re.search(r"\[null\]|_extract_path(_text)?\(.*, null\b", f[2]):
                seen["a mistake in a value that a null path or subscript is used on"] += 1
            elif s.startswith(("ok", "err\t22")) and o.startswith("err\t22008\ttimestamp out of range") and re.search(r"\btz\b|timestamptz", f[2]) and re.search(r"\b(date|time)\b", f[2]):
                seen["the day of the first instants where it isn't one that a date can be"] += 1
            elif "input of anonymous composite types is not implemented" in s + o and s.startswith("err") and o.startswith("err"):
                seen["the first of two mistakes with a record"] += 1
            elif s.startswith("err\t4") and o.startswith("err\t42883\tcould not identify a comparison function for type record"):
                seen["the first of two mistakes with a record"] += 1
            elif s.startswith("ok") and f[1] != "all" and o.startswith("err\t42883\tcould not identify a comparison function for type record"):
                seen["refused before any row is read"] += 1
            elif s.startswith("err\t22") and o.startswith("err\t22") and "overlaps(" in f[2]:
                seen["the first of two mistakes in an OVERLAPS"] += 1
            elif s.startswith(("err\t42P08", "err\t42P18")) and o.startswith("err\t22P02"):
                seen["the first of two mistakes with a parameter"] += 1
            elif s.startswith("err\t22003\tinvalid octet value in \"macaddr\"") and o.startswith("err\t22P02\tinvalid input syntax for type macaddr"):
                seen["a bad card address, for another reason"] += 1
            elif re.match(r'err\t22023\ttime zone ".*" not recognized', s) and o.startswith("err\t22008\tdate/time field value out of range"):
                seen["a bad time, for another reason"] += 1
            elif s != o and same_but_rounding(f[2], s, o):
                seen["last digits differ"] += 1
            elif s != o and "\ufffd" not in s:
                bad.append("%s\n  zone  %s\n  stock %s\n  ours  %s" % (q[:900], zone, s[:500], o[:500]))
    for b in sorted(bad, key=len)[:40]:
        print(b)
    print("compared: %s" % ", ".join("%s %d" % x for x in seen.most_common()))
    print("refused as unsupported: %s" % "; ".join("%s (%d)" % x for x in reasons.most_common(40)))
    print("differences: %d" % len(bad))
    return len(bad)


def sample(count, cases, stock, ours):
    taken, out, zone, place = Counter(), [], None, None
    chosen = {re.sub(r"\br3\.t\b", "r%s.t" % c[0], c[1]) for c in CHOSEN}
    kinds = {n: {"int2": "int4", "int8": "int4", "varchar": "text"}.get(t, t) for n, t in T + O}
    for q, s, o in zip(cases, stock, ours):
        f = q.split("\t")
        if f[0] == "zone":
            zone, place = (q, s), q
            continue
        if f[0] != "q":
            out += [q, s]
            continue
        a = s.split("\t")
        words = [kinds.get(w, w) for w in re.findall(r"[a-z]\w*|[^\w\s'().,]+", f[2])]
        # Keeps what shows something new: a kind of mistake, or two words next to each other.
        mistake = re.sub("|".join(KINDS), "T", re.sub(r'"[^"]*"', "X", " ".join(a[1:4])))
        new = list(zip(words, words[1:])) if a[0] == "ok" else [(mistake, n) for n in range(5)]
        if "not supported yet" in o:
            continue
        if f[2] in chosen:
            new = [(q, place)]
        elif s != o or len(q) + len(s) > 400:
            continue
        if all(taken[n] >= count for n in new):
            continue
        for n in new if a[0] == "ok" else [n for n in new if taken[n] < count][:1]:
            taken[n] += 1
        if zone:
            out += zone
            zone = None
        out += [q, s]
    print("\n".join(out))


if __name__ == "__main__":
    command, *args = sys.argv[1:]
    if command == "make":
        write(args[2], make(int(args[0]), int(args[1])))
    elif command == "functions":
        write(args[2], make_calls(int(args[0]), int(args[1])))
    elif command == "arrays":
        write(args[2], [q for q in make(0, 0) if not q.startswith("q\t")] + questions(int(args[0]), int(args[1]), len(ROWS)))
    elif command == "json":
        asked = json_questions.questions(random.Random(int(args[0])), int(args[1]))
        write(args[2], [q for q in make(0, 0) if not q.startswith("q\t")] + ["\t".join(["q", rows, esc(q)]) for rows, q in asked])
    elif command == "patterns":
        asked, zone = [q for q in make(0, 0) if not q.startswith("q\t")], None
        for z, q in pattern_questions.questions(random.Random(int(args[0])), int(args[1])):
            asked += [] if z == zone else ["zone\t" + z]
            asked.append("\t".join(["q", "0", esc(q)]))
            zone = z
        write(args[2], asked)
    elif command == "ask":
        s = Stock()
        write(args[1], [s.answer(q) for q in read(args[0])])
    elif command == "compare":
        sys.exit(1 if compare(*map(read, args)) else 0)
    elif command == "sample":
        sample(int(args[0]), *map(read, args[1:]))
