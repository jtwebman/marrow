"""Chosen scripts about queries inside queries for sql_diff.py. Random ones come from join_scripts.py."""

ROWS = [
    "create table t (id int primary key, a int, b text, c numeric)", "create table u (x int, y int, z text collate \"C\", primary key (x, y))",
    "insert into t values (1, 1, 'a', 1.0), (2, 1, 'b', 1.00), (3, 2, null, null), (4, null, 'ä', 2)", "insert into u values (1, 1, 'x'), (1, 2, 'y'), (3, 1, 'Z')",
]

CHOSEN = [
    ROWS + [
        # names
        "select * from (select id, b from t) q order by id", "select q.id from (select id from t) q order by q.id", "select * from (select id, b from t) q (n) order by n", "select b, n from (select id, b from t) as q (n) order by n", "select * from (select id from t) q (n, m)", "select id from (select id from t) order by id", "select t.id from (select id from t)", "select unnamed_subquery.id from (select id from t)",
        "select * from (select 1 as a, 2 as a) q", "select a from (select 1 as a, 2 as a) q", "select q.* from (select id + 1, count(*) from t group by id) q order by 1", "select \"?column?\" from (select 1 + 1) q", "select max from (select max(id) from t) q", "select * from (select 1) q, (select 2) q", "select * from (select 1), (select 2)", "select * from (select 1 as t) t, t t2 order by id",
        "select * from t, (select t.id) q", "select * from t join (select t.id) q on true", "select * from (select nope from t) q", "select nope from (select id from t) q", "select * from (select id from nope) q", "select x.id from (select x.id from t x) q", "select id from t q where exists (select 1) and false",
        "select b as id from (select id, b from t) q order by q.id", "select 1 from (select from t) q", "select * from (select) q", "select count(*) from (select from t) q",
        # what it is
        "select * from (select null as n, 'x' as s, 1 as i, 1.50 as d) q", "select n || 'a' from (select null as n) q", "select s + 1 from (select '1' as s) q", "select 'a' || s from (select 'b' as s) q", "select * from (select b::varchar(3), c::numeric(6,2) from t) q order by 1", "select n = 'x' from (select 'x'::char(3) as n) q",
        "select z from (select z from u) q order by z", "select z from (select z from u) q order by z collate \"und-x-icu\"", "select z || 'a' from (select z from u) q order by 1", "select z < b from (select z, b from t, u where t.id = u.x) q order by 1", "select z from (select z collate \"und-x-icu\" from u) q order by z", "select b from (select b from t) q where b > 'Z' order by b",
        # order, limits, and what's in the rows
        "select * from (select id from t order by id desc limit 2) q order by id", "select id from (select id from t order by id limit 2 offset 1) q where id > 2", "select id from (select id from t where id > 1) q where id < 4 order by id", "select count(*) from (select id from t limit 0) q", "select count(*), sum(n) from (select a, count(*) as n from t group by a) q", "select * from (select distinct a from t) q order by a", "select a from (select distinct on (a) a, id from t order by a, id desc) q order by a", "select * from (select a, count(*) from t group by a having count(*) > 1) q",
        "select * from (select * from (select * from (select id from t) x where id > 1) y where id < 4) z order by id", "select * from (select sum(id) from t) q", "select * from (select id from t where id = 2) q where id = 2", "select * from (select 1 as n where false) q", "select n + 1 from (select 1 as n) q where n = 1",
        # what isn't read isn't worked out
        "select id from (select id, 1 / 0 as bad from t) q order by id", "select bad from (select id, 1 / 0 as bad from t) q", "select id from (select id, 1 / (id - 1) as bad from t) q order by id", "select id from (select id, 1 / (id - 1) as bad from t) q where bad = 1", "select count(*) from (select 1 / (id - 1) from t) q", "select 1 from (values (1 / 0)) v", "select n from (values (1, 1 / 0)) v (n) ",
        # joined
        "select t.id, q.n from t join (select a, count(*) as n from t group by a) q on q.a = t.a order by t.id", "select t.id, q.n from t left join (select a, count(*) as n from t group by a) q on q.a = t.a order by t.id", "select t.id, q.x from t left join (select x from u where y = 1) q on q.x = t.id order by t.id", "select q.id, r.id from (select id from t) q full join (select id + 2 as id from t) r on q.id = r.id order by 1, 2", "select * from (select id from t) q natural join (select id, b from t) r order by id", "select id, b from (select id from t) q join (select id, b from t) r using (id) order by id",
        "select t.b, u.z from t, u, (select 1 as n) q where t.id = u.x and u.y = q.n order by 1", "select (q).id from (select id from t) q", "select q from (select id from t) q",
    ],
    ROWS + [
        # VALUES
        "select * from (values (1, 'a'), (2, null)) v order by 1", "select * from (values (1, 'a'), (2, null)) v (n, s) order by n desc", "select column1 from (values (1), (2.5)) v order by 1", "select * from (values (1), ('x')) v", "select * from (values (null), (null)) v", "select n || 'x' from (values ('a'), (null)) v (n) order by 1", "select * from (values (1, 2), (3)) v", "select * from (values (1)) order by 1", "select v.column1 from (values (1)) as v",
        "values (3), (1), (2) order by 1", "values (3, 'c'), (1, 'a') order by column2 desc", "values (3), (1), (2) order by 1 limit 1", "values (3), (1), (2) limit 2", "values (3), (1), (2) offset 2", "values (1) order by nope", "values (2), (1) order by column1 + 1", "values (2), (1) order by 2", "values (2), (1) order by count(*)", "values ('b'), ('a'), (null) order by 1 nulls first", "values (1), (2) limit null", "values (1) limit -1", "values (1) order by count(column1)",
        "select sum(column1) from (values (1), (2)) v", "select id, w from t join (values (1, 'one'), (2, 'two')) v (n, w) on n = id order by id",
        # INSERT
        "insert into u select id + 10, n, b from (select id, 7 as n, b from t) q returning *", "insert into u (y, x) select * from (values (1, 20), (2, 21)) v returning x, y", "insert into u values (30, 1, 'q') , (31, 1, 'r') returning z", "insert into u values (41, 1), (40, 1) order by 1 returning x", "insert into u select x + 50, y, z from (select * from u) u where x < 5 returning x", "insert into u select * from (select id, null, b from t) q", "insert into u select n from (select id as n from t) q", "insert into u select * from (values (1.5, 2.5, 3)) v returning *", "insert into u select q.nope from (select id from t) q", "insert into u values (60, 1, (select 1))", "insert into u select x.x, 100, null from (select 77 as x) x returning *", "select * from u order by x, y",
        # UPDATE and DELETE
        "update t set b = q.z from (select x, min(z) as z from u group by x) q where q.x = t.id returning t.id, t.b, q.z", "update t set a = n from (values (1, 100), (2, 200)) v (i, n) where i = id returning id, a, v.n", "delete from t using (select x from u where x > 2) q where q.x = t.id returning t.*", "update t set a = q.id from (select t.id) q", "select * from t order by id",
    ],
]
