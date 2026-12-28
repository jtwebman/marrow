"""Scripts about random numbers, UUIDs and the clock, for scripts/sql_diff.py. After setseed the numbers are stock's. What
can't be the same is only asked about."""

SEED = "select setseed(0.5)"


def seeded(*all):
    return [x for s in all for x in (SEED, s)]


CHOSEN = [
    [SEED, "select random(), random()", "select random(1, 10), random(-5::bigint, 5000000000), random(1.5, 2.25), random(0::numeric, 1e30), random(-0.0005, 0.001), random(0.12345, 123456789012345678901.5), random(1e40, 1.5e45), random(0, 1234567890123456789.123456)", "select round(random_normal()::numeric, 9), round(random_normal(5, 2)::numeric, 9), round(random_normal(mean => 1, stddev => 0)::numeric, 9), round(random_normal(3)::numeric, 9)",
     "select random('2020-01-01'::date, '2024-02-29'), random('2020-01-01'::timestamp, '2024-02-29 12:00'), random(timestamptz '2020-01-01', '2024-02-29 12:00')", "select setseed(0)", "select i, random(), random(1, i) from generate_series(1, 20) i", "select random(min => 3, max => 4), random(max => 3, min => 2)"],
    # bounds and seeds that are refused
    ["select setseed(1.5)", "select setseed('nan')", "select setseed(null)", "select pg_typeof(setseed(-1))", "select setseed(-1)", "select random()", "select random(2, 1)", "select random(2::bigint, 1)", "select random(2.5, 1)", "select random('nan', 1.5)", "select random(1.5, 'infinity')", "select random('-infinity', 1.5)", "select random(null, 1), random(1, null::int), random(null::date, '2020-01-01')",
     "select random('infinity'::date, '2020-01-01')", "select random('2020-01-01'::date, 'infinity')", "select random('-infinity'::timestamp, '2020-01-01')", "select random(timestamptz '2020-01-01', 'infinity')", "select random('2021-01-01'::date, '2020-01-01')", "select random('infinity'::date, 'infinity')", "select random(1, 1), random(1.50, 1.5), random('2020-01-01'::date, '2020-01-01')", "select random('a', 'b')", "select random(1)",
     "select random(-9223372036854775808, 9223372036854775807), random(-2147483648, 2147483647)"],
    # how often it's worked out
    seeded("create table t (a int primary key, b float)", "insert into t select i, random() from generate_series(1, 10) i", "select * from t", "select a from t order by random()", "select a, random() from t order by a limit 3", "select a from t where random() < 0.5", "select a, x, x from (select a, random() x from t) s", "select a, x from (select a, random() x from t) s where x < 0.5", "with r as (select random() x) select a.x = b.x from r a, r b",
     "with r as (select random() x) select x = x from r", "select (select random()) = (select random())", "select count(distinct r) from (select (select random()) r from t) s", "select count(distinct r) from (select random() r from t) s", "select sum(random()) from t", "select a % 2, sum(b + random()) from t group by 1 order by 1", "select max(b) >= min(random()) from t",
     "select random() = random()", "select case when a > 5 then random() else 0 end from t", "select coalesce(null, random()), coalesce(1, random())", "select a, random() r from t order by r limit 3", "select a, random() from t order by random() limit 3", "select t.a, u.a from t join t u on t.a = u.a and random() < 0.5", "select a from t where a = random(1, 10)", "select a from t where b < random() and a = 5",
     "delete from t where random() < 0.3 returning a", "select random(1, 6) + random(1, 6) from t", "select array(select random(1, 9) from generate_series(1, 5))", "values (random()), (random())", "select random() union all select random()", "select count(*) from (select random() union select random()) s", "update t set b = random() where a < 4 returning b"),
    # the session's, whatever becomes of the transaction, and not another's
    [SEED, "begin", "select random()", "savepoint a", "select random()", "rollback to a", "select random()", "rollback", "select random()", "@2 " + SEED, "@2 select random()", "select random()", "@2 select random()", "discard all", "select random()"],
    ["begin", "select now() <= statement_timestamp(), clock_timestamp() >= statement_timestamp()", "select transaction_timestamp() = now(), statement_timestamp() = statement_timestamp(), clock_timestamp() <= clock_timestamp()", "commit",
     "select count(distinct statement_timestamp()), count(distinct now()), count(distinct clock_timestamp()) > 1 from generate_series(1, 1000)", "select bool_and(x <= y) from (select clock_timestamp() x, clock_timestamp() y from generate_series(1, 5)) s", "select x <= y from (select clock_timestamp() x, pg_sleep(0.01), clock_timestamp() - interval '9 ms' y) s",
     "select pg_typeof(clock_timestamp()), pg_typeof(statement_timestamp()), pg_typeof(timeofday())", "select timeofday() ~ '^[A-Z][a-z]{2} [A-Z][a-z]{2} \\d\\d \\d\\d:\\d\\d:\\d\\d\\.\\d{6} 20\\d\\d UTC$'", "set timezone = 'Asia/Tokyo'", "select right(timeofday(), 4)", "set timezone = '+05:30'", "select right(timeofday(), 1) = ' '", "reset timezone"],
    # UUIDs
    ["select uuid_extract_version(gen_random_uuid()), uuid_extract_version(uuidv4()), uuid_extract_version(uuidv7()), uuid_extract_timestamp(uuidv4())", "select now() - uuid_extract_timestamp(uuidv7()) between '-1 second' and '1 second'", "select uuid_extract_timestamp(uuidv7('-1 day')) - now() between '-1 day -1 second' and '-23:59:59'", "select uuid_extract_timestamp(uuidv7(shift => '1 year')) > now() + '364 days'",
     "select uuidv7(null) is null", "select uuidv7('infinity')", "select uuidv7('-100 years')", "select uuidv7('100000 years')", "select uuidv7('x')", "select bool_and(a < b) from (select uuidv7() a, uuidv7() b from generate_series(1, 100)) s", "select count(distinct u), count(distinct v) from (select uuidv7() u, gen_random_uuid() v from generate_series(1, 2000)) s",
     "select uuid_extract_version(x::uuid), uuid_extract_timestamp(x::uuid) from (values ('01890a5d-ac96-774b-bcce-b302099a8057'), ('c232ab00-9414-11ec-b3c8-9f6bdeced846'), ('a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11'), ('00000000-0000-0000-0000-000000000000'), ('ffffffff-ffff-ffff-ffff-ffffffffffff'), ('01890a5d-ac96-774b-0cce-b302099a8057'), (null)) t(x)", "select gen_random_uuid() = gen_random_uuid()", "select length(uuidv7()::text)"],
    # as the default of a key, which is what they're for
    ["create table t (id uuid primary key default uuidv7(), v uuid unique default gen_random_uuid(), n int, at timestamptz not null default clock_timestamp())", "insert into t (n) values (1), (2), (3)", "insert into t (n) select i from generate_series(4, 100) i", "insert into t default values", "insert into t (id, n) values (default, 101) returning id is not null, v is not null, n",
     "select count(*), count(distinct id), count(distinct v), count(at) from t", "select n from t order by id limit 10", "select count(*) from t a join t b on a.id = b.id", "select count(*) from t a join t b on a.v = b.v", "select bool_and((select count(*) from t b where b.id = a.id and b.v = a.v) = 1) from t a", "update t set v = gen_random_uuid(), id = uuidv7() where n < 50", "select count(*), count(distinct v) from t", "select bool_and((select count(*) from t b where b.id = a.id and b.v = a.v) = 1) from t a",
     "insert into t (id, n) select id, 0 from t limit 1", "insert into t (n) select n from t on conflict do nothing", "insert into t (id, n) select id, -1 from t on conflict (id) do update set v = excluded.v, n = t.n + 1000", "select count(*), min(n) from t", "select bool_and((select count(*) from t b where b.id = a.id and b.v = a.v) = 1) from t a", "delete from t where id = uuidv7()"],
    # where they can't be
    ["create table t (a int)", "create index on t (random())", "create index on t (a) where random() < 1", "create table u (a float generated always as (random()) stored)", "create table u (a timestamptz generated always as (statement_timestamp()) stored)", "create index on t (uuid_extract_version(uuidv4()))"],
    ["create table t (a uuid, b int)", "create index on t (uuid_extract_timestamp(a))", "insert into t values ('01890a5d-ac96-774b-bcce-b302099a8057', 1), (null, 2)", "select b from t where uuid_extract_timestamp(a) < '2024-01-01'"],
]

DRAWS = ["random()", "random() * 10", "round(random_normal()::numeric, 9)", "random(1, 6)", "random(1, n)", "random(0.00, 9.99)", "random(1, 5000000000)", "random('2020-01-01'::date, '2020-12-31')", "case when random() < 0.5 then random(1, 9) else -1 end", "random() + random()", "(select random())", "array[random(1, 9), random(1, 9)]"]


def bound(r):
    return "%s%d%s" % (r.choice(["", "-"]), r.randint(0, 10 ** r.randint(1, 40)), r.choice(["", ".%0*d" % (r.randint(1, 20), r.randint(0, 9))]))


def script(r):
    """The numbers come in the order of the rows, which only a list of them has on both sides."""
    out = ["select setseed(%s)" % r.choice(["0", "1", "-1", "0.25", "-0.7"]), "create table t (n int primary key, x float default random(), k int default random(1, 5), u uuid unique default uuidv7())"]
    for _ in range(r.randint(4, 12)):
        some = ", ".join(r.choice(DRAWS) for _ in range(r.randint(1, 3)))
        rows = "generate_series(1, %d) n" % r.randint(1, 30)
        out.append(r.choice([
            "select n, %s from %s" % (some, rows),
            "select n from %s where random() < 0.5" % rows,
            "select n from %s order by random()" % rows,
            "select sum(random(1, 9)), max(random(1, 1000)) from %s" % rows,
            "with r as (select n, random() q from %s) select q from r union all select q from r" % rows,
            "insert into t (n) select n + (select count(*) from t) from %s returning n, x, k" % rows,
            "insert into t (n, x, k) values ((select count(*) + 1 from t), random(), random(1, 3)), ((select count(*) + 2 from t), random(), random(1, 9)) returning x, k",
            "select case when random() < 0.5 then random() else -random() end from %s" % rows,
            "select random(%s, %s)" % (bound(r), bound(r)),
            "select setseed(random())",
            "select count(distinct u) = count(*) from t",
            "select bool_and((select count(*) from t b where b.u = a.u and b.n = a.n) = 1) from t a",
            "select n from t order by u",
            "begin", "rollback", "commit",
        ]))
    return out
