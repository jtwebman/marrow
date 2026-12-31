"""Scripts about FOR UPDATE and the like, for scripts/sql_diff.py. Three sessions lock rows, wait for each other, change them and give up."""

import ask_scripts
import join_scripts

JOBS = ["create table jobs (id int primary key, done bool not null default false, who text)", "insert into jobs (id) select i from generate_series(1, 6) i"]
PAIR = ["create table a (id int primary key, b int, n int)", "create table b (id int primary key, t text)", "insert into b values (1, 'one'), (2, 'two'), (3, 'three')", "insert into a values (1, 1, 10), (2, 1, 20), (3, 2, 30), (4, null, 40)"]
KEYS = ["create table k (id int primary key, e int unique, n int, p int)", "create unique index on k (p) where p > 0", "create unique index on k ((n + 100))", "insert into k values (1, 10, 1, 1), (2, 20, 2, 2), (3, null, 3, 3)"]
TWO = ["create table g (a int primary key, b int)", "create table h (a int primary key, b int)", "insert into g values (1, 1), (2, 2)", "insert into h values (1, 1), (2, 2)"]
MODES = ["access share", "row share", "row exclusive", "share update exclusive", "share", "share row exclusive", "exclusive", "access exclusive"]
EXPRESSIONS = ["n + b", "-n", "+n", "n::text || b", "nullif(n, 20)", "coalesce(b, n, 0)", "greatest(n, b)", "least(n, 25, b)", "case b when 1 then n when 2 then -n end", "case when n > 15 then 'x' when b = 1 then 'y' else null end", "abs(n - 25)", "array[b, n]", "(array[b, n])[2]", "substr('hello', b, 2)", "upper(n::text || 'x')",
               "(select t from b where b.id = a.b)", "(select max(b.id) + a.n from b)", "array(select b.id + a.id from b order by 1)", "n::numeric / 3", "round(n / 7.0, 2)", "'2020-01-01'::date + n", "n * interval '1 day'", "extract(year from '2020-01-01'::date + n)", "'x' || id collate \"C\"", "json_build_object('n', n)", "(jsonb_build_object('n', n) -> 'n')::text", "position('0' in n::text)", "length((select string_agg(t, a.n::text order by t) from b))"]
TESTS = ["b = 1", "n between 10 and 25", "not (n between b and 15)", "b in (1, 3)", "n not in (10, b)", "b is null", "b is distinct from 1", "(b = 1) is not true", "n = any (array[10, b, 30])", "n > all (array[b, 5])", "id = any (select b.id from b)", "n <> all (select b.id from b where b.id <> a.b)", "exists (select 1 from b where b.id = a.b and t like 'o%')", "n::text like '%0'", "n::text ilike '_0' escape '!'", "n::text ~ '^[12]'", "b = 1 or n > 25 and not n = 40", "b = 1 and n = 10", "n::text collate \"C\" > '2'"]
REFERS = KEYS + ["create table r (id int primary key, e int references k (e))"]
LOOSE = ["create table l (x int, y text)", "insert into l values (1, 'a'), (2, 'b'), (2, 'b')"]

CHOSEN = [
    # what it is without anyone else
    JOBS + PAIR + LOOSE + ["select * from jobs where id < 3 order by id for update", "select id from jobs order by id limit 2 for update", "select id from jobs order by id desc offset 1 limit 2 for no key update", "select id from jobs limit 0 for share", "select count(*) from (select id from jobs for update) x",
     "select a.id, b.t from a join b on a.b = b.id order by a.id for update", "select a.id, b.t from a left join b on a.b = b.id order by a.id for update of a", "select a.id, t from a, b where a.b = b.id order by 1 for update of b, a", "select * from l order by x for update", "select x + 1 as z, y || 'x' from l where x > 1 order by y, x for share",
     "select 1 for update", "select * from generate_series(1, 2) for update", "select id from a, generate_series(1, 2) g order by id, g for update", "select id, v from a, (values (1), (2)) v (v) order by 1, 2 for update", "with w as (select 1 as x) select id, x from a, w order by id for update", "select id from jobs where id in (select b from a) order by id for update",
     "select id, (select t from b where b.id = a.b) from a order by id for update", "select nextval from (select 1 as nextval) x for update", "select a.* from a order by n + 1 desc for update", "select from jobs for update", "select a.id from a order by 1 for update"],
    # what it can't be with
    JOBS + PAIR + ["select distinct done from jobs for update", "select done from jobs group by done for update", "select max(id) from jobs for share", "select 1 from jobs having true for update", "select generate_series(1, 2) from jobs for update", "select id from jobs union select 1 for update", "(select id from jobs for update) union select 1", "values (1) for update",
     "select * from jobs for update of nothing", "select * from jobs for update of public.jobs", "select * from jobs j for update of jobs", "select * from (a join b on a.b = b.id) x for update of x", "select * from generate_series(1, 2) g for update of g", "with w as (select 1) select * from w for update of w", "select * from a left join b on a.b = b.id for update",
     "select * from a left join b on a.b = b.id for update of b", "select * from a right join b on a.b = b.id for share of a", "select * from a full join b on a.b = b.id for update of a", "select a.id from a left join b on a.b = b.id where b.t > 'a' order by 1 for update", "select a.id from a full join b on a.b = b.id where b.t > 'a' and a.n > 0 order by 1 for update",
     "select a.id from a full join b on a.b = b.id where a.n > 0 order by 1 for update of a", "select a.id from a full join b on a.b = b.id where a.n > 0 order by 1 for update of b", "begin read only", "select * from jobs for update", "rollback", "begin read only", "select 1 for update", "select * from (select * from jobs for share) x", "rollback", "select * from jobs for update nowait skip locked", "select * from jobs for update for share for update of jobs nowait"],
    # jobs are handed out one by one
    JOBS + ["begin", "@2 begin", "@3 begin"] + ["@%d select id from jobs where not done order by id limit 1 for update skip locked" % i for i in (1, 2, 3)] + ["update jobs set done = true, who = 'one' where id = 1", "commit", "@2 rollback", "select id from jobs where not done order by id limit 2 for update skip locked", "@3 commit", "select id from jobs where not done order by id for update skip locked", "select * from jobs order by id"],
    JOBS + ["begin", "select id from jobs where not done order by id limit 2 for update skip locked", "@2 select id from jobs where not done order by id limit 2 for update skip locked", "@2 select id from jobs order by id offset 1 limit 2 for update skip locked", "@2 select id from jobs order by id desc limit 5 for update skip locked", "@2 select id from jobs where id = 1 for update nowait", "@2 select id from jobs where id = 3 for update nowait", "@2 select id from jobs order by id for share nowait", "commit", "@2 select id from jobs where id = 1 for update nowait"],
    # a job that's done while someone waits for it isn't one any more, and the next one is taken
    JOBS + ["begin", "select id from jobs where not done order by id limit 1 for update", "@2 begin", "@2 select id from jobs where not done order by id limit 1 for update", "update jobs set done = true where id = 1", "commit", "@2 rollback"],
    JOBS + ["begin", "update jobs set who = 'x' where id = 1", "@2 begin", "@2 select id, who from jobs where not done order by id limit 1 for update", "commit", "@2 update jobs set who = who || 'y' where id = 1", "@2 commit", "select * from jobs where id = 1"],
    JOBS + ["begin", "delete from jobs where id = 1", "@2 select id, who from jobs order by id limit 2 for update", "commit", "select count(*) from jobs"],
    # the row moves to another key, comes back, or someone else takes its place
    JOBS + ["begin", "update jobs set id = 100 where id = 1", "@2 select id, who from jobs where who is null order by id for update", "commit"],
    JOBS + ["begin", "update jobs set id = 100 where id = 1", "@2 select id, who from jobs where id = 1 for update", "commit"],
    JOBS + ["begin", "update jobs set id = 100 where id = 1", "insert into jobs values (1, false, 'other')", "@2 select id, who from jobs where id < 3 order by id for update", "@3 select id from jobs where id < 3 order by id for update skip locked", "commit"],
    # the order stays as it was, and what comes out is new
    JOBS + ["begin", "update jobs set who = 'z' where id = 2", "@2 select id, who, id * 2 as d from jobs order by who nulls first, id for update", "commit"],
    # a change that's undone was none
    JOBS + ["begin", "update jobs set done = true where id = 1", "@2 select * from jobs where id = 1 and not done for update", "rollback"],
    # which go together
    JOBS + ["begin", "@2 begin", "@3 begin", "select id from jobs where id = 1 for share", "@2 select id from jobs where id = 1 for share", "@3 update jobs set who = 'x' where id = 1", "commit", "@2 commit", "@3 commit", "select who from jobs where id = 1"],
    JOBS + ["begin", "@2 begin", "select id from jobs where id = 1 for no key update", "@2 select id from jobs where id = 1 for share nowait", "@2 rollback", "@2 select id from jobs where id = 1 for no key update skip locked", "@2 delete from jobs where id = 1", "commit", "select count(*) from jobs"],
    # both share, and both want more
    JOBS + ["begin", "@2 begin", "select id from jobs where id = 1 for share", "@2 select id from jobs where id = 1 for share", "update jobs set who = 'a' where id = 1", "@2 update jobs set who = 'b' where id = 1", "rollback", "@2 rollback", "select who from jobs where id = 1"],
    JOBS + ["begin", "@2 begin", "@3 begin", "select id from jobs where id = 1 for share", "@2 select id from jobs where id = 1 for share", "@3 select id from jobs where id = 2 for update", "@3 select id from jobs where id = 1 for update", "@2 select id from jobs where id = 2 for update", "commit", "@2 rollback", "@3 rollback"],
    JOBS + ["begin", "@2 begin", "select id from jobs where id = 1 for update", "@2 select id from jobs where id = 2 for update", "select id from jobs where id = 2 for update", "@2 select id from jobs where id = 1 for update", "@2 rollback", "rollback"],
    # savepoints
    JOBS + ["begin", "savepoint s", "select id from jobs where id = 1 for update", "@2 select id from jobs where id = 1 for update", "rollback to s", "savepoint t", "select id from jobs where id = 2 for update", "@2 select id from jobs where id = 2 for update skip locked", "select id from jobs where id = 2 for update of nobody", "@2 select id from jobs where id = 2 for update skip locked", "rollback to s", "@2 select id from jobs where id = 2 for update skip locked", "commit"],
    JOBS + ["begin", "select id from jobs where id = 1 for share", "savepoint s", "select id from jobs where id = 1 for update", "@2 select id from jobs where id = 1 for share skip locked", "rollback to s", "@2 select id from jobs where id = 1 for share skip locked", "@2 select id from jobs where id = 1 for update skip locked", "commit"],
    # one snapshot for the whole transaction
    JOBS + ["begin isolation level repeatable read", "select count(*) from jobs", "@2 begin", "@2 select id from jobs where id = 1 for update", "select id from jobs where id = 1 for update", "@2 commit", "update jobs set who = 'a' where id = 1", "commit"],
    JOBS + ["begin isolation level repeatable read", "select count(*) from jobs", "@2 update jobs set who = 'b' where id = 1", "select id from jobs where id = 2 for update", "select id from jobs where id = 1 for update", "rollback", "begin isolation level repeatable read", "select count(*) from jobs", "@2 delete from jobs where id = 1", "select id from jobs where id = 1 for share", "rollback"],
    JOBS + ["begin isolation level repeatable read", "select count(*) from jobs", "@2 begin", "@2 insert into jobs values (1) on conflict (id) do update set who = 'x' where false", "select id from jobs where id = 1 for update skip locked", "insert into jobs values (1) on conflict do nothing", "@2 commit", "update jobs set who = 'mine' where id = 1", "commit", "select who from jobs where id = 1"],
    # joins: only what's named, and the conditions once more
    PAIR + ["begin", "select a.id, b.t from a join b on a.b = b.id where a.id = 1 for update of a", "@2 select id from b order by id for update nowait", "@2 select id from a order by id for update skip locked", "commit"],
    PAIR + ["begin", "update a set b = 2 where id = 1", "@2 select a.id, b.id, b.t, n from a join b on a.b = b.id order by a.id for update of a", "commit", "begin", "update a set b = 3 where id = 1", "@2 select a.id, b.id, b.t, n from a left join b on a.b = b.id order by a.id for update of a", "commit"],
    PAIR + ["begin", "update b set t = 'new' where id = 1", "@2 select a.id, b.t, b.t || a.n from a join b on a.b = b.id order by a.id for update", "commit", "begin", "update b set t = 'zzz' where id = 1", "@2 select a.id, b.t from a join b on a.b = b.id and b.t < 'p' order by a.id for update", "commit"],
    PAIR + ["begin", "update a set b = 3 where id = 1", "@2 select a.id, b.id, c.id from a left join (b join b c on b.id = c.id) on a.b = b.id where n < 30 order by a.id for update of a", "commit", "begin", "update a set n = 99 where id = 2", "@2 select a.id, b.id from b right join a on a.b = b.id where n < 30 order by a.id for update of a", "commit"],
    PAIR + ["begin", "update a set n = 0 where id = 2", "@2 select a.id, n, b.id from a full join b on a.b = b.id and n > 5 where a.id < 3 order by a.id for update of a", "commit"],
    # each clause for its own table
    PAIR + ["begin", "select a.id, b.id from a join b on a.b = b.id where a.id = 1 for update of a for share of b", "@2 select id from b where id = 1 for share nowait", "@2 select id from b where id = 1 for update nowait", "@2 select a.id, b.id from a join b on a.b = b.id order by a.id for update of a skip locked for share of b nowait", "@2 select a.id, b.id from a join b on a.b = b.id order by a.id for update of b nowait for update of a skip locked", "commit"],
    # in queries in queries, and in WITH
    JOBS + ["begin", "with w as (select id from jobs where not done order by id limit 2 for update skip locked) select * from w", "@2 with w as (select id from jobs where not done order by id limit 2 for update skip locked) select * from w order by id desc limit 1", "@2 select * from (select id from jobs order by id for update skip locked) x limit 1", "@2 select (select id from jobs order by id limit 1 for update skip locked)",
     "@2 select id from jobs where id = (select id from jobs order by id limit 1 for update skip locked)", "@2 select array(select id from jobs order by id for update skip locked)", "@2 select exists (select 1 from jobs where id = 1 for update skip locked), exists (select 1 from jobs where id = 3 for update skip locked)", "@2 select i, (select id from jobs where id = i for update skip locked) from generate_series(1, 3) i",
     "@2 with w as (select id from jobs where id = 1 for update nowait) select 1", "@2 with w as (select id from jobs where id = 1 for update nowait) select * from w", "commit"],
    JOBS + ["create table took (id int)", "begin", "insert into took select id from jobs where not done order by id limit 2 for update skip locked", "@2 insert into took select id from jobs where not done order by id limit 2 for update skip locked returning id", "@2 with w as (select id from jobs order by id desc limit 1 for update) insert into took select id from w", "commit", "select * from took order by id"],
    # jobs are taken by the statement that changes them
    JOBS + ["begin", "@2 begin", "@3 begin"] + ["@%d update jobs set done = true, who = 'n%d' where id = (select id from jobs where not done order by id limit 1 for update skip locked) returning id, who" % (i, i) for i in (1, 2, 3)] + ["rollback", "@2 commit", "@3 update jobs set done = true where id in (select id from jobs where not done order by id limit 2 for update skip locked)", "@3 commit", "select * from jobs order by id"],
    JOBS + ["begin", "with w as (select id from jobs where not done order by id limit 1 for update skip locked) update jobs set done = true from w where w.id = jobs.id returning jobs.id", "@2 with w as (select id from jobs where not done order by id limit 1 for update skip locked) update jobs set done = true from w where w.id = jobs.id returning jobs.id", "@2 delete from jobs where id = (select id from jobs where not done order by id limit 1 for update skip locked) returning *", "@2 delete from jobs where id = (select id from jobs order by id limit 1 for update nowait) returning *", "commit"],
    JOBS + ["begin", "select id from jobs where id = 1 for update", "@2 update jobs set done = true where id = (select id from jobs where not done order by id limit 1 for update)", "update jobs set done = true where id = 1", "commit", "select * from jobs order by id"],
    # a statement that changes the rows it locks
    JOBS + ["update jobs set who = (select x.id || 'x' from jobs x where x.id = jobs.id - 1 for update)", "select * from jobs order by id", "update jobs set who = (select x.who || 'y' from jobs x where x.id = jobs.id + 1 for update)", "select * from jobs order by id", "begin", "update jobs set who = 'z' where id = 2", "update jobs set who = (select x.who || 'z' from jobs x where x.id = jobs.id + 1 for no key update) where id < 3", "select * from jobs order by id", "commit"],
    # nobody drops or changes a table with locked rows in it
    JOBS + ["begin", "select id from jobs where id = 1 for update", "@2 alter table jobs add z int", "select id from jobs where id = 2 for share", "commit", "select * from jobs order by id limit 1 for update"],
    JOBS + ["begin", "select id from jobs where id = 1 for update", "@2 truncate jobs", "commit", "select count(*) from jobs"],
    # rows that refer to one that's locked
    ["create table p (id int primary key, x int)", "create table c (id int primary key, p int references p on delete cascade)", "insert into p values (1, 1), (2, 2)", "begin", "select id from p where id = 1 for update", "@2 insert into c values (1, 2)", "@2 insert into c values (2, 1)", "commit", "begin", "select id from p where id = 1 for no key update", "@2 insert into c values (3, 1)", "commit",
     "begin", "@2 begin", "@2 insert into c values (4, 1)", "select id from p where id = 1 for no key update nowait", "select id from p where id = 1 for update nowait", "rollback", "select id from p where id = 1 for update", "@2 commit", "select count(*) from c"],
    # FOR KEY SHARE goes on beside a change that leaves the keys alone, and sees what was there before
    KEYS + ["begin", "update k set n = 11, p = 0 where id = 1", "update k set n = n + 1 where id = 1", "@2 begin", "@2 select * from k order by id for key share", "@2 select * from k order by id for key share nowait", "@2 select id from k order by id for share skip locked", "commit", "@2 select * from k order by id for key share", "@3 update k set n = 5 where id = 2", "@3 update k set e = 21 where id = 2", "@2 commit", "select * from k order by id"],
    KEYS + ["begin", "update k set e = 11 where id = 1", "@2 select * from k order by id for key share", "commit", "begin", "update k set e = 12 where id = 1", "@2 select * from k order by id for key share", "rollback", "begin", "update k set e = 13 where id = 1", "@2 select id from k order by id for key share skip locked", "@2 select id from k where id = 1 for key share nowait", "update k set e = 11 where id = 1", "@2 select id from k where id = 1 for key share nowait", "commit"],
    KEYS + ["begin", "update k set e = e where id = 1", "@2 select * from k where id = 1 for key share nowait", "update k set e = 30 where id = 3", "@2 select * from k where id = 3 for key share", "commit", "begin", "update k set e = null where id = 3", "@2 select * from k where e = 30 for key share", "commit"],
    KEYS + ["begin", "update k set id = 7 where id = 1", "@2 select * from k where n = 1 for key share", "commit", "begin", "delete from k where id = 7", "@2 select * from k where n = 1 for key share", "rollback", "begin", "delete from k where id = 7", "insert into k values (7, 10, 1, 1)", "@2 select * from k where n = 1 for key share", "commit"],
    KEYS + ["begin", "select id from k where id = 1 for key share", "@2 delete from k where id = 1", "rollback", "begin", "select id from k where id = 2 for key share", "@2 update k set id = 8 where id = 2", "rollback", "begin", "select id from k where id = 3 for key share", "@2 update k set e = 1 where id = 3", "@3 select id from k where id = 3 for update nowait", "rollback"],
    KEYS + ["begin", "select id from k where id = 1 for update", "@2 select id from k where id = 1 for key share", "commit", "begin", "select id from k where id = 1 for key share", "@2 select id from k where id = 1 for no key update nowait", "@2 select id from k where id = 1 for update nowait", "@2 select id from k where id = 1 for update", "commit"],
    # one snapshot: what's changed since doesn't matter to FOR KEY SHARE unless it's a key
    KEYS + ["begin isolation level repeatable read", "select * from k order by id", "@2 update k set n = 12 where id = 1", "@2 update k set n = 13 where id = 1", "@3 begin", "@3 update k set n = 14 where id = 1", "select * from k where id = 1 for key share", "@3 commit", "select * from k where id = 1 for key share", "@2 update k set e = 21 where id = 2", "select * from k where id = 2 for key share", "rollback",
     "begin isolation level repeatable read", "select count(*) from k", "@2 delete from k where id = 3", "select * from k where id = 3 for key share", "rollback", "begin isolation level repeatable read", "select count(*) from k", "@2 update k set n = 0 where id = 1", "select * from k where id = 1 for key share", "select * from k where id = 1 for share", "rollback"],
    # a savepoint gives up the entries too
    KEYS + ["begin", "savepoint s", "select id from k where id = 1 for key share", "@2 update k set e = 11 where id = 1", "rollback to s", "@2 update k set e = 10 where id = 1", "commit", "begin", "select id from k order by id for key share skip locked", "@2 begin", "@2 update k set n = n + 1", "@2 update k set e = e + 1 where id = 2", "commit", "@2 commit", "select * from k order by id"],
    # rows that refer by another key than the primary one
    REFERS + ["begin", "select id from k where id = 1 for update", "@2 insert into r values (1, 10)", "commit", "begin", "select id from k where id = 1 for no key update", "@2 insert into r values (2, 10)", "@2 insert into r values (3, 20)", "commit", "begin", "@2 begin", "@2 insert into r values (4, 20)", "select id from k order by id for update skip locked", "select id from k where id = 2 for no key update nowait", "select id from k where id = 2 for key share nowait", "select id from k where id = 2 for update nowait", "rollback", "@2 rollback"],
    REFERS + ["begin", "insert into r values (1, 10)", "@2 select id, n from k where id = 1 for update", "update k set n = n + 1 where id = 1", "commit", "select * from r"],
    REFERS + ["begin", "select id from k where id = 1 for update", "@2 insert into r values (1, 10)", "update k set e = 15 where id = 1", "commit", "begin", "savepoint s", "select id from k for update", "@2 insert into r values (2, 20)", "rollback to s", "commit", "select * from r order by id"],
    # whoever lines up at a table behind one who waits for it goes first if they'd wait for each other otherwise
    *[["create table t (a int primary key, b int)", "create table u (a int primary key, b int)", "insert into t values (1, 1)", "insert into u values (1, 1)",
       "begin", "update t set b = 2", "@2 begin", "@2 update u set b = 2", "@3 begin", "@3 " + x, "@2 insert into t values (2, 2)", "update u set b = 3 where a = 1", "@2 commit", "commit", "@3 rollback", "select * from t order by a", "select * from u"]
      for x in ("lock t", "truncate t", "drop table t", "create index on t (b)", "lock t in share mode", "alter table t add c int")],
    *[["create table t (a int primary key, b int)", "create table u (a int primary key, b int)", "begin", "lock t in row exclusive mode", "@2 begin", "@2 lock u in row exclusive mode", "@3 begin", "@3 lock t in " + x + " mode", "@2 lock t in " + y + " mode", "lock u in share mode", "@2 commit", "commit", "@3 commit"]
      for x in ("share", "access exclusive") for y in ("row share", "row exclusive", "share")],
    # several hold it, and one of them waits for whoever wants it
    ["create table t (a int)", "create table u (a int)", "begin", "lock t in row exclusive mode", "@2 begin", "@2 lock t in row exclusive mode", "@3 begin", "@3 lock u", "@2 insert into u values (1)", "@3 lock t", "rollback", "@2 rollback", "@3 rollback"],
    # FOR KEY SHARE that had to wait gives what the row is by then, and looks at its conditions once more
    JOBS + PAIR + [x for q in ("select id, who, done from jobs where id = 1 for key share", "select id, who from jobs where id = 1 and not done for key share", "select id, who from jobs where who is null and id < 3 order by id for key share", "select jobs.id, who, a.n from jobs left join a on a.id = jobs.id where jobs.id < 3 order by 1 for key share of jobs")
                   for x in ("begin", "select id from jobs where id = 1 for update", "update jobs set who = 'n', done = true where id = 1", "@2 " + q, "commit", "update jobs set who = null, done = false")],
    JOBS + ["begin", "select id from jobs where id = 1 for update", "@2 select id, who from jobs where id < 3 order by id for key share", "@3 update jobs set who = 'late' where id = 2", "commit", "begin", "select id from jobs where id = 1 for update", "@2 begin isolation level repeatable read", "@2 select id, who from jobs where id < 3 order by id for key share", "@3 update jobs set who = 'later' where id = 2", "update jobs set who = 'n' where id = 1", "commit", "@2 commit"],
    # LOCK TABLE: every mode against every other one, and against what statements take
    TWO + ["begin", "@2 begin"] + [x for a in MODES for x in ["lock table g in %s mode" % a] + [y for b in MODES for y in ("@2 lock g in %s mode nowait" % b, "@2 rollback", "@2 begin")] + ["rollback", "begin"]] + ["rollback", "@2 rollback"],
    # into a query in FROM: a plain one locks only what comes out in the end, and any other all that it gives
    JOBS + ["begin", "select * from (select id, who from jobs where not done) x order by id limit 1 for update", "@2 select id from jobs order by id for update skip locked", "rollback", "@2 rollback",
     "begin", "select * from (select id from jobs where not done order by id limit 3) x order by id limit 1 for update", "@2 select id from jobs order by id for update skip locked", "rollback",
     "begin", "select * from (select id from jobs where not done order by id limit 3) x where id > 1 for update", "@2 select id from jobs order by id for update skip locked", "rollback",
     "begin", "select * from (with w as (select 1) select id from jobs where id < 3) x order by id limit 1 for update", "@2 select id from jobs order by id for update skip locked", "rollback",
     "begin", "select id from (select * from (select id + 0 as id from jobs) y where id > 2) x where id < 5 order by id desc limit 1 for share", "@2 select id from jobs order by id for update skip locked", "rollback",
     "begin", "select * from (select id from jobs where id < 4 for share) x order by id desc limit 1 for update", "@2 select id from jobs order by id for update skip locked", "@2 select id from jobs order by id for share skip locked", "rollback"],
    JOBS + PAIR + ["select * from (select distinct done from jobs) x for update", "select * from (select done from jobs group by done) x for update", "select * from (select count(*) from jobs) x for share", "select * from (select 1 having true) x for update", "select * from (select generate_series(1, 2) from jobs) x for update",
     "select * from (select id from jobs union select 1) x for update", "select * from (select id from jobs union select 1) x, a for update of a", "select * from (select 1 as n) x for update", "select * from (values (1), (2)) x (n) order by n for update", "select * from (select * from generate_series(1, 3) g) x order by g for update",
     "select * from (select id from (select distinct id from jobs) y) x for no key update", "select * from (with w as (select id from jobs) select * from w) x order by id limit 1 for update",
     "select a.id, x.id from a left join (select id from b) x on a.b = x.id for update", "select a.id, x.id from a left join (select id from b) x on a.b = x.id for update of x", "select a.id, x.id from a left join (select id from b) x on a.b = x.id order by a.id for update of a",
     "select a.id, x.id from a left join (select id from b) x on a.b = x.id where x.id > 0 order by a.id for update", "select a.id, x.id from a full join (select id from b where id > 1) x on a.b = x.id for update", "select a.id, x.id from a right join (select id from b where id > 1) x on a.b = x.id order by x.id for update of x",
     "select * from (select a.id, b.t from a left join b on a.b = b.id) x for update", "select * from (select a.id, b.t from a left join b on a.b = b.id) x where t > '' order by id for update", "select * from a left join (select id from b limit 1) x on a.b = x.id for update of x"],
    PAIR + ["select x.id, x.m, y.t from (select id, b, n + 1 as m from a where n > 0) x join (select id, t || '!' as t from b) y on x.b = y.id order by x.id for update", "select x.s, x.s || x.s from (select t || 'a' as s from b) x order by 1 for update",
     "select * from (select a.id, b.t from a, b where a.b = b.id) x order by id for update", "select * from (select a.id, b.t from a join b on a.b = b.id and b.id > 1) x, (select id as i from b) y order by id, i for share",
     "select a.id, x.* from a, lateral (select t, a.n * 2 as d from b where b.id = a.b) x order by a.id for update", "select a.id, x.* from a, lateral (select t, a.n * 2 as d from b where b.id = a.b limit 1) x order by a.id for update",
     "select y.k, z.id from (select 5 as k from a) y, lateral (select id from b where id < y.k order by id limit 1) z order by 1, 2 for update", "select x.id, (select t from b where b.id = x.k) from (select id, b as k from a) x order by id for update",
     "select x.id, x.has from (select id, exists (select 1 from b where b.id = a.b) as has from a) x where x.has order by id for update", "select x.id, x.id = any (array(select id from b)) from (select id from a where id in (select id from b)) x order by id for update",
     "select x.k, x.k, x.k + 1 from (select case when n > 5 then n else -n end as k from a) x order by 1 for update", "select * from (select id, t from b where t = any (array['x', 'y', 'one', 'two', 'b1', 'b2'])) x (i, j) order by i for update",
     "select x from (select id from a) x order by id for update", "select x.* from (select id, now() is not null as n from a) x order by id for update", "select x.id, x.r between 0 and 1 from (select id, random() as r from a) x order by id for update", "insert into a select id + 100, b, n from (select * from a) x for update", "select count(*) from a"],
    # every kind of expression, used twice
    PAIR + ["select x.e, x.e from (select id, %s as e from a) x where x.e is not null order by id for update" % e for e in EXPRESSIONS] + ["select x.id, x.e is distinct from x.e, case when x.e then 1 end from (select id, %s as e from a) x where x.e order by id for update" % e for e in TESTS],
    # the rows are looked at once more, with the inner condition and what's worked out inside
    JOBS + ["begin", "update jobs set who = 'z', done = false where id = 1", "@2 select * from (select id, who || '!' as w from jobs where not done) x order by id limit 1 for update", "commit",
     "begin", "update jobs set done = true where id = 1", "@2 select * from (select id, who from jobs where not done) x order by id limit 1 for update", "commit",
     "begin", "update jobs set done = true where id = 2", "@2 select * from (select id, who from jobs where not done order by id limit 1) x for update", "commit", "begin", "update jobs set who = 'k' where id = 3", "@2 select * from (select id, who from jobs where id = 3) x where who is null for update", "commit"],
    PAIR + ["begin", "update b set t = 'new' where id = 1", "@2 select x.id, y.t, y.t || x.n from (select * from a) x join (select id, upper(t) as t from b) y on x.b = y.id order by x.id for update", "commit", "begin", "update a set b = 2 where id = 1", "@2 select * from (select a.id, b.id as j, b.t from a join b on a.b = b.id) x order by id for update", "commit",
     "begin", "update a set b = 1 where id = 1", "@2 select a.id, z.t from a, lateral (select t from b where b.id = a.b) z order by a.id for update", "commit"],
    # with other clauses, and holding the tables inside
    JOBS + PAIR + ["begin", "select x.id, a.id from (select id from jobs where id < 3) x, a where a.id = x.id order by 1 for update of x for share of a", "@2 select id from jobs order by id for update skip locked", "@2 select id from a order by id for share skip locked", "@2 select id from a order by id for update skip locked", "@2 lock jobs in exclusive mode nowait", "rollback",
     "begin", "@2 begin", "@2 select id from jobs where id = 2 for update", "select * from (select id from jobs) x order by id for update skip locked", "rollback", "select * from (select id from jobs) x order by id for update nowait", "rollback", "@2 rollback"],
] + [
    TWO + ["begin", "lock g in %s mode" % a, "@2 select a from g where a = 1 for update", "commit", "begin", "lock g in %s mode" % a, "@2 update g set b = 5 where a = 1", "commit", "begin", "lock g in %s mode" % a, "@2 insert into g values (3, 3)", "@3 delete from g where a = 2", "commit", "select * from g order by a"] for a in MODES
] + [
    TWO + ["begin", "update g set b = 4 where a = 1", "@2 begin", "@2 lock g in %s mode" % a, "commit", "@2 update g set b = b + 1", "@2 commit", "select * from g order by a"] for a in MODES
] + [
    TWO + ["lock g", "lock table g in share mode", "begin", "lock", "rollback", "begin", "lock nothing", "rollback", "begin", "lock g_pkey", "rollback", "create sequence q", "begin", "lock table q in share mode", "rollback", "begin", "lock g, nothing nowait", "rollback", "begin", "lock table only g, public.h in exclusive mode", "lock g in row share mode", "@2 lock h", "@2 select * from h order by a", "commit", "begin read only", "lock g", "commit"],
    # its order is that of the names, and the last one to close a circle hears of it
    TWO + ["begin", "@2 begin", "lock g in share row exclusive mode", "@2 lock h, g in share row exclusive mode", "lock h in share row exclusive mode", "rollback", "@2 rollback"],
    TWO + ["begin", "@2 begin", "lock g in share mode", "@2 lock g in share mode", "update g set b = 3 where a = 1", "@2 update g set b = 4 where a = 2", "rollback", "@2 rollback", "select * from g order by a"],
    TWO + ["begin", "@2 begin", "update g set b = 3 where a = 1", "@2 update g set b = 4 where a = 2", "lock g in share row exclusive mode", "@2 commit", "select * from g order by a", "commit"],
    # whoever keeps to one snapshot locks first
    TWO + ["begin", "update g set b = 9 where a = 1", "@2 begin isolation level repeatable read", "@2 lock g in exclusive mode", "commit", "@2 select * from g order by a", "@2 update g set b = b + 1 where a = 1", "@2 commit", "select * from g order by a"],
    TWO + ["begin isolation level repeatable read", "lock g in share mode", "set transaction isolation level read committed", "@2 update g set b = 7 where a = 1", "select b from g where a = 1", "commit", "select b from g where a = 1"],
    TWO + ["begin isolation level repeatable read", "select * from g order by a", "@2 update g set b = 8 where a = 1", "lock g in exclusive mode", "select * from g order by a", "update g set b = 9 where a = 2", "update g set b = 9 where a = 1", "rollback"],
    # a table that someone drops, renames or changes meanwhile
    TWO + ["begin", "drop table g", "@2 begin", "@2 lock g", "commit", "@2 rollback"],
    TWO + ["begin", "alter table g rename to i", "alter table h rename to g", "@2 begin", "@2 lock g in share mode", "commit", "@3 update i set b = 0 where a = 1", "@3 update g set b = 0 where a = 1", "@2 commit"],
    TWO + ["begin", "alter table g rename to i", "alter table h rename to g", "@2 begin", "@2 lock g in share mode", "@3 update i set b = 0 where a = 1", "commit", "@3 update i set b = 5 where a = 1", "@2 commit", "select * from i order by a"],
    TWO + ["begin", "alter table g rename to i", "alter table h rename to g", "@2 begin", "@2 lock g in row exclusive mode", "@2 lock g in share mode", "commit", "@2 commit"],
    TWO + ["begin", "alter table g add column c int", "@2 begin", "@2 lock table g in share row exclusive mode", "commit", "@2 insert into g values (5, 5, 5)", "@2 commit", "select * from g order by a"],
    # new rows that refer to a table only share it
    TWO + ["create table f (x int references g)", "begin", "lock g in share row exclusive mode", "@2 insert into f values (1)", "commit", "begin", "lock g in exclusive mode", "@2 insert into f values (2)", "commit", "begin", "lock f in share mode", "@2 delete from g where a = 2", "@3 delete from g where a = 7", "commit", "select * from f order by x"],
    LOOSE + ["begin", "select * from l where x = 2 limit 1 for update", "@2 select * from l order by x for update skip locked", "@2 update l set y = 'c' where x = 1", "commit", "select * from l order by x"],
]

LOCKS = ["for update"] * 4 + ["for no key update"] * 2 + ["for share"] * 3 + ["for key share"] * 3


def lock(r, of=()):
    out = r.choice(LOCKS)
    if of and r.random() < 0.6:
        out += " of " + ", ".join(r.sample(of, r.randint(1, len(of))))
    return out + r.choice(["", "", "", " nowait", " skip locked", " skip locked"])


def condition(r, t=""):
    return r.choice(["{t}a = %d" % r.randint(1, 5), "{t}a <= %d" % r.randint(1, 5), "{t}b > %d" % r.randint(0, 4), "{t}c = 'x'", "not {t}c = 'x' and {t}b < 5", "true", "{t}b in (1, 3)", "{t}a between 2 and 4"]).format(t=t)


def query(r):
    k = r.random()
    if k < 0.55:
        s = "select %s from t where %s order by %s" % (r.choice(["*", "a, b", "a, b * 2 + a", "c, a"]), condition(r), r.choice(["a", "a desc", "b, a", "c desc, a"]))
        if r.random() < 0.5:
            s += r.choice([" limit 1", " limit 2", " offset 1", " limit 2 offset 1"])
        return s + " " + lock(r)
    if k < 0.65:
        return "select u.x, u.y from u where %s order by x, y %s" % (r.choice(["x < 3", "y > 1", "true"]), lock(r))
    if k < 0.8:
        kind = r.choice(["join", "join", "left join"])
        clause = lock(r, ("t",)) if kind == "left join" else lock(r, ("t", "v"))
        if kind == "left join" and " of " not in clause:
            clause = "for update of t"
        return "select t.a, t.b, v.a, v.d from t %s v on t.b = v.a%s where %s order by t.a, v.a %s" % (kind, r.choice(["", " and v.d > 1"]), condition(r, "t."), clause)
    if k < 0.9:
        inner = "(select a, b, c, b * 2 as d from t where %s%s) x" % (condition(r), r.choice(["", "", "", " order by a limit 2", " offset 0"]))
        outer = r.choice(["select a, d from {q} where {c} order by a", "select a, b, c from {q} where {c} order by b, a limit 1", "select x.a, v.d, x.d from {q} join v on x.b = v.a where {c} order by x.a, v.a"]).format(q=inner, c=condition(r, "x."))
        return outer + " " + lock(r, ("x",))
    if k < 0.94:
        return "with w as (select a, b from t where %s order by a %s %s) select * from w order by a" % (condition(r), r.choice(["", "limit 1", "limit 2"]), lock(r))
    return "select a from t where a = (select a from t where %s order by a limit 1 %s)" % (condition(r), lock(r))


def change(r):
    k = r.random()
    where = condition(r)
    if k < 0.4:
        return "update t set b = b + 1 where " + where
    if k < 0.5:
        return "update t set c = '%s' where %s" % (r.choice("xyz"), where)
    if k < 0.6:
        return "update t set a = a + 10 where a = %d" % r.randint(1, 5)
    if k < 0.7:
        return "delete from t where a = %d" % r.randint(1, 5)
    if k < 0.75:
        return "update t set b = b + 5 where a = (select a from t where %s order by a limit 1 %s) returning a, b" % (where, lock(r))
    if k < 0.8:
        return "insert into t values (%d, %d, 'x') on conflict (a) do %s" % (r.randint(1, 5), r.randint(1, 5), r.choice(["nothing", "update set b = excluded.b", "update set b = excluded.b where t.b > 2"]))
    if k < 0.86:
        return "update v set d = d + 1 where a = %d" % r.randint(1, 5)
    if k < 0.9:
        if r.random() < 0.2:
            return r.choice(["delete from v where e = %d", "insert into v values (6, 6, %d)", "delete from f where x = %d"]) % (r.randint(1, 5) * 10)
        return "update v set e = %s where a = %d" % (r.choice(["e + 100", "e - 100", "e", "null", "e, a = a, d = d"]), r.randint(1, 5))
    if k < 0.95:
        return "insert into f values (%d)" % (r.randint(1, 5) * 10)
    return "update u set y = y + 1 where x = %d" % r.randint(1, 3)


def wrapped(r):
    """Queries of other kinds of scripts, as they are and in a FROM."""
    out = []
    for s in r.choice([ask_scripts, join_scripts]).script(r):
        if s.startswith("select ") and r.random() < 0.8:
            if r.random() < 0.75:
                s = "select * from (%s) q" % s
            s += " " + r.choice(LOCKS)
        out.append(s)
    return out


def script(r):
    if r.random() < 0.35:
        return wrapped(r)
    out = ["create table t (a int primary key, b int, c text)", "create table u (x int, y int)", "create table v (a int primary key, d int, e int unique)", "create table f (x int references v (e))"]
    if r.random() < 0.3:
        out.append("create index on t (b)")
    out += ["insert into t select i, i % 4 + 1, case when i % 2 = 0 then 'x' else 'y' end from generate_series(1, 5) i", "insert into u values (1, 1), (2, 2), (3, 3)", "insert into v select i, i, i * 10 from generate_series(1, 5) i"]
    for _ in range(r.randint(8, 25)):
        k = r.random()
        if k < 0.5:
            s = query(r)
        elif k < 0.66:
            s = change(r)
        elif k < 0.69:
            s = "lock %s in %s mode%s" % (r.choice(["t", "u", "v", "t, v", "v, t"]), r.choice(MODES), r.choice(["", "", " nowait"]))
        elif k < 0.8:
            s = r.choice(["begin", "begin", "begin", "begin isolation level repeatable read"])
        elif k < 0.85:
            s = "savepoint s"
        elif k < 0.89:
            s = "rollback to s"
        else:
            s = r.choice(["commit", "commit", "rollback"])
        out.append("@%d %s" % (r.randint(1, 3), s))
    # Whoever still waits is let go one by one.
    out += ["@%d rollback" % i for _ in range(3) for i in (1, 2, 3)]
    return out + ["select * from t order by a", "select * from u order by x, y", "select * from v order by a", "select * from f order by x"]
