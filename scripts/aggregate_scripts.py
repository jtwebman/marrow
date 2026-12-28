"""Scripts about aggregates that collect their rows for sql_diff.py."""

ROWS = [
    "create table t (id int primary key, a int, b text, c numeric, ar int[], j json, jb jsonb, x xid, f float8, p char(3), v varchar(4), ts timestamp, tz timestamptz, d date, by bytea, bo bool, n name, ta text[])",
    "insert into t values (1, 1, 'x', 1.0, '{1,2}', '1', '{\"b\":1,\"a\":[1.50,\"q\"]}', '1', 0.1, 'q', 'v', '2020-01-01', '2020-01-01 12:00+02', '2020-01-01', '\\x00ff', true, 'nn', '{a,\"b c\"}')",
    "insert into t values (2, 1, null, 1.00, '{3,4}', '{\"a\" : 1}', '[]', '1', 'nan', null, '', 'infinity', null, '2020-02-02', '', false, '', '{null,\"\"}')",
    "insert into t values (3, 2, 'y\"\\', null, '{5,6}', null, 'null', '2', '-0', 'r s', null, null, '2020-01-01', null, null, null, 'm', '{\"a\\\"b\",\"c,d\"}')",
    "insert into t values (4, 2, 'x', 1, null, null, null, null, null, 'q  ', 'é', null, null, null, 'k', true, null, null)",
    "insert into t values (5, null, e'\\t\\u0001', 1e30, '{{1},{2}}', '\"s\"', '\"s\"', '7', 1e300, null, null, '0001-01-01 BC', null, 'infinity', 'l', null, 'm', '{}')",
]

COLLECTED = ["array_agg(%s)", "json_agg(%s)", "jsonb_agg(%s)", "json_agg_strict(%s)", "jsonb_agg_strict(%s)"]
COLUMNS = ["id", "a", "b", "c", "j", "jb", "x", "f", "p", "v", "ts", "tz", "d", "by", "bo", "n"]

CHOSEN = [
    # every type
    ROWS + ["select %s from t" % ", ".join(f % c for f in COLLECTED) for c in COLUMNS]
    + ["select %s from t" % ", ".join(f % c for f in COLLECTED[1:]) for c in ("ar", "ta")]
    + ["select json_object_agg(id, %s), jsonb_object_agg(id, %s), json_object_agg_strict(id, %s), jsonb_object_agg_strict(id, %s) from t" % (c, c, c, c) for c in COLUMNS + ["ar", "ta"]]
    + ["select json_object_agg(%s, id), jsonb_object_agg(%s, id) from t where %s is not null" % (c, c, c) for c in COLUMNS + ["ar", "ta"]]
    + ["select string_agg(%s, ',') from t" % c for c in COLUMNS + ["ta"]],
    ROWS + [
        # string_agg
        "select string_agg(b, ','), string_agg(b, null), string_agg(b, id::text), string_agg(null, ','), string_agg(b, '') from t", "select string_agg(b, ', ') from t where id > 9", "select string_agg(by, '\\xaa'), string_agg(by, null), string_agg(by, by) from t",
        "select string_agg('x', 'y') from t", "select string_agg(null, null)", "select string_agg('a'::bytea, ',')", "select string_agg(id, ',') from t", "select string_agg(b) from t", "select string_agg(b, ',', ',') from t", "select string_agg(id::text, a::text) from t", "select string_agg(b, 1) from t",
        "select a, string_agg(id::text, '-') from t group by a order by a", "select string_agg(v, p) from t", "select length(string_agg(b || 'zz', ',')) from t", "select string_agg(b, ',') filter (where a = 1), string_agg(b, ',') filter (where false) from t",
        # array_agg
        "select array_agg(ar) from t where id < 4", "select array_agg(ar) from t", "select array_agg(ar) from t where id > 4", "select array_agg(ar) from t where id > 2", "select array_agg(ta) from t where id < 4", "select array_agg(ta) from t where id = 5", "select array_agg(ar) from t where id > 9",
        "select a, array_agg(id), array_agg(b) from t group by a order by a", "select array_agg(array[id, a]) from t", "select array_agg(array[array[id, a], array[a, id]]) from t", "select (array_agg(id))[2], array_length(array_agg(id), 1), cardinality(array_agg(id)) from t", "select array_agg('{{{{{{1}}}}}}'::int[]) from t",
        "select array_agg('x')", "select array_agg(null)", "select array_agg('x'::text), array_agg(null::int)", "select array_agg(*) from t", "select array_agg() from t", "select array_agg(id, a) from t", "select array_agg(ar) from (values ('[2:3]={1,2}'::int[]), ('[2:3]={1,2}')) x(ar)",
        "select array_agg(ar) from (values ('[2:3]={1,2}'::int[]), ('{1,2}')) x(ar)", "select array_agg(id) = '{1,2,3,4,5}', array_agg(id) || 6, 3 = any(array_agg(id)) from t", "select array_agg(id) from t having cardinality(array_agg(id)) > 4", "select array_agg(id) from t having cardinality(array_agg(id)) > 5",
        "select array_agg(id + a) filter (where a is not null) from t", "select array_agg(1 / (a - 1)) from t", "select array_agg(sum(id)) from t", "select id from t where array_agg(id) = '{1}'", "select id from t group by id having array_agg(id) = '{1}'", "select array_agg(id) from t group by a order by 1", "select array_agg(random()) is null from t",
        # JSON
        "select json_agg('x')", "select json_agg(null)", "select jsonb_agg(null)", "select json_agg(1), jsonb_agg(true), json_agg('x'::text), json_agg(null::int)", "select json_object_agg(b, id) from t", "select jsonb_object_agg(b, id) from t", "select json_object_agg_strict(b, null::int) from t", "select jsonb_object_agg_strict(b, null::int) from t",
        "select json_object_agg(a, id), jsonb_object_agg(a, id) from t where a > 0", "select json_object_agg('a', 'b'), jsonb_object_agg('a', 'b'), json_object_agg('a', null), jsonb_object_agg('a', null)", "select json_object_agg(id) from t", "select json_object_agg(null, 1)", "select jsonb_object_agg(null, 1)",
        "select json_agg_strict(b), jsonb_agg_strict(b) from t where b is null", "select json_object_agg_strict(id, b), jsonb_object_agg_strict(id, b) from t where b is null", "select json_agg(b), jsonb_agg(b), json_object_agg(id, b), jsonb_object_agg(id, b), json_agg_strict(b) from t where false",
        "select a, json_agg(id), jsonb_agg(jb), json_object_agg(id, jb) from t group by a order by a", "select json_agg(json_build_object('id', id, 'b', b)), jsonb_agg(jsonb_build_object('id', id, 'b', b)) from t", "select json_build_object('all', json_agg(id)) from t", "select jsonb_agg(id) -> 1, jsonb_object_agg(id, b) ->> '1' from t",
        "select coalesce(json_agg(id) filter (where id > 9), '[]') from t", "select json_agg(array[b, v]), jsonb_agg(array[array[id, 1], array[a, 2]]) from t",
        "select id, (select json_agg(json_build_object('id', y.id)) from t y where y.a = t.a) from t order by id", "select id, array(select y.id from t y where y.a = t.a), (select array_agg(y.id) from t y where y.a = t.a) from t order by id",
        "select x.a, x.ids from (select a, array_agg(id) as ids from t group by a) x order by a", "select (select array_agg(t.id)) from t", "select a, count(*) from t group by a having json_agg(id)::text = '[1, 2]'", "select array_agg(id), array_agg(id), array_agg(a) from t",
        # rows of VALUES
        "select sum(x), array_agg(x), string_agg(x::text, '+') from (values (1), (2), (3)) v(x)", "select y, json_agg(x) from (values (1, 'a'), (2, 'b'), (3, 'a')) v(x, y) group by y order by y", "values (1), (2) order by count(*)", "select count(*) from (values (1), (2)) v",
        # into tables
        "create table u (k int primary key, ids int[], names text, doc jsonb)", "insert into u select a, array_agg(id), string_agg(b, ','), jsonb_agg(c) from t where a > 0 group by a returning *", "update u set ids = (select array_agg(id) from t where a = k) where k = 1 returning *",
        "select k, unnest from u, unnest(ids)", "select bool_and(bo) from t", "select t.a, array_agg(t.id) from t join u on u.k = t.a where t.a = 1 group by t.a",
    ],
]
