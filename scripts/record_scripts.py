"""Scripts about JSON as rows for sql_diff.py: json_to_record, json_to_recordset, json_populate_record and their kin."""

import json

CHOSEN = [
    [
        'select * from json_to_record(null) as x(a int, b text)',
        'select * from jsonb_to_record(null) as x(a int, b text)',
        'select * from json_to_recordset(null) as x(a int)',
        'select * from json_to_record(\'{"a":1}\')',
        'select * from json_to_record(\'{"a":1}\') x(a)',
        'select * from json_to_record(\'{"a":1}\') with ordinality as x(a int)',
        'select * from json_to_record(\'{"a":1}\') with ordinality',
        'select * from rows from (json_to_record(\'{"a":1}\') as (a int), json_to_recordset(\'[{"b":1},{"b":2}]\') as (b text)) with ordinality as x(p, q)',
        'select * from rows from (json_to_record(\'{"a":1}\'), json_to_recordset(\'[{"b":1},{"b":2}]\')) as x(a int)',
        'select * from rows from (json_to_record(\'{"a":1}\')) as x(a int)',
        'select * from rows from (json_to_record(\'{"a":1}\') as (a int)) as (a int)',
        'select * from generate_series(1,2) as x(a int)',
        "select * from json_each('{}') as x(a int)",
        "select * from unnest('{1}'::int[], '{2}'::int[]) as x(a int)",
        "select * from rows from (unnest('{1}'::int[], '{2}'::int[]) as (a int))",
        'select * from json_to_record(\'{"a":1}\') as x(a int, a int)',
        'select * from json_to_record(\'{"a":1}\') as x(a setof int)',
        'select * from json_to_record(\'{"a":1}\') as x(a nosuch)',
        'select * from json_to_record(\'{"a":1}\') as x(a void)',
        'select * from json_to_record(\'{"a":1}\') as x(a unknown)',
        'select * from json_to_record(\'{"a":1}\') as x(a int collate "C")',
        'select * from json_to_record(\'{"a":1}\') as x(a record)',
        'select json_to_record(\'{"a":1}\')',
        'select json_to_recordset(\'[{"a":1}]\')',
        'select * from json_to_record(\'{"a":1,"b":[1, 2],"c":"x","d":{"a" :1},"e":true,"f":null, "g":1e3}\') as (a text, b text, c text, d text, e text, f text, g text)',
        'select * from jsonb_to_record(\'{"a":1,"b":[1, 2],"c":"x","d":{"a" :1},"e":true,"f":null, "g":1e3}\') as (a text, b text, c text, d text, e text, f text, g text)',
        'select * from json_to_record(\'{"a":1,"b":[1, 2],"c":"x","d":{"a" :1},"e":true,"f":null, "g":"\\u0041\\n"}\') as (a jsonb, b json, c json, d json, e json, f json, g json)',
        'select * from jsonb_to_record(\'{"a":1,"b":[1, 2],"c":"x","d":{"a" :1},"e":true,"f":null, "g":"\\u0041\\n"}\') as (a jsonb, b json, c json, d json, e json, f json, g json)',
        'select f is null, g from jsonb_to_record(\'{"a":1,"b":[1, 2],"c":"x","d":{"a" :1},"e":true,"f":null, "g":"\\u0041\\n"}\') as (f jsonb, g jsonb)',
        'select json_to_record.a from json_to_record(\'{"a":1}\') as (a int)',
        'select * from (json_to_record(\'{"a":1}\') as (a int) join (select 1) y on true)',
        "select * from json_to_record('[]') as (a int)",
        "select * from json_to_record('1') as (a int)",
        "select * from jsonb_to_record('[]') as (a int)",
        "select * from jsonb_to_record('1') as (a int)",
        "select * from json_to_recordset('{}') as (a int)",
        "select * from json_to_recordset('1') as (a int)",
        "select * from json_to_recordset('[1]') as (a int)",
        "select * from json_to_recordset('[[]]') as (a int)",
        "select * from json_to_recordset('[null]') as (a int)",
        "select * from jsonb_to_recordset('{}') as (a int)",
        "select * from jsonb_to_recordset('1') as (a int)",
        "select * from jsonb_to_recordset('[1]') as (a int)",
        "select * from jsonb_to_recordset('[null]') as (a int)",
        'select * from json_to_recordset(\'[{"a":1},{"a":"x"}]\') as (a int) limit 1',
        'select * from json_to_record(\'{"a":[]}\') as (a int[])',
        'select * from json_to_record(\'{"a":[[],[]]}\') as (a int[])',
        'select * from json_to_record(\'{"a":[[],[1]]}\') as (a int[])',
        'select * from json_to_record(\'{"a":[[1],[]]}\') as (a int[])',
        'select * from json_to_record(\'{"a":[[1],2]}\') as (a int[])',
        'select * from json_to_record(\'{"a":[2,[1]]}\') as (a int[])',
        'select * from json_to_record(\'{"a":[2,[1]]}\') as (a text[])',
        'select * from jsonb_to_record(\'{"a":[2,[1]]}\') as (a text[])',
        'select * from json_to_record(\'{"a":[[1],{"a":1}]}\') as (a text[])',
        'select * from json_to_record(\'{"a":[{"a":1},[1], null, "x", "NULL", 1.50]}\') as (a text[])',
        'select * from json_to_record(\'{"a":{"a":1}}\') as (a text[])',
        'select * from json_to_record(\'{"a":"{1,2}"}\') as (a int[])',
        'select * from json_to_record(\'{"a":"[3:4]={1,2}"}\') as (a int[])',
        'select * from json_to_record(\'{"a":"x"}\') as (a int[])',
        'select * from json_to_record(\'{"a":1}\') as (a int[])',
        'select * from jsonb_to_record(\'{"a":1}\') as (a int[])',
        'select * from jsonb_to_record(\'{"a":[[1],2]}\') as (a int[])',
        'select * from json_to_record(\'{"a":[[[[[[[1]]]]]]]}\') as (a int[])',
        'select * from json_to_record(\'{"a":[[[[[[1]]]]]]}\') as (a int[])',
        'select * from json_to_record(\'{"a":[[1,2],[3,4]]}\') as (a int[][][])',
        'select * from json_to_record(\'{"a":[1,2]}\') as (a int2vector)',
        'select * from json_to_record(\'{"a":"1 2"}\') as (a int2vector)',
        'select * from json_to_record(\'{"a":"1 2"}\') as (a oidvector)',
        'select * from json_to_record(\'{"a":["ab","c"],"b":"abc","c":"abc","d":["abcd"], "e":1.555, "f":[1.555,2]}\') as (a char(3)[], b varchar(2))',
        'select * from json_to_record(\'{"a":["ab","c"],"b":"ab ","c":"ab"}\') as (a char(3)[], b varchar(2), c char(4))',
        'select * from json_to_record(\'{"e":1.555, "f":[1.555,2],"g":"2020-01-01T10:11:12.345678Z"}\') as (e numeric(5,2), f numeric(5,1)[], g timestamptz(2))',
        'select * from json_to_record(\'{"a":true,"b":"true","c":1,"d":"yes"}\') as (a bool,b bool, c bool, d bool)',
        'select * from json_to_record(\'{"a":1.0}\') as (a int)',
        'select * from json_to_record(\'{"a":1e2}\') as (a int)',
        'select * from jsonb_to_record(\'{"a":1e2, "b":1.0}\') as (a int)',
        'select * from jsonb_to_record(\'{"a":1e2, "b":1.0}\') as (b int)',
        'select * from json_to_record(\'{"a":1,"a":2}\') as (a int)',
        'select * from json_to_record(\'{"a":1,"a":null}\') as (a int)',
        'select * from json_to_record(\'{"a":1,"\\u0061":3}\') as (a int)',
        'select * from json_to_record(\'{"A":1,"a ":3}\') as (a int, "A" int, "a " int)',
        'select * from json_to_record(\'{"a":"\\u0000"}\') as (b int)',
        'select * from json_to_recordset(\'[{"a":1},{"a":"\\ud800"}]\') as (a int)',
        'select * from json_to_record(\'{"a":"now"}\') as (a regclass)',
        'select * from json_to_record(\'{"a":"pg_class","b":["pg_class"], "c":"int4"}\') as (a regclass, b regclass[], c regtype)',
        'select * from json_to_record(\'{"a":"x", "b":["x","y"], "c":12, "d":[1,true]}\') as (a "char", b name[], c name, d text[])',
        'select * from json_to_record(\'{"a":["x", {"a":  1}, null, [1]]}\') as (a json[])',
        'select * from json_to_record(\'{"a":["x", {"a":  1}, null, [1]]}\') as (a jsonb[])',
        'select * from jsonb_to_record(\'{"a":["x", {"a":  1}, null, [1]]}\') as (a json[])',
        'select * from json_to_record(\'{"a":"{\\"b\\":1}"}\') as (a json)',
        'select * from json_to_record(\'{"a":"{\\"b\\":1}"}\') as (a jsonb)',
        'select * from json_to_record(\'{"a":"{\\"b\\":1}"}\') as (a json[])',
        'select * from json_to_record(\'{"a":["a,b","c\\"d", ""]}\') as (a text[])',
        'select * from json_to_record(\'{"a":"\\\\x41","b":["\\\\x41"]}\') as (a bytea, b bytea[])',
        'select * from json_to_record(\'{"a":" 12 ","b":""}\') as (a int, b text)',
        'select * from json_to_record(\'{"b":""}\') as (b int)',
        "select * from json_to_record('{}') as (b int)",
        "select * from json_to_recordset('[]') as (b int)",
        'select * from json_to_recordset(\'[{},{"b":1}]\') as (b int)',
        'select * from (values (1,\'[{"b":1},{"b":2}]\'::json),(2,null),(3,\'[]\')) v(i,j), json_to_recordset(j) as x(b int)',
        'select * from (values (1,\'{"b":1}\'::json),(2,null),(3,\'{}\')) v(i,j) left join lateral json_to_record(j) as x(b int) on true',
        'select x.b collate "C" from json_to_record(\'{}\') as x(b text collate "nosuch")',
        'select * from json_to_record(\'{"b":1}\') as x(b int) where b = 1 for update',
        'select * from json_to_record(\'{"b":1}\') as (b int) as y',
        'select x from json_to_record(\'{"b":1}\') as x(b int)',
        'select x from json_to_record(\'{"b":1,"c":2}\') as x(b int, c int)',
        'select count(*) from json_to_recordset(\'[{},{"b":1}]\') as (b int)',
        'select pg_typeof(b), * from json_to_recordset(\'[{},{"b":1}]\') as (b varchar(3))',
    ],
    [
        'create table people(id int, name text, tags int[], gone int)',
        'alter table people drop column gone',
        'select * from json_populate_record(null::people, null)',
        'select * from json_populate_record(null::people, \'{"id":1,"tags":[1,2]}\')',
        'select * from json_populate_recordset(null::people, \'[{"id":1,"tags":[1,2]},{"id":2,"name":[1, 2]}]\') with ordinality',
        'select * from json_populate_recordset(null::people, null)',
        "select * from json_populate_record(null, '{}')",
        "select * from json_populate_record(null::int, '{}')",
        'select * from json_populate_record(null::record, \'{"a":1}\') as x(a int)',
        'select * from json_populate_record(null::record, \'{"a":1}\')',
        'select * from json_populate_record(null::people, \'{"a":1}\') as x(a int)',
        'select json_populate_record(null::people, \'{"id":1}\')',
        "select * from json_populate_recordset(null::people,'{}')",
        "select * from jsonb_populate_recordset(null::people,'{}')",
        "select * from jsonb_populate_record(null::people,'[]')",
        'select * from (values (1,\'{"b":1}\'::json),(2,null),(3,\'{}\')) v(i,j) left join lateral json_populate_record(null::people, j) x on true',
        "select json_populate_record(null::people, '{}', true)",
        'select * from json_populate_record(base := null::people, from_json := \'{"id":4}\', use_json_as_text := true)',
        'select * from json_populate_record(null::people, from_json => \'{"id":4}\')',
        'select * from json_populate_record(cast(null as public.people), from_json => \'{"id":4}\')',
        'select * from json_populate_record(null::people[], \'{"id":4}\')',
        'select * from json_populate_record(null::nosuch, \'{"id":4}\')',
        'select * from json_populate_record((select null::people), \'{"id":4}\')',
        'select * from json_populate_record((1,\'x\',\'{4}\')::people, \'{"id":4}\')',
        "create type mood as enum ('sad', 'ok')",
        "create schema other",
        "create table other.p (m mood, \"A b\" char(3) collate \"C\", ms mood[], n numeric(4, 1) not null default 5)",
        "create table nothing ()",
        "select * from json_populate_record(null::other.p, '{\"m\": \"ok\", \"A b\": \"x\", \"ms\": [\"sad\", null], \"n\": 1.25}')",
        "select x.*, x.n + 1 from jsonb_populate_recordset(cast(null as other.p), '[{\"n\": 1}, {\"A b\": \"toolong\"}]') x",
        "select x.n from jsonb_populate_recordset(null::other.p, '[{\"n\": 1.26}, {}, {\"n\": null}]') as x(p, q, r)",
        "select * from json_populate_recordset(null::nothing, '[{\"n\": 1}, {}]')",
        "select count(*) from json_populate_recordset(null::nothing, '[{\"n\": 1}, {}]')",
        "select * from json_populate_record(null::pg_catalog.record, '{\"a\": 1}') as x(a int)",
        "select * from rows from (json_populate_record(null::other.p, '{\"n\": 1}'), json_populate_recordset(null::record, '[{\"n\": 1}, {}]') as (n text)) with ordinality",
        "insert into other.p select * from json_populate_recordset(null::other.p, '[{\"m\": \"ok\", \"n\": 7}, {\"m\": \"sad\", \"n\": 8}]') returning *",
        "insert into other.p select * from json_populate_recordset(null::other.p, '[{\"m\": \"ok\"}]')",
        "prepare q (json) as select * from json_populate_record(null::people, $1)",
        "execute q ('{\"id\": 5, \"name\": \"x\"}')",
        "alter table people rename column name to called",
        "execute q ('{\"id\": 5, \"called\": \"x\"}')",
        "alter table people add column more int",
        "execute q ('{\"id\": 5, \"more\": 1}')",
        "drop table people",
        "execute q ('{\"id\": 5}')",
        "drop type other.p",
        "drop type if exists nothing",
        "alter type nothing add value 'x'",
        "alter type other.p rename to x",
        "select null::nothing",
        "create table bad (x nothing)",
    ],
    [
        "create type mood as enum ('sad', 'ok')",
        "select * from json_to_record('{\"a\": [1, 2], \"b\": [], \"c\": [null]}') as x(a int2vector)",
        "select * from json_to_record('{\"a\": [1, 2], \"b\": [], \"c\": [null]}') as x(b oidvector)",
        "select * from json_to_record('{\"a\": [1, 2], \"b\": [], \"c\": [null]}') as x(c int2vector)",
        "create table k (a int primary key, b text, c numeric(5, 1) default 7, d int[])",
        "insert into k select * from json_to_recordset('[{\"a\": 1, \"b\": \"x\"}, {\"a\": 2, \"c\": 1.25, \"d\": [1, 2]}]') as x(a int, b text, c numeric, d int[])",
        "insert into k (b, a) select b, a from jsonb_to_recordset('[{\"a\": 3, \"b\": \"x\"}, {\"a\": 1, \"b\": \"y\"}]') as x(a int, b text) on conflict (a) do update set b = excluded.b returning *",
        "update k set b = x.b from json_to_recordset('[{\"a\": 3, \"b\": \"new\"}, {\"a\": 9, \"b\": \"y\"}]') as x(a int, b text) where k.a = x.a returning k.*",
        "delete from k using json_to_recordset('[{\"a\": 1}]') as x(a int) where k.a = x.a",
        "select * from k order by a",
        "select * from json_to_record('{\"a\": \"sad\", \"b\": [\"ok\", null]}') as x(a mood, b mood[])",
        "select * from json_to_record('{\"a\": \"glad\"}') as x(a mood)",
        "select x.a, max(x.b) from jsonb_to_recordset('[{\"a\": \"b\", \"b\": 1}, {\"a\": \"B\", \"b\": 2}, {\"a\": \"b\", \"b\": 3}]') as x(a text collate \"C\", b int) group by x.a order by x.a",
        "select a < b from json_to_record('{\"a\": \"a\", \"b\": \"B\"}') as x(a text collate \"C\", b text collate \"POSIX\")",
        "select * from json_to_record('{\"a\": \"1 day 2:03:04.567\", \"b\": \"3 years 4 days\"}') as x(a interval(1), b interval year)",
    ],
]

# What a value may look like for each type: mostly right, in both forms of JSON.
WORDS = {
    "int": ["1", "-5", "0", '"7"', '" 12 "', "2147483647"],
    "bigint": ["1", "-5", '"9223372036854775807"', "4294967296"],
    "smallint": ["1", '"-32768"'],
    "numeric": ["1.50", "-0", "1e3", '"NaN"', "12345678901234567890.5", '" 1.0 "'],
    "numeric(5, 2)": ["1.555", "-2", '"3.1"', "1e2"],
    "real": ["1.5", "1e10", '"-inf"'],
    "double precision": ["0.1", "1e-5", '"nan"', "3"],
    "text": ['"x"', '""', '"a b, c"', '"\\u00e9\\n\\"q\\\\"', "1.50", "true", "[1,  2]", '{"b":  1}', '"null"'],
    "varchar(4)": ['"abc"', '"ab     "', "12", '"\\u00e9\\u00e9"'],
    "char(3)": ['"ab"', '""', "7", '"abc "'],
    "bpchar": ['"ab "', "1"],
    "name": ['"ab"', "1"],
    '"char"': ['"a"', "3"],
    "bool": ["true", "false", '"yes"', '"t"', "1", '"off"'],
    "date": ['"2020-02-29"', '"infinity"', "20200301"],
    "time": ['"10:11:12.5"', '"04:05 PM"'],
    "timestamp": ['"2020-01-01T10:11:12.345678"', '"2020-01-01"'],
    "timestamp(1)": ['"2020-01-01T10:11:12.345678"'],
    "timestamptz": ['"2020-01-01T10:11:12+02"', '"2020-06-01 00:00"'],
    "interval": ['"1 day 02:03"', '"P1Y"', '"-1 mon"'],
    "uuid": ['"a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11"'],
    "bytea": ['"\\\\x4142"', '"ab"'],
    "json": ["1.50", '"a\\u0041\\n"', "[1,  {\"a\": null}]", '{"b":1,  "a": [ ]}', "true", '"{}"'],
    "jsonb": ["1.50", '"a\\u0041\\n"', "[1,  {\"a\": null}]", '{"b":1,  "a": [ ], "b": 2}', "false", "1e2", '"{}"'],
    "int2vector": ['"1 2"', '""'],
    "mood": ['"sad"', '"ok"', '"so so"'],
}
ANYTHING = ["1", "1.0", "1e2", '"x"', '""', "true", "[]", "{}", "[1]", "[[1], 2]", '{"a": 1}', '"{1,2}"', '"{"', "99999999999999999999", '"2020-13-01"']
NAMES = ["a", "b", "c", "A", "a b", "\u00e9", "id", "x" * 63]
LISTED = [t for t in WORDS if t not in ("int2vector", '"char"')]


def spaced(r, text):
    return r.choice(["", "", "", " ", "\n  "]) + text


def escaped(r, name):
    """A key, with some of its letters written as escapes."""
    return '"%s"' % "".join("\\u%04x" % ord(c) if r.random() < 0.05 else c for c in name)


def one(r, t):
    if r.random() < 0.12:
        return "null"
    return r.choice(ANYTHING) if r.random() < 0.006 else r.choice(WORDS[t])


def array(r, t, dims=None):
    k = r.random()
    if dims is None and k < 0.08:
        return '"{}"' if k < 0.03 else json.dumps("{%s}" % ", ".join("null" for _ in range(r.randint(1, 3))))
    if dims is None and k < 0.1:
        return r.choice(["[[], []]", "[[[]]]", "[ ]"])
    if dims is None:
        dims = [r.choice([1, 2, 3, 0] if n == 0 else [1, 2]) for n in range(r.choice([1, 1, 1, 2, 2, 3]))]
    if not dims:
        return one(r, t)
    n = dims[0] + (r.random() < 0.004)
    return "[%s]" % ",".join(spaced(r, array(r, t, dims[1:])) for _ in range(n))


def value(r, t):
    if t.endswith("[]"):
        return "null" if r.random() < 0.1 else r.choice(ANYTHING) if r.random() < 0.006 else array(r, t[:-2])
    return one(r, t)


def record(r, columns):
    pairs = []
    for name, t in columns:
        if r.random() < 0.85:
            pairs.append((name, value(r, t)))
        if r.random() < 0.06:
            pairs.append((name, value(r, t)))
    for _ in range(r.choice([0, 0, 1, 2])):
        name = r.choice(NAMES + ["other", "", "x" * 64])
        if name not in [n for n, _ in columns]:
            pairs.append((name, r.choice(ANYTHING)))
    r.shuffle(pairs)
    return "{%s}" % ",".join(spaced(r, escaped(r, n)) + spaced(r, ":") + spaced(r, v) for n, v in pairs)


def defined(r):
    names = r.sample(NAMES, r.choice([1, 2, 3, 3, 4, 5, 8]))
    return [(n, r.choice(LISTED) + "[]" if r.random() < 0.25 else r.choice(list(WORDS))) for n in names]


def shown(name):
    return name if name.isascii() and name.isalpha() and name.islower() else '"%s"' % name


def definitions(r, columns):
    text = lambda t: any(t.startswith(x) for x in ("text", "varchar", "char(", "bpchar"))
    collated = lambda t: r.choice([' collate "C"', ' collate "default"', ""]) if text(t) and r.random() < 0.2 else ""
    return "(%s)" % ", ".join("%s %s%s" % (shown(n), t, collated(t)) for n, t in columns)


def quoted(text):
    return "'%s'" % text.replace("'", "''")


def records(r, columns, many):
    """A document, or null, for one row or for many."""
    if r.random() < 0.03:
        return r.choice(["null", "'[]'", "'{}'", "'1'", "'[1]'", "'null'"])
    if not many:
        return quoted(spaced(r, record(r, columns)))
    rows = [record(r, columns) for _ in range(r.choice([0, 1, 2, 3, 5, 9]))]
    if r.random() < 0.02:
        rows.append(r.choice(["null", "1", "[]"]))
    return quoted("[%s]" % ",".join(spaced(r, x) for x in rows))


def call(r, columns, name, document=None):
    """One of these functions in a FROM, with its definitions and an alias."""
    kind, many = r.choice(["json", "jsonb"]), r.random() < 0.6
    f = "%s_to_record%s(%s)" % (kind, "set" if many else "", document[many] + "::" + kind if document else records(r, columns, many))
    how = r.random()
    if how < 0.15:
        return "rows from (%s as %s)%s as %s" % (f, definitions(r, columns), r.choice(["", " with ordinality"]), name)
    if how < 0.2:
        return "rows from (%s as %s, generate_series(1, 3)) as %s" % (f, definitions(r, columns), name)
    return "%s%s%s%s" % (f, r.choice([" as ", " "]), name, definitions(r, columns))


def script(r):
    out = ["create type mood as enum ('sad', 'ok', 'so so')"]
    kept = defined(r)
    out.append("create table t (n int, one text, many text)")
    for n in range(3):
        out.append("insert into t values (%d, %s, %s)" % (n, records(r, kept, False), records(r, kept, True)))
    into = [c for c in defined(r) if c[0] != "id"]
    if into:
        out.append("create table k (id int, %s)" % definitions(r, into)[1:-1])
    for _ in range(r.randint(10, 16)):
        k = r.random()
        columns = defined(r)
        some = lambda: ", ".join("x.%s" % shown(n) for n, _ in r.sample(columns, r.randint(1, len(columns))))
        if k < 0.5:
            out.append("select %s from %s" % (r.choice(["*", "*", "x.*", some()]), call(r, columns, "x")))
        elif k < 0.55:
            out.append("select count(*) from %s" % call(r, columns, "x"))
        elif k < 0.6:
            n, t = r.choice(columns)
            out.append("select %s from %s where x.%s is not null" % (some(), call(r, columns, "x"), shown(n)))
        elif k < 0.8:
            how = r.choice([", %s", " cross join lateral %s", " left join %s on true"])
            out.append("select t.n, x.* from t" + how % call(r, kept, "x", ("t.one", "t.many")))
        elif into:
            out.append("insert into k (%s) select * from %s%s" % (", ".join(shown(n) for n, _ in into), "jsonb_to_recordset(%s) as x%s" % (records(r, into, True), definitions(r, into)), r.choice(["", " returning *"])))
    if into:
        out.append("select * from k")
    return out
