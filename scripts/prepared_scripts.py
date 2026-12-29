"""Scripts about PREPARE, EXECUTE and DEALLOCATE, for scripts/sql_diff.py."""

import ask_scripts
import change_scripts
import enum_scripts
import group_scripts
import join_scripts
import sub_scripts
import with_scripts

T = ["create table t (a int primary key, b text, c numeric(6, 2), d date)", "insert into t values (1, 'one', 1.5, '2020-01-01'), (2, 'two', 22.25, '2021-02-03'), (3, null, null, null)"]
LIST = "select name, statement, parameter_types, result_types, from_sql from pg_prepared_statements order by name"

CHOSEN = [
    T + ["prepare p as select * from t where a = $1", "execute p(1)", "execute p(1 + 1)", "execute p('3')", "execute p(1.6)", "execute p(null)", "execute p", "execute p(1, 2)", "execute p()", "execute p('x')", "execute p(true)", "execute p('2020-01-01'::date)", "execute p((select 1))", "execute p(max(1))", "execute p(count(*) over ())", "execute p(generate_series(1, 2))", "execute p(a)", "execute p(t.a)", "execute p($1)", "execute p(default)", "execute q(1)", "execute P(1)", 'execute "P"(1)',
         "prepare p as select 1", "deallocate p", "deallocate p", "execute p(1)", "deallocate prepare p", "deallocate prepare all", "deallocate all"],
    # what the parameters are
    T + ["prepare p as select $1", "execute p(1)", "execute p('x')", "prepare p1 as select $1 + 1, $2 || 'x'", "execute p1(1, 2)", "execute p1('1', 'a')", "prepare p2 as select $2", "prepare p3 as select $1 is null", "prepare p4 (int, text) as select 1", "execute p4(1, 'x')", "execute p4", "prepare p5 (int) as select $1, $2 || 'a'", "execute p5(1, 'b')", "prepare p6 (text) as select $1 + 1", "prepare p7 (unknown) as select $1 + 1", "execute p7(4)", "prepare p8 (nothing) as select 1", "prepare p9 (int, nowhere.nothing) as select 1",
         "prepare pa (int[], date, interval) as select $1, $2 + $3", "execute pa('{1,2}', '2020-01-01', '1 day')", "execute pa(array[1, 2], '2020-01-01'::timestamp, '1 hour'::interval)", "execute pa(array['1'], '2020-01-01', '1 day')", "prepare pb (varchar(2), numeric(3, 1), char(3)) as select $1, $2, $3 || '|'", "execute pb('abcd', 12.345, 'a')", "prepare pc (smallint) as select $1", "execute pc(70000)", "execute pc(7)", "prepare pd (setof int) as select 1", "prepare pe (float) as select $1 / 2", "execute pe(3)", "prepare pf (json, jsonb) as select $1, $2", "execute pf('{\"a\": 1}', '{\"a\":   1}')", LIST],
    # what can be prepared, and what can't
    T + ["prepare a as values (1, 'x'), (2, 'y')", "execute a", "prepare b as insert into t values ($1, $2) returning a, b", "execute b(4, 'four')", "execute b(4, 'four')", "prepare c as update t set b = $1 where a = $2", "execute c('new', 1)", "execute c('new', 100)", "prepare d as delete from t where a = $1 returning *", "execute d(1)", "prepare e as with w as (delete from t where a > $1 returning a) select count(*) from w", "execute e(3)", "prepare f as (select a from t order by a desc)", "execute f", "prepare g as table t", "execute g",
         "prepare h as create table u (a int)", "prepare h as begin", "prepare h as execute g", "prepare h as", "prepare as select 1", "prepare h as select 1; select 2", "deallocate h", "prepare h select 1", "prepare h (int as select 1", "prepare \"\" as select 1", "prepare \"two words\" as select 1", "execute \"two words\"", "prepare h as select * from nothing", "prepare h as select nothing from t", "prepare h as select * from t for update", "execute h", "prepare select as select 1", "prepare int as select 1", "execute int", LIST],
    # they belong to the session and not to a transaction
    T + ["begin", "prepare a as select count(*) from t", "rollback", "execute a", "begin", "execute b", "execute a", "prepare c as select 1", "deallocate a", "rollback", "execute a", "begin", "deallocate a", "rollback", "execute a", "prepare z as select 1", "@2 execute z", "@2 prepare z as select 2", "@2 execute z", "execute z", "@2 deallocate all", "execute z", LIST, "@2 " + LIST],
    # tables that change between
    T + ["prepare a as select * from t where a = 1", "prepare b as select a, b from t where a = 1", "prepare n as select count(*) from t", "prepare i as insert into t (a) values ($1)", "execute a", "alter table t add e int default 7", "execute b", "execute n", "execute a", "alter table t drop e", "execute a", "drop table t", "execute b", "execute i(1)", "create table t (a int, b text)", "execute b", "execute i(1)", "execute n", "create temp table x (a int)", "drop table t", "create table t (a bigint, b text)", "execute b", "execute i(5000000000)", "execute n"],
    T + ["prepare a as select * from t order by a", "create schema s", "create table s.t (z text)", "insert into s.t values ('here')", "set search_path = s, public", "execute a", "prepare b as select * from t", "execute b", "reset search_path", "execute b", "set timezone = 'Asia/Tokyo'", "prepare d (timestamptz) as select $1", "execute d('2020-01-01 00:00')", "set timezone = 'UTC'", "execute d('2020-01-01 00:00')"],
    # the same rules as for others
    T + ["begin read only", "prepare c as update t set b = 'x' where a = $1", "execute c(1)", "rollback", "prepare c as update t set b = 'x' where a = $1", "begin read only", "execute c(1)", "rollback", "begin", "execute c(1)", "savepoint s", "execute c('x')", "execute c(2)", "rollback to s", "execute c(2)", "select a, b from t order by a", "commit", "prepare d as select 1 / $1", "execute d(0)", "execute d(2)"],
    T + ["prepare up as update t set c = c + $2 where a = $1", "begin", "@2 begin", "execute up(1, 1)", "@2 prepare up as update t set c = c * $2 where a = $1", "@2 execute up(1, 2)", "commit", "@2 commit", "select c from t where a = 1", "prepare lo as select a from t where a = $1 for update", "begin", "execute lo(1)", "@2 execute lo(1)", "@2 prepare lo as select a from t where a = $1 for update nowait", "@2 execute lo(1)", "commit", "@2 execute lo(1)"],
    # what an EXECUTE gives can count and do things
    T + ["create sequence q", "prepare long (text, text) as select length($1), length($2)", "execute long(repeat('x', 3000000), 'y')", "execute long(repeat('x', 100000), repeat('y', 100000))", "prepare a as select $1, $1", "prepare b (bigint) as select $1, $1", "execute b(nextval('q'))", "execute b(nextval('q'))", "execute b(nextval('nothing'))", "execute b(currval('q'))", "prepare n (bigint, bigint) as select $1 + $2", "execute n(nextval('q'), nextval('q'))", "execute b(length('four'))", "prepare tm (timestamptz) as select $1 = now()", "execute tm(now())", "begin", "execute tm('now')", "commit", "execute b(1 / 0)", "prepare s (text) as select $1", "execute s(current_user)", "execute s(current_setting('nothing'))"],
    ["create type mood as enum ('sad', 'ok', 'happy')", "create table m (a mood, b mood[])", "prepare i (mood, mood[]) as insert into m values ($1, $2)", "execute i('sad', '{ok,happy}')", "execute i('happy'::mood, array['sad'::mood])", "execute i('angry', null)", "execute i(1, null)", "prepare w as select a, b from m where a >= $1 order by a", "execute w('ok')", "execute w('sad'::text)", LIST, "drop table m", "drop type mood", "execute w('ok')", "deallocate i"],
    [LIST, "prepare a as select 1;", "prepare b (int) as select $1 as x, 'y' as y", "prepare c as delete from pg_prepared_statements", LIST, "select generic_plans + custom_plans, prepare_time <= now() from pg_prepared_statements order by name", "execute a", "execute b(1)", "execute b(2)", "select name, generic_plans + custom_plans as n from pg_prepared_statements order by name", "select p.name, q.name from pg_prepared_statements p left join pg_prepared_statements q on p.name < q.name order by 1, 2",
     "select 'x' in (select name from pg_prepared_statements)", "prepare d as " + LIST, "execute d", "select relkind, relhasrules, relnatts, relam from pg_class where relname in ('pg_prepared_statements', 'pg_cursors') order by relname", "select attname, atttypid::regtype, attnotnull, attcollation from pg_attribute where attrelid = 'pg_prepared_statements'::regclass and attnum > 0 order by attnum", "insert into pg_prepared_statements (name) values ('x')", "drop table pg_prepared_statements", "deallocate a", LIST, "discard plans", LIST, "deallocate all", LIST],
]

VALUES = ["1", "2", "0", "-3", "'2'", "'x'", "null", "1.5", "2 + 1", "length('abc')", "true", "'2021-02-03'", "'2020-01-01'::date", "3000000000", "abs(-2)", "(select 1)", "'1'::text", "$1", "array[1, 2]"]
TYPES = ["int", "bigint", "text", "numeric", "date", "unknown", "smallint", "varchar(3)", "int[]", "bool"]
STATEMENTS = ["select * from t where a = $1 order by a", "select b, c from t where a >= $1 and a < $2 order by a", "select $1, $2", "select $1::int + 1", "select count(*), max(c) from t where b <> $1", "select a from t where d < $1 or b = $2 order by a", "insert into t (a, b) values ($1, $2) returning *", "insert into t (a) select a + $1 from t on conflict do nothing", "update t set b = $2 where a = $1", "update t set c = c + $1 returning a, c", "delete from t where a = $1", "values ($1, $2), (1, 'x')", "select a, $1 from t order by a limit $2", "select a from t where a = any ($1) order by a",
              "select a from t where b like $1 order by a", "with w as (select $1 as x) select * from w, t where a = 1", "select x.a from t x join t y on x.a = y.a + $1 order by 1", "select (select max(a) from t where a < o.a + $1) from t o order by a", "select b || $1, c * $2 from t order by a", "select 1", "select count(*) from t", "select case when a = $1 then $2 else b end from t order by a", "select a from t where ($1 is null or a = $1) order by a", "select coalesce($1, a) from t order by a"]
OTHERS = [m.script for m in (join_scripts, group_scripts, sub_scripts, with_scripts, change_scripts, ask_scripts, enum_scripts)]


def others(r):
    """What other scripts ask, asked twice by name."""
    out = []
    for i, s in enumerate(r.choice(OTHERS)(r)):
        if s.split(None, 1)[0].lower() in ("select", "insert", "update", "delete", "values", "with", "(select"):
            out += ["prepare p%d as %s" % (i, s)] + ["execute p%d" % i] * r.randint(1, 2)
        else:
            out.append(s)
    return out


def script(r):
    if r.random() < 0.4:
        return others(r)
    out = list(T)
    for _ in range(r.randint(6, 25)):
        name = r.choice("pqrs")
        kind = r.random()
        if kind < 0.35:
            types = " (%s)" % ", ".join(r.choice(TYPES) for _ in range(r.randint(1, 3))) if r.random() < 0.4 else ""
            out.append("prepare %s%s as %s" % (name, types, r.choice(STATEMENTS)))
        elif kind < 0.8:
            n = r.choice([0, 1, 1, 1, 2, 2, 2, 3])
            out.append("execute %s%s" % (name, "(%s)" % ", ".join(r.choice(VALUES) for _ in range(n)) if n else ""))
        elif kind < 0.87:
            out.append("deallocate %s" % r.choice(["all", name, name, name, "prepare " + name]))
        else:
            out.append(r.choice(["begin", "commit", "rollback", "savepoint s", "rollback to s", "alter table t add e%d int default 5" % r.randint(1, 3), "alter table t drop e%d" % r.randint(1, 3), "select * from t order by a", LIST, "insert into t (a) select max(a) + 1 from t", "discard plans", "discard all"]))
    return out
