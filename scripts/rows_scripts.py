"""Scripts about functions that give rows for sql_diff.py. Such a function is one more table for the makers of random queries."""

import ask_scripts
import group_scripts
import join_scripts
from join_scripts import TYPES, Item, Made, column, conditions, kin, query, sources

SMALL = ["create table t (id int primary key, a int[], c int)", "insert into t values (1,'{1,2}',3),(2,'{5}',4),(3,'{}',3)"]
LISTS = ["create table t (id int primary key, a int[], b text[], c int)", "insert into t values (1, '{1,2,3}', '{x,y}', 2), (2, '{}', null, 3), (3, null, '{z}', 0), (4, '{4,null}', '{p,q,r}', 1), (5, '{{7,8},{9,10}}', '{y}', 2)"]
DOCUMENTS = [
    "create table d (id int, j json, b jsonb, t text, a text[])",
    "insert into d values (1, '{\"a\": 1, \"b\": [1, \"x\\n\", null], \"a\": \"two\"}', '{\"a\": 1, \"b\": [1, \"x\\n\", null], \"c\": {\"d\": 1.50}}', 'a,b,,c', '{a,b,null}'), (2, '[1, {\"a\": null}, \"é\", [2, 3], null, true]', '[1, {\"a\": null}, \"é\", [2, 3], null, true]', '', '{}'), (3, null, null, null, null), (4, '{}', '[]', 'x', '{{1,2},{3,4}}')",
]

CHOSEN = [
    # Long values beside many rows.
    ["create table t (id int primary key, a text[], d text, j jsonb)",
     "create table u (id int, tid int, w text)",
     "insert into t select n, array(select repeat('e', 40) || i from generate_series(1, n * 30) i), case when n % 3 = 0 then null else repeat(chr(96 + n), 700 * n) end, jsonb_build_object('k', n, 'l', repeat('j', 900)) from generate_series(1, 6) n",
     "insert into u select n, n % 8, case when n % 5 = 0 then repeat('w', 600 + n) else 'w' || n end from generate_series(1, 60) n",
     "select t.id, cardinality(a), count(*), max(length(x)), max(length(d)) from t, unnest(a) x group by 1, 2 order by 1",
     "select t.id, cardinality(a), length(x), length(d), i from t, unnest(a) with ordinality as x(x, i) where i % 29 = 0 order by 1, i",
     "select t.id, length(t.d), length(u.w), u.id from t join u on u.tid = t.id order by u.id, t.id",
     "select t.id, length(t.d), length(u.w), u.id, cardinality(a) from t left join u on u.tid = t.id and u.w > t.d order by u.id, t.id",
     "select t.id, length(t.d), length(u.w), u.id, x = any (a) from t full join u on u.tid = t.id left join lateral unnest(t.a) x on x like '%7' where u.id % 7 < 3 or u.id is null order by t.id, u.id, x",
     "select u.id, length(q.d), cardinality(q.a), u.w = any (q.a), length(q.d || u.w) from (select * from t where id = 4) q, u order by u.id",
     "select sum(length(q.d)), sum(cardinality(q.a)), count(*), count(distinct q.d) from t q, u, unnest(q.a) x",
     "select t.id, y.n, length(y.x), length(t.d), length(y.w) from t, lateral (select u.w, x, u.id as n from u, unnest(t.a) x where u.tid = t.id and x like '%5' and u.w <> t.d) y order by 1, 2, 3, x",
     "select t.id, length(d), y.* from t left join lateral (select u.id, length(u.w || t.d) from u where u.tid = t.id and length(u.w) < length(t.d)) y on true order by 1, 3",
     "select t.id, length(d), length(e), length(f) from t, unnest(array[d, d || 'x']) e, unnest(array[e, d, 'k']) f order by 1, 2, 3, 4",
     "select t.id, length(d), length(e), v.id, length(v.w) from t, unnest(array[d, 'y', d]) e, u v where v.id < 4 and t.id < 5 order by 1, 2, 3, 4",
     "select length(d), length(j ->> 'l'), count(*) from t, generate_series(1, 700) g group by d, j order by 1",
     "select length(max(d)), length(min(d)), max(cardinality(a)) from t, generate_series(1, 700) g",
     "select id, length(d), g from t, generate_series(1, 600) g where g > 597 or d is null and g = 1 order by 1, 3",
     "select a.id, b.id, length(a.d), length(b.d) from t a join t b on a.d <= b.d order by 1, 2",
     "with recursive r(n, d) as (select id, d from t union all select n + 1, d from r where n < 9) select n, length(d), count(*) from r group by 1, 2 order by 1, 2",
     "with recursive r(n, d) as (select n, repeat('q', 900) from generate_series(1, 2) n union all select n + 1, d from r where n < 9) select n, length(d) from r order by 1, 2",
     "select length(d), x from t, unnest(array[1, 2]) x union all select length(d), x from t, unnest(array[3]) x order by 1, 2",
     "select d is null, x, length(d) from (select d, x from t, unnest(array[1, 2, 3]) x union all select w, id from u) q order by 3, 2",
     "select id, length(d) from t where exists (select from u, unnest(t.a) x where u.tid = t.id and x like '%' || u.id) order by id"],
    LISTS + [
        "select * from unnest(array[1,2,3])", "select * from unnest(array['a','b']) with ordinality as x(v, n)", "select * from unnest(array[1,2], array['a','b','c']) with ordinality", "select * from unnest(array[1,2], array['a','b','c']) as u(a, b)", "select * from unnest(array[1,2], array['a','b','c']) as u(a, b, c)", "select * from unnest(array[1,2], array['a','b','c']) with ordinality as u(a, b, c, d)",
        "select * from unnest('{1,2}')", "select * from unnest(null)", "select * from unnest(null::int[])", "select * from unnest('{}'::int[]) with ordinality", "select * from unnest('[3:4][2:3]={{1,2},{3,null}}'::int[]) with ordinality", "select * from unnest(1)", "select * from unnest()", "select * from unnest('{ab,c}'::varchar(1)[]) x where x = 'a'", "select * from unnest(array[1,2]) a join unnest(array[2,3]) b on a = b", "select * from unnest(array[1,2]) a (x) full join unnest(array[2,3]) b (x) using (x) order by 1",
        "select t.id, x.* from t, unnest(t.a) with ordinality x(v, n) order by 1, 3", "select t.id, x.* from t left join unnest(t.a, t.b) with ordinality x(v, w, n) on true order by 1, 4", "select t.id, x.* from t cross join lateral unnest(t.b) x order by 1, 2", "select t.id, x.* from t right join unnest(t.b) x on true", "select t.id, x.* from t full join unnest(t.b) x on true", "select t.id, x.* from t left join unnest(t.b) x on x > 'x' order by 1, 2",
        "select id, v from unnest(a) v, t", "select t.id, (select sum(v) from unnest(t.a) v) from t order by 1", "select t.id from t where exists (select from unnest(t.a) v where v > 3) order by 1", "select id from t where 2 in (select unnest from unnest(a)) order by 1", "select x, y from unnest(array[1,2]) x, generate_series(x, 2) y order by 1, 2", "select * from t, unnest(t.a) v, generate_series(1, v) g where t.id = 1 order by id, v, g",
        "select a.*, b.* from t join lateral unnest(t.a, t.b) a (x, y) on x > 1 left join unnest(array[a.x, t.id]) with ordinality b (z, n) on b.z = a.x order by 1, 2, 3, 4", "select id, (select array_length(a, 1) from generate_subscripts(a, 1) limit 1) from t order by 1", "select u.* from unnest(array[1,2]) u", "select u.u, u from unnest(array[1,2]) u", "select unnest.unnest, unnest from unnest(array[1,2])", "select * from unnest(array[1,2]) as a (b), unnest(array[1,2]) as a (c)",
        "select * from unnest(array[1,2]), unnest(array[1,2])", "select v from unnest(array['b','a','ä','B']) v order by v", "select v from unnest(array['b','a','ä','B'] collate \"de-x-icu\") v order by v", "select v from unnest(array['b' collate \"C\",'a','ä','B']) v order by v", "select v from unnest(array['b' collate \"C\"], array['a' collate \"de-x-icu\"]) x (v, w) where v > w",
    ],
    LISTS + [
        "select * from generate_series(1, 5)", "select * from generate_series(5, 1, -2) g", "select * from generate_series(5, 1)", "select g + 1 from generate_series(5, 1, -2) g", "select * from generate_series(1, 5, 0)", "select * from generate_series(1, null)", "select * from generate_series(1, 5, null)", "select * from generate_series(2147483646, 2147483647)", "select * from generate_series(-2147483647, -2147483648, -1)", "select * from generate_series(2147483000, 2147483647, 2147483647)", "select * from generate_series(9223372036854775806, 9223372036854775807)", "select * from generate_series(1::bigint, 3)",
        "select * from generate_series(1::smallint, 3::smallint)", "select * from generate_series('1', '2')", "select * from generate_series(1, 3.5)", "select * from generate_series(1.5, 3)", "select * from generate_series(1::numeric, 3, 0.5) with ordinality", "select * from generate_series(3::numeric, 1, -1)", "select * from generate_series(1::numeric, 3, 0)", "select * from generate_series('nan'::numeric, 3)", "select * from generate_series(1, 'nan'::numeric)", "select * from generate_series(1, 3, 'nan'::numeric)", "select * from generate_series('infinity'::numeric, 3)", "select * from generate_series(1, '-infinity'::numeric)", "select * from generate_series(1, 3, 'infinity'::numeric)", "select * from generate_series(1::float8, 3)",
        "select * from generate_series(timestamp '2020-01-01', '2020-01-03', '12 hours')", "select * from generate_series(timestamp '2020-01-31', '2020-06-30', '1 month') with ordinality", "select * from generate_series(timestamp '2020-01-03', '2020-01-01', '-1 day')", "select * from generate_series(timestamp '2020-01-03', '2020-01-01', '1 day')", "select * from generate_series(timestamp '2020-01-03', '2020-01-01', '0')", "select * from generate_series(timestamp '2020-01-01', '2020-01-02', 'infinity')", "select * from generate_series(timestamp '2020-01-01', '2020-01-02', '-infinity')", "select * from generate_series(timestamp '294276-12-31', 'infinity', '1 day')",
        "select * from generate_series(timestamptz '2020-01-01', '2020-03-01', '1 month')", "select * from generate_series(timestamptz '2020-03-28 12:00', '2020-03-31', '1 day', 'Europe/Berlin')", "select * from generate_series(timestamptz '2020-03-28 12:00', '2020-03-31', '1 day', 'Nowhere')", "select * from generate_series(date '2020-01-01', date '2020-01-03', '1 day')", "select * from generate_series(date '2020-01-01', date '2020-01-03', interval '1 day') d (day)", "select g::date from generate_series('2020-01-01'::timestamp, '2020-01-03', '1 day') g", "select * from generate_series('2020-01-01', '2020-01-03', '1 day'::interval)",
        "select * from generate_series(1, 100000) limit 3", "select count(*), sum(g), min(g), max(g) from generate_series(1, 100000) g", "select g from generate_series(1, 10) g where g % 3 = 0 order by g desc", "select * from generate_series(1, (select max(id) from t)) g", "select (select sum(g) from generate_series(1, t.id) g) from t order by 1", "select t.id, g from t join generate_series(1, 3) g on g = t.c order by 1", "select t.id, g from t full join generate_series(1, 4) g on g = t.c order by 1, 2", "select g, count(t.id) from generate_series(0, 4) g left join t on t.c = g group by g order by g", "select t.id, g from t, generate_series(t.id, t.c) g order by 1, 2",
        "select g, g.g, g.* from generate_series(1, 2) g", "select generate_series.generate_series from generate_series(1, 2)", "select g.g, g.ordinality from generate_series(1, 2) with ordinality g", "insert into t (id) select g from generate_series(10, 12) g returning id", "update t set c = g from generate_series(10, 11) g where g = id returning id, c", "delete from t using generate_series(10, 11) g where g = id returning id", "with recursive r (n) as (select 1 union all select n + g from r, generate_series(1, 2) g where n < 3) select * from r order by 1", "with q as (select * from generate_series(1, 3) g) select x.g, y.g from q x join q y on x.g = y.g + 1",
        "select * from generate_series(1, 3) g order by g desc limit 1 offset 1", "select * from generate_series(1, 2) union all select * from generate_series(5, 6)", "select distinct g / 2 from generate_series(1, 5) g order by 1", "select 1 from generate_series(1, 3)", "select from generate_series(1, 3)", "select count(*) from generate_series(1, 3), generate_series(1, 4)",
    ],
    LISTS + [
        "select * from generate_subscripts('{{1,2},{3,4},{5,6}}'::int[], 1) s", "select * from generate_subscripts('{{1,2},{3,4},{5,6}}'::int[], 2, true) s", "select * from generate_subscripts('{{1,2},{3,4},{5,6}}'::int[], 2, false) s", "select * from generate_subscripts('{{1,2},{3,4},{5,6}}'::int[], 3) s", "select * from generate_subscripts('{1}'::int[], 0) s", "select * from generate_subscripts('{1}'::int[], -1) s", "select * from generate_subscripts('[-2:0]={1,2,3}'::int[], 1)", "select * from generate_subscripts('{}'::int[], 1)", "select * from generate_subscripts(null::int[], 1)", "select * from generate_subscripts('{1}'::int[], null)", "select id, i, a[i] from t, generate_subscripts(a, 1) i order by 1, 2", "select id, i, j, a[i][j] from t, generate_subscripts(a, 1) i, generate_subscripts(a, 2) j order by 1, 2, 3",
        # any function
        "select * from current_schema()", "select * from lower('ABC') x", "select * from lower('ABC') x (y)", "select * from lower(null) with ordinality", "select * from coalesce(1, 2)", "select * from coalesce(1, 2) with ordinality x", "select x.* from abs(-4) x(n)", "select * from t, abs(t.id - 3) d order by 1", "select * from t left join abs(t.id - 3) d on d > 0 order by 1", "select * from greatest(1, 2), least(1, 2)", "select * from nope(1)", "select * from abs('a')", "select * from nullif(1, 1)", "select * from cast(1 as text)", "select * from current_date where false", "select * from length('abc') as l, upper('x') as u",
        "select * from rows from (generate_series(1, 3), unnest(array['a']), abs(-1)) with ordinality", "select * from rows from (generate_series(1, 3), unnest(array['a'], array[1,2])) as z(a, b, c)", "select * from rows from (abs(-1))", "select * from rows from (abs(-1), abs(-2))", "select t.id, z.* from t, rows from (generate_series(1, t.c), unnest(t.b)) with ordinality z order by 1, 4", "select * from rows from (unnest(array[1,2]), nope(1))",
        # refused
        "select * from count(1)", "select * from t, max(t.id)", "select * from generate_series(1, generate_series(1, 2))", "select * from abs(generate_series(1, 2))", "select * from coalesce(generate_series(1, 2), 1)", "select * from generate_series(1, id)", "select * from t, generate_series(1, t.nope)", "select * from t right join generate_series(1, t.id) on true", "select * from t, (select * from generate_series(1, t.id)) x", "select * from t, lateral (select * from generate_series(1, t.id)) x order by 1, 5", "select * from t where id in (select * from generate_series(1, 2)) order by 1", "select * from generate_series(1, 2) as g (a int)", "select * from generate_series(1, 2) for update", "select * from t, generate_series(1, 2) for update of generate_series",
        "select * from generate_series(1, count(*))", "select id, count(*) from t group by id having exists (select from generate_series(1, count(*)::int)) order by 1", "select count(*), (select sum(g) from generate_series(1, count(*)::int) g) from t", "select max(id), (select max(id) from generate_series(1, 2)) from t", "select id, (select max(t.id) from generate_series(1, 2)) from t group by id order by 1",
    ],
    SMALL + [
        # among the outputs
        "select generate_series(1,2) in (1,2)", "select generate_series(1,2) in (1)", "select 1 in (generate_series(1,2), 3)", "select 1 in (generate_series(1,2))", "select id in (generate_series(1,2), id) from t", "select generate_series(1,2) = any(array[1,2])", "select 1 = any(array[generate_series(1,2)])", "select generate_series(1,2) between 1 and 1", "select generate_series(1,2) = 1 is true", "select (generate_series(1,2) = 1) is unknown", "select generate_series(1,2) is null", "select nullif(generate_series(1,2), 1)", "select greatest(generate_series(1,2), 1)", "select case when generate_series(1,2) = 1 then 1 end", "select case generate_series(1,2) when 1 then 1 end", "select case when true then generate_series(1,2) end", "select generate_series(1,2) is distinct from 1", "select generate_series(1,2) || 'a' like '1%'", "select count(generate_series(1,2))", "select count(*) filter (where generate_series(1,2) = 1)", "select sum(id), generate_series(1,2) from t", "select sum(id), generate_series(1,sum(id)::int) from t", "select generate_series(1,2) as g, count(*) from t group by g", "select (array[1,2])[generate_series(1,2)]", "select id, (select generate_series(1, id)) from t where id = 1",
        "select exists (select generate_series(1,2)), 1 in (select generate_series(1,2))", "select generate_series(1,2) where false", "select generate_series(1,2) for update", "select id, generate_series(1,2) from t for update", "select distinct on (generate_series(1,2)) generate_series(1,2), id from t order by 1, 2", "select id from t order by generate_series(1,2), id", "select id from t group by generate_series(1,2), id", "select id from t group by id order by generate_series(1,2), id", "select id from t limit generate_series(1,2)", "select id from t having generate_series(1,2) = 1", "select generate_series(1,2) limit 1", "select generate_series(1,2) union select 2 order by 1", "select generate_series(1,2) union select 2 order by generate_series(1,2)", "select a, unnest(a) from t order by c, unnest", "select not (generate_series(1,2) = 1)", "select row(generate_series(1,2), 3)", "select array(select generate_series(1,2))", "select generate_series(1,2) + generate_series(1,3)", "select extract(day from generate_series(timestamp '2020-01-01', '2020-01-02', '1 day'))", "select generate_series(1,2), * from t", "values (generate_series(1,2))", "select a, unnest(a) from t order by id", "select id, unnest(a) u, generate_series(1, id) g from t order by id", "select id, unnest(a) u from t order by u desc, id", "select id, unnest(a) + 1, id + unnest(a) from t order by id desc limit 2",
        "select distinct unnest(a) from t order by 1", "select distinct on (c) c, unnest(a) from t order by c, 2 desc", "select unnest(a), count(*) from t group by unnest(a) order by 1", "select unnest(a) x, count(*), generate_series(1, 2) from t group by x order by 1, 3", "select c, unnest(array[c, 7]), count(*) from t group by c order by 1, 2", "select c, count(*), generate_series(1, count(*)::int) from t group by c order by c, 3", "select a, id, unnest(a) from t group by id order by id, 3", "select c, unnest(a) from t group by c", "select generate_series(1,2) a, generate_series(1, generate_series(1,2)) b, generate_series(10,12) c", "select generate_series(1, generate_series(1, generate_series(1, 3)))", "select id, generate_series(1, unnest(a)) from t order by id, 2", "select unnest(a), count(*) from t group by 1 having count(*) > 0 order by 2, 1", "select sum(x) from (select unnest(a) x from t) y", "select count(*) from (select id, unnest(a) from t) y", "select id from (select id, unnest(a) from t) y order by id", "select exists (select unnest(a) from t where id = 3), exists (select unnest(a) from t where id = 1)", "select id, (select sum(x) from (select unnest(t.a) x) y) from t order by id", "select id, array(select unnest(t.a) order by 1 desc) from t order by id", "select id, x from t, lateral (select unnest(t.a) x) y order by 1, 2", "select id, (select unnest(a) from t u where u.id = t.id) from t where id = 2", "select 1 as x union all select generate_series(5, 6) order by x", "with q as (select id, unnest(a) u from t) select x.id, y.u from q x join q y on x.id = y.id order by 1, 2", "with q as (select generate_series(1, 3) n) select n, (select count(*) from q) from q order by 1", "with q as (select 3 n) select generate_series(1, (select n from q)), (select n from q)", "select generate_series(1, 3) limit 2 offset 1",
        "select generate_series(1, 3) offset 1", "select generate_series(1, 3), 1 / (id - id) from t", "select generate_series(1, 3), 1 where false", "select coalesce(generate_series(1, 2), 1)", "select unnest(a, b) from t", "select unnest(array['a','b']) || 'x', unnest(array[1])", "select generate_series('2020-01-01'::timestamp, '2020-01-03', '1 day')::date d", "select id, generate_subscripts(a, 1) s, unnest(a) from t where id < 4 order by 1, 2", "select a[generate_subscripts(a, 1)] from t where id = 1", "select unnest(null::int[]), 1", "select unnest(array[1,2]) order by unnest desc", "select unnest(array['b','a','B']) x order by x collate \"de-x-icu\"", "select id from t order by unnest(a), id", "select max(id) from t order by generate_series(1, 2)", "select unnest(array_agg) from (select array[1,2] array_agg) x", "select 5 + generate_series(1, 2) order by 1 desc", "select not exists (select generate_series(1, 0))", "select * from (select generate_series(1, 3) g, generate_series(1, 2) h) x where h is null", "select t.*, unnest(a) from t where id = 1", "select generate_series(1, 2) from t group by id order by 1", "select id, c, unnest(array[c, id]) x from t where id < 4 group by id having max(c) > 3 order by x",
    ],
    SMALL + ["insert into t values (generate_series(10,11)) returning *", "insert into t values (generate_series(10,11)), (12)", "insert into t (id, c) values (generate_series(20,21), default) returning *", "update t set id = generate_series(1,2)", "delete from t where id = generate_series(1,2)", "insert into t values (30) returning generate_series(1,2)", "insert into t (id, c) select generate_series(100, 102), 9 returning id, c", "insert into t (id, a) select id + 200, array[unnest(a) , 1] from t where id = 2 returning id, a", "insert into t select unnest(array[301,302]), unnest(array['{1}','{2}'])::int[], unnest(array[5]) returning *", "select * from t order by id"],
    DOCUMENTS + [
        "select id, e from d, json_array_elements(j) e where id = 2", "select id, e from d, jsonb_array_elements(b) e where id = 2", "select id, e.* from d, jsonb_array_elements_text(b) with ordinality e where id = 2", "select id, e->>'a' from d, jsonb_array_elements(b) e where id = 2", "select id, value->>'a' from d, jsonb_array_elements(b) where id = 2", "select e.value from d, jsonb_array_elements(b) e where id = 2", "select id, key, value from d, json_each(j) where id = 1", "select id, k, v from d, jsonb_each(b) x(k, v) where id = 1", "select id, x.* from d, json_each_text(j) x where id in (1, 3, 4)",
        "select id, x.* from d, jsonb_each_text(b) x where id = 1", "select id, x from d, jsonb_each_text(b) x where id = 1", "select id, k from d, json_object_keys(j) k where id = 1", "select id, k from d, jsonb_object_keys(b) k where id = 1", "select id, k.* from d left join lateral string_to_table(t, ',') k on true order by id", "select id, string_to_table(t, ',', 'b') from d order by id", "select id, string_to_table(t, null) from d order by id", "select id, string_to_table(t, '') from d order by id", "select jsonb_each('{\"a\":1}')", "select (jsonb_each('{\"a\":1}')).key", "select json_array_elements('{\"a\":1}')",
        "select jsonb_array_elements('{\"a\":1}')", "select json_array_elements('1')", "select jsonb_array_elements('1')", "select json_each('[1]')", "select * from json_each('[1]')", "select * from jsonb_each('[1]')", "select * from json_each_text('1')", "select * from jsonb_each_text('1')", "select json_object_keys('[1]')", "select jsonb_object_keys('[1]')", "select json_object_keys('1')", "select jsonb_object_keys('1')", "select * from json_each(null)", "select json_array_elements(null)", "select jsonb_array_elements_text('[\"a\", null, \"b\\u00e9\", {\"a\": \"\\n\"}]')",
        "select json_array_elements_text('[\"a\", null, \"b\\u00e9\", {\"a\": \"\\n\"}]')", "select json_array_elements('[\"\\ud800\"]')", "select json_array_elements_text('[\"\\ud800\"]')", "select value::int + 1 from jsonb_array_elements_text('[1,2]')", "select sum(value::int) from jsonb_array_elements_text('[1,2]')", "select sum(x::int) from jsonb_array_elements_text('[1,2]') x", "select x, count(*) from d, jsonb_object_keys(b) x where id = 1 group by x order by x",
    ],
    DOCUMENTS + [
        "select abs(variadic array[1])", "select cardinality(variadic array[1,2])", "select concat(variadic 1)", "select concat(variadic null)", "select concat(variadic '{a,b}')", "select concat(variadic null::text[]), concat_ws(',', variadic null::int[]), format('%s', variadic null::text[]), num_nulls(variadic null::int[]), num_nonnulls(variadic null::int[])", "select json_build_array(variadic null::int[]), jsonb_build_object(variadic null::text[])",
        "select concat('a', variadic array[1,2]), concat_ws(',', variadic array[1,null,3]), concat_ws(',', 'x', variadic array[1,null,3]), concat_ws(variadic array['a','b','c'])", "select concat_ws(null, variadic array[1])", "select format('%s %s', variadic array[1,2]), format('%2$s %1$s', variadic array['a','b']), format('%s', variadic array[true]), format(variadic array['%s','b'])", "select num_nulls(variadic array[1,null,3]), num_nonnulls(variadic array[1,null,3]), num_nulls(variadic '{}'::int[]), num_nulls(1, variadic array[1])",
        "select json_build_array(variadic array[1,null,3]), jsonb_build_array(variadic array['a','b']), json_build_object(variadic array['a','b','c','d']), jsonb_build_object(variadic array['a','1'])", "select json_build_object(variadic array['a'])", "select json_build_object('a', variadic array['a'])", "select json_build_array(variadic '{}'::int[]), json_build_array(variadic '{{1,2},{3,4}}'::int[])", "select json_extract_path('{\"a\":{\"b\":1}}', variadic array['a','b']), jsonb_extract_path_text('{\"a\":{\"b\":1}}', variadic '{a,b}'), json_extract_path('{\"a\":1}', variadic null)",
        "select jsonb_delete('{\"a\":1,\"b\":2}'::jsonb, variadic array['a'])", "select concat(variadic array[true, false]), concat(variadic array['2020-01-01'::date]), concat(variadic array[1.50, null])", "select max(variadic array[1])", "select count(variadic array[1])", "select least(variadic array[1,2])", "select concat(variadic array[1,2], 3)", "select concat(variadic array['a', 'b']) collate \"C\"", "select lower(variadic 'a')", "select nope(variadic array[1])", "select unnest(variadic array[1,2])", "select concat(variadic a => array[1])", "select concat(variadic array[array[1,2],array[3,4]])",
        "select format('%s', variadic 1)", "select variadic_x(variadic 1)", "select id, concat(variadic a), concat_ws('-', variadic a), num_nulls(variadic a), json_build_array(variadic a) from d order by id", "select id, format('%s', variadic a) from d where a <> '{}' order by id", "select id, format('x', variadic a) from d order by id", "select id, format(null, variadic a) from d order by id", "select id, concat_ws(null, variadic a) from d order by id", "select jsonb_extract_path_text(b, variadic array['b', '1']) from d order by id", "select id, jsonb_build_object(variadic a) from d where id = 4",
        "select id, jsonb_build_object(variadic a) from d where id = 1",
    ],
    SMALL + [
        # with aggregates and system tables
        "select unnest(array_agg(id order by id desc)) from t", "select unnest(array_agg(distinct c)), generate_series(1, count(*)::int) from t", "select c, unnest(array_agg(id order by id desc)), count(*) from t group by c order by c, 2", "select c, json_array_elements_text(json_agg(id order by id)) from t group by c order by c, 2", "select array_agg(unnest(a)) from t", "select array_agg(id order by unnest(a)) from t", "select string_agg(id::text, ',' order by generate_series(1, 2)) from t", "select count(distinct unnest(a)) from t", "select array_agg(x order by x desc) from t, unnest(a) x",
        "select id, (select array_agg(x order by n desc) from unnest(a) with ordinality u(x, n)) from t order by id", "select string_agg(g::text, ',' order by g desc) from generate_series(1, 5) g", "select json_agg(g) from generate_series(1, 3) g", "select concat(variadic array_agg(id order by id)) from t", "select string_agg(variadic array['a']) from t", "select array_agg(variadic a order by id) from t where id = 1", "select json_object_agg(k, v order by k) from t, json_each('{\"b\":1,\"a\":2}') x(k, v) where id = 1",
        "select n.nspname, unnest(c.conkey) from pg_constraint c join pg_namespace n on n.oid = c.connamespace where c.conrelid = 't'::regclass and c.contype = 'p'", "select a.attname, k.n from pg_constraint c cross join lateral unnest(c.conkey) with ordinality k(attnum, n) join pg_attribute a on a.attrelid = c.conrelid and a.attnum = k.attnum where c.conrelid = 't'::regclass and c.contype = 'p' order by k.n", "select i.indkey[s], s from pg_index i, generate_subscripts(i.indkey, 1) s where i.indrelid = 't'::regclass",
        "select unnest(i.indkey), unnest(i.indoption) from pg_index i where i.indrelid = 't'::regclass",
    ],
    SMALL + [
        # with grouping sets
        "select c, generate_series(1, 2), count(*) from t group by rollup(c) order by 1, 2", "select c, id, generate_series(1, grouping(c, id) + 1) g, count(*) from t group by cube(c, id) order by 1, 2, 3, 4", "select c, grouping(c), unnest(array[c, grouping(c)]) from t group by grouping sets ((c), ()) order by 1, 2, 3", "select unnest(a) x, c, count(*) from t group by rollup(x, c) order by 1, 2, 3", "select unnest(a) x, grouping(unnest(a)), count(*) from t group by grouping sets ((unnest(a)), ()) order by 1, 2, 3", "select g % 3 m, sum(g), grouping(g % 3) from generate_series(1, 10) g group by rollup(m) order by 1, 2", "select x, n, count(*) from t, unnest(a) with ordinality u(x, n) group by cube(x, n) order by 1, 2, 3", "select c, generate_series(1, 2) s, sum(id) from t group by grouping sets ((c, s), (s)) order by 1, 2, 3", "select distinct c, generate_series(1, 2) from t group by rollup(c) order by 1, 2", "select c, unnest(array_agg(id order by id)) from t group by rollup(c) order by 1, 2", "select generate_series(1, count(*)::int) from t group by grouping sets ((), ()) order by 1", "select grouping(generate_series(1, 2)) from t",
    ],
    SMALL + ["create sequence s start 3",
        # what's asked while it runs
        "select unnest(a) from t where 't'::regclass::oid::int > 5 order by 1", "select generate_series(1, 't'::regclass::oid::int) limit 1", "select generate_series(1, nextval('s'))", "select id, generate_series(1, nextval('s')) from t order by id, 2", "select * from generate_series(1, nextval('s'))", "select t.id, g from t, generate_series(1, nextval('s') - t.id) g order by 1, 2", "select currval('s')", "select unnest(a), 't'::regclass from t order by 1", "select concat(variadic array[nextval('s')])",
        "insert into t (id) select unnest(array[21, nextval('s')]) returning id",
        # stock takes a number more here, so nothing may follow
        "select nextval('s'), generate_series(1, 2)",
    ],
]


def listed(r, x, t):
    """An array around a value, and what it's an array of."""
    return "array[%s]" % ", ".join([x] + [r.choice([x, "%s::%s" % (r.choice(TYPES[t]), t)]) for _ in range(r.choice([0, 1, 2, 4]))])


def constant(r):
    t = r.choice(["int", "int", "int", "bigint", "numeric", "text", "text", "char(3)", "bpchar", "timestamp", "date", "bool"])
    return "%s::%s" % (r.choice(TYPES[t]), t), t


def small(r, seen):
    """A little whole number."""
    some = [x for x, t in seen if t in ("int", "smallint")]
    return "least(%s, 9)" % r.choice(some) if some and r.random() < 0.6 else r.choice(["1", "2", "3", "0", "5", "null::int"])


def document(r, seen):
    """A document with some values in it, or null, and whether it's an object."""
    kind = r.choice(["json", "jsonb"])
    if r.random() < 0.1:
        return "%s '%s'" % (kind, r.choice(["null", "1", "[]", "{}", "[1, [2], {\"a\": null}]", '{"a": {"b": [1.50]}, "": "x"}'])), kind, r.random() < 0.5
    values = [r.choice(seen)[0] if seen and r.random() < 0.6 else "%s::%s" % constant(r) for _ in range(r.choice([0, 1, 2, 3, 5]))]
    if r.random() < 0.5:
        return "%s_build_array(%s)" % (kind, ", ".join(values)), kind, False
    # jsonb keeps one of each key, sorted.
    return "%s_build_object(%s)" % (kind, ", ".join("'%s', %s" % (r.choice(["b", "a", "cc", "", "é"]), v) for v in values)), kind, True


def from_document(r, seen, in_from):
    text, kind, is_object = document(r, seen)
    if r.random() < 0.03:
        is_object = not is_object
    if not is_object:
        return ("%s_array_elements_text(%s)" if in_from or r.random() < 0.6 else "%s_array_elements(%s)::text") % (kind, text), ["text"]
    return ("%s_each_text(%s)" % (kind, text), ["text", "text"]) if in_from and r.random() < 0.7 else ("%s_object_keys(%s)" % (kind, text), ["text"])


def variadic(r, seen):
    """A call whose last argument is a list of all the others."""
    x, t = r.choice(seen) if seen and r.random() < 0.7 else constant(r)
    if r.random() < 0.05:
        # A bad width would name whichever row comes first.
        return "format('%%*s|%%*s', variadic array[-4, 5, 3, null]::%s[])" % r.choice(["int", "text", "bigint", "smallint"])
    many = r.choice([listed(r, x, t)] * 6 + ["null::%s[]" % t, "'{}'::int[]", "'{{1,2},{3,null}}'::int[]", "'{a,b,c}'", x])
    return r.choice(["concat(variadic %s)", "concat_ws(',', variadic %s)", "concat_ws(null, variadic %s)", "format('%%s', variadic %s)", "format('%%2$s %%1$L', variadic %s)", "num_nulls(variadic %s)", "num_nonnulls(variadic %s)",
                     "json_build_array(variadic %s)::text", "jsonb_build_array(variadic %s)", "json_build_object(variadic %s)::text", "jsonb_build_object(variadic %s)", "json_extract_path('{\"a\": 1}', variadic %s)", "greatest(1, num_nulls(variadic %s))", "concat('x', variadic %s)", "length(variadic %s)"]) % many


def call(r, seen, in_from=False):
    """A function that gives rows, and the types of its columns. It can use what's `seen`."""

    def one():
        return r.choice(seen) if seen and r.random() < 0.7 else constant(r)

    if r.random() < 0.2:
        return from_document(r, seen, in_from)
    if r.random() < 0.06:
        return "string_to_table(%s, %s%s)" % (r.choice(["'a,b,,c'", "''", "null", "concat_ws(',', %s)" % one()[0]]), r.choice(["','", "','", "''", "null", "',,'"]), r.choice(["", ", 'b'", ", ''", ", null"])), ["text"]
    k = r.random()
    if k < 0.45:
        some = [one() for _ in range(r.choice([1, 1, 1, 2, 3]))]
        return "unnest(%s)" % ", ".join(listed(r, *x) for x in some), [t for _, t in some]
    if k < 0.75:
        t = r.choice(["int", "int", "bigint", "numeric"])
        step = r.choice(["", "", ", 1", ", 2", ", -1", ", -2"]) if t != "numeric" else r.choice(["", ", 0.5", ", -1"])
        cast = "" if t == "int" else "::" + t
        return "generate_series(%s%s, %s%s%s)" % (small(r, seen), cast, small(r, seen), cast, step), [t]
    if k < 0.8:
        t = r.choice(["timestamp", "timestamptz"])
        return "generate_series(%s '2020-03-%d', '2020-04-%02d', '%s')" % (t, r.randint(20, 31), r.randint(1, 9), r.choice(["1 day", "36 hours", "1 month", "-1 day"])), [t]
    if k < 0.9:
        return "generate_subscripts(%s, 1%s)" % (listed(r, *one()), r.choice(["", ", true"])), ["int"]
    x, t = one()
    if x.startswith("null::char"):
        # Stock forgets the length of a null that it works out beforehand.
        return "lower('A')", ["text"]
    return "coalesce(%s, %s)" % (x, x), [t]


def function(r, used, seen, forms=1):
    """One in a FROM, as a table."""
    text, types = call(r, seen, True)
    if r.random() < 0.08:
        more, others = call(r, seen, True)
        text, types = "rows from (%s, %s)" % (text, more), types + others
    name = "f%d" % len(used)
    used.append(name)
    names = r.sample("abcdefgh", len(types))
    if r.random() < 0.35:
        text += " with ordinality"
        types = types + ["bigint"]
        names += ["n"] if r.random() < 0.7 else ["ordinality"]
    given = len(names) - (names[-1] == "ordinality")
    columns = list(zip(names, types))
    return Item("%s%s%s (%s)" % (text, r.choice([" ", " as "]), name, ", ".join(names[:given])), {name: columns}, columns)


def beside(r, tables):
    """Tables and queries with functions that use what's to their left."""
    used = []
    item, parts = sources(r, tables, r.choice([1, 1, 2]), used)
    for _ in range(r.choice([1, 1, 2])):
        seen = [("%s.%s" % (n, c), t) for n, cs in item.named.items() for c, t in cs]
        f = function(r, used, seen)
        how = r.choice([", %s", ", lateral %s", " cross join %s", " join %s on true", " left join %s on true", " left join %s on ", " join %s on "])
        text = item.text + how % f.text
        named, columns = {**item.named, **f.named}, item.columns + f.columns
        if how.endswith("on "):
            text += join_scripts.on(r, item, f)
        item, parts = Item(text, named, columns), parts + 1
    return item, parts


def spread(r, tables):
    """A query with such functions among its outputs, and what those are."""
    one = r.random() < 0.6
    t = r.choice(tables)
    item, parts = (Item(t.name, {t.name: t.columns}, t.columns), 1) if one else sources(r, tables, 2)
    seen = [("%s.%s" % (n, c), u) for n, cs in item.named.items() for c, u in cs]
    out = []
    for _ in range(r.choice([1, 1, 2, 3])):
        text, types = call(r, seen)
        while len(types) > 1 or text.startswith("coalesce"):
            text, types = call(r, seen)
        if r.random() < 0.12:
            text = "generate_series(1, least(generate_series(1, %s), 3))" % small(r, seen)
            types = ["int"]
        k = r.random()
        if k < 0.1:
            text, types = "%s is null" % text, ["bool"]
        elif k < 0.2:
            text, types = "(%s)::text || 'x'" % text, ["text"]
        elif k < 0.25 and types == ["int"]:
            # Stock drops the function if it sees that this gives null anyway.
            text = "%s + %s" % (text, small(r, seen).replace("null::int", "7"))
        out.append((text, types[0]))
    out += [column(r, item) for _ in range(r.choice([0, 1, 1, 2]))]
    r.shuffle(out)
    where = conditions(r, item, parts)
    look_alike = any(t in join_scripts.LOOK_ALIKE for _, t in out)
    k = r.random()
    if k < 0.2:
        by = [x for x, _ in out if r.random() < 0.8] or [out[0][0]]
        shown = [group_scripts.shown(x, t) for x, t in out if x in by]
        return "select %s, count(*) from %s%s group by %s" % (", ".join(shown), item.text, where, ", ".join(by)), None
    if k < 0.3 and not look_alike:
        return "select distinct %s from %s%s" % (", ".join(x for x, _ in out), item.text, where), None
    names = r.sample("abcdefgh", len(out))
    text = "select %s from %s%s" % (", ".join("%s as %s" % (x, n) for (x, _), n in zip(out, names)), item.text, where)
    columns = [(n, t) for n, (_, t) in zip(names, out)]
    if one and t.key and k < 0.55:
        return text + " order by " + ", ".join("%s.%s%s" % (t.name, n, r.choice(["", " desc"])) for n in t.key) + r.choice(["", " limit 3", " limit 5 offset 1", " offset 2"]), columns
    if k < 0.75 and not look_alike and "xid" not in [t for _, t in out]:
        return text + " order by " + ", ".join(str(i + 1) + r.choice(["", " desc"]) for i in r.sample(range(len(out)), len(out))) + r.choice(["", " limit 3", " offset 2"]), columns
    return text, columns


def in_from(r, tables):
    """The same as a table, some of whose columns are read, or none."""
    text, columns = spread(r, tables)
    if not columns:
        return text
    if r.random() < 0.3:
        return "select count(*) from (%s) s0" % text
    item = Item("(%s) s0" % text, {"s0": columns}, columns)
    if r.random() < 0.4:
        item = join_scripts.join(r, item, join_scripts.leaf(r, tables, ["s0"]))
    return "select %s from %s%s" % (", ".join(column(r, item)[0] for _ in range(r.randint(1, 3))), item.text, conditions(r, item, 1))


def script(r):
    tables = [Made(r, n) for n in "tuv"[: r.randint(1, 3)]]
    out = [t.create for t in tables]
    for t in tables:
        out += t.rows(r)
    join_scripts.CALLS = lambda used: function(r, used, [])
    for _ in range(r.randint(8, 14)):
        k = r.random()
        if r.random() < 0.06:
            t = r.choice(tables)
            seen = [("%s.%s" % (t.name, c), u) for c, u in t.columns]
            out.append("select %s, %s from %s" % (r.choice(seen)[0], variadic(r, seen), t.name))
        elif r.random() < 0.45:
            out.append(spread(r, tables)[0] if r.random() < 0.7 else in_from(r, tables))
        elif k < 0.5:
            item, parts = beside(r, tables)
            if r.random() < 0.3:
                out.append(group_scripts.grouped(r, tables, item, 1))
                continue
            outputs = [column(r, item)[0] for _ in range(r.randint(1, 4))]
            tail = " order by " + ", ".join(str(i + 1) for i in range(len(outputs))) + r.choice(["", " limit 3", " offset 2"]) if r.random() < 0.4 else ""
            out.append("select %s from %s%s%s" % (r.choice(["*", ", ".join(outputs), ", ".join(outputs)]) if not tail else ", ".join(outputs), item.text, conditions(r, item, 1), tail))
        elif k < 0.75:
            out.append(join_scripts.select(r, tables))
        elif k < 0.9:
            out.append(ask_scripts.select(r, tables))
        else:
            out.append(query(r, tables, 0)[0])
    join_scripts.CALLS = None
    return out
