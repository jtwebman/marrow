"""Scripts about DO, blocks of PL/pgSQL, for scripts/sql_diff.py."""

T = ["create table t (a int primary key, b text, c numeric(6, 2))", "insert into t values (1, 'one', 1.5), (2, 'two', 22.25), (3, null, null), (4, 'four', 7)"]
ALL = "select * from t order by a"


def do(*lines, declare=""):
    return "do $$ %sbegin %s end $$" % ("declare %s; " % declare if declare else "", " ".join(lines))


def told(x, declare):
    """What an expression is, as a notice."""
    return do("raise notice '%', " + x + ";", declare=declare)


CHOSEN = [
    ["do $$ begin end $$", "do $$ begin null; end; $$", "do 'begin raise notice ''x''; end'", "do language plpgsql $$ begin end $$", "do $$ begin end $$ language plpgsql", "do $$ begin end $$ language 'plpgsql'", "do $$ begin end $$ language sql",
     "do $$ begin end $$ language nothing", "do language plpgsql", "do $$ begin end", "do", "do $$ $$", "do $$ begin $$", "do $$ select 1 $$", "do $$ begin end $$ $$ begin end $$", "do $$ begin 1; end $$", "do $$ begin selec 1; end $$", "select 1"],
    # values and their types
    [told(x, "a int := 2; b text := 'x'; c numeric(5, 2) := 1.239; d date := '2026-12-30'; e int[] := '{1,2,3}'; f bool; g varchar(3) := 'ab'; h jsonb := '{\"k\": [1, 2]}'")
     for x in ["a", "b", "c", "d + a", "e", "e[2]", "f", "f is null", "g || b", "h->'k'->>1", "a + c", "a / 0", "a || b", "-a", "a = 2 and b = 'x'", "(select max(x) from unnest(e) x)", "case when a > 1 then b else g end", "a::text || 'y'", "pg_typeof(c)", "pg_typeof(g)", "nothing", "b.x", "array_length(e, 1), a", "length(b)", "coalesce(f, true)"]],
    [do("x := %s; raise notice '%%', x;" % v, declare="x %s" % t) for t in ("int", "text", "numeric(4, 1)", "date", "bool", "varchar(2)", "char(4)", "int[]", "real", "timestamp", "bigint", "smallint") for v in ("1", "'2'", "1.55", "'2026-12-30'", "true", "null", "'abc'", "'{1,2}'", "40000", "array[1.5, 2]")],
    [do("raise notice '%', x;", declare=d) for d in ("x int = 1", "x int default 1", "x constant int := 1", "x int not null := 1", "x int not null", "x int not null := null", "x constant int", "x", "x int int", "x nothing", "x int; x int", "x int := 1; y int := x + 1", "x int := y; y int := 1", "x double precision := 1", "x timestamp with time zone := null", "x int; y alias for x", "x numeric(3) := 1.5", "x text collate \"C\"", "x interval := '1 day'", "\"X\" int := 1; x int := 2")],
    # what a name means
    T + [do("raise notice '% %', x, outside.x;", declare="x int := 1").replace("$$ declare", "$$ <<outside>> declare"), "do $$ <<o>> declare x int := 1; begin declare x int := 2; begin raise notice '% %', x, o.x; o.x := 5; end; raise notice '%', x; end $$",
     do("perform a from t;", declare="a int := 1"), do("select b into b from t where a = 1;", declare="b text"), do("select t.b into b from t where t.a = 1; raise notice '%', b;", declare="b text"), do("insert into t (a, b) values (a, b);", declare="a int := 9; b text := 'nine'"),
     "do $$ #variable_conflict use_variable\n declare a int := 9; n bigint; begin select count(*) into n from t where t.a = a; raise notice '%', n; end $$", "do $$ #variable_conflict use_column\n declare a int := 9; n bigint; begin select count(*) into n from t where t.a = a; raise notice '%', n; end $$",
     "do $$ #variable_conflict error\n declare a int := 9; begin perform a from t; end $$", do("update t set b = x where a = y; select b into x from t where a = 2; raise notice '%', x;", declare="x text := 'new'; y int := 1"), ALL],
    # numbers of parameters, which a block has none of, and statements in which names mean no variable
    T + [do("perform $1;", declare="x int := 1"), do("raise notice '%', x + $1;", declare="x int := 1"), do("update t set b = $2 where a = x;", declare="x int := 1"), do("prepare p (int) as select $1 + 1; execute p (x);", declare="x int := 1"), do("prepare p (int) as select $1 + 1; execute 'execute p (5)' into x; raise notice '%', x;", declare="x int := 1"),
         "deallocate all", do("create view v as select x as y;", declare="x int := 1"), do("create view v as select a as y from t; select sum(y) into a from v; raise notice '%', a;", declare="a int := 1"), do("create table u (a int default x);", declare="x int := 1"), do("alter table t add d int default x;", declare="x int := 1"), do("create index on t (a) where a > x;", declare="x int := 1"),
         do("execute 'select $1, $2' using 1;"), do("execute 'select $3' using 1, 2;"), do("execute 'select 1' into x using 1, 2; raise notice '%', x;", declare="x int"), do("for i in 1..2 loop raise notice '%', i; end loop;", declare="i constant int := 5"), do("lock table t; truncate t; select count(*) into t from t; raise notice '%', t;", declare="t int"),
         do("declare c cursor for select a from t where a > x order by a; fetch c into x; raise notice '%', x;", declare="x int := 1")],
    # rows
    T + [do("select * into r from t where a = 1; raise notice '% % %', r.a, r.b, r.c; r.b := 'other'; raise notice '%', r.b; select 5 as z into r; raise notice '%', r.z; raise notice '%', r.a;", declare="r record"), do("raise notice '%', r.a;", declare="r record"),
     do("select * into r from t where a = 77; raise notice '% %', r.a, found;", declare="r record"), do("select * into r from t where a = 2; raise notice '% %', r.a, r.c; r.c := 1.239; raise notice '%', r.c;", declare="r t%rowtype"),
     do("raise notice '%', r.a;", declare="r t%rowtype"), do("raise notice '%', r.a; r.a := 'x';", declare="r t"), do("x := 'long enough'; raise notice '%', x;", declare="x t.b%type"), do("null;", declare="x t.z%type"), do("null;", declare="x u.z%type"), do("null;", declare="x u%rowtype"),
     do("select a, b into x, y from t where a = 1; raise notice '% %', x, y; select a into x, y from t where a = 1; raise notice '% %', x, y; select a, b, c into x, y from t where a = 1; raise notice '% %', x, y;", declare="x int; y text")],
    # INTO
    T + [do("select a into x from t order by a; raise notice '% %', x, found;", declare="x int"), do("select a into strict x from t;", declare="x int"), do("select a into strict x from t where a > 9;", declare="x int"), do("select into x a from t where a = 3; raise notice '%', x;", declare="x int"),
     do("insert into t values (5, 'five') returning a into x; raise notice '% %', x, found;", declare="x int"), do("update t set b = b returning a into x;", declare="x int"), do("delete from t where a = 5 returning b into x; raise notice '%', x; delete from t where a = 5 returning b into x; raise notice '% %', x, found;", declare="x text"),
     do("insert into t values (6) into x;", declare="x int"), do("select 1 into y;", declare="x int"), do("select a into x into x from t;", declare="x int"), do("select 1;"), do("values (1);"), do("insert into t values (7) returning a;"), do("select 1 into x; get diagnostics x = row_count; raise notice '%', x;", declare="x int"), ALL],
    # FOUND and ROW_COUNT
    T + [do("get diagnostics n = row_count; raise notice '% %', n, found; %s get diagnostics n = row_count; raise notice '%% %%', n, found;".replace("notice '% %', n, found; %s", "notice '%% %%', n, found; %s") % s, declare="n int; r record")
         for s in ("update t set b = b;", "update t set b = b where a > 9;", "perform 1 from t;", "perform 1 from t where false;", "insert into t values (9);", "delete from t where a = 9;", "for r in select * from t loop null; end loop;", "for r in select * from t where false loop null; end loop;", "execute 'update t set b = b';", "execute 'select 1 from t';", "for i in 1..0 loop null; end loop;", "for i in 1..2 loop null; end loop;", "select a into n from t;", "create table u (a int);", "perform 1; for i in 1..0 loop exit; end loop;")],
    # loops
    [do("for i in %s loop raise notice '%%', i; end loop; raise notice '%%', found;" % x) for x in ("1..3", "3..1", "reverse 3..1", "reverse 1..3", "1..10 by 3", "reverse 10..1 by 4", "1..null", "null..1", "1..3 by 0", "1..3 by -1", "1..3 by null", "2147483645..2147483647", "'1'..'2'", "1.4..3.6", "-1..1", "1 + 1..2 * 2")],
    [do("loop i := i + 1; exit when i = 3; continue when i = 1; raise notice '%', i; end loop; while i < 5 loop i := i + 1; if i = 4 then continue; end if; raise notice '%', i; end loop;", declare="i int := 0"), do("<<o>> for i in 1..3 loop for j in 1..3 loop continue o when j = 2; exit o when i = 3; raise notice '% %', i, j; end loop; end loop o;"),
     do("<<b>> begin raise notice 'in'; exit b; raise notice 'never'; end; raise notice 'out';"), do("exit;"), do("continue;"), do("loop exit nowhere; end loop;"), do("<<b>> begin loop continue b; end loop; end;"), do("<<a>> loop exit; end loop b;"), do("loop exit; end loop b;"), do("for i in 1..2 loop i := i + 5; raise notice '%', i; end loop;"),
     do("foreach x in array array[1, null, 3] loop raise notice '%', x; end loop; raise notice '%', found;", declare="x int"), do("foreach x in array '{}'::int[] loop raise notice '%', x; end loop; raise notice '%', found;", declare="x int"), do("foreach x in array null::int[] loop null; end loop;", declare="x int"), do("foreach x in array 5 loop null; end loop;", declare="x int"),
     do("foreach x slice 1 in array array[[1, 2], [3, 4]] loop raise notice '%', x; end loop;", declare="x int[]"), do("foreach x slice 2 in array array[[1, 2], [3, 4]] loop raise notice '%', x; end loop;", declare="x int[]"), do("foreach x slice 3 in array array[[1, 2], [3, 4]] loop null; end loop;", declare="x int[]"), do("foreach x in array array[[1, 2], [3, 4]] loop raise notice '%', x; end loop;", declare="x int"),
     do("foreach x slice 1 in array array[1, 2] loop null; end loop;", declare="x int"), do("foreach x in array array[1, 2] loop null; end loop;", declare="x int[]")],
    T + [do("for r in select * from t order by a loop raise notice '% %', r.a, r.b; if r.a = 2 then exit; end if; end loop; raise notice '% %', found, r.a;", declare="r record"), do("for x, y in select a, b from t order by a desc loop raise notice '% %', x, y; end loop;", declare="x int; y text"),
     do("for r in select * from t order by a loop delete from t where a = r.a + 1; insert into t values (r.a + 100); end loop;", declare="r record"), ALL, do("for r in select * from t where false loop null; end loop; raise notice '% %', found, r.a;", declare="r record"), do("for x in select a from t order by a loop for y in select a from t where a < x order by a loop raise notice '% %', x, y; end loop; end loop;", declare="x int; y int"),
     do("for r in insert into t values (200), (201) returning a, a + 1 as z loop raise notice '% %', r.a, r.z; end loop;", declare="r record"), do("for r in create table z (a int) loop null; end loop;", declare="r record"), do("for q in select 1 loop null; end loop;"), do("for r in execute 'select a from t where a > $1 order by a' using 100 loop raise notice '%', r.a; end loop;", declare="r record"), do("for r in execute 'select 1; select 2' loop null; end loop;", declare="r record")],
    ["create table big (a int, b text)", do("for i in 1..500 loop insert into big values (i, repeat('x', i)); end loop;"), "select count(*), sum(a), sum(length(b)) from big", do("for r in select * from big order by a loop s := s + length(r.b); if r.a % 100 = 0 then update big set b = 'y' where a = r.a + 1; raise notice '%', s; end if; end loop; raise notice '%', s;", declare="r record; s bigint := 0"), "select count(*), sum(length(b)) from big"],
    # branches
    [do("if %s then raise notice 'a'; elsif %s then raise notice 'b'; elseif false then null; else raise notice 'c'; end if;" % (x, y)) for x in ("true", "false", "null", "1 = 1", "'t'", "1", "'x'") for y in ("true", "null")],
    [do("case %s when 1, 2 then raise notice 'few'; when 3 then raise notice 'three'; %s end case;" % (x, e)) for x in ("1", "2", "3", "4", "null", "'2'") for e in ("", "else raise notice 'many';")] + [do("case when %s then raise notice 'yes'; end case;" % x) for x in ("true", "false", "null")] + [do("case 'a' when 'a' then raise notice 'a'; end case;"), do("case 1.5 when 1.5 then raise notice 'a'; end case;"), do("case end case;")],
    # EXECUTE
    T + [do("execute 'select $1 + $2' into x using 1, 2; raise notice '%', x;", declare="x int"), do("execute 'update t set b = $1 where a = $2' using 'set', 1; get diagnostics x = row_count; raise notice '%', x;", declare="x int"), do("execute format('insert into %I values (%L)', 't', 50);"), do("execute null;"), do("execute '';"), do("execute 'selec';"), do("execute 'select 1' into strict x using 1; raise notice '%', x;", declare="x int"),
         do("execute 'select a from t where false' into strict x;", declare="x int"), do("execute 'select a from t' into strict x;", declare="x int"), do("execute 'create table u (a int); insert into u values (1), (2)';"), "select * from u", do("execute 'commit';"), do("execute 'begin';"), do("execute 'savepoint x';"), do("execute 'select x';", declare="x int := 1"), do("execute 'select $1';"), do("execute 5;"), do("execute 'insert into u values (3)' into x;", declare="x int"),
         do("execute 'do ' || quote_literal('begin raise notice ''in''; end'); raise notice 'out';"), do("execute 'prepare p as select 1'; execute 'execute p' into x; raise notice '%', x;", declare="x int"), "deallocate p", ALL],
    # errors
    T + [do("raise exception 'a';"), do("raise exception 'a %', 1;"), do("raise 'b';"), do("raise exception 'a' using detail = 'd', hint = 'h', errcode = '22012';"), do("raise exception using message = 'm';"), do("raise unique_violation using message = 'm';"), do("raise unique_violation;"), do("raise sqlstate '12345';"), do("raise nothing;"), do("raise exception 'a' using errcode = 'nothing';"), do("raise exception 'a' using hint = null;"),
         do("raise notice 'a %';"), do("raise notice 'a', 1;"), do("raise notice '%%'"), do("raise notice '%% %', 1;"), do("raise notice '%', null;"), do("raise warning 'w'; raise info 'i'; raise log 'l'; raise debug 'd';"), do("raise notice 'a' using detail = 'b', hint = 'c';"), do("raise;"), do("raise exception 'a' using message = 'b';"), do("raise notice using message = 'b';"), do("assert true;"), do("assert false;"), do("assert null, 'told';"), do("assert 1 = 2, 'n' || 'o';"),
         "set client_min_messages = warning", do("raise notice 'n'; raise warning 'w'; raise info 'i';"), "set client_min_messages = error", do("raise notice 'n'; raise warning 'w'; raise info 'i';"), "reset client_min_messages"],
    T + [do("begin %s exception when %s then raise notice '%% %%', sqlstate, sqlerrm; end;" % (s, w)) for s in ("perform 1 / 0;", "insert into t values (1);", "raise exception 'e';", "perform nothing;", "insert into t values ('x');", "null;", "assert false;", "select a into strict x from t;") for w in ("others", "division_by_zero", "unique_violation or raise_exception", "sqlstate '22012'", "data_exception", "assert_failure", "too_many_rows")],
    T + [do("insert into t values (10); begin insert into t values (11); insert into t values (1); exception when unique_violation then insert into t values (12); end; insert into t values (13);"), ALL, do("begin insert into t values (20); raise exception 'x'; exception when others then raise; end;"), do("begin insert into t values (21); raise exception 'x'; exception when others then raise exception 'y'; end;"), ALL,
         do("begin perform 1 / 0; exception when others then get stacked diagnostics a = returned_sqlstate, b = message_text, c = pg_exception_detail, d = pg_exception_hint; raise notice '[%] [%] [%] [%]', a, b, c, d; end;", declare="a text; b text; c text; d text"), do("begin insert into t values (1); exception when others then get stacked diagnostics a = table_name, b = constraint_name, c = schema_name, d = column_name; raise notice '[%] [%] [%] [%]', a, b, c, d; end;", declare="a text; b text; c text; d text"),
         do("get stacked diagnostics a = message_text;", declare="a text"), do("for i in 1..5 loop begin insert into t values (i * 2, 'loop'); exception when unique_violation then raise notice 'had %', i * 2; end; end loop;"), ALL, do("x := 1; begin x := 2; raise exception 'e'; exception when others then raise notice '%', x; end; raise notice '%', x;", declare="x int"), do("raise notice '%', sqlerrm;"),
         do("begin begin raise exception 'a'; exception when others then raise notice '%', sqlerrm; begin raise exception 'b'; exception when others then raise notice '%', sqlerrm; end; raise notice '%', sqlerrm; end; end;"), do("begin perform 1; exception when nothing then null; end;"), do("begin perform 1; exception end;")],
    # in transactions
    T + ["begin", do("insert into t values (30);"), "savepoint s", do("insert into t values (31); perform 1 / 0;"), "select 1", "rollback to s", do("begin insert into t values (32); perform 1 / 0; exception when others then null; end; insert into t values (33);"), "commit", ALL, "begin", do("insert into t values (40);"), "rollback", ALL, "begin read only", do("insert into t values (41);"), "rollback", do("commit;"), do("rollback;"), "begin isolation level repeatable read", do("raise notice '%', (select count(*) from t);"), "@2 insert into t values (42)", do("raise notice '%', (select count(*) from t);"), "commit"],
    T + ["begin", do("insert into t values (60); begin insert into t values (61); perform 1 / 0; exception when others then insert into t values (62); end;"), "@2 insert into t values (61)", "@2 insert into t values (62)", "commit", ALL, "begin", "update t set b = 'mine' where a = 1", "@2 " + do("update t set b = 'yours' where a = 1; raise notice '%', found;"), "commit", ALL],
    # what's made in a block is there at once
    [do("create table v (a int, b text); insert into v values (1, 'x'); for r in select * from v loop raise notice '% %', r.a, r.b; end loop; alter table v add c int default 5; for r in select * from v loop raise notice '% % %', r.a, r.b, r.c; end loop; drop table v;", declare="r record"), do("create table if not exists w (a int); create table if not exists w (a int);"), do("drop table if exists nothing;"),
     do("if to_regclass('w') is not null then raise notice 'there'; end if; if exists (select from pg_class where relname = 'w') then raise notice 'yes'; else raise notice 'no'; end if;"), do("for i in 1..3 loop create table x1 (a int); insert into x1 select g from generate_series(1, i) g; raise notice '%', (select count(*) from x1); drop table x1; end loop;"), do("begin create type e as enum ('a', 'b'); create type e as enum ('a'); exception when duplicate_object then raise notice 'again'; end;"),
     do("create type e as enum ('a', 'b'); raise notice '%', 'b'::e;"), do("x := 'b'; raise notice '%', x; x := 'c';", declare="x e"), "create domain small as int check (value < 10)", do("x := 5; raise notice '%', x; x := x * 3;", declare="x small"), do("null;", declare="x small := 11"), "create domain must as int not null", do("null;", declare="x must"), do("x := null;", declare="x must := 1")],
    # settings and sequences
    ["create sequence q", do("perform nextval('q'); raise notice '% %', currval('q'), lastval(); perform setval('q', 10); raise notice '%', nextval('q');"), do("perform set_config('app.x', 'one', false); raise notice '%', current_setting('app.x'); begin perform set_config('app.x', 'two', false); perform 1 / 0; exception when others then raise notice '%', current_setting('app.x'); end;"), "show app.x", do("set timezone = 'UTC'; raise notice '%', current_setting('timezone');"),
     do("set local application_name = 'here'; raise notice '%', current_setting('application_name');"), "select current_setting('application_name')", do("raise notice '%', now() = now(); raise notice '%', clock_timestamp() >= now();")],
    # arrays
    [do("x[%s] := %s; raise notice '%%', x;" % (i, v), declare="x int[] := %s" % s) for i in ("1", "2", "5", "0", "null", "'2'") for v in ("7", "'8'", "null", "1.5") for s in ("null", "'{1,2,3}'")] + [do("x[1][1] := 1;", declare="x int[]"), do("x[1] := 1;", declare="x int"), do("r.a[2] := 5; raise notice '%', r.a;", declare="r record"), do("select array[1, 2] as a into r; r.a[2] := 5; raise notice '%', r.a;", declare="r record")],
    # extensions
    ["create extension if not exists plpgsql", "create extension plpgsql", "create extension if not exists \"plpgsql\" with schema pg_catalog", "create extension if not exists plpgsql schema pg_catalog", "select extname, extversion from pg_extension", "select lanname, lanpltrusted from pg_language order by 1", "select name, installed_version from pg_available_extensions where name = 'plpgsql'"],
]

NUMBERS = ["1", "0", "-2", "i", "j", "i + j", "i * 2 - j", "length(s)", "coalesce(k, 3)", "k", "(select max(a) from t)", "(select count(*) from t where a > i)", "abs(j)", "n::int", "(case when i > j then 1 else k end)", "a[1]", "a[i]"]
TEXTS = ["s", "s || i", "'x'", "null", "upper(s)", "(select b from t where a = i)", "n::text", "left(s, 3)", "'q' || j", "i::text", "array_to_string(a, '-')"]
TESTS = ["i > j", "k is null", "i % 2 = 0", "s like 'x%'", "found", "not found", "n > 5", "exists (select from t where a = i)", "true", "null", "j between 0 and 3", "s = 'x' or i = 1", "i in (1, 2, k)"]
CONDITIONS = ["others", "division_by_zero", "unique_violation", "raise_exception or not_null_violation", "sqlstate '23505'", "data_exception", "no_data_found or too_many_rows"]


class Block:
    """A random block. `budget` keeps it short, and every loop ends."""

    def __init__(self, r):
        self.r = r
        self.budget = r.randint(3, 25)
        self.loops = 0
        self.names = 0

    def number(self):
        x = self.r.choice(NUMBERS)
        return x if self.r.random() < 0.85 else "(%s) %s (%s)" % (x, self.r.choice("+-*/%"), self.r.choice(NUMBERS))

    def told(self):
        return self.r.choice(["raise notice 'i=% j=% k=% s=% found=%', i, j, k, s, found;", "raise notice 'n=% a=%', n, a;", "raise notice '%%', %s;" % self.number(), "raise notice '%%', %s;" % self.r.choice(TEXTS)])

    def body(self, deep):
        out = []
        for _ in range(self.r.randint(1, 4)):
            if self.budget <= 0:
                break
            self.budget -= 1
            out.append(self.one(deep))
        return " ".join(out or ["null;"])

    def one(self, deep):
        r = self.r
        simple = [
            lambda: "i := %s;" % self.number(), lambda: "j := %s;" % self.number(), lambda: "k := %s;" % self.number(), lambda: "s := %s;" % r.choice(TEXTS), lambda: "n := %s;" % self.number(), lambda: "a[%s] := %s;" % (r.choice("123i"), self.number()),
            self.told, self.told, self.told,
            lambda: "insert into t values (%s, %s);" % (self.number(), r.choice(TEXTS)), lambda: "update t set b = %s where a %s %s;" % (r.choice(TEXTS), r.choice(["=", ">", "<"]), self.number()), lambda: "delete from t where a = %s;" % self.number(),
            lambda: "select a, b into %sk, s from t where a %s %s order by a;" % (r.choice(["", "", "strict "]), r.choice(["=", ">"]), self.number()), lambda: "select * into r from t where a = %s; raise notice '%% %%', r.a, r.b;" % self.number(),
            lambda: "insert into t values (%s, %s) returning a into k;" % (self.number(), r.choice(TEXTS)), lambda: "get diagnostics k = row_count;", lambda: "perform %s;" % self.number(), lambda: "perform a from t where a = %s;" % self.number(),
            lambda: "execute 'select $1 + $2' into k using %s, %s;" % (self.number(), self.number()), lambda: "execute 'update t set b = $1 where a = $2' using %s, %s;" % (r.choice(TEXTS), self.number()), lambda: "execute 'delete from t where a = ' || %s;" % self.number(),
            lambda: "raise exception '%%', %s%s;" % (r.choice(TEXTS), r.choice(["", "", " using errcode = '23505'", " using errcode = 'division_by_zero', hint = s"])), lambda: "assert %s, %s;" % (r.choice(TESTS), r.choice(TEXTS)),
        ]
        nested = [
            lambda: "if %s then %s %s end if;" % (r.choice(TESTS), self.body(deep + 1), r.choice(["", "else %s" % self.body(deep + 1), "elsif %s then %s" % (r.choice(TESTS), self.body(deep + 1))])),
            lambda: "case %s when %s then %s when %s, %s then %s %s end case;" % (self.number(), self.number(), self.body(deep + 1), self.number(), self.number(), self.body(deep + 1), r.choice(["", "else %s" % self.body(deep + 1), "else null;"])),
            lambda: self.loop(deep), lambda: self.loop(deep), lambda: self.loop(deep),
            lambda: "begin %s exception when %s then %s end;" % (self.body(deep + 1), r.choice(CONDITIONS), self.body(deep + 1) + r.choice(["", " raise notice '% %', sqlstate, sqlerrm;", " raise;"])),
            lambda: "begin %s exception when others then raise notice '%% %%', sqlstate, sqlerrm; end;" % self.body(deep + 1),
            lambda: "declare i int := %s; begin %s end;" % (self.number(), self.body(deep + 1)),
        ]
        return r.choice(nested)() if deep < 4 and r.random() < 0.35 else r.choice(simple)()

    def loop(self, deep):
        r = self.r
        self.names += 1
        label, me = "l%d" % self.names, "x%d" % self.names
        body = self.body(deep + 1)
        jump = r.choice(["", "", "exit when %s; " % r.choice(TESTS), "continue when %s; " % r.choice(TESTS), "exit %s when %s; " % (label, r.choice(TESTS)), "if %s then return; end if; " % r.choice(TESTS)])
        head = r.choice(["for %s in 1..3" % me, "for %s in reverse 6..1 by 2" % me, "for r in select * from t order by a limit 4", "for k, s in select a, b from t where a > 1 order by a limit 3", "for r in execute 'select a, b from t where a < $1 order by a limit 4' using %s" % self.number(), "foreach k in array array[2, null, 5]"])
        return "<<%s>> %s loop %s%s end loop;" % (label, head, jump, body)


def block(r):
    b = Block(r)
    text = b.body(0)
    return "do $$ declare i int := %d; j int := %d; k int; s text := %s; n numeric(8, 2) := 1.25; a int[] := '{3,1}'; r record; begin %s %s end $$" % (r.randint(0, 4), r.randint(0, 4), r.choice(["'x'", "null", "'abc'"]), text, "raise notice 'end % % % % % %', i, j, k, s, n, a;")


def script(r):
    out = ["create table t (a int primary key, b text)", "insert into t values (1, 'one'), (2, 'two'), (3, null), (4, 'four')"]
    inside = False
    for _ in range(r.randint(3, 10)):
        x = r.random()
        if x < 0.1:
            out.append("begin" if not inside else r.choice(["commit", "rollback", "savepoint s", "rollback to s"]))
            inside = True if out[-1] == "begin" else False if out[-1] in ("commit", "rollback") else inside
        else:
            out.append(block(r))
            if r.random() < 0.6:
                out.append("select * from t order by a")
    return out
