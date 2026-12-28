"""Scripts about enums, for scripts/sql_diff.py."""

MOOD = "create type mood as enum ('sad', 'ok', 'happy')"
COLOR = "create type color as enum ('red', 'green', 'blue', 'light blue', 'Red')"
KINDS_OF = ("select typname, typnamespace::regnamespace, typowner::regrole is not null, typlen, typbyval, typtype, typcategory, typispreferred, typisdefined, typdelim, typrelid, typsubscript, typelem::regtype, "
            "typarray::regtype, typinput, typoutput, typreceive, typsend, typmodin, typmodout, typanalyze, typalign, typstorage, typnotnull, typbasetype, typtypmod, typndims, typcollation, typdefaultbin, typdefault, typacl "
            "from pg_type where oid >= 16384 and typtype = 'e' or typelem >= 16384 and typname not in ('_t', '_u', '_w') order by typname")

CHOSEN = [
    # making them
    [MOOD, MOOD, "create type e as enum ()", "create type d as enum ('a', 'b', 'a')", "create type l as enum ('%s')" % ("x" * 63), "create type l2 as enum ('%s')" % ("x" * 64), "create type l3 as enum ('%s')" % ("ä" * 32), "create type b as enum ('')", "select ''::b = ''",
     "create type nope.x as enum ('a')", "create type a.b.c.d as enum ('a')", "create type \"Big One\" as enum ('a')", "select 'a'::\"Big One\", pg_typeof('a'::\"Big One\")", "select 'a'::big", "create schema s", "create type s.mood as enum ('other')", "select 'other'::s.mood, 'ok'::mood, 'ok'::public.mood",
     "select 'ok'::s.mood", "select pg_typeof('other'::s.mood), pg_typeof('ok'::public.mood), pg_typeof(null::s.mood[])", "create type t as enum ('a')", "create table t (a int)", "create sequence t", "create type u as enum ('a', 'b', )", "create type u as enum (a)", "create type u as enum ('a' 'b')",
     "create table w (a int)", "create type w as enum ('a')", "create sequence q", "create type q as enum ('q')", "alter table w rename to t", "create table s.t (a int)", "alter table s.t set schema public", "drop table w, s.t", "create type w as enum ('a')", "create table if not exists w (a int)"],
    [MOOD, "select 'ok'::mood", "select 'nope'::mood", "select 'Ok'::mood", "select ' ok'::mood", "select null::mood", "select mood 'sad'", "select cast('sad' as mood)", "select 'sad'::mood[]", "select '{sad,happy,null}'::mood[]", "select '{sad,nope}'::mood[]", "select 'sad'::nope", "select 'sad'::nope.mood", "select 'sad'::mood(3)", "select 'sad'::_mood", "select '{sad}'::_mood",
     "select array['sad', 'ok']::mood[], array['sad'::mood, 'ok']", "select '{{sad,ok},{happy,null}}'::mood[]", "select ('{sad,ok,happy}'::mood[])[2], ('{sad,ok,happy}'::mood[])[2:3]", "select x from unnest('{sad,ok}'::mood[]) x", "select 'ok'::mood::text || '!', 'ok'::mood::varchar(1), 'ok'::mood::char(4)", "select 'ok'::text::mood", "select 'ok'::varchar::mood", "select 'ok'::char(5)::mood", "select 'ok'::name::mood",
     "select 'ok'::mood::int", "select 1::mood", "select true::mood", "select 'ok'::mood::bytea", "select 'ok' || 'ok'::mood", "select 'ok'::mood || 'ok'::mood", "select 'ok'::mood || 'ok'::text", "select '{sad}'::mood[] || 'ok'::mood, '{sad}'::mood[] || '{ok}'::mood[]", "select '{sad}'::mood[]::text[], array['sad'::text]::mood[]", "select array['no'::text]::mood[]"],
    # comparing
    [MOOD, COLOR, "select 'sad'::mood < 'ok', 'happy'::mood > 'ok'::mood, 'ok'::mood = 'ok', 'ok'::mood <> 'ok', 'ok'::mood <= 'sad', 'ok'::mood >= null", "select 'ok'::mood = 'nope'", "select 'ok'::mood = 'ok'::text", "select 'ok'::mood = 'red'::color", "select 'ok'::mood = 1", "select 'ok'::mood is distinct from 'sad', 'ok'::mood is not distinct from null", "select 'ok'::mood in ('ok', 'sad')", "select 'ok'::mood in ('ok', 'nope')",
     "select 'ok'::mood = any('{sad,ok}')", "select 'ok'::mood = any('{sad,ok}'::text[])", "select 'ok'::mood < all('{happy}'::mood[])", "select 'ok'::mood between 'sad' and 'happy'", "select 'ok'::mood like 'o%'", "select 'ok'::mood::text like 'o%'", "select greatest('ok'::mood, 'sad', 'happy'), least('ok'::mood, null, 'sad'), nullif('ok'::mood, 'ok'), coalesce(null, 'ok'::mood)",
     "select greatest('ok'::mood, 'red'::color)", "select case when true then 'ok'::mood else 'sad' end", "select case when true then 'ok'::mood else 'red'::color end", "select case 'ok'::mood when 'sad' then 1 when 'ok' then 2 end", "select ('ok'::mood, 1) < ('ok', 2)", "select 'sad'::mood collate \"C\"", "select -'sad'::mood", "select 'sad'::mood + 1", "select '{sad}'::mood[] = '{sad}', '{sad}'::mood[] < '{ok}', '{sad,ok}'::mood[] @> '{ok}', '{sad,ok}'::mood[] && '{happy}'",
     "select '{sad}'::mood[] = '{red}'::color[]"],
    # functions
    [MOOD, "select enum_first(null::mood), enum_last('sad'::mood), enum_range(null::mood)", "select enum_range('ok'::mood, 'happy'), enum_range(null, 'ok'::mood), enum_range('ok'::mood, null), enum_range('happy'::mood, 'sad')", "select enum_range('ok'::mood)", "select enum_first(null)", "select enum_first('ok'::text)", "select enum_range(null::mood, null)", "create type e as enum ()", "select enum_first(null::e)", "select enum_range(null::e)", "select enum_last(null::e)",
     "select unnest(enum_range(null::mood))", "select upper('ok'::mood)", "select length('ok'::mood)", "select concat('ok'::mood, 1), format('%s %L %I', 'ok'::mood, 'ok'::mood, 'sad'::mood), quote_literal('ok'::mood), quote_nullable('ok'::mood)", "select to_json('ok'::mood), to_jsonb('{sad,ok}'::mood[]), json_build_object('ok'::mood, 'sad'::mood), jsonb_build_array('ok'::mood)", "select row_to_json(x) from (select 'ok'::mood m) x",
     "select array_position('{sad,ok}'::mood[], 'ok'), array_append('{sad}'::mood[], 'ok'), array_remove('{sad,ok}'::mood[], 'ok'), array_length('{sad,ok}'::mood[], 1), array_to_string('{sad,null}'::mood[], ',', '?')", "select array_sort('{ok,happy,sad}'::mood[])", "select md5('ok'::mood::text)", "select pg_typeof('ok'::mood), pg_typeof('{ok}'::mood[])", "select string_agg('ok'::mood, ',')", "select string_agg('ok'::mood::text, ',')", "select replace('ok'::mood::text, 'o', 'a')", "select sum('ok'::mood)", "select 'ok'::mood::text::json"],
    # in tables
    [MOOD, "create table t (id int primary key, m mood, d mood not null default 'ok', all_of mood[] default '{sad}', check (m <> 'sad'))", "insert into t values (1, 'ok'), (2, 'happy', 'sad', null), (3, null, 'happy', '{ok,happy}')", "select * from t order by id", "insert into t values (4, 'sad')", "insert into t values (4, 'nope')", "insert into t values (4, 'ok'::text)", "insert into t values (4, 'ok'::text::mood) returning m, d", "insert into t values (5, null, null)",
     "insert into t (id, m) select 10 + id, m from t", "insert into t (id, m) select 20, 'ok'", "insert into t (id, m) select 21, x from (values ('ok')) v(x)", "insert into t (id, m) values (22, 'happy'), (23, 'ok')", "select id, m from t order by m desc nulls last, id", "select id from t where m = 'ok' order by id", "select id from t where m > 'ok' order by id", "select id from t where m in ('happy', 'ok') and d = 'ok' order by id",
     "select m, count(*), min(d), max(d) from t group by m order by m", "select distinct m from t order by m", "select max(m), min(m), count(distinct m), array_agg(m order by m, id) from t", "select a.id, b.id from t a join t b on a.m = b.d where a.id < 4 and b.id < 4 order by 1, 2", "update t set m = 'happy' where m = 'ok' returning id, old.m, new.m", "update t set m = d", "update t set m = 'sad' where id = 1", "update t set d = m::text where id = 1", "update t set m = null, d = 'sad' where id = 1 returning *",
     "delete from t where d = 'sad' returning id, d", "select m from t union select d from t order by 1", "select m from t where id = 3 union all select 'ok'", "select m from t union select 'x'::text", "select m::text from t union select 'x' order by 1", "select (select m from t where id = 3), exists (select 1 from t where m = 'happy')", "select id from t where all_of @> '{sad}' order by id", "select id, unnest(all_of) from t where id = 3", "with x as (select 'ok'::mood y) select id from t, x where d = y order by id"],
    # indexes
    [MOOD, "create table t (id int primary key, m mood, u mood unique)", "insert into t select i, case i % 4 when 0 then 'sad' when 1 then 'ok' when 2 then 'happy' end::mood from generate_series(1, 40) i", "create index on t (m)", "create index on t (m desc, id)", "create index on t ((m::text))", "create index p on t (id) where m = 'ok'", "create index on t ((m = 'ok'))", "create index on t (m enum_ops)", "create index on t (m text_ops)", "create index on t (m collate \"C\")",
     "select id from t where m = 'sad' order by id", "select id from t where m > 'sad' order by m, id limit 12", "select m, id from t order by m desc nulls last, id limit 5", "select id from t where m = 'ok' and id < 10 order by id", "select max(m), min(m) from t", "update t set m = 'happy' where m = 'sad'", "select count(*) from t where m = 'happy'", "select count(*) from t where m is null", "insert into t values (100, null, 'ok')", "insert into t values (101, null, 'ok')", "insert into t values (101, null, 'ok') on conflict (u) do nothing",
     "insert into t values (101, 'sad', 'ok') on conflict (u) do update set m = excluded.m returning *", "create unique index on t (m)", "select pg_get_indexdef(indexrelid) from pg_index where indrelid = 't'::regclass order by 1", "delete from t where m = 'happy'", "select count(*) from t"],
    # keys
    [COLOR, "create table p (c color primary key, n int)", "insert into p values ('red', 1), ('blue', 2), ('light blue', 3)", "create table r (id int, c color references p on update cascade on delete set null)", "insert into r values (1, 'red'), (2, 'green')", "insert into r values (1, 'red'), (2, 'blue'), (3, null)", "delete from p where c = 'red'", "update p set c = 'green' where c = 'blue'", "select * from r order by id", "insert into p values ('light blue', 0)", "create table z (c text references p)", "create table z (id int, c color, primary key (id, c))",
     "insert into z values (1, 'red'), (1, 'blue')", "insert into z values (1, 'blue')", "select * from z where (id, c) > (1, 'red')", "select * from p join z using (c)", "select * from p left join r using (c) order by c"],
    # what tables say of them
    [COLOR, "create table t (a color not null default 'light blue', b color[] default array['red'::color], c text default 'red'::color::text, d color generated always as (case when a = 'red' then 'green' else a end) stored, constraint k check (a <> 'Red' and a in ('red', 'light blue')), check (b is null or 'red' = any(b)))",
     "select pg_get_expr(adbin, adrelid) from pg_attrdef where adrelid = 't'::regclass order by adnum", "select conname, pg_get_constraintdef(oid) from pg_constraint where conrelid = 't'::regclass and contype = 'c' order by 1", "insert into t default values returning *", "insert into t (a) values ('Red')", "insert into t (a, b) values ('red', '{green}')", "create index i on t (a) where a > 'red' and a = any('{red,blue}')", "select pg_get_indexdef('i'::regclass)",
     "select attname, attlen, attbyval, attalign, attstorage, format_type(atttypid, atttypmod), attcollation, atthasdef from pg_attribute where attrelid = 't'::regclass and attnum > 0 order by attnum", "set search_path = pg_catalog", "select pg_get_expr(adbin, adrelid) from pg_attrdef where adrelid = 'public.t'::regclass order by adnum", "select pg_get_constraintdef(oid) from pg_constraint where conrelid = 'public.t'::regclass and contype = 'c' order by 1", "select 'public.color'::regtype, format_type('public.color'::regtype, null)", "insert into public.t values ('nope')", "select 'red'::color"],
    # the system tables
    [MOOD, "create schema s", "create type s.zz as enum ('p')", KINDS_OF, "select enumtypid::regtype, enumsortorder, enumlabel from pg_enum order by 1::text, 2", "select t.typname, e.enumlabel from pg_type t join pg_enum e on t.oid = e.enumtypid where t.typname = 'mood' order by enumsortorder", "select enumlabel from pg_enum where enumtypid = 'mood'::regtype order by enumsortorder", "select count(*) from pg_enum where enumtypid = 0", "select 'mood'::regtype, 'mood[]'::regtype, '_mood'::regtype, 's.zz'::regtype, to_regtype('nope'), to_regtype('s.nope')", "select 'nope'::regtype", "select 'nope.x'::regtype",
     "select pg_type_is_visible('mood'::regtype), pg_type_is_visible('s.zz'::regtype), format_type('mood'::regtype, null), format_type('mood[]'::regtype, -1), format_type(99999999, null)", "comment on type mood is 'how it is'", "comment on type nope is 'x'", "select obj_description('mood'::regtype, 'pg_type')", "select description from pg_description where objoid = 'mood'::regtype", "comment on type mood is null", "select obj_description('mood'::regtype, 'pg_type')",
     "create table t (a mood, b mood[])", "select classid::regclass, objsubid, refclassid::regclass, refobjid::regtype, deptype from pg_depend where refclassid = 'pg_type'::regclass and refobjid >= 16384 and deptype = 'n' and classid = 'pg_class'::regclass order by 2"],
    # dropping
    [MOOD, "create table t (a mood check (a <> 'ok') default 'sad', b mood[], c text default 'sad'::mood::text)", "create index on t (a) where a = 'sad'", "drop type mood", "drop type t", "drop type _mood", "drop type int4", "drop type nope", "drop type if exists nope", "drop type if exists nope.x, mood", "drop type nope.x", "drop type mood, mood", "alter table t drop column a, drop column b", "drop type mood", "alter table t alter c drop default", "drop type mood", "select 'ok'::mood", "select typname from pg_type where oid >= 16384 and typtype = 'e'", MOOD, "drop type mood restrict",
     "create schema s", "create type s.a as enum ('x')", "create table s.t (x s.a)", "drop schema s", "drop schema s cascade", "select count(*) from pg_enum", "create type a as enum ('1')", "create type b as enum ('2')", "drop type a, b", "drop type a"],
    [MOOD, "create table t (id int, m mood)", "create table u (id int check (id::text <> 'ok'::mood::text))", "drop type mood", "drop table u", "drop type mood", "drop table t", "drop type mood", "create table t (m mood)"],
    # what transactions do
    ["begin", MOOD, "create table t (m mood)", "insert into t values ('ok')", "@2 select 'ok'::mood", "select * from t", "savepoint a", "drop table t", "drop type mood", "select 'ok'::mood", "rollback to a", "select m from t where m = 'ok'", "commit", "@2 select * from t", "begin", "drop table t", "drop type mood", "rollback", "select 'ok'::mood, * from t"],
    [MOOD, "create table t (m mood)", "begin", "insert into t values ('ok')", "@2 drop type mood", "@2 begin", "@2 create table u (m mood)", "drop table t", "commit", "drop type mood", "@2 commit", "drop type mood"],
    [MOOD, "begin", "drop type mood", "@2 select 'ok'::mood", "@2 create table t (m mood)", "commit", "@2 select 'ok'::mood"],
    # another one of the same name
    [MOOD, "create table t (m mood)", "insert into t values ('ok')", "select 'ok'::mood < 'sad'", "drop table t", "drop type mood", "create type mood as enum ('ok', 'sad')", "select 'ok'::mood < 'sad'", "create table t (m mood)", "insert into t values ('ok'), ('sad'), ('happy')", "insert into t values ('ok'), ('sad')", "select * from t order by m"],
    # schemas with another name
    [MOOD, "create schema s", "create type s.k as enum ('a', 'b')", "create table t (x s.k default 'a', check (x < 'b'))", "alter schema s rename to z", "select 'a'::s.k", "select 'a'::z.k", "insert into t values (default) returning x, pg_typeof(x)", "insert into t values ('b')", "insert into t values ('c')", "select pg_get_expr(adbin, adrelid) from pg_attrdef where adrelid = 't'::regclass"],
    # changing tables that have them
    [MOOD, "create table t (id int primary key, m text)", "insert into t values (1, 'ok'), (2, 'sad')", "alter table t add n mood", "alter table t add o mood not null default 'happy'", "select * from t order by id", "alter table t alter n set default 'ok'", "insert into t (id) values (3) returning *", "alter table t alter n set default 'nope'", "alter table t add check (o > 'ok')", "insert into t (id, o) values (4, 'ok')", "alter table t rename n to nn", "alter table t drop column o", "select * from t order by id", "alter table t alter nn set not null", "update t set nn = m::mood", "alter table t alter nn set not null",
     "alter table t alter m type mood using m::mood", "alter table t alter m type mood"],
    [MOOD, "copy (select 'ok'::mood, '{sad}'::mood[]) to stdout"],
]


LABELS = ["a", "b", "c", "dd", "E", "f g", "h'h", "zz", "Aa", "10", "9", "ä"]


def lit(s):
    return "'" + s.replace("'", "''") + "'"


def script(r):
    """Two enums and a table with both, and all sorts of statements about it."""
    kinds = {"k": r.sample(LABELS, r.randint(1, 7)), "l": r.sample(LABELS, r.randint(1, 4))}
    out = ["create type %s as enum (%s)" % (k, ", ".join(map(lit, v))) for k, v in kinds.items()]
    out.append("create table t (id int primary key, x k%s, y l%s, z k[]%s)" % (
        r.choice(["", " default %s" % lit(kinds["k"][-1]), " not null default %s" % lit(kinds["k"][0])]), r.choice(["", " unique", " check (y is null or y::text <> 'zz')"]), r.choice(["", " default '{}'"])))

    def label(of="k", wrong=0.03):
        return lit(r.choice(LABELS if r.random() < wrong else kinds[of]))

    def value(of="k"):
        return r.choice([label(of), label(of), label(of), "null", "%s::%s" % (label(of), of), "%s::text::%s" % (label(of), of)])

    def array():
        return r.choice(["null", "array[%s]::k[]" % ", ".join(value() for _ in range(r.randint(0, 4))), "enum_range(null::k)", "enum_range(%s::k, %s)" % (label(), value()), "array(select x from t order by id limit 3)"])

    def cond(depth=1):
        op = r.choice(["=", "<", ">", "<=", ">=", "<>", "is distinct from"])
        if depth and r.random() < 0.3:
            return "(%s %s %s)" % (cond(0), r.choice(["and", "or"]), cond(0))
        return r.choice(["x %s %s" % (op, value()), "y %s %s" % (op, value("l")), "x is null", "x in (%s, %s)" % (label(), value()), "x between %s and %s" % (label(), label()), "x = any(z)", "x %s all(%s)" % (r.choice(["=", "<", ">"]), array()),
                         "z @> array[%s]::k[]" % label(), "x::text = y::text", "x::text %s %s" % (op, label()), "x %s (select %s(x) from t)" % (op, r.choice(["min", "max"])), "id %s %d" % (r.choice(["<", ">"]), r.randint(0, 20)), "array_length(z, 1) > 1", "x = z[1]"])

    def one():
        return r.choice(["x", "y", "z", "x::text", "z[1]", "greatest(x, %s)" % label(), "least(x, z[1])", "coalesce(x, %s)" % label(), "nullif(x, %s)" % label(), "enum_range(x, null)", "enum_first(x)", "x < %s" % label(), "case when %s then x else %s end" % (cond(0), label()),
                         "z || x", "array_position(z, x)", "to_jsonb(z)", "pg_typeof(z)", "array_sort(z)", "case x when %s then 1 else 0 end" % label(), "y || '-'", "y::text || '-'"])

    at = 0
    for _ in range(r.randint(10, 24)):
        roll = r.random()
        if roll < 0.35:
            rows = []
            for _ in range(r.randint(1, 5)):
                at += 1
                rows.append("(%d, %s, %s, %s)" % (at, value(), value("l"), array()))
            out.append("insert into t values %s%s" % (", ".join(rows), r.choice(["", "", " returning id, x, y, z", " on conflict do nothing"])))
        elif roll < 0.45:
            out.append("update t set %s where %s" % (r.choice(["x = %s" % value(), "x = %s, z = %s" % (value(), array()), "z = z || x", "x = z[1]"]), cond()))
        elif roll < 0.5:
            out.append("delete from t where %s and id %% 3 = 0" % cond())
        elif roll < 0.57:
            out.append(r.choice(["create index on t (x)", "create index on t (x desc nulls last, id)", "create index on t (z)", "create index on t (y, x) where x > %s" % label(), "create index on t ((x = %s))" % label(), "create index on t (greatest(x, z[1]))", "drop index if exists t_x_idx"]))
        elif roll < 0.62:
            out.append(r.choice(["begin", "rollback", "commit", "alter table t add check (%s)" % cond(0), "alter table t alter x set default %s" % label(), "alter table t alter x drop default", "drop type k", "drop type l"]))
        else:
            order = r.choice(["id", "x, id", "x desc, id", "y nulls first, id", "z, id", "x::text, id", "greatest(x, %s), id" % label()])
            out.append(r.choice([
                "select id, %s, %s from t where %s order by %s" % (one(), one(), cond(), order),
                "select id, %s from t order by %s limit %d" % (one(), order, r.randint(1, 6)),
                "select x, count(*), min(y), max(z) from t where %s group by x order by x" % cond(),
                "select distinct x, y from t order by x, y",
                "select a.id, b.id from t a join t b on a.x = b.x%s order by 1, 2" % r.choice(["", " and a.id < b.id", " and a.y = b.y"]),
                "select x from t where %s union%s select unnest(z) from t order by 1" % (cond(), r.choice(["", " all"])),
                "select max(x), min(x), count(x), count(distinct x), array_agg(x order by id) from t where %s" % cond(),
                "select id, u from t, unnest(z) u where %s order by 1, 2" % cond(),
                "select pg_get_constraintdef(oid) from pg_constraint where conrelid = 't'::regclass and contype = 'c' order by 1",
            ]))
    return out
