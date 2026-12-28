"""Scripts for sql_diff.py about aggregates that collect their rows or want them in an order: some chosen ones, and random ones. Also about grouping sets."""
from group_scripts import made_of, shown, some_value
from join_scripts import Made, column, conditions, leaf, sources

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
    ROWS + [
        # in an order
        "select array_agg(b order by b desc), array_agg(b order by b desc nulls last), array_agg(id order by a desc, id), array_agg(b order by a, b, id) from t", "select string_agg(b, ',' order by id desc), string_agg(id::text, '' order by a nulls first, id desc) from t", "select json_agg(id order by id desc), json_object_agg(id, a order by id desc), jsonb_object_agg(a, id order by id desc) filter (where a > 0) from t",
        "select a, array_agg(id order by id desc), count(*), sum(id) from t group by a order by a", "select string_agg(b, ',' order by 1, id) from t", "select string_agg(b, ',' order by 1, id desc) from t", "select string_agg(b, ',' order by 'k', id) from t", "select string_agg(b, ',' order by nope) from t", "select array_agg(id order by x) from t", "select count(j order by j) from t",
        "select array_agg(id order by jb, id), array_agg(id order by ar, id), array_agg(id order by ta desc, id) from t", "select array_agg(b order by b using <) from t", "select array_agg(a order by sum(id)) from t", "select max(id order by id), min(b order by id), sum(f order by id), avg(c order by c) from t", "select array_agg(id order by 1 / (a - 1)) from t", "select array_agg(1 / (a - 1) order by id) from t",
        "select array_agg(id order by id) from t where id > 9", "select a, array_agg(id order by id) from t where id > 9 group by a", "select array_agg(id order by id) from t having false", "select array_agg(id order by id) from t having count(*) = 5", "select array_agg(id order by id) from t limit 0", "select array_agg(id order by id) from t offset 1", "select array_agg(1 order by 2)", "select 1 where false having array_agg(1 order by 1) is null",
        "select array_agg(p order by p, id), string_agg(p, '|' order by p, id), string_agg(p, '|' order by p desc, id desc) from t", "select array_agg(b order by b collate \"C\", id) from t", "select array_agg(id order by random()) is null from t",
        # DISTINCT
        "select count(distinct a), count(distinct b), count(distinct c), count(distinct f), count(distinct p), count(distinct jb), count(distinct ar), count(distinct bo), count(distinct by), count(distinct tz) from t", "select array_agg(distinct a), array_agg(distinct b), array_agg(distinct b order by b desc), array_agg(distinct p) from t", "select sum(distinct a), avg(distinct a), min(distinct a), max(distinct b) from t",
        "select string_agg(distinct b, ','), string_agg(distinct b, ',' order by b), string_agg(distinct v, ',' order by v desc), string_agg(distinct p, ',' order by p) from t", "select json_agg(distinct a), jsonb_agg(distinct ar order by ar desc), json_object_agg(distinct a, b) filter (where a is not null) from t", "select count(distinct a) filter (where id > 2), count(distinct (a + 1)) from t",
        "select array_agg(distinct b order by id) from t", "select string_agg(distinct b, ',' order by b, ',') from t", "select string_agg(distinct b, ',' order by 1) from t", "select string_agg(distinct b, ',' order by b collate \"C\") from t", "select array_agg(distinct a order by a + 1) from t", "select array_agg(distinct a + 1 order by a + 1 desc) from t", "select string_agg(distinct b, v order by v, b) from t",
        "select count(distinct j) from t", "select count(distinct x) from t", "select count(distinct *) from t", "select count(* order by id) from t", "select count(distinct) from t", "select count(distinct a, b) from t", "select count(distinct 'x'), count(distinct null) from t", "select json_object_agg(distinct j, a) from t", "select abs(distinct 1)", "select abs(1 order by 1)", "select abs(1 order by nope)", 
        "select a, count(distinct b), count(b), count(distinct b) = count(b) from t group by a order by count(distinct b), a", "select a from t group by a having count(distinct id) > 1 order by a", "select count(distinct a) + count(distinct a) from t", "select count(distinct a), count(a) from t", "select distinct count(distinct a) from t group by a order by 1", "select count(distinct a) from t where id > 9", "select count(distinct a) from t order by count(distinct b)",
        "select count(distinct t.a), count(distinct u.b) from t left join t u on u.id = t.id + 1", "select x, count(distinct y) from (values (1, 1), (1, 1), (1, 2), (2, null)) v(x, y) group by x order by x", "select count(distinct x) from (select a as x from t union all select id from t) q", "select id, (select array_agg(y.id order by y.id desc) from t y where y.a = t.a), (select count(distinct y.a) from t y where y.id > t.id) from t order by id",
        "with c as (select a, array_agg(id order by id desc) as ids from t group by a) select * from c order by a", "select array_agg(distinct a order by a) from t union all select array_agg(id order by id desc) from t", "create table u (k int primary key, ids int[])", "insert into u select a, array_agg(id order by id desc) from t where a > 0 group by a returning *", "insert into u select count(distinct a) + 10, null from t returning *", "select array_agg(ids order by k) from u",
        "select array_agg(ids order by k) from u where ids is not null", "select (select count(distinct t.a + v.x) from (values (1), (1), (2)) v(x)) from t order by id",
    ],
    ROWS + [
        # grouping sets
        "select a, b, count(*), sum(id) from t group by rollup(a, b) order by a, b, 3, 4", "select a, b, count(*), grouping(a, b), grouping(b, a), grouping(a) from t group by cube(a, b) order by 4, 1, 2", "select a, b, grouping(a, b), array_agg(id order by id) from t group by grouping sets ((a, b), (b), ()) order by 3, 1, 2", "select a, count(*) from t group by grouping sets (a, a) order by 1", "select a, count(*) from t group by grouping sets (a, a, ()) having grouping(a) = 0 order by 1",
        "select a, b, c, count(*), grouping(a, b, c) from t group by a, rollup(b, c) order by 5, 1, 2, 3", "select a, b, c, count(*), grouping(a, b, c) from t group by cube(a, b), rollup(c) order by 5, 1, 2, 3", "select a, b, grouping(a, b), count(*) from t group by distinct rollup(a, b), rollup(a) order by 3, 1, 2", "select a, b, grouping(a, b), count(*) from t group by all rollup(a, b), rollup(a) order by 3, 1, 2", "select a, b, grouping(a, b), count(*) from t group by grouping sets (rollup(a, b), cube(a), grouping sets ((), b)) order by 3, 1, 2, 4",
        "select a, b, v, count(*), grouping(a, b, v) from t group by rollup((a, b), v) order by 5, 1, 2, 3", "select count(*) from t group by ()", "select count(*), sum(a) from t where false group by ()", "select 1 from t group by ()", "select 1 from t where false group by ()", "select 1 from t where false group by (), ()", "select 1 from t group by grouping sets ((), ())", "select a from t group by ()", "select a, count(*) from t group by (), a order by a",
        "select a, count(*), grouping(a), sum(id), array_agg(id order by id), json_agg(a) from t where false group by grouping sets (a, (), ())", "select a, count(*) from t where false group by rollup(a)", "select a, count(*) from t where false group by (), a", "select a, count(*) from t where false group by rollup(a) having count(*) > 0", "select a, count(*) from t where false group by grouping sets ((), a, (), ()) limit 2", "select count(*) from t where false group by grouping sets ((), ()) having grouping() = 0",
        "select grouping(a) from t", "select grouping(a), a from t group by a order by a", "select grouping(b), a from t group by a", "select grouping(1), a from t group by a", "select grouping(a + 1) from t group by rollup(a)", "select grouping(a + 1), a + 1 from t group by rollup(a + 1) order by 1, 2", "select a from t where grouping(a) = 1 group by a", "select a from t group by grouping(a)", "select grouping(a) from t group by 1", "select sum(grouping(a)) from t group by a", "select grouping(sum(a)) from t group by a", "select sum(a) filter (where grouping(a) = 0) from t group by a", "select a from t join t u using (a) group by a, grouping(a)",
        "select grouping(a), count(*) from t group by rollup(a) order by grouping(a), a", "select a, sum(id) from t group by rollup(a) order by grouping(a) desc, a nulls first", "select case when grouping(a) = 1 then 'all' else a::text end as who, count(*) from t group by rollup(a) order by grouping(a), a", "select distinct grouping(a) from t group by cube(a) order by 1", "select grouping(a) + grouping(b) as level, count(*) from t group by rollup(a, b) order by 1, 2", "select a, count(*) from t group by rollup(a) having grouping(a) = 1", "select a, count(*) from t group by rollup(a) having a is null order by 2",
        "select id, a, count(*) from t group by rollup(id) order by 1", "select id, a, count(*) from t group by id, rollup(b) order by 1, 3, grouping(b)", "select id, a, grouping(b), count(*) from t group by grouping sets ((id), (id, b)) order by 1, 3", "select id, a from t group by grouping sets ((id), ())", "select a + 1, a, a + 2 from t group by rollup(a + 1, a) order by 1, 2, 3, grouping(a + 1, a)", "select coalesce(a, 0), a, grouping(a, coalesce(a, 0)) from t group by grouping sets (a, coalesce(a, 0)) order by 3, 1, 2", "select a is null, count(*) from t group by rollup(a) order by 1, 2", "select id is null, count(*) from t group by rollup(id) order by 1, 2",
        "select sum(a), avg(a), max(b), count(distinct a), string_agg(b, ',' order by b desc), a, b from t group by cube(a, b) order by a, b, grouping(a, b)", "select a, sum(a), sum(a) filter (where a > 1) from t group by rollup(a) order by a, 2", "select a, count(*) from t group by rollup(1) order by 1", "select a, b as x, count(*) from t group by rollup(1, x) order by 1, 2, 3", "select a, count(*) from t group by rollup(1, 3)", "select a, count(*) from t group by rollup(1, 2)", "select a, count(*) from t group by cube(nope)",
        "select 'k'::text, 1 + 1, count(*), grouping('k'::text, 1 + 1) from t group by rollup('k'::text, 1 + 1) order by 4", "select count(*) from t group by rollup(j)", "select ar, count(*) from t group by rollup(ar) order by 1, 2", "select p, c, count(*) from t group by cube(p, c) order by grouping(p, c), 1, 2", "select a, b from t group by rollup(a)", "select a, b, count(*) from t group by grouping sets ((a), (b)) order by 1, 2",
        "select count(*) from t group by cube(a, a, a, a, a, a, a, a, a, a, a, a, a)", "select count(*) from t group by cube(a, a, a, a, a, a, a, a), cube(a, a, a, a, a, a, a, a)", "select count(*), sum(count) from (select count(*) as count from t group by cube(a, b, c, f, p, v, ts, tz, d, by, bo, n)) q", "select count(*) from (select 1 from t group by grouping sets (cube(a, b, c, f, p, v, ts, tz, d, by, bo, n), ())) q", "select grouping(" + ", ".join(["a"] * 31) + ") from t group by rollup(a) order by 1", "select grouping(" + ", ".join(["a"] * 32) + ") from t group by a",
        "select x, count(*) from (select a, count(*) as x from t group by rollup(a)) q group by rollup(x) order by 1, 2", "select a, count(*) from t group by rollup(a) union all select id, 0 from t order by 1, 2", "select id, (select count(*) from (select 1 from t u where u.a = t.a group by rollup(u.id)) q) from t order by id", "select t.id, q.* from t, lateral (select u.a, grouping(u.a), count(*) from t u where u.id <= t.id group by rollup(u.a)) q order by 1, 3, 2", "select t.a, u.b, count(*) from t join t u on u.id = t.id group by cube(t.a, u.b) order by 1, 2, 3",
        "create table s (a int, n bigint, g int)", "insert into s select a, count(*), grouping(a) from t group by rollup(a) returning *", "with q as (select a, grouping(a) as g from t group by rollup(a)) select count(*) from q where g = 1", "select rollup(a) from t", "select 1 from t group by cube", "select a from t group by rollup()", "select a from t group by grouping sets ()", "select grouping() from t", "select (select grouping(a)) from t group by a", "select row_number, a from (select a, max(id) as row_number from t group by rollup(a)) q order by 1, 2 nulls first", "select a, count(*) from t group by rollup(a) order by a limit 2 offset 1", "select a, a from t group by rollup(a), a order by 1", "select count(*) from t group by grouping sets ((x))", "select count(*) from t group by (a, b), rollup(c) order by 1",
    ],
    ROWS + [
        # yes or no, bits, any, and statistics
        "select bool_and(bo), bool_or(bo), every(bo), bool_and(a > 0), bool_or(a > 1), every(b is null) from t", "select a, bool_or(b = 'x'), bool_and(id > 1) from t group by a having bool_or(id > 0) order by a", "select bool_and(bo), bool_or(bo) from t where false", "select bool_or(null), every(null) from t", "select bool_or(a) from t", "select bool_and(distinct bo), bool_or(bo order by id) filter (where id > 2) from t", "select coalesce(bool_or(a = 2), false) from t where id > 9", "select bool_or('t'), bool_and('nope') from t",
        "select bit_and(a), bit_or(a), bit_xor(a), bit_or(id::smallint), bit_xor(id::bigint), pg_typeof(bit_or(id::smallint)) from t", "select bit_or(c) from t", "select bit_xor(distinct a) from t", "select any_value(a order by a), any_value(b order by b desc), any_value(ar order by ar) from t where id > 1", "select any_value(a) from t where a is null", "select any_value(null) from t", "select any_value(j) from t where id = 1", "select max(any_value(a)) from t",
        "select var_pop(a), var_samp(a), variance(a), stddev(a), stddev_samp(a), stddev_pop(a) from t", "select var_pop(c), var_samp(c), variance(c), stddev(c), stddev_samp(c), stddev_pop(c) from t", "select var_pop(f), var_samp(f), variance(f), stddev(f), stddev_samp(f), stddev_pop(f) from t", "select variance(f::real), stddev(id::smallint), stddev(id::bigint * 1000000000000), pg_typeof(stddev(id)), pg_typeof(stddev(f)) from t", "select stddev(id), variance(id), stddev_pop(id), var_pop(id), stddev(f), var_pop(f) from t where id = 1", "select stddev(id), var_pop(f), corr(f, f), regr_count(f, f) from t where false", "select stddev(b) from t", "select stddev(null) from t", "select stddev(ts - ts) from t",
        "select stddev(x), var_pop(x) from (values ('nan'::numeric), (1)) v(x)", "select stddev(x), var_pop(x) from (values ('infinity'::numeric)) v(x)", "select stddev(x), var_pop(x) from (values ('infinity'::float8), (1), (2)) v(x)", "select variance(x) from (values (1e200::float8), (-1e200)) v(x)", "select variance(x), stddev(x) from (values (1e-200::numeric), (3e-200)) v(x)", "select var_pop(x), stddev_pop(x) from (values (1e60000::numeric), (0)) v(x)", "select var_pop(x) from (values (1e80000::numeric), (0)) v(x)", "select stddev(x) from (values (7.10), (7.1), (7.100)) v(x)",
        "select corr(f, id), covar_pop(f, id), covar_samp(f, id), regr_avgx(f, id), regr_avgy(f, id), regr_count(f, id) from t", "select regr_intercept(f, id), regr_r2(f, id), regr_slope(f, id), regr_sxx(f, id), regr_sxy(f, id), regr_syy(f, id) from t", "select corr(a, c), regr_count(a, c), covar_samp(a, a) filter (where id = 1) from t", "select corr(1, id), corr(id, 1), regr_r2(1, id), regr_r2(id, 1), regr_slope(id, 1), regr_intercept(1.1, id), regr_avgx(id, 0.1), regr_sxx(id, 0.1) from t", "select corr(y, x), regr_avgx(y, x), covar_pop(y, x), regr_sxy(y, x) from (values (1::float8, 'nan'::float8), (2, 1)) v(y, x)", "select corr(y, x), regr_avgx(y, x), covar_pop(y, x), regr_syy(y, x) from (values (1::float8, 'infinity'::float8), (2, 1)) v(y, x)", "select regr_sxx(x, x) from (values (1e200::float8), (-1e200)) v(x)", "select corr(x, x), regr_r2(x, -x), regr_intercept(x, x) from (values (1e-160::float8), (2e-160)) v(x)", "select corr(x, x), regr_r2(x, x) from (values (1e150::float8), (3e150)) v(x)", "select corr(b, b) from t", "select corr(f) from t", "select regr_count(distinct f, a), corr(f, id order by id) from t",
        "create table bits (b bit(3))", "select bit_or(b) from bits",
    ],
]


def grouped_by(r, by):
    """GROUP BY's list, most often with sets, and whether each value is always there."""
    texts = [x for x, _ in by]
    if r.random() < 0.55:
        return None
    some = lambda: "(%s)" % ", ".join(r.sample(texts, r.randint(0, len(texts))))
    def item(depth):
        kind = r.choice(["rollup", "cube", "sets", "one"])
        if kind == "one":
            return some() if r.random() < 0.5 else r.choice(texts)
        if kind == "sets":
            return "grouping sets (%s)" % ", ".join(item(depth + 1) if depth < 2 and r.random() < 0.3 else some() for _ in range(r.randint(1, 3)))
        inside = r.sample(texts, r.randint(1, len(texts)))
        return "%s(%s)" % (kind, ", ".join(inside))
    out = [item(0) for _ in range(r.choice([1, 1, 1, 2]))]
    # Without any, the outputs would be refused each time.
    out[0] = r.choice(["rollup(%s)", "cube(%s)", "grouping sets ((%s), ())"]) % ", ".join(r.sample(texts, len(texts))) if r.random() < 0.7 else out[0]
    return r.choice(["", "", "distinct "]) + ", ".join(out)
SPREADS = ("int", "smallint", "bigint", "numeric", "real", "float8")


def arguments(r, item):
    """A value for an aggregate that looks the same whenever it's equal, and its type."""
    x, t = made_of(r, *column(r, item)) if r.random() < 0.3 else column(r, item)
    return shown(x, t), t


def order(r, items):
    return ", ".join(x + r.choice(["", "", " desc", " nulls first", " desc nulls last"]) for x in items)


def aggregate(r, item):
    """Its rows are in an order that leaves nothing open, unless they're only counted."""
    x, t = arguments(r, item)
    y, u = arguments(r, item)
    sorts = t != "xid"
    distinct = sorts and r.random() < 0.35
    kind = r.choice(["count", "count", "best", "sum", "array", "array", "text", "json", "jsonb", "object", "truth", "bits", "any", "spread", "spread", "pair"])
    if kind == "sum" and t not in ("int", "smallint", "bigint"):
        kind = "count"
    if kind == "best" and t in ("bool", "uuid", "xid", "interval") or kind == "text" and not sorts:
        kind = "count"
    if kind == "truth":
        return "%s(%s %s)" % (r.choice(["bool_and", "bool_or", "every"]), x, r.choice(["is null", "is not null"] + (["= " + some_value(r, t)] if sorts and t != "done" else [])))
    if kind == "bits" and t in ("int", "smallint", "bigint"):
        return "%s(%s%s)" % (r.choice(["bit_and", "bit_or", "bit_xor"]), "distinct " if distinct else "", x)
    # What floats give depends on the order they're added in.
    if kind == "spread" and t in SPREADS:
        return "%s(%s%s order by %s)" % (r.choice(["var_pop", "var_samp", "variance", "stddev", "stddev_samp", "stddev_pop"]), "distinct " if distinct else "", x, x)
    if kind == "pair" and t in SPREADS and u in SPREADS:
        return "%s(%s, %s order by %s)" % (r.choice(["corr", "covar_pop", "covar_samp", "regr_avgx", "regr_avgy", "regr_count", "regr_intercept", "regr_r2", "regr_slope", "regr_sxx", "regr_sxy", "regr_syy"]), y, x, order(r, [x, y]))
    if kind == "any" and sorts:
        return "any_value(%s order by %s)" % (x, order(r, [x]))
    if kind in ("bits", "spread", "pair", "any"):
        kind = "count"
    if kind == "object":
        # The last of equal keys counts, so all of the values are in the order.
        keys = [x] if u == "xid" else [x, y]
        if not sorts:
            return "count(%s)" % x
        out = "%s_object_agg(%s, %s)" % (r.choice(["json", "jsonb"]), x, r.choice([y, y, "(%s)::text" % y]))
        out = out[:-1] + (" order by %s)" % order(r, keys) if u != "xid" else ")")
        if u == "xid":
            return "count(%s)" % x
        return out + " filter (where %s is not null)" % x
    args = x if kind != "text" else "(%s)::text, %s" % (x, r.choice(["','", "', '", "''", "null", "(%s)::text" % x]))
    value = x if kind != "text" else "(%s)::text" % x
    name = {"count": "count", "best": r.choice(["min", "max"]), "sum": r.choice(["sum", "avg"]), "array": "array_agg", "text": "string_agg", "json": r.choice(["json_agg", "json_agg_strict"]), "jsonb": r.choice(["jsonb_agg", "jsonb_agg_strict"])}[kind]
    if not sorts:
        return "count(%s)" % x
    by = [value]
    if not distinct and u != "xid" and r.random() < 0.5:
        by.insert(0, y)
    free = kind in ("count", "best", "sum") or distinct
    text = "%s(%s%s%s)" % (name, "distinct " if distinct else "", args, " order by " + order(r, by) if not free or r.random() < 0.4 else "")
    if r.random() < 0.15:
        y, u = column(r, item)
        text += " filter (where %s %s)" % (y, r.choice(["is null", "is not null", "= " + some_value(r, u)]))
    return text


def query(r, tables):
    item, parts = (leaf(r, tables, []), 1) if r.random() < 0.7 else sources(r, tables, 3)
    by = [made_of(r, *column(r, item)) for _ in range(r.choice([0, 1, 1, 1, 2]))]
    sets = grouped_by(r, by) if by else None
    if sets:
        # Two that look the same would leave the order open.
        by = list({shown(x, t): (x, t) for x, t in by if x in sets or r.random() < 0.03}.values()) or by[:1]
    outputs = [shown(x, t) for x, t in by] + [aggregate(r, item) for _ in range(r.choice([1, 1, 2, 3, 4]))]
    level = "grouping(%s)" % ", ".join(x for x, _ in by)
    if sets:
        outputs.insert(len(by), level)
    text = "select %s from %s%s" % (", ".join(outputs), item.text, conditions(r, item, parts))
    if sets:
        text += " group by " + sets
    elif by:
        text += " group by " + ", ".join(str(i + 1) if r.random() < 0.3 and shown(x, t) == x else x for i, (x, t) in enumerate(by))
    if r.random() < 0.2:
        text += " having " + r.choice(["count(*) > 1", "count(distinct %s) > 1" % column(r, item)[0], "false", "count(*) < 4"] + ([level + " > 0"] if sets else []))
    if sets:
        # Two sets can be the same, and then only the whole row tells them apart.
        text += " order by " + ", ".join(str(i + 1) for i in range(len(by) + 1))
    elif by and r.random() < 0.6:
        text += " order by " + ", ".join(str(i + 1) for i in range(len(by))) + r.choice(["", "", " limit 3", " offset 1"])
    return text


def script(r):
    tables = [Made(r, n) for n in "tuv"[: r.randint(1, 3)]]
    out = [t.create for t in tables]
    for t in tables:
        for _ in range(r.choice([1, 2, 3])):
            out += t.rows(r)
    return out + [query(r, tables) for _ in range(r.randint(8, 14))]
