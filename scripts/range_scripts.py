"""Range bounds, comparison, arrays and index keys for sql_diff.py."""

CHOSEN = [
    ["select int4range(1, 2147483647, '[]')", "select int8range(9223372036854775807, null, '()')",
     "select int4range(1, 2, null)", "select numrange(1, 2, '[[')", "select daterange('infinity','infinity','[]')"],
    ["select a * b, a + b, range_merge(a, b) from (select '[1.0,2.50]'::numrange a, '[1.00,2.5]'::numrange b) t",
     "select '[1,4]'::int4range - '[2,3]'::int4range", "select '(1,2)'::numrange + '(2,3)'::numrange"],
    ["select encode(array_send(array[int4range(1,2),null,'empty'::int4range]),'hex')",
     "select encode(array_send('[0:1]={\"[1.00,2.5]\",\"(,)\"}'::numrange[]),'hex')"],
    ["create type place as (street text, number int)", "create type stretch as range (subtype = float8)",
     "create table shaped (id int primary key, home place, length stretch)",
     "insert into shaped values (1, ('Main', 5), '[1,2]')",
     "select home, length, lower(length), upper(length), length @> 1.5::float8 from shaped",
     "select t.typname,t.typtype,t.typcategory,t.typalign,r.rngsubtype,r.rngsubopc,r.rngconstruct2,r.rngconstruct3 from pg_type t join pg_range r on t.oid=r.rngtypid where t.typname='stretch'",
     "select p.proname,p.prosrc,p.proargtypes,pg_get_function_result(p.oid),pg_get_function_arguments(p.oid) from pg_proc p where p.proname='stretch' order by p.pronargs",
     "prepare bounds(float8,float8) as select stretch($1,$2,'[]')", "execute bounds(1,3)",
     "select stretch(1,2,null)", "select stretch(null,2,'[]'), public.stretch(1,null)",
     "select '[1,2]'::stretch * '[2,4]'::stretch", "select stretch(1,2,'()')"],
    ["create type steps as range (subtype = integer)", "create table t (a steps default steps(1,2,'()'))",
     "insert into t default values", "select a,isempty(a),pg_typeof(a),pg_typeof(array[a]) from t",
     "alter type steps rename to stair", "insert into t default values", "select distinct a,pg_typeof(a) from t"],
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


CUSTOM = {**dict(TYPES.values()),
    "int2": ["-32768", "-1", "0", "1", "32767"],
    "float4": ["-Infinity", "-1", "-0", "0", "0.5", "Infinity", "NaN"],
    "float8": ["-Infinity", "-5", "-0", "0", "2.25", "Infinity", "NaN"],
    "time": ["00:00", "10:23:04.050", "12:00", "24:00"],
    "interval": ["-1 day", "0", "20 seconds", "1 day", "30 days", "1 month"],
    "boolean": ["false", "true"],
    "uuid": ["00000000-0000-0000-0000-000000000000", "11111111-2222-3333-4444-555555555555", "ffffffff-ffff-ffff-ffff-ffffffffffff"],
    "bytea": ["a", "aa", "b", "z"],
    "oid": ["0", "1", "2345", "4294967295"],
    "inet": ["10.0.0.0/8", "10.0.0.1", "127.0.0.1", "::1"],
    "cidr": ["10.0.0.0/8", "10.0.0.0/16", "127.0.0.1/32", "::1/128"],
    "macaddr": ["00:00:00:00:00:00", "00:01:02:03:04:05", "ff:ff:ff:ff:ff:ff"],
    "macaddr8": ["00:00:00:00:00:00:00:00", "00:01:02:03:04:05:06:07", "ff:ff:ff:ff:ff:ff:ff:ff"],
}


def script(r):
    if r.randrange(2):
        subtype, words = r.choice(list(CUSTOM.items()))
        name = "span"
        setup = [f"create type {name} as range (subtype = {subtype})"]
    else:
        name = r.choice(list(TYPES))
        subtype, words = TYPES[name]
        setup = []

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
    return setup + [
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
