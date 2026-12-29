"""Scripts about queries inside expressions for sql_diff.py."""

import join_scripts
from join_scripts import LOOK_ALIKE, TYPES, Item, Made, column, conditions, kin, leaf, pair, query, set_query, sources

ROWS = [
    "create table t (id int primary key, a int, b text, c numeric)", "create table u (x int, y int, z text collate \"C\", primary key (x, y))", "create table none (n int)",
    "insert into t values (1, 1, 'a', 1.0), (2, 1, 'b', 1.00), (3, 2, null, null), (4, null, 'ä', 2)", "insert into u values (1, 1, 'x'), (1, 2, 'y'), (3, 1, 'Z')",
]

CHOSEN = [
    # Rows among those of a query, where that's no join.
    ["create table l (id int, a int, b text)", "create table r (a bigint, b varchar(9), c numeric)", "insert into l values (1, 1, 'x'), (2, 1, null), (3, null, 'x'), (4, null, null), (5, 9, 'q'), (6, 2, 'y'), (7, 9, null), (8, null, 'q')", "insert into r values (1, 'x', 1), (2, 'y', 2.0), (2, 'z', 3), (3, null, 4), (5, 'w', null), (1, 'x', 5)", "select id, (a, b) in (select a, b from r), (a, b) not in (select a, b from r), (a, b) <> all (select a, b from r), (a, b) = any (select a, b from r where b is not null), (a, b) not in (select a, b from r where b is not null) from l order by id", "select id, (a, b, id) in (select a, b, c from r), (a, id) in (select a, c from r), (id, id) not in (select c, a from r), (a, b) in (select a, b from r where false), (a, b) not in (select a, b from r where false) from l order by id", "select id, (b, a) in (select b, a from r where c is not null) from l where (a, b) in (select a, b from r) or id = 5 order by id", "select id, (a, 1) in (select a, 1 from r), (null, a) in (select b, a from r), (null, null) in (select a, b from r), (1, 'x') in (select a, b from r) from l order by id", "select id, (a, b) = all (select a, b from r where a = 1), (a, b) <> any (select a, b from r), (a, b) < any (select a, b from r) from l order by id", "select id, (a, b collate \"und-x-icu\") in (select a, b from r) from l order by id", "select id, (a, b) in (select l.a, l.b from r) from l order by id", "select count(*) from (select (n, n % 100) in (select n, n % 100 from generate_series(1, 5000) n) as f, (n, n % 100) not in (select n, n % 100 from generate_series(1, 5000) n) as g from generate_series(2001, 7000) n) q where f and not g", "select id, (repeat(b, 400), a) in (select repeat(b, 400), a from r), (repeat(b, 400), a) not in (select repeat(b, 400), a from r) from l order by id", "update l set id = 10 where (a, b) in (select a, b from r) or (a, b) not in (select a, b from r) returning a", "select id from l where a in (select a from r) or b in (select b from r) order by id"],
    ROWS + [
        # one value
        "select (select 1), (select null), (select 'x')", "select (select 1 where false)", "select (select id from t where id = 2)", "select (select id from t)", "select (select id, a from t)", "select (select from t)", "select (select id from t limit 1 offset 10)", "select (select 1) + 1", "select (select '1') + 1", "select (select a from t where id = 4) is null", "select (select b from t where id = 1) || 'x'", "select (select 1 as n), (select max(id) from t), (select b as c from t where id = 1)", "select (values (1))", "select (values (1), (2))", "select (select 1 union select 1)", "select (select 1 union select 2)", "select ((select 1))", "select (select (select 2))", "select (select 1.50)::int", "select (select '2024-01-01')::date", "select (select 'x'::char(3)) || '|'", "select (select b::varchar(1) from t where id = 1)",
        # with something of the row around it
        "select id, (select count(*) from u where x = id) from t order by id", "select id, (select max(z) from u where x = t.id) from t order by id", "select id, (select z from u where x = t.id and y = 1) from t order by id", "select id, (select z from u where x = t.id) from t order by id", "select id, (select t.b) from t order by id", "select id, (select b) from t order by id", "select id, (select b || z from u where x = id and y = 1) from t order by id", "select id, (select count(*) from u where x = (select max(a) from t t2 where t2.a <= t.id)) from t order by id", "select id, (select sum(n) from (select y as n from u where x = t.id) q) from t order by id", "select id, (select sum(n) from (select y as n from u where x = t.id union all select t.id) q) from t order by id", "select id, (select y from u where x = t.id union select 9 order by 1 limit 1) from t order by id", "select id, (select id from (values (t.id * 2)) v (id)) from t order by id", "select id, (select max(q.m) from (select x, max(y) as m from u where x <= t.id group by x having max(y) >= t.a) q) from t order by id",
        "select id, (select u.y from u left join t t2 on t2.id = u.y and t2.id = t.id where u.x = t.id order by 1 limit 1) from t order by id", "select id, (select t.id + u.x from u order by 1 desc limit 1) from t order by id", "select id, (select a from u where x = 3) from t order by id", "select id, (select c) from t order by id", "select nope, (select 1) from t", "select id, (select t.* from u where x = 1 and y = 1) from t order by id", "select x, (select u.* limit 1) from u", "select id, exists (select t.* from u where x = t.id) from t order by id", "select id from t where exists (select nope.* from u)", "select id, (select sum(p) from (select t.*) q (p, o)) from t order by id", "select (select nope from t)", "select (select nope.x from t)", "select (select t.nope) from t", "select id, (select id from t t2 where t2.id = t.id + 1) from t order by id",
        # exists
        "select exists (select 1)", "select exists (select 1 where false)", "select exists (select 1 / 0 from t)", "select exists (select from none)", "select exists (select * from u), not exists (select * from none)", "select exists (select count(*) from none)", "select exists (select n from none group by n)", "select exists (select 1 from t limit 0)", "select exists (select 1 from t offset 4)", "select id from t where exists (select 1 from u where x = id) order by id", "select id from t where not exists (select 1 from u where x = id) order by id", "select id from t where exists (select 1 from u where x = id and y > 1) or id = 4 order by id", "select id, exists (select 1 from u where x = id) as e from t order by id", "select id from t where exists (select 1 from none) order by id", "select id from t where exists (select 1 from u) order by id", "select id from t where exists (select 1 from u where x = id having count(*) > 1) order by id", "select count(*) filter (where exists (select 1 from u where x = id)) from t",
        # in, any, all
        "select 1 in (select 1)", "select 1 in (select x from u)", "select 2 in (select x from u)", "select 2 in (select a from t)", "select 1 in (select a from t)", "select null in (select x from u)", "select null in (select n from none)", "select 1 not in (select n from none)", "select 2 not in (select a from t)", "select null::int = all (select n from none)", "select 1 in (select x, y from u)", "select (1, 2) in (select 1)", "select 1 in (select 'x')", "select 1 in (select '1')", "select '1' in (select 1)", "select 1.0 in (select x from u)", "select 'x' in (select z from u)", "select 'x  '::char(3) in (select z from u)",
        "select id from t where id in (select x from u) order by id", "select id from t where id not in (select x from u) order by id", "select id from t where id not in (select a from t) order by id", "select id from t where a in (select y from u where x = id) order by id", "select id from t where a not in (select y from u where x = id) order by id", "select id, a in (select x from u where y = 2) from t order by id", "select id, a > any (select y from u), a > all (select y from u), a <= any (select y from u), a <= all (select y from u) from t order by id", "select id, id < any (select a from t), id < all (select a from t), id >= any (select a from t), id >= all (select a from t), id <> any (select a from t), id = all (select a from t) from t order by id", "select id, id < any (select n from none), id < all (select n from none), a <> all (select n from none), a = any (select n from none) from t order by id", "select id, id <> any (select 1), id = all (select 1), id <> any (select x from u where false) from t order by id", "select id, b like any (select z || '%' from u) from t order by id", "select id, b < any (select z from u), b = any (select b from t) from t order by id", "select id, c in (select 1), c in (select 1.000) from t order by id", "select 1 = any (select array[1])", "select id from t where 1 / (id - 1) in (select 1) order by id",
        # arrays
        "select array(select id from t order by id)", "select array(select id from t where false)", "select array(select b from t order by id)", "select array(select id, a from t)", "select id, array(select y from u where x = id order by y desc) from t order by id", "select array(select z from u order by 1) || array(select 'q')", "select array(select array[id] from t)", "select cardinality(array(select id from t))", "select (array(select id from t order by id))[2]", "select array(select 'a')", "select array(select null)", "select array(select 1.5::numeric(4,2))",
    ],
    ROWS + [
        # where they can be
        "select id from t where id = (select max(x) from u)", "select id from t where id > (select min(x) from u) and id < (select max(id) from t) order by id", "select id from t where (select true) order by id", "select id from t where (select 1)", "select id from t where id = (select x from u)", "select id from none, t where n = (select x from u)", "select id from t order by (select count(*) from u where x = id) desc, id", "select id from t order by (select b) desc nulls last, id", "select id from t limit (select 2)", "select id from t order by id offset (select 3)", "select id from t limit (select id from t)", "select id from t limit (select null)", "select distinct (select a) from t order by 1", "select distinct on ((select a)) a, id from t order by (select a), id", "select a, (select count(*) from u where y = a) from t group by a order by a", "select (select max(x) from u where y = a), count(*) from t group by 1 order by 1", "select (select b), count(*) from t group by a", "select a, count(*) from t group by a having count(*) > (select min(y) from u) order by a", "select a, count(*) from t group by a having exists (select 1 from u where y = a) order by a", "select a from t group by a having exists (select 1 from u where y = b)", "select a, (select max(id) from t t2 where t2.a = t.a and t2.id < count(*) + 2) from t group by a order by a", "select sum((select max(y) from u where x = id)) from t", "select max(id) + (select 1) from t", "select max(id), (select id) from t", "select count(*), (select count(*) from u) from t", "select sum(id) filter (where id in (select x from u)) from t", "select count(*) from t having (select false)", "select (select count(id)) from t", "select (select count(id) from u) from t", "select (select sum(t.id + u.x) from u) from t order by 1",
        "values ((select 1)), ((select max(id) from t))", "values (1), (2) order by (select -column1)", "values (1), (2) limit (select 1)", "select * from (values (1, (select 2))) v", "select case when id = 1 then (select 10) when id = 2 then (select 1 / (id - 2)) end from t where id < 2", "select coalesce(b, (select 'none ' || id)) from t order by id", "select id between (select 2) and (select 3) from t order by id", "select id in (1, (select 3)) from t order by id", "select id in ((select 2), (select 3)) from t order by id", "select nullif(id, (select 2)) from t order by id", "select id from t where not (id in (select x from u)) order by id", "select id from t where (id in (select x from u)) is not true order by id", "select id from t where id in (select x from u) and id in (select y from u) order by id", "select id from t where id in (select x from u) or b is null order by id",
        # joins
        "select t.id, u.y from t join u on u.x = t.id and u.y = (select max(y) from u u2 where u2.x = t.id) order by 1, 2", "select t.id, u.y from t left join u on u.x = t.id and u.y = (select max(y) from u u2 where u2.x = t.id) order by 1, 2", "select t.id, u.y from t left join u on u.x = t.id where u.y is not distinct from (select max(y) from u u2 where u2.x = t.id) order by 1, 2", "select t.id, u.y from t full join u on u.x = t.id and exists (select 1 from u u2 where u2.x = t.id and u2.y > u.y) order by 1, 2", "select t.id, u.y from t, u where exists (select 1 from t t2 where t2.id = t.id and t2.a = u.y) order by 1, 2", "select t.id, u.y from t join u on t.id in (select u.x) order by 1, 2", "select t.id from t left join u on u.x = t.id and u.x in (select a from t) order by 1", "select t.id, u.x from t join u on true where t.id + u.x = (select max(id) from t) order by 1, 2", "select t.id, u.x from t join u on t.id = (select u.x) order by 1, 2", "select q.id from (select id from t where exists (select 1 from u where x = id)) q where q.id in (select 3)", "select q.n from (select id, (select count(*) from u where x = id) as n from t) q where n > 0 order by n", "select q.id from (select id, (select 1 / 0) as bad from t) q order by id",
        # INSERT
        "insert into none values ((select max(id) from t)), ((select count(*) from none))", "insert into none select (select count(*) from none) from t returning n", "insert into none select n + 10 from none where n = (select max(n) from none)", "insert into none values (exists (select 1))", "insert into none values ((select id from t))", "insert into u values (9, (select max(y) + 1 from u), (select b from t where id = 1)) returning *", "select * from none order by n", "select * from u order by x, y",
        # settings of how texts compare
        "select id from t where b in (select z from u) order by id", "select z = (select 'x' collate \"und-x-icu\") from u order by z", "select (select z from u where y = 2) < b from t order by id", "select id from t where b > (select 'a') order by id",
        # the same query again
        "select (select b), count(*) from t group by (select b) order by 1", "select (select  B ), count(*) from t group by (select b /* the same */) order by 1", "select (select c), count(*) from t group by (select b)", "select (select max(x) from u where y = a) + 1, count(*) from t group by (select max(x) from u where y = a) order by 1", "select (select max(x) from u where y = id), count(*) from t group by (select max(x) from u where y = a)", "select distinct (select b) from t order by (select b)", "select distinct (select b) from t order by (select c)", "select (select '@1'), (select '@2')", "select (select '\"@1'), (select '\"@2')", "select q.n from (select 1 as n) q, (select 1 as n) p where exists (select 1 as n) and (select 1 as n) = 1", "select exists (select id from t), array(select id from t), (select id from t limit 1), (select id from t limit 1) is null, exists (select id from t where false), exists (select id from t where false)",
        "select x1.id from t x1 join u y1 on (select x1.id) = 1 join t x2 on (select x2.id) = 1 where (select x2.id) = (select x1.id) order by 1", "select (select x from u where y = 2 and x = id), (select x from u where y = 2 and x = a) from t order by id",
        # a condition that says nothing about the rows of the query it's around
        "select id, array(select n from (values (1), (2)) q (n) where a >= 2) from t order by id", "select id, (select count(*) from (values (1), (2)) q (n) where a >= 2 and n > 0) from t order by id", "select id, (select n from (select count(*) as n from u) q where a >= 2) from t order by id", "select id, array(select x from (select x from u order by x limit 2) q where a >= 2) from t order by id", "select id, exists (select from (select x from u union select y from u) q where a >= 2) from t order by id", "select id, array(select y from (select y, count(*) from u group by y) q where a >= 2 order by y) from t order by id", "select id, q.* from t, lateral (select x, n from (select x, count(*) as n from u group by x having count(*) > 1) q where a = 1) q order by id",
        "prepare p (int) as select * from (values (1), (2)) q (n) where $1 > 2", "execute p (null)", "execute p (1)", "execute p (3)",
        "select id from t where id = (select 2) and id = (select 2)", "select (select max(id) from t where id < (select max(id) from t)), (select max(id) from t where id < (select max(id) from t))",
    ],
    ROWS + [
        # LATERAL
        "select t.id, q.* from t, lateral (select y, z from u where x = t.id) q order by 1, 2", "select t.id, q.y from t left join lateral (select y from u where x = t.id order by y desc limit 1) q on true order by 1", "select t.id, q.y from t cross join lateral (select y from u where x = t.id) q order by 1, 2", "select t.id, q.y from t inner join lateral (select y from u where x = t.id) q on q.y > 1 order by 1, 2", "select t.id, q.y from t left join lateral (select y from u where x = t.id) q on q.y > 1 order by 1, 2", "select t.id, q.y from t left join lateral (select y from u where x = t.id) q on q.y = t.a order by 1, 2",
        "select t.id, q.y from t left join lateral (select y from u where x = t.id) q on q.y = t.a where q.y is null order by 1, 2", "select t.id, q.y from t left join lateral (select y from u where x = t.id) q on true where q.y > 1 order by 1, 2", "select t.id, q.y from t left join lateral (select y from u where x = t.id) q on true where coalesce(q.y, 0) <> t.a order by 1, 2", "select t.id, a.n, b.m from t left join lateral (select count(*) as n from u where x = t.id) a on true left join lateral (select max(y) + a.n as m from u where x = t.id) b on true order by 1", "select * from t, lateral (select t.id + 1) q (n), lateral (select n * 2, t.a) r (m, o) order by id",
        "select * from t, lateral (select 1) q order by id", "select * from t, lateral (select * from u) q order by id, x, y", "select t.id, q.x from t, lateral (values (t.id), (t.a)) q (x) order by 1, 2", "select t.id, q.x from t, lateral (select t.id union all select y from u where x = t.id) q (x) order by 1, 2", "select t.id, q.x from t, lateral (select t.id union select y from u where x = t.id order by 1 desc limit 1) q (x) order by 1, 2", "select t.id, q.x from t, lateral (select a from t t2 where t2.id > t.id group by a having count(*) >= t.a) q (x) order by 1, 2",
        "select t.id, u.x, q.s from t join u on u.x = t.id, lateral (select t.id + u.y as s) q order by 1, 2, 3", "select t.id, q.* from t, lateral (select u.y, t2.id as other from (u join t t1 on t1.id = u.x and u.y = t.a) right join t t2 on t2.id = u.x) q order by 1, 2, 3", "select t.id, q.* from t, lateral (select u.y, t2.id as other from t t2 left join (u join t t1 on t1.id = u.x and u.y = t.a) on t2.id = u.x) q order by 1, 2, 3", "select t.id, q.* from t, lateral (select u.y, t2.id as other from (u join t t1 on t1.id = u.x and u.y = t.a) full join t t2 on t2.id = u.x) q order by 1, 2, 3", "select t.id, u.x, q.s from t, u left join lateral (select t.id + u.y as s) q on true order by 1, 2, 3", "select t.id, u.x, q.s from t, u left join lateral (select t.id as s where u.y = 1) q on q.s = u.x order by 1, 2, 3", "select t.id, u.x, q.s from t cross join (u left join lateral (select u.y as s) q on true) order by 1, 2, 3", "select t.id, q.x, q.s from t cross join lateral (select u.x, p.s from u left join lateral (select t.id * u.y as s) p on p.s > 1) q order by 1, 2, 3",
        "select t.id, q.n from t join lateral (select count(*) as n from t t2 where t2.a = t.a) q on q.n = 2 order by 1", "select q.n, count(*) from t, lateral (select count(*) as n from u where x = t.id) q group by q.n order by 1", "select t.id from t, lateral (select 1 from u where x = t.id limit 1) q order by 1", "select t.id, q.id from t, lateral (select t2.id from t t2 where t2.id < t.id) q order by 1, 2", "select x, id, w from (t join u on t.id = u.x) left join lateral (select x + id as w) q on true order by 1, 2, u.y", "select id, w from t t1 join t t2 using (id) left join lateral (select id * 2 as w) q on true order by 1", "select id, w from t full join (select 9 as id) t2 using (id) left join lateral (select id * 2 as w) q on true order by 1",
        "select * from lateral (select 1) q", "select * from lateral (select t.id) q, t", "select * from t right join lateral (select t.id) q on true", "select * from t full join lateral (select t.id) q on true", "select * from t right join lateral (select id) q on true", "select * from t left join (select t.id) q on true", "select * from (select t.id) q, t", "select * from t t1, (select t.id) q", "select * from t, lateral (select id from u) q order by 1, 6 limit 3", "select * from t, lateral (select nope) q", "select * from t join lateral (select t.id) t on true", "select t.id, q.* from t, lateral (select sum(t.id)) q", "select * from t, lateral (select 1 / (t.id - 9)) q (z) order by id",
        "select id, (select s from u, lateral (select u.y + t.id as s) q where u.x = t.id order by 1 limit 1) from t order by id", "select id from t where exists (select 1 from u, lateral (select u.y = t.id as f) q where q.f) order by id", "select t.id, q.y from t, lateral (select y from u where x = t.id and exists (select 1 from t t2 where t2.id = u.y and t2.a = t.a)) q order by 1, 2", "select q.id, r.k from (select id from t where a = 1) q left join lateral (select q.id * 10 as k) r on true order by 1", "select t.id, u.x, v.x from t left join u on u.x = t.id and u.y = 1 left join lateral (select x from u u2 where u2.x = u.x and u2.y = 2) v on true order by 1",
        "update t set a = q.m from lateral (select max(y) as m from u) q where id = 1 returning id, a", "update t set a = q.id from lateral (select t.id) q", "update t set a = q.m from u, lateral (select u.y * 100 as m) q where id = u.x and u.y = 1 returning id, a, q.m", "delete from u using t, lateral (select t.id + 0 as k) q where x = q.k and t.a = 9 returning *", "delete from u using lateral (select u.x) q", "insert into none select q.y from t, lateral (select y from u where x = t.id) q returning n", "select * from t, lateral (select t.*) q order by 1", "select t.id, q from t, lateral (select 1) q",
        # as Drizzle asks for a table with its related rows
        "select \"t\".\"id\", \"t\".\"b\", \"t_posts\".\"data\" as \"posts\" from \"t\" \"t\" left join lateral (select coalesce(max(\"t_posts\".\"y\"), 0) as \"data\" from (select * from \"u\" \"t_posts\" where \"t_posts\".\"x\" = \"t\".\"id\" order by \"t_posts\".\"y\" desc limit 5) \"t_posts\") \"t_posts\" on true order by \"t\".\"id\" limit 3",
    ],
]


def source(r, tables, item):
    """A table or two, or a query, with a condition that may name something of `item`."""
    used = list(item.named)
    inner, parts = sources(r, tables, r.choice([1, 1, 1, 1, 2]), used, 2)
    text = inner.text + conditions(r, inner, parts)
    if item.named and r.random() < 0.75:
        got = pair(r, inner, Item("", item.named, []))
        if got:
            text += "%s%s %s %s" % (" and " if " where " in text and text.count("(") == text.count(")") and conditions_end(text) else " where ", got[0], r.choice(["=", "=", "=", "=", "<", ">=", "<>"]), got[1])
    return text, inner


def conditions_end(text):
    """Whether its last WHERE belongs to itself and not to a query in it."""
    return text.rfind(" where ") > text.rfind(")") or text[text.rfind(" where "):].count("(") == text[text.rfind(" where "):].count(")")


def value(r, tables, item, sure=True):
    """A query that gives one value, and its type."""
    text, inner = source(r, tables, item)
    x, t = column(r, inner)
    k = r.random()
    if k < 0.3:
        return "(select count(%s) from %s)" % (r.choice(["*", x]), text), "bigint"
    if k < 0.6 and t not in ("bool", "uuid", "xid") and t not in LOOK_ALIKE:
        return "(select %s(%s) from %s)" % (r.choice(["min", "max"]), x, text), t
    if k < 0.65 and item.named:
        x, t = column(r, item, 0)
        return "(select %s)" % x, t
    if t == "xid" or t in LOOK_ALIKE:
        return "(select count(*) from %s)" % text, "bigint"
    if not sure and k < 0.7:
        return "(select %s from %s)" % (x, text), t
    return "(select %s from %s order by 1%s limit 1)" % (x, text, r.choice(["", " desc"])), t


def test(r, tables, item):
    k = r.random()
    if k < 0.35:
        text, inner = source(r, tables, item)
        return "%sexists (select %s from %s)" % (r.choice(["", "", "not "]), r.choice(["1", "*", column(r, inner)[0]]), text)
    if k < 0.75:
        text, inner = source(r, tables, item)
        got = pair(r, item, inner)
        if got:
            way = r.choice(["in", "in", "in", "not in", "not in", "= any", "<> all", "< any", "> all", ">= any", "<= all", "<> any", "= all"])
            return "%s %s (select %s from %s)" % (got[0], way, got[1], text)
    x, t = value(r, tables, item)
    return "%s %s" % (x, r.choice(["is null", "is not null", "= " + r.choice(TYPES[t]), "> " + r.choice(TYPES[t]), "<> " + r.choice(TYPES[t])]))


def beside(r, tables, item, name):
    """Puts a LATERAL query on the right of `item`."""
    text, inner = source(r, tables, item)
    k = r.random()
    if k < 0.2:
        x, t = column(r, item, 0)
        query, columns = "select %s, %s from %s" % (x, column(r, inner)[0], text), 2
    elif k < 0.4:
        query, columns = "select count(*), max(%s) from %s" % (next((x for x, t in inner.columns if t not in ("bool", "uuid", "xid")), "1"), text), 2
    else:
        query, columns = "select %s, %s from %s order by 1, 2%s" % (column(r, inner)[0], column(r, inner)[0], text, r.choice(["", " limit 1", " limit 2", " offset 1"])), 2
    how = r.choice([", lateral (%s) %s", " left join lateral (%s) %s on true", " cross join lateral (%s) %s", " left join lateral (%s) %s on %s.la is not null", " join lateral (%s) %s on %s.lb = %s.lb"])
    alias = "%s (la, lb)" % name
    return how % ((query, alias) + (name,) * (how.count("%s") - 2))


def select_beside(r, tables):
    item, parts = sources(r, tables, r.choice([1, 1, 2, 3]))
    text = item.text
    names = ["q9%s" % c for c in "ab"[: r.choice([1, 1, 2])]]
    for n in names:
        text += beside(r, tables, item, n)
    outputs = [column(r, item)[0]] + [n + c for n in names for c in (".la", ".lb")]
    if r.random() < 0.2:
        outputs.append(value(r, tables, item)[0])
    where = conditions(r, item, parts + 1)
    if r.random() < 0.3:
        where += "%s%s.la is %snull" % (" and " if conditions_end(where) and " where " in where else " where ", r.choice(names), r.choice(["", "not "]))
    return "select %s from %s%s" % (", ".join(outputs), text, where if where.count(" where ") < 2 else "")


def select(r, tables):
    if r.random() < 0.35:
        return select_beside(r, tables)
    item, parts = sources(r, tables, r.choice([1, 1, 2, 3]))
    outputs = []
    for _ in range(r.choice([1, 2, 2, 3])):
        outputs.append(value(r, tables, item, parts > 1)[0] if r.random() < 0.6 else column(r, item)[0])
    if r.random() < 0.2:
        outputs.append(test(r, tables, item))
    return "select %s from %s%s" % (", ".join(outputs), item.text, conditions(r, item, parts))


def script(r):
    import group_scripts

    tables = [Made(r, n) for n in "tuv"[: r.randint(1, 3)]]
    out = [t.create for t in tables]
    for t in tables:
        for _ in range(r.choice([1, 2])):
            out += t.rows(r)
    join_scripts.ASK = lambda item: test(r, tables, item)
    for _ in range(r.randint(8, 14)):
        k = r.random()
        if k < 0.45:
            out.append(select(r, tables))
        elif k < 0.7:
            out.append(join_scripts.select(r, tables))
        elif k < 0.8:
            out.append(query(r, tables, 0)[0])
        elif k < 0.85:
            out.append(set_query(r, tables, 0)[0])
        else:
            item, parts = (leaf(r, tables, []), 1) if r.random() < 0.6 else sources(r, tables, 3)
            out.append(group_scripts.grouped(r, tables, item, parts) if r.random() < 0.7 else group_scripts.distinct(r, item, parts))
    join_scripts.ASK = None
    return out
