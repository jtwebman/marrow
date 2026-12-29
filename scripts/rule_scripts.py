"""Scripts about which rows are there for whom, for scripts/sql_diff.py."""

END = ["commit", "reset role", "reset session authorization", "drop owned by ann, bob, own cascade", "drop role ann, bob, own", "select rolname from pg_authid where oid >= 16384"]
LAND = ["create role ann", "create role bob", "create role own", "grant all on schema public to own"]
AS = ["@2 set session authorization ann", "@3 set session authorization bob"]

# Conditions that ask a query for each row, which joins answer, with rows of a table that has rules on either side.
ASKING = [
    "select id from u where exists (select from t where t.id = u.id) order by 1", "select id from u where not exists (select from t where t.id = u.id) order by 1", "select id from u where exists (select from t where t.id = u.id and note::int > 0) order by 1", "select id from u where not exists (select from t where t.id = u.id and 1 / v > 0) order by 1", "select id from u where exists (select from t where 1 / (t.id - u.id - 1) < 5) order by 1",
    "select id from u where not exists (select from t where t.v = u.id and 1 / (t.v + t.id - 4) > 5) order by 1", "select id from u where exists (select from t where t.v > u.id) order by 1", "select id from u where exists (select from t where t.who = 'bob' and t.id >= u.id)", "select id from u where not exists (select from t where t.who is null)", "select id from u where exists (select from t join u y on y.id = t.id where 1 / t.v > 0 and t.id = u.id) order by 1",
    "select id from u where exists (select from t left join u y on 1 / t.v > 0 and y.id = t.id where t.id = u.id) order by 1", "select id from u where exists (select from u y left join t on t.id = y.id and 1 / t.v > 0 where y.id = u.id and t.id is null) order by 1", "select id from u where exists (select from (select id, 1 / v w from t) x where x.w > 0 and x.id = u.id) order by 1", "select id from u where exists (select from (select id, v from t offset 0) x where 1 / x.v > 0 and x.id = u.id) order by 1", "select id from u where exists (select from t where t.id = u.id group by who having min(1 / v) > 0) order by 1",
    "select id from u where exists (select v from t where t.id >= u.id offset 2) order by 1", "select id from u where exists (select from t where t.id = u.id and u.id > 1 and note <> '') order by 1", "select id from u where id in (select v from t) order by 1", "select id from u where id not in (select v from t) order by 1", "select id from u where id in (select 1 / v from t) order by 1",
    "select id from u where id not in (select note::int from t) order by 1", "select id from u where id in (select id from t where who = 'bob' or 1 / v > 0) order by 1", "select id from u where id = any (select id from t where note::int > 0) order by 1", "select id from u where id <> all (select v from t where 1 / v > 0) order by 1", "select id from u where id > all (select v from t) order by 1",
    "select id from u where id < any (select v from t) order by 1", "select id from u where 'x' || id not in (select who from t) order by 1", "select id from u where nullif(id, 1) not in (select id from t) order by 1", "select id from u where nullif(id, 1) not in (select v from t where who = 'bob') order by 1", "select id from u where (id, id::text) in (select id, note from t) order by 1",
    "select id from u where (id, id::text) not in (select v, who from t) order by 1", "select id from u where (id, id) not in (select id, 1 / v from t) order by 1", "select id from u where (nullif(id, 1), nullif(id, 2)) not in (select v, id from t) order by 1", "select id from u where not (id, 1) = any (select id, v from t where 1 / v > 0) order by 1", "select id from u where (id, 'x') not in (select id, who from t where t.id >= u.id) order by 1",
    "select id from u where id in (select max(id) from t group by who) order by 1", "select id from u where id in (select id from t order by id desc limit 1)", "select id from u where id not in (select id from t union all select 1 / v from t) order by 1", "select id from u where id in (with x as (select * from t) select id from x where 1 / v > 0) order by 1", "select id from u where id in (select id from t for update) order by 1",
    "select id from t where exists (select from u where u.id = t.id) order by 1", "select id from t where not exists (select from u where u.id = t.id) order by 1", "select id from t where v in (select id from u) order by 1", "select id from t where v not in (select id from u) order by 1", "select id from t where 1 / v in (select id from u) order by 1",
    "select id from t where 1 / v not in (select id from u) order by 1", "select id from t where note::int not in (select id from u) order by 1", "select id from t where exists (select from u where 1 / t.v = u.id) order by 1", "select id from t where not exists (select from u where u.id = t.id and note::int = 1) order by 1", "select id from t where (1 / v, note::int) not in (select id, id from u) order by 1",
    "select id from t where exists (select from t y where y.v = t.id) order by 1", "select id from t where not exists (select from t y where y.id = t.id + 1) order by 1", "select id from t where exists (select from t y where 1 / (y.v * t.v) >= 0 and y.id <> t.id) order by 1", "select id from t where v not in (select y.v from t y where y.id <> t.id) order by 1", "select id from t where 1 / v > 0 and id in (select id from u) and note::int not in (select 1 / v from t) order by 1",
    "select count(*) from t where id in (select id from u)", "select who, count(*) from t where id in (select v from t) group by who", "select id from t where id in (select id from u) order by id desc limit 1", "select distinct on (who) who, id from t where v in (select id from u) order by who, id limit 3", "select id from u where exists (select from u y where y.id = u.id and exists (select from t where t.id = y.id and 1 / t.v > 0)) order by 1",
    "select id from u where not exists (select from u y where y.id = u.id and y.id not in (select v from t)) order by 1", "select id from u where exists (select from t where t.id = u.id and t.v not in (select y.v from t y where y.id > 1 and 1 / y.v >= 0)) order by 1", "select id from u where exists (select from t where t.id >= u.id and exists (select from u y where y.id = u.id and 1 / t.v > 0)) order by 1", "select t.id, u.id from u left join t on t.id = u.id where exists (select from u y where y.id = t.id) order by 1", "select t.id, u.id from u left join t on t.id = u.id where t.v not in (select id from u where id > 2) order by 1, 2",
    "select t.id, u.id from u left join t on t.id = u.id where not exists (select from u y where 1 / t.v = y.id) order by 1, 2", "select t.id, u.id from t full join u on t.id = u.id where u.id in (select v from t) order by 1, 2", "select u.id from u left join t on t.id = u.id and t.v in (select id from u) order by 1", "select t.id, u.id from t right join u on t.id = u.id and exists (select from t y where y.v = u.id and 1 / y.v > 0) order by 2", "select t.id, x.id from t, t x where t.id = x.v and exists (select from u where u.id = t.id + x.id - 1) order by 1, 2",
    "select x.n from (select id, (select count(*) from t where t.v = u.id and t.id in (select v from t)) n from u) x order by x.id", "update t set v = 7 where exists (select from u where u.id = t.id) returning id", "update t set v = 7 where id not in (select v from t) returning id", "update t set v = 7 where 1 / v in (select id from u) returning id", "update t set v = u.id from u where u.id = t.id and t.v not in (select 1 / v from t) returning t.id",
    "update u set id = 9 where exists (select from t where t.id = u.id and 1 / v > 0) returning id", "update u set id = 9 where id not in (select v from t)", "delete from t where id in (select id from u) returning id", "delete from t where not exists (select from t y where y.id > t.id) returning id", "delete from u where not exists (select from t where t.id = u.id) returning id",
    "delete from u where (id, id) not in (select id, v from t) returning id", "delete from u using t where t.id = u.id and exists (select from t y where y.v = u.id and 1 / y.v > 0) returning u.id", "insert into u select id from t where id not in (select 1 / v from t)", "with x as (delete from t where v in (select id from u) returning id) select id from u where id in (select id from x) order by 1", "select id from t where exists (select from u where u.id = t.id) order by id for update",
    "select id from t where 1 / v not in (select id from u where id > 1) order by id for update", "select id from u where id in (select id from t where 1 / v > 0) order by id for update", "select u.id from u left join t on t.id = u.id where t.v in (select id from u) order by 1 for update",
]
HERS = ["create policy p on t using (who = current_user)", "create policy p on t using (who || '' = current_user)"]
ASKED = [LAND + ["set session authorization own", "create table t (id int primary key, who text, v int, note text)", "create index on t (who, v)", "create index on t (v)", "create table u (id int)", "insert into t values (1, 'ann', 1, '1'), (2, 'bob', 0, 'secret'), (3, 'ann', 2, '7'), (4, null, 0, 'other'), (5, 'bob', 1001, '0'), (6, 'zed', -1, 'x'), (7, 'bob', null, '3')", "insert into u values (1), (2), (3), (4)", rule, "grant all on t, u to ann", "alter table t enable row level security", "set session authorization ann"] + [y for x in ASKING for y in (["begin", x, "rollback"] if x.startswith(("update", "delete", "insert", "with x as (delete")) else [x])] + END for rule in HERS]

CHOSEN = ASKED + [
    # MERGE and ON CONFLICT DO SELECT
    [
      "create role ann", "create role own", "grant all on schema public to own", "set session authorization own", "create table t (id int primary key, who text, v int)", "create table u (id int, w int)",
      "insert into t values (1, 'ann', 10), (2, 'bob', 20), (3, 'ann', 30), (4, 'bob', 0), (5, null, 5)", "insert into u values (1, 1), (2, 2), (3, 3), (9, 9)", "grant select, insert, update, delete on t, u to ann",
      "create policy s on t for select using (who = 'ann' or id = 4)", "create policy up on t for update using (who = 'ann' and id <> 3) with check (v < 100)", "create policy d on t for delete using (id = 1)",
      "create policy i on t for insert with check (who = 'ann')", "alter table t enable row level security", "set session authorization ann", "begin",
      "merge into t using u on t.id = u.id when matched then do nothing when not matched then insert values (u.id + 50, 'ann', 1) returning merge_action(), t.id", "rollback", "begin",
      "merge into t using u on t.id = u.id when matched then update set v = 1 returning t.id", "rollback", "begin", "merge into t using u on t.id = u.id and t.id = 1 when matched then update set v = 1 returning old.v, new.v",
      "rollback", "begin", "merge into t using u on t.id = u.id and t.id = 1 when matched then update set v = 1000", "rollback", "begin",
      "merge into t using u on t.id = u.id and t.id = 1 when matched then update set who = 'bob'", "rollback", "begin",
      "merge into t using u on t.id = u.id when matched and u.id = 1 then delete when matched then do nothing returning t.id", "rollback", "begin", "merge into t using u on t.id = u.id when matched then delete", "rollback",
      "begin", "merge into t using u on t.id = u.id when matched and 1 / (t.v - 20) < 5 then do nothing", "rollback", "begin", "merge into t using u on t.id = u.id when not matched then insert values (u.id, 'ann', 1)",
      "rollback", "begin", "merge into t using u on t.id = u.id when not matched and u.id = 9 then insert values (u.id, 'ann', 1) returning t.id", "rollback", "begin",
      "merge into t using u on t.id = u.id when not matched and u.id = 9 then insert values (u.id, 'bob', 1)", "rollback", "begin", "merge into t using u on t.id = u.id when not matched by source then update set v = 7",
      "rollback", "begin", "merge into t using u on t.id = u.id when not matched by source and t.id = 4 then do nothing when not matched by source then delete when matched and t.id = 1 then delete returning t.id", "rollback",
      "begin", "merge into t using (select 1) x on true when matched then update set v = 1", "rollback", "begin", "merge into t using (select 1) x on true when matched then delete", "rollback", "begin",
      "merge into t using (select 1) x on true when matched then do nothing", "rollback", "begin", "merge into t using (select 1) x on false when not matched then insert values (7, 'ann', 1)", "rollback",
      "reset session authorization", "revoke select on t from ann", "alter policy up on t using (true)", "set session authorization ann", "begin", "merge into t using (select 1) x on true when matched then update set v = 1",
      "reset session authorization", "select id, who, v from t order by id", "rollback", "begin", "merge into t using (select 1) x on true when matched then delete", "rollback", "begin",
      "merge into t using (select 1) x on false when not matched then insert values (7, 'ann', 1)", "rollback", "begin", "merge into t using u on t.id = u.id when matched then do nothing", "rollback",
      "reset session authorization", "grant select on t to ann", "alter policy s on t using (id = 1)", "set session authorization ann", "begin",
      "merge into t using u on t.id = u.id when not matched and u.id = 9 then insert values (u.id, 'ann', 1)", "rollback", "begin",
      "merge into t using u on t.id = u.id when not matched and u.id = 9 then insert values (u.id, 'ann', 1) returning t.id", "rollback", "begin",
      "merge into t using u on t.id = u.id when not matched and u.id = 9 then insert values (u.id, 'ann', 1) returning u.id", "rollback", "begin", "merge into t using u on t.id = u.id when matched then update set id = 8",
      "rollback", "begin", "insert into t values (1, 'ann', 1) on conflict (id) do select returning id, v", "rollback", "begin", "insert into t values (3, 'ann', 1) on conflict (id) do select returning id, v", "rollback",
      "begin", "insert into t values (3, 'ann', 1) on conflict (id) do select where false returning id", "rollback", "begin", "insert into t values (3, 'ann', 1) on conflict (id) do select where 1 / (t.v - 30) = 1 returning id",
      "rollback", "begin", "insert into t values (11, 'ann', 1) on conflict (id) do select returning id", "rollback", "begin", "insert into t values (1, 'bob', 1) on conflict (id) do select returning id", "rollback",
      "reset session authorization", "alter policy s on t using (id < 4 or id > 9)", "alter policy up on t using (id <> 3)", "set session authorization ann", "begin",
      "insert into t values (3, 'ann', 1) on conflict (id) do select returning id, v", "rollback", "begin", "insert into t values (3, 'ann', 1) on conflict (id) do select for update returning id, v", "rollback", "begin",
      "insert into t values (3, 'ann', 1) on conflict on constraint t_pkey do select for key share returning id, v", "rollback", "begin", "insert into t values (1, 'ann', 1) on conflict (id) do select for update returning id, v",
      "rollback", "begin", "insert into t values (1, 'ann', 1), (12, 'ann', 2) on conflict (id) do select returning 5", "rollback", "begin", "insert into t values (4, 'ann', 1) on conflict (id) do select returning 5", "rollback",
      "reset session authorization", "alter policy s on t using (who = 'ann')", "alter policy up on t using (v < 30)", "set session authorization ann", "begin",
      "insert into t values (2, 'ann', 1) on conflict (id) do select returning id, v", "rollback", "begin", "insert into t values (2, 'ann', 1) on conflict (id) do select where false returning id, v", "rollback", "begin",
      "insert into t values (2, 'ann', 1) on conflict (id) do select where 1 / (t.v - 20) = 1 returning id, v", "rollback", "begin", "insert into t values (5, 'ann', 1) on conflict (id) do select for share returning id, v",
      "rollback", "begin", "insert into t values (3, 'ann', 1) on conflict (id) do select for no key update returning id, v", "rollback", "begin", "insert into t values (3, 'ann', 1) on conflict (id) do select returning id, v",
      "rollback", "begin", "insert into t values (2, 'ann', 1) on conflict (id) do update set v = 3 returning id", "rollback", "reset session authorization", "create policy r on t as restrictive for update using (v > 10)",
      "create policy k on t as restrictive with check (v <> 13)", "set session authorization ann", "begin", "merge into t using u on t.id = u.id when matched then update set v = 1", "rollback", "begin",
      "merge into t using u on t.id = u.id and t.id = 2 when matched then update set v = 13", "rollback", "begin", "merge into t using u on t.id = u.id and t.id = 2 when matched then update set v = 14 returning t.id", "rollback",
      "set session authorization own", "begin", "merge into t using u on t.id = u.id when matched then update set v = 1 returning t.id", "rollback", "begin",
      "insert into t values (4, 'x', 1) on conflict (id) do select returning id, who", "rollback", "alter table t force row level security", "begin",
      "merge into t using u on t.id = u.id when matched then update set v = 1 returning t.id", "rollback", "begin", "insert into t values (4, 'x', 1) on conflict (id) do select returning id, who", "rollback",
      "reset session authorization", "drop policy s on t", "drop policy up on t", "drop policy r on t", "drop policy k on t", "create policy a on t using (v = current_setting('app.v')::int)", "set app.v = '10'",
      "set session authorization ann", "prepare m as merge into t using u on t.id = u.id when matched then update set v = t.v returning t.id", "begin", "execute m", "rollback", "set app.v = '30'", "begin", "execute m",
      "rollback", "set row_security = off", "begin", "execute m", "rollback", "begin", "merge into t using u on t.id = u.id when matched then do nothing", "rollback", "begin",
      "merge into u using t on t.id = u.id when matched then do nothing", "rollback", "begin", "insert into t values (1, 'ann', 1) on conflict (id) do select returning id, v", "rollback",
    ] + END,
    # who sees which rows
    [
      "create role ann", "create role bob", "create role own", "create role boss bypassrls", "grant all on schema public to own", "set session authorization own",
      "create table t (id int primary key, who text, v int, g int generated always as (v * 2) stored)", "create index t_who on t (who)",
      "insert into t values (1, 'ann', 10), (2, 'bob', 20), (3, 'ann', 30), (4, 'bob', 0), (5, null, 5)", "create table u (id int primary key, t_id int, note text)",
      "insert into u values (1, 1, 'a'), (2, 2, 'b'), (3, 4, 'c'), (4, 9, 'd')", "grant select, insert, update, delete on t, u to ann, bob, boss", "create policy p on t using (who = current_user)", "select id from t order by id",
      "set session authorization ann", "select id from t order by id", "set session authorization own", "alter table t enable row level security", "select relrowsecurity, relforcerowsecurity from pg_class where relname = 't'",
      "select id from t order by id", "select row_security_active('t')", "set session authorization ann", "select row_security_active('t'), row_security_active('u'), row_security_active('t'::regclass::oid)",
      "select id from t order by id", "select count(*), sum(v), max(id), min(who) from t", "set session authorization bob", "select id from t order by id", "set session authorization boss", "select id from t order by id",
      "select row_security_active('t')", "reset session authorization", "select id from t order by id", "set role bob", "select id from t order by id", "reset role", "set session authorization ann", "select id from t where id = 2",
      "select id from t where id in (1, 2, 3) order by id desc", "select id from t where who = 'bob'", "select id from t where who is null", "select id from t order by id desc limit 1", "select distinct who from t",
      "select x.id, y.id from t x, t y order by 1, 2", "select u.id, t.id from u join t on t.id = u.t_id order by 1", "select u.id, t.id from u left join t on t.id = u.t_id order by 1",
      "select u.id, t.id from t left join u on t.id = u.t_id order by 2", "select u.id, t.id from t right join u on t.id = u.t_id order by 1", "select u.id, t.id from t full join u on t.id = u.t_id order by 1, 2",
      "select u.id from u where t_id in (select id from t) order by 1", "select u.id from u where t_id not in (select id from t) order by 1", "select u.id, (select v from t where t.id = u.t_id) from u order by 1",
      "select u.id from u where exists (select from t where t.id = u.t_id) order by 1", "select u.id, x.v from u, lateral (select v from t where t.id = u.t_id limit 1) x order by 1",
      "with x as (select * from t) select id, g from x order by 1", "with x as materialized (select * from t) select count(*) from x",
      "with recursive r as (select id from t union select r.id + 1 from r where r.id < 5) select id from r order by 1", "select id from (select id, v from t) x where v > 0 order by 1",
      "select n from (select who, count(*) n from t group by who) x order by 1", "select id from t union all select id from t order by 1", "select id from t except select 1",
      "select who, count(*) from t group by who having count(*) > 0", "select a.id from t a join t b on a.id = b.id join t c on b.id = c.id order by 1", "select id from t for update",
      "select t.id from t join u on t.id = u.t_id for share of t", "select id, who from t order by id", "values ((select count(*) from t))", "set session authorization own", "create policy r on t as restrictive using (v > 10)",
      "create policy q on t for select to ann using (id = 2)", "set session authorization ann", "select id from t order by id", "select u.id, t.id from u left join t on t.id = u.t_id order by 1", "set session authorization bob",
      "select id from t order by id", "set session authorization own", "drop policy p on t", "set session authorization bob", "select id from t order by id", "set session authorization own", "alter table t force row level security",
      "select id from t order by id", "select row_security_active('t')", "create policy o on t to own using (id > 1)", "select id from t order by id", "set session authorization ann", "select id from t order by id",
      "reset session authorization", "grant own to ann", "set session authorization ann", "select id from t order by id", "set session authorization own", "alter table t no force row level security", "set session authorization ann",
      "select id from t order by id", "reset session authorization", "revoke own from ann", "set session authorization ann", "select id from t order by id", "set row_security = off", "select id from t order by id",
      "select count(*) from u", "update t set v = 1", "insert into t values (7, 'ann', 1)", "delete from u where id in (select id from t)", "reset session authorization", "select id from t order by id",
      "set session authorization boss", "select id from t order by id", "set session authorization own", "select id from t order by id", "alter table t force row level security", "select id from t order by id", "reset row_security",
      "select id from t order by id", "alter table t disable row level security", "select id from t order by id", "set session authorization ann", "select id from t order by id", "set session authorization own",
      "alter table t enable row level security", "drop policy q on t", "drop policy r on t", "create policy s on t using (who = current_setting('app.tenant', true))", "set session authorization ann", "select id from t order by id",
      "set app.tenant = 'bob'", "select id from t order by id", "begin", "set local app.tenant = 'ann'", "select id from t order by id", "commit", "select id from t order by id", "select set_config('app.tenant', 'ann', false)",
      "select id from t order by id", "prepare s as select id from t order by id", "execute s", "set app.tenant = 'bob'", "execute s", "set role bob", "execute s", "reset role", "execute s",
      "prepare n (int) as select id from t where id >= $1 order by id", "execute n (3)", "set app.tenant = 'ann'", "execute n (3)", "set session authorization own", "alter policy s on t using (id < 3)", "execute n (1)",
      "set session authorization ann", "execute n (1)", "reset session authorization", "drop owned by boss", "drop role boss",
    ] + END,
    # who may leave which behind
    [
      "create role ann", "create role bob", "create role own", "grant all on schema public to own", "set session authorization own",
      "create table t (id int primary key, who text not null default current_user, v int check (v < 100), g int generated always as (v * 2) stored, k int unique)",
      "insert into t (id, who, v, k) values (1, 'ann', 10, 1), (2, 'bob', 20, 2), (3, 'ann', 30, 3), (4, 'bob', 0, 4)", "create table u (id int)", "insert into u values (1), (2), (3)",
      "grant select, insert, update, delete on t, u to ann, bob", "alter table t enable row level security", "set session authorization ann", "insert into t (id) values (9)", "update t set v = 1", "update t set v = 1 returning id",
      "delete from t", "insert into t (id) select 9 where false", "set session authorization own", "create policy p on t using (who = current_user)", "set session authorization ann",
      "insert into t (id, v) values (9, 9) returning id, who, g", "insert into t (id, who, v) values (10, 'bob', 9)", "insert into t (id, who, v) select id + 20, case id when 3 then 'bob' else 'ann' end, 1 from u",
      "update t set v = v + 1", "update t set v = v + 1 where id = 2", "select id, v from t order by id", "update t set who = 'bob' where id = 1", "update t set who = null where id = 1", "update t set v = 200 where id = 2",
      "update t set v = 200 where id = 1", "update t set who = 'bob', v = 200 where id = 1", "insert into t (id, who, v) values (30, 'bob', 200)", "insert into t (id, who, v) values (30, null, 1)",
      "insert into t (id, v) values (30, 200)", "delete from t where id = 2", "delete from t where id = 9 returning id, who", "delete from u using t where t.id = u.id returning u.id", "insert into u values (1), (3)",
      "update u set id = id + 10 from t where t.id = u.id returning u.id", "update t set v = 3 from u where t.id = u.id - 10 returning t.id", "update t set v = 5 from u where t.id = u.id returning t.id",
      "with x as (delete from t where v = 3 returning id, who) select * from x order by 1", "with x as (insert into t (id, v) values (1, 1), (3, 3) returning id), y as (select id from t) select count(*) from x, y",
      "insert into t (id) values (2)", "insert into t (id) values (2) on conflict do nothing", "insert into t (id) values (2) on conflict (id) do nothing returning id",
      "insert into t (id) values (1) on conflict (id) do update set v = 7 returning id, v", "insert into t (id) values (2) on conflict (id) do update set v = 7",
      "insert into t (id) values (1) on conflict (id) do update set who = 'bob'", "insert into t (id, who) values (1, 'bob') on conflict (id) do update set v = 8",
      "insert into t (id, who) values (2, 'bob') on conflict (id) do nothing", "insert into t (id) values (2) on conflict (id) do update set v = 7 where false", "update t set k = 2 where id = 1", "set session authorization own",
      "select id, who, v from t order by id", "drop policy p on t", "create policy s on t for select using (true)", "create policy i on t for insert with check (who = current_user)",
      "create policy c on t for update using (who = current_user) with check (v < 50)", "set session authorization ann", "select id from t order by id", "insert into t (id, v) values (5, 5) returning id",
      "insert into t (id, who) values (6, 'bob')", "update t set v = 40 where id = 5 returning id", "update t set v = 60 where id = 5", "update t set who = 'bob' where id = 5 returning id, who", "update t set v = 40 where id = 2",
      "delete from t", "select id from t where id < 3 for update", "select id from t where id < 3 for key share", "insert into t (id, who) values (1, 'ann') on conflict (id) do update set v = 41 returning v",
      "insert into t (id, who) values (1, 'bob') on conflict (id) do update set v = 41 returning v", "insert into t (id, who) values (1, 'ann') on conflict (id) do update set v = 51 returning v",
      "insert into t (id, who) values (2, 'ann') on conflict (id) do update set v = 41 returning v", "set session authorization own", "drop policy s on t", "create policy s on t for select using (v > 10)",
      "create policy d on t for delete using (true)", "set session authorization ann", "insert into t (id, v) values (7, 5)", "insert into t (id, v) values (8, 5) returning id",
      "insert into t (id, v) values (8, 5) on conflict do nothing", "insert into t (id, v) values (9, 5) on conflict (id) do nothing", "insert into t (id, v) values (9, 5) on conflict on constraint t_pkey do nothing",
      "update t set v = 5", "update t set v = 6 where id = 1", "update t set v = 16 where id = 1", "delete from t where id = 7", "delete from t", "set session authorization own", "select count(*) from t",
      "insert into t (id, who, v, k) values (1, 'ann', 10, 1), (2, 'bob', 20, 2), (3, 'ann', 30, 3), (4, 'bob', 0, 4)", "create policy z on t as restrictive for insert with check (v > 0)",
      "create policy b on t as restrictive for insert with check (v > 1)", "create policy m on t as restrictive for update using (id < 4) with check (v < 45)", "set session authorization ann", "insert into t (id, v) values (9, 0)",
      "insert into t (id, v) values (9, 1)", "insert into t (id, v) values (9, 9)", "insert into t (id, who, v) values (10, 'bob', 0)", "update t set v = 47", "update t set v = 44 where id > 0 returning id",
      "update t set v = 44 where id = 9 returning id", "insert into t (id, v) values (9, 9) on conflict (id) do update set v = 33", "set session authorization own",
      "create table f (a int references t on update cascade on delete cascade)", "grant insert, select on f to ann", "set session authorization ann", "insert into f values (2)", "insert into f values (77)",
      "set session authorization own", "create policy f on f using (a = 1)", "alter table f enable row level security", "alter table f force row level security", "update t set id = 22 where id = 2",
      "alter table f no force row level security", "select * from f", "delete from t where id = 22", "select * from f", "set session authorization ann", "truncate t", "set session authorization own", "truncate t cascade",
      "reset session authorization",
    ] + END,
    # plans that are kept while rules, roles and settings change
    LAND[1:2] + [
      "create role ann", "create role own", "grant all on schema public to own", "create table n (id int, who text, w text default current_setting('app.who', true))", "grant all on n to ann",
      "create policy p on n using (who = current_setting('app.who')) with check (who = current_setting('app.who') and w = who)", "alter table n enable row level security", "insert into n values (0, 'zz')",
      "set session authorization ann", "select id from n", "prepare q (text) as select id, current_user, current_setting('app.who') = $1 from n order by id", "set app.who = 'x'",
      "insert into n values (1, 'x'), (2, 'x') returning id, w", "insert into n values (3, 'y')", "insert into n values (3, current_setting('app.who')) returning w",
      "prepare q (text) as select id, current_user, current_setting('app.who') = $1 from n order by id", "execute q ('x')", "set app.who = 'y'", "execute q ('x')", "insert into n values (4, 'y') returning id, w", "execute q ('x')",
      "begin", "set local app.who = 'x'", "execute q ('x')", "savepoint a", "set local app.who = 'y'", "execute q ('x')", "rollback to a", "execute q ('x')", "rollback", "execute q ('x')",
      "select set_config('app.who', 'x', false), id from n order by id", "execute q ('x')", "select id from n where id > (select 2) order by id", "update n set who = 'y' where id = 1", "update n set id = id + 10 returning id",
      "delete from n returning id", "reset session authorization", "create table m (id int, who text)", "insert into m values (1, 'ann'), (2, 'bob')", "grant all on m to ann", "set role ann",
      "prepare m as select id from m order by id", "prepare w as update m set id = id returning id", "execute m", "reset role", "create policy p on m using (who = current_user)", "set role ann", "execute m", "reset role",
      "alter table m enable row level security", "set role ann", "execute m", "execute w", "reset role", "alter policy p on m using (who = 'bob')", "set role ann", "execute m", "execute w", "reset role",
      "create policy q on m for select using (true)", "set role ann", "execute m", "execute w", "reset role", "drop policy p on m", "set role ann", "execute m", "execute w", "reset role", "alter role ann bypassrls", "set role ann",
      "execute m", "execute w", "reset role", "alter role ann nobypassrls", "alter table m owner to ann", "set role ann", "execute m", "reset role", "alter table m force row level security", "set role ann", "execute w",
      "reset role", "execute m", "alter table m owner to own", "drop policy q on m", "create policy o on m to own using (id = 2)", "set role ann", "execute m", "reset role", "grant own to ann", "set role ann", "execute m",
      "reset role", "revoke own from ann", "set role ann", "execute m", "reset role",
    ] + END,
    # a row that others change while someone waits for it
    LAND + ["create table t (id int primary key, who text, v int)", "insert into t values (1, 'ann', 1), (2, 'ann', 2), (3, 'bob', 3)", "grant all on t to ann, bob", "create policy p on t using (who = current_user)", "alter table t enable row level security"] + AS + [
        "begin", "update t set who = 'bob' where id = 1", "@2 update t set v = v + 1 returning id", "commit", "begin", "update t set v = 9 where id = 2", "@2 delete from t where 1 / (v - 2) is null returning id, v", "@3 select id from t order by id for update", "commit",
        "begin", "update t set who = 'ann' where id = 3", "@3 select id from t order by id for update", "@2 select id from t where id > 2 for update", "commit", "begin", "update t set who = 'bob', v = 0 where id = 2", "@2 select id, 1 / v from t order by id for share", "commit", "select * from t order by id",
        "begin", "insert into t values (4, 'bob', 1)", "@2 insert into t values (4, 'ann', 1)", "commit", "begin", "insert into t values (5, 'bob', 1)", "@2 insert into t values (5, 'ann', 1) on conflict (id) do update set v = 8", "@3 insert into t values (5, 'bob', 1) on conflict (id) do update set v = 7 returning *", "commit",
        "begin", "update t set who = 'bob' where id = 3", "@2 insert into t values (3, 'ann', 1) on conflict (id) do update set v = 8 returning *", "commit", "begin", "delete from t where id = 5", "@2 insert into t values (5, 'ann', 1) on conflict (id) do update set v = 8 returning *", "commit", "select * from t order by id"] + END,
    # what's set in a transaction
    LAND + ["create table t (id int, tenant int)", "create index on t (tenant)", "insert into t select n, n % 3 from generate_series(1, 9) n", "grant all on t to ann, bob", "create policy p on t using (tenant = current_setting('app.tenant')::int)", "alter table t enable row level security"] + AS + [
        "select id from t order by id", "@2 select id from t", "@2 set app.tenant = 1", "@2 select id from t order by id", "@2 begin", "@2 set local app.tenant = 2", "@2 select id from t order by id", "@2 insert into t values (10, 1)", "@2 rollback", "@2 select id from t order by id", "@2 begin", "@2 select set_config('app.tenant', '0', true)",
        "@2 select id from t order by id", "@2 insert into t values (10, 0) returning id", "@2 commit", "@2 select id from t order by id", "@3 set app.tenant = 'x'", "@3 select id from t", "@3 set app.tenant = ''", "@3 update t set id = 1", "@3 reset app.tenant", "@3 delete from t", "@3 set app.tenant = 0", "@3 delete from t returning id", "select * from t order by id"] + END,
]


# What a MERGE or an INSERT waited for may not be there for the user any more.
HELD = LAND + ["create table t (id int primary key, who text, v int)", "create index on t (who)", "create table u (id int, w int)", "insert into t values (1, 'ann', 1), (2, 'ann', 2), (3, 'bob', 3), (4, 'ann', 4), (5, 'ann', 5)", "insert into u values (1, 10), (2, 20), (3, 30), (9, 90)", "grant select, insert, update, delete on t, u to ann", "create policy p on t using (who = current_user)", "alter table t enable row level security"]
CROWDS = [
    HELD + ["set session authorization ann", "@2 begin", "@2 " + move, ask, "@2 " + end, "reset session authorization", "select * from t order by id"] + END
    for move in ("update t set who = 'bob' where id = 2", "update t set who = 'bob' where id = 4", "update t set v = 9 where id = 2", "update t set who = 'ann' where id = 3", "delete from t where id = 2", "update t set id = 12, who = 'bob' where id = 2")
    for ask in ("merge into t using u on t.id = u.id when matched then update set v = w returning t.id, v", "merge into t using u on t.id = u.id when matched then delete when not matched and u.id < 3 then insert values (u.id + 50, 'ann', w) when not matched by source then update set v = 100 / v returning merge_action(), t.id",
                "merge into t using u on t.id = u.id when not matched by source and 100 / v > 0 then delete when not matched then do nothing", "insert into t values (2, 'ann', 7) on conflict (id) do select returning id, v", "insert into t values (2, 'ann', 7) on conflict (id) do select for update returning id, v", "insert into t values (2, 'ann', 7) on conflict (id) do update set v = excluded.v returning id, v")
    for end in ("commit", "rollback")
    # Stock then goes on with a row that isn't there for the user any more, as one that the source has nothing for.
    if not ("who = 'bob'" in move and "not matched by source" in ask and end == "commit")
]


def script(r):
    n = lambda: r.randint(0, 6)
    who = lambda: r.choice(["ann", "ann", "bob", "own"])
    out = LAND + ["create table t (id int primary key, who text, v int%s, k int%s)" % (r.choice(["", " check (v < 90)", " not null"]), r.choice(["", " unique"])), "create table u (id int, note text)"]
    if r.random() < 0.3:
        out.append("create table f (id int references t on update cascade on delete %s)" % r.choice(["cascade", "set null", "no action"]))
    else:
        out.append("create table f (id int)")
    out += r.sample(["create index on t (who)", "create index on t (v)", "create index on t (who, v desc)", "create index on t (k) where v > 1"], r.randint(0, 2))
    out += ["insert into t values %s" % ", ".join("(%d, %s, %d, %d)" % (i, r.choice(["'ann'", "'ann'", "'bob'", "'own'", "null"]), n(), i * 10) for i in range(1, 9)), "insert into u values (1, 'a'), (3, 'b'), (5, 'c'), (12, 'd')", "insert into f values (1), (2), (6)"]
    out += ["alter table t owner to own", "alter table u owner to own", "grant select, insert, update, delete on t, u, f to %s" % r.choice(["public", "ann, bob, own", "ann, bob"])] + r.sample(["grant own to ann", "grant bob to ann", "alter role bob bypassrls", "set app.v = '1'", "@2 set app.v = '2'", "@3 set app.v = '3'"], r.randint(0, 4))
    names = ["a", "b", "c", "d", "e"]

    def condition():
        return r.choice(["who = current_user", "who = current_user", "who = 'ann'", "id %% %d <> 0" % r.randint(2, 4), "v > %d" % n(), "v < %d" % n(), "true", "who is not null", "id < 7 or who = 'bob'", "v = nullif(current_setting('app.v', true), '')::int", "coalesce(v, 0) + k > 30", "false", "k is null or k > 20"])

    def rule():
        command = r.choice(["", "", "", " for all", " for select", " for select", " for insert", " for update", " for delete"])
        using, check = r.random() < 0.9 and "insert" not in command, r.random() < 0.4 and "select" not in command and "delete" not in command
        return "create policy %s on t%s%s%s%s%s" % (r.choice(names), r.choice(["", "", " as restrictive"]), command, r.choice(["", "", "", " to ann", " to bob, own", " to public", " to own"]), " using (%s)" % condition() if using else "", " with check (%s)" % condition() if check else "")

    def asks(t):
        own, there, more = r.choice(["%sid", "%sv", "nullif(%sid, 2)"]) % (t or "t."), r.choice(["s.id", "s.v", "s.k / 10"]), r.choice(["", " where s.v > %d" % n(), " where s.who = '%s'" % who(), " where s.id in (select id from u)"])
        source = r.choice(["t s", "t s", "u s1 join t s on s.id = s1.id", "u s1 left join t s on s.id = s1.id", "(select * from t offset 0) s"])
        also = more.replace(" where", " and")
        return r.choice(["exists (select from %s where %s = %s%s)" % (source, there, own, also), "not exists (select from %s where %s = %s%s)" % (source, there, own, also), "exists (select from %s where s.v > %s%s)" % (source, own, also), "%s in (select %s from %s%s)" % (own, there, source, more), "%s not in (select %s from %s%s)" % (own, there, source, more), "%s not in (select %s from %s%s)" % (own, there, source, more),
            "(%s, %sv) not in (select %s, s.v from %s%s)" % (own, t or "t.", there, source, more), "(%s, %sid) in (select %s, s.id from %s%s)" % (own, t or "t.", there, source, more), "%s not in (select id from u where id > %d)" % (own, n())])

    def where(t=""):
        return r.choice(["%sid = %d" % (t, r.randint(1, 8)), "%sid > %d" % (t, n()), "%swho = '%s'" % (t, who()), "%sv > %d" % (t, n()), "%sk between 20 and 60" % t, "%swho is null" % t, "true", "%sid in (select id from u)" % t, "not (%sv = %d and %swho = 'ann')" % (t, n(), t), "%sid = any (array[1, 3, %d])" % (t, n()), asks(t)])

    def ask():
        return r.choice([
            "select id from u where id %s (select %s from t s where %s) order by 1" % (r.choice(["in", "not in"]), r.choice(["s.id", "s.v"]), where("s.")), "select u.id, t.id from u left join t on t.id = u.id where %s and t.id in (select id from u) order by 1, 2 for update" % where("t."), "select * from t where %s order by id" % where(), "select * from t order by id", "select count(*), min(who), sum(v) from t where %s" % where(), "select t.id, note from t %s u on t.id = u.id where %s order by 1, 2" % (r.choice(["join", "left join", "right join", "full join"]), where("t.")),
            "select u.id, t.v from u left join t on t.id = u.id and %s order by 1" % where("t."), "select x.id, y.id from t x join t y on x.v = y.v and %s where %s order by 1, 2" % (where("y."), where("x.")), "select id from u where %s (select from t where t.id = u.id and %s) order by 1" % (r.choice(["exists", "not exists"]), where("t.")),
            "select who, count(*) from t group by who order by 1", "with x as (select * from t where %s) select id from x where %s order by 1" % (where(), where("x.")), "select id from (select id, who, v, k from t union all select id, null, 1, 2 from u) x where %s order by 1" % where("x."), "select id from t where %s order by id for %s" % (where(), r.choice(["update", "share", "key share", "no key update"])),
            "select t.id from u join t on t.id = u.id where %s order by 1 for update of t" % where("t."), "select id from t where id > (select min(id) from t) and %s order by 1 desc limit 2" % where(), "select row_security_active('t'), current_user", "select id from t union select id from f order by 1"])

    def change():
        row = lambda: "(%d, %s, %d, %d)" % (r.choice([r.randint(1, 8), r.randint(9, 30)]), r.choice(["'ann'", "'ann'", "'bob'", "'own'", "current_user"]), n(), r.choice([r.randint(1, 8) * 10, r.randint(100, 200)]))
        back = r.choice(["", " returning id", " returning id, who, v"])
        put = r.choice(["v = %d" % n(), "v = v + 1", "who = '%s'" % who(), "who = current_user", "v = 2, who = 'bob'", "k = id"])
        own = put.replace("k = id", "k = t.id")
        return r.choice([
            "insert into t values %s%s" % (row(), back), "insert into t values %s%s" % (row(), back), "insert into t values %s on conflict do nothing%s" % (row(), back), "insert into t values %s on conflict (id) do nothing%s" % (row(), back), "insert into t values %s on conflict (id) do update set v = 5%s" % (row(), back),
            "insert into t as x values %s on conflict (id) do update set %s%s" % (row(), r.choice(["v = x.v + 1", "who = excluded.who", "v = excluded.v, who = 'ann'"]), back), "insert into t select id + 40, %s, 3, id + 300 from u%s" % (r.choice(["'ann'", "current_user", "note"]), back),
            "insert into t as x values %s on conflict (id) do select%s%s returning id, who, v" % (row(), r.choice(["", "", " for update", " for share", " for key share"]), r.choice(["", " where x.v > 1", " where x.who = excluded.who"])),
            *["merge into t using u on t.id = u.id%s %s%s" % (r.choice(["", " and %s" % where("t.")]), " ".join(sorted(r.sample(["when matched and %s then delete" % where("t."), "when matched then update set %s" % own, "when not matched then insert values (u.id + 60, %s, 3, u.id + 400)" % r.choice(["'ann'", "current_user", "note"]),
                "when not matched by source and %s then update set %s" % (where("t."), own), "when not matched by source and t.v = %d then delete" % n(), "when matched and t.v = %d then do nothing" % n()], r.randint(1, 3)), key=lambda x: " and " not in x.split(" then ")[0])), r.choice(["", " returning merge_action(), t.id, who"]))  for _ in range(3)],
            "merge into u using t on t.id = u.id and %s when matched then update set note = who when not matched and v > %d then insert values (t.id, 'm') returning u.id" % (where("t."), n()),
            "update t set %s where %s%s" % (put, where(), back), "update t set %s where %s%s" % (put, where(), back), "update t set %s%s" % (put, back), "update t set v = 4 from u where t.id = u.id%s" % r.choice(["", " returning t.id"]), "delete from t where %s%s" % (where(), back), "delete from t where %s%s" % (where(), back),
            "delete from t using u where t.id = u.id and %s%s" % (where("t."), r.choice(["", " returning t.id"])), "update u set note = 'z' where id in (select id from t where %s) returning id" % where(), "insert into f values (%d)" % r.randint(1, 9), "insert into f select id from t where %s returning id" % where()])

    out += [rule() for _ in range(r.randint(0, 4))] + ["alter table t enable row level security"] + (["alter table t force row level security"] if r.random() < 0.3 else []) + AS
    open_ones = set()
    prepared = 0
    for _ in range(r.randint(12, 35)):
        k = r.random()
        me = r.choice(["", "@2 ", "@2 ", "@2 ", "@3 ", "@3 "])
        if k < 0.12 and not open_ones:
            s = r.choice([rule(), rule(), "drop policy if exists %s on t" % r.choice(names), "alter policy %s on t using (%s)" % (r.choice(names), condition()), "alter table t %s row level security" % r.choice(["enable", "force", "no force", "disable", "enable"]), r.choice(["grant own to ann", "revoke own from ann", "grant bob to ann", "alter role bob nobypassrls", "alter role ann bypassrls", "alter role ann nobypassrls"])])
        elif k < 0.2:
            s = me + r.choice(["set app.v = '%d'" % n(), "set row_security = off", "reset row_security", "set role own", "reset role", "set role bob"])
        elif k < 0.3 and me:
            s = me + (r.choice(["commit", "rollback"]) if me in open_ones else "begin")
            open_ones ^= {me}
        elif k < 0.4:
            prepared += 1
            s = me + "prepare p%d as %s" % (prepared, ask() if r.random() < 0.7 else change())
            out += [s, me + "execute p%d" % prepared]
            continue
        elif k < 0.47 and prepared:
            s = me + "execute p%d" % r.randint(1, prepared)
        elif k < 0.75:
            s = me + ask()
        else:
            s = me + change()
        out.append(s)
    out += [me + "rollback" for me in sorted(open_ones)]
    return out + ["rollback", "reset role", "set row_security = on", "select * from t order by id", "select * from f order by id", "select * from u order by id, note"] + ["@2 rollback", "@2 reset session authorization", "@3 rollback", "@3 reset session authorization"] + END
