"""Range bounds, comparison, arrays and index keys for sql_diff.py."""

CHOSEN = [
    ["select int4range(1, 2147483647, '[]')", "select int8range(9223372036854775807, null, '()')",
     "select int4range(1, 2, null)", "select numrange(1, 2, '[[')", "select daterange('infinity','infinity','[]')"],
    ["select a * b, a + b, range_merge(a, b) from (select '[1.0,2.50]'::numrange a, '[1.00,2.5]'::numrange b) t",
     "select '[1,4]'::int4range - '[2,3]'::int4range", "select '(1,2)'::numrange + '(2,3)'::numrange"],
    ["select encode(array_send(array[int4range(1,2),null,'empty'::int4range]),'hex')",
     "select encode(array_send('[0:1]={\"[1.00,2.5]\",\"(,)\"}'::numrange[]),'hex')"],
    ["select rngtypid::regtype, rngsubtype::regtype, rngconstruct2::oid, rngconstruct3::oid, rngcanonical, rngsubdiff from pg_range order by rngtypid"],
]

TYPES = {
    "int4range": ("integer", ["-2147483648", "-1", "0", "1", "2", "3", "2147483646"]),
    "int8range": ("bigint", ["-9223372036854775808", "-1", "0", "4294967297", "9223372036854775806"]),
    "numrange": ("numeric", ["-Infinity", "-3.000", "0", "0.00", "1.234", "1.2340", "Infinity", "NaN"]),
    "daterange": ("date", ["-infinity", "1999-12-31", "2000-01-01", "2000-02-29", "2000-03-01", "infinity"]),
    "tsrange": ("timestamp", ["-infinity", "2000-01-01", "2000-01-01 00:00:00.000001", "2000-02-01", "infinity"]),
    "tstzrange": ("timestamptz", ["-infinity", "1999-12-31 19:00-05", "2000-01-01 00:00+00", "2000-02-01", "infinity"]),
}


def script(r):
    name = r.choice(list(TYPES))
    subtype, words = TYPES[name]

    def item(text):
        return f"'{text}'::{subtype}" if text else "null"

    def span():
        if r.randrange(8) == 0:
            return f"'empty'::{name}"
        lo, hi = sorted(r.choices(words, k=2), key=words.index)
        lo = lo if r.randrange(4) else ""
        hi = hi if r.randrange(4) else ""
        left, right = r.choice(["[]", "[)", "(]", "()"])
        if r.randrange(2):
            return f"'{left}{lo},{hi}{right}'::{name}"
        return f"{name}({item(lo)}, {item(hi)}, '{left}{right}')"

    values = ", ".join(f"({i}, {span()}, {span()})" for i in range(r.randint(4, 15)))
    point = item(r.choice(words))
    other = span()
    return [
        f"create table t (id int, a {name}, b {name}, primary key(a, id))",
        "create index ix on t (b range_ops desc, id)",
        f"insert into t values {values}",
        "select id, a, b, lower(a), upper(b), lower_inc(a), upper_inc(b), lower_inf(a), upper_inf(b), isempty(a) from t order by a, id",
        "select id, a = b, a < b, a && b, a @> b, a <@ b, a -|- b, a << b, a >> b, a &< b, a &> b, range_cmp(a,b) from t order by b desc, id",
        f"select id, a @> {point}, {point} <@ b, range_merge(a,b), a * b, array[a,b,null] from t order by id",
        f"select id, a, encode(range_send(a), 'hex') from t where a >= {other} order by a, id",
        f"update t set a = a * {other} where b && {other}",
        "select id, a, b from t order by a, id",
        "select a+b from t where id=1",
        "select a-b from t where id=2",
    ]
