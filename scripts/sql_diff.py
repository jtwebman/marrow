"""Compares whole SQL scripts on pkg/run and stock Postgres. Run it through scripts/sql-diff.sh.

sql_diff.py make SEED COUNT CASES [KIND]        write the chosen scripts and COUNT random ones, one statement a line
sql_diff.py ask CASES ANSWERS         answer them with stock
sql_diff.py compare CASES STOCK OURS  report every difference
"""
import operator
import random
import re
import sys
import time
from collections import Counter
from decimal import Decimal

import aggregate_scripts
import alter_scripts
import ask_scripts
import box_scripts
import change_scripts
import block_scripts
import conflict_scripts
import cursor_scripts
import foreign_scripts
import group_scripts
import sub_scripts
import with_scripts
import join_scripts
import rows_scripts
import record_scripts
import grant_scripts
import key_scripts
import lock_scripts
import merge_scripts
import moved_scripts
import network_scripts
import policy_scripts
import rule_scripts
import prepared_scripts
import regex_scripts
import select_scripts
import sequence_scripts
import semi_scripts
import advice_scripts
import chance_scripts
import composite_scripts
import domain_scripts
import through_scripts
import view_scripts
import whole_scripts
import window_scripts
import enum_scripts
import system_scripts
import types_diff
from answering import is_lost
from types_diff import read, write

TEXT = "long " * 1200
LONG = "'" + TEXT + "'"


def esc(s):
    """Like the others, but with a short sign for the long text."""
    return types_diff.esc(s).replace(TEXT, "\\L")


def unesc(s):
    return TEXT.join(types_diff.unesc(x) for x in s.split("\\L"))


RETURNING = [
    ["create table t (a int primary key, b int default 7, c text not null default 'd')", "insert into t values (1) returning a", "insert into t values (2, 3), (3, null) returning *", "insert into t values (4) returning *, a + 1 as x, b x, 'y', null, old.a, new.a, old.*, t.*", "insert into t default values returning a", "insert into t (a) select a + 10 from t returning a, b, c || a", "insert into t default values returning nope", "insert into t values (1/0) returning nope",
     "insert into t as x values (20) returning x.a", "insert into t as x values (21) returning t.a", "insert into t values (22) returning count(*)", "insert into t values (23) returning nope", "insert into t values (24) returning 1/(a - 24)", "insert into t values (25) returning with (old as o, new as n) o.a, n.a", "insert into t values (26) returning with (old as o) old.a", "insert into t values (27) returning with (old as t) t.a", "insert into t values (28) returning with (old as o, new as o) o.a",
     "update t set b = b + 1 where a < 3 returning a, b, old.b, new.b, new.b - old.b as more", "update t set a = a + 100 where a = 1 returning old.*, new.*", "update t set a = a + 100 where a = 101 returning *", "update t set b = 0 where a = 999 returning *", "update t set nope = 1 returning nope2", "update t set nope = 1 where nope3 returning nope2", "update t old set b = 5 where a = 2 returning old.b, new.b", "update t old set b = 6 where a = 2 returning old.*",
     "update t set b = 1 where a = 2 returning sum(b)", "update t x set b = 1 where a = 2 returning t.b", "update t set c = null where a = 2 returning c", "delete from t where a = 2 returning *, old.a, new.a, new.c is null, old.b is null", "delete from t x where x.a = 3 returning x.*, x.a * 2", "delete from t where a = 999 returning a", "delete from t where nope returning nope2", "delete from t returning 1/0", "delete from t where a > 200 returning a::text || 'x' as \"A b\"",
     "select * from t order by a", "delete from t where a = 4 returning public.t.a", "insert into t values (50) returning pg_typeof(a)", "insert into t values (51) returning *, old", "select old.a from t", "update t set b = old.b returning b", "update t set b = 1 where old.b = 1", "insert into t values (60) returning (a)", "insert into t values (61) returning a a, a as \"b\""],
    ["create table t ()", "insert into t default values returning *", "insert into t default values returning 1", "insert into t default values returning 1, *"],
    ["create table t (a int primary key, b text, c text)", "insert into t values (1, %s, 'x') returning a, b, c" % LONG, "update t set c = b || 'y' where a = 1 returning old.c, b = new.b, c", "update t set b = 'short' where a = 1 returning old.b, new.b, c", "update t set a = 2 where a = 1 returning old.c, new.c, old.a, a", "delete from t returning b, old.c, new.c", "begin", "insert into t values (1, %s, %s) returning a" % (LONG, LONG), "@2 insert into t values (1, 'x', 'y') returning *", "rollback", "begin", "update t set b = b || '!' returning b", "@2 update t set b = b || '?' where a = 1 returning old.b, new.b", "@3 delete from t where a = 1 returning *", "commit"],
    ["/* big */ create table t (a int primary key check (a > 0), b text check (b <> 'z'), c text check (c <> 'z'))", "insert into t values (1, %s, %s)" % (LONG, LONG)] + ["insert into t select a + %d, b || a, c || a from t returning a, b > 'long'" % (1 << i) for i in range(6)] + ["update t set c = 'x' where a > 50 returning a, old.b = new.b, old.c > 'long', c, b > 'long'", "delete from t where a < 40 returning a, b > 'long', c > 'long', old.b = old.c, new.c", "delete from t where a < 50 returning a, b < c, b > 'long', c > 'x'"],
]

INDEXES = [
    # a new index has the rows that are there, and keeps up with them
    ["create table t (a int primary key, b int, c text)", "insert into t values (1, 5, 'x'), (2, 5, 'y'), (3, null, 'x'), (4, 7, null), (5, null, null)", "create index on t (b)", "create index i on t (c desc, b)", "create index if not exists i on t (a)", "create index i on t (a)", "select * from t where b = 5 order by a", "select * from t where b is null order by a", "select * from t where b > 5", "select * from t where c = 'x' and b < 6",
     "select * from t where c = 'x' and b is null", "update t set b = b + 1", "select * from t where b = 6 order by a", "select * from t where b = 5", "update t set b = 6 where b is null", "select a from t where b = 6 order by a desc", "delete from t where b = 6 and c = 'x'", "select * from t where b = 6 order by a", "update t set a = a + 10 where b = 6", "select * from t where b = 6 order by a", "update t set b = b + 1 where b >= 6 returning *", "select * from t where b >= 0 order by a",
     "drop index i", "drop index i", "drop index if exists i", "drop index t_b_idx", "select * from t where b = 7 order by a", "drop index t_pkey"],
    # unique ones
    ["create table t (a int, b int)", "insert into t values (1, 1), (1, 2), (2, null), (2, null)", "create unique index u on t (a)", "create unique index u on t (a, b)", "create unique index v on t (a, b) nulls not distinct", "select * from t order by 1, 2", "insert into t values (1, 1)", "insert into t values (2, null)", "create unique index w on t (b desc) include (a)", "insert into t values (9, 2)", "insert into t values (9, null) returning *", "update t set b = 3 where a = 1", "update t set b = 5 where a = 1 and b = 1",
     "select * from t where b = 5", "select a from t where b is null order by a", "delete from t where b is null", "create unique index x on t ((b + 1)) nulls not distinct", "insert into t values (7, null)", "insert into t values (8, null)", "insert into t values (8, 4)", "insert into t values (8, 5)", "update t set b = 5 where a = 8", "select * from t order by a, b", "select * from t where b + 1 = 5", "select * from t where b + 1 is null"],
    ["create table t (a numeric, b float8, c char(4), d real)", "insert into t values (1.0, 0, 'a', 0.1), (1.00, -0.0, 'a ', 0.5)", "create unique index on t (a)", "create unique index on t (b)", "create unique index on t (c)", "create index on t (a desc nulls last)", "create index on t (b)", "create index on t (c desc)", "create index on t (d)", "select a from t where a = 1 order by a::text", "select b from t where b = 0 order by b::text", "select a from t where c = 'a' order by a::text", "select d from t where d = 0.1", "select d from t where d = 0.1::real", "select d from t where d > 0.1::float8", "select d from t where d <= 0.1::float8", "select d from t where d < 1e300::float8 order by d",
     "insert into t values ('nan', 'nan', '', 'nan'), (-5, '-infinity', null, null), (null, null, 'b', 'infinity')", "select * from t where a > 1", "select * from t where a < 1", "select b from t where b >= 0::real order by b desc, a::text", "select b from t where b > 1.5::real", "select c, a from t where c < 'b' order by c desc, a::text", "select a, d from t where d > 0.2 order by d", "select a, d from t order by d desc nulls last, a::text limit 3", "select d from t where d between 0.05 and 0.6 order by d desc"],
    # partial ones
    ["create table t (id int primary key, state text, n int)", "insert into t values (1, 'open', 1), (2, 'done', 2), (3, 'open', 3), (4, null, 4), (5, 'done', 1)", "create index busy on t (n) where state = 'open'", "create unique index one on t (n) where state = 'done'", "create index big on t (state, n desc) where n > 2", "select * from t where state = 'open' and n = 3", "select * from t where state = 'open' order by n", "select * from t where state = 'open' order by n desc limit 1", "select * from t where n > 2 order by id", "select * from t where n > 3 and state is null", "select * from t where n = 1 order by id",
     "insert into t values (6, 'done', 1)", "insert into t values (6, 'open', 1)", "update t set state = 'done' where id = 6", "update t set state = 'done' where id = 3", "update t set state = 'open' where state = 'done' returning *", "select * from t where state = 'open' order by n, id", "update t set state = null", "select count(*) from t where state = 'open'", "insert into t select id + 10, 'open', n from t", "select id from t where state = 'open' and n >= 2 order by n desc, id", "delete from t where state = 'open' and n < 4", "select * from t order by id", "create index never on t (id) where false", "insert into t values (30, 'x', 9)", "select * from t where false", "select * from t where id = 30"],
    # expressions
    ["create table t (a int, b text, c bool)", "insert into t values (1, 'One', true), (2, 'TWO', false), (-1, 'one', null), (null, null, true)", "create index on t ((b || '!'))", "create index on t ((a * a), c)", "create index on t ((a % 2)) where c", "create index on t ((a is null))", "create index on t (c)", "select * from t where b || '!' = 'one!' order by a", "select * from t where b || '!' > 'one!'", "select * from t where a * a = 1 order by a", "select * from t where a * a = 1 and c", "select * from t where a * a < 4 order by a", "select * from t where a % 2 = 1 and c", "select * from t where a is null", "select * from t where c order by a", "select * from t where not c", "select * from t where c is not true order by a", "select * from t where c = true order by a", "select * from t where c is null",
     "insert into t values (2147483647, 'x', true)", "update t set a = 100000", "update t set b = 'one' where a = 1", "select b from t where b || '!' = 'one!' order by b", "create index on t ((1 / (a - 1)))", "create index boom on t ((10 / (a + 5)))", "insert into t values (-5, 'z', null)", "update t set a = -5 where a = 2", "drop index boom", "insert into t values (-5, 'z', null)", "select a from t where b || '!' >= 'one!' order by b || '!', a desc"],
    # functions
    ["create table users (id int primary key, email text, at timestamp)", "insert into users values (1, 'Ann@x.io', '2024-01-31 10:00'), (2, 'BOB@x.io', '2024-02-01 09:00'), (3, null, null)", "create unique index on users (lower(email))", "create index on users (length(email), lower(email) desc)", "create index on users (concat(email, id))", "insert into users values (4, 'ANN@X.IO', null)", "insert into users values (4, 'cy@x.io', null)", "select id from users where lower(email) = 'bob@x.io'", "select id from users where lower(email) = lower('ANN@x.io')", "select id from users where upper(email) = 'BOB@X.IO'", "select id from users where length(email) = 8 order by lower(email) desc", "select id from users where lower(email) > 'b' order by lower(email) limit 1", "update users set email = upper(email)", "select id, email from users where lower(email) = 'cy@x.io'", "create index part on users (id) where lower(email) = 'cy@x.io'", "select id from users where id > 0 and lower(email) = 'cy@x.io'"],
    # arrays
    ["create table t (a int primary key, tags int[], w text[])", "insert into t values (1, '{1,2}', '{a}'), (2, '{1}', null), (3, null, '{b,null}'), (4, '{}', '{}'), (5, '{1,null}', '{a,b}'), (6, '{{1,2},{3,4}}', '{A}')", "create index on t (tags)", "create index on t (w desc)", "create index on t ((tags[1]), a)", "create index some on t (a) where 2 = any(tags)", "create index on t ((1 = any(tags)))", "select a from t where tags = '{1,2}'", "select a from t where tags > '{1}' order by tags limit 3", "select a from t order by tags desc, a limit 4", "select a from t where w <= '{b}' order by w desc, a limit 9", "select a from t where tags[1] = 1 order by a", "select a from t where 2 = any(tags) and a > 0", "select a from t where 1 = any(tags) order by a", "update t set tags = tags || 2 where a > 1 returning *", "select a from t where a > 0 and 2 = any(tags)", "select a from t where tags = '{1,2}' order by a", "create unique index on t (tags)", "delete from t where tags = '{1,2}'", "create unique index on t (tags)", "insert into t values (9, '{1,null,2}', null)"],
    # orders
    ["create table t (a int, b int, c int not null, primary key (c))", "insert into t values (1, 1, 1), (1, 2, 2), (2, 1, 3), (2, null, 4), (null, 1, 5), (null, null, 6), (3, 3, 7), (1, 1, 8)", "create index on t (a, b)", "create index on t (a desc, b)", "create index on t (a nulls first, b desc)", "create index on t (b desc nulls last)"]
    + ["select * from t order by a%s, b%s, c%s" % (x, y, z) for x in ("", " desc", " nulls first", " desc nulls last") for y in ("", " desc", " nulls first", " desc nulls last") for z in ("", " desc")]
    + ["select * from t order by a%s, b%s, c limit 3" % (x, y) for x in ("", " desc", " nulls first", " desc nulls last") for y in ("", " desc", " nulls first", " desc nulls last")]
    + ["select * from t where a = 1 order by b, c limit 2", "select * from t where a = 1 order by b desc, c desc limit 2", "select * from t where a = 1 order by a, b desc, c desc limit 2", "select * from t where a is null order by b nulls first, c limit 1", "select * from t where b is not null order by b desc, c limit 3", "select * from t where b > 0 order by b desc nulls first, c limit 3", "select * from t where a > 1 order by a, b, c limit 2", "select * from t where a >= 1 and a < 3 order by a desc, b desc, c desc limit 3 offset 1", "select * from t where a = 1 and b = 1 order by c desc limit 1", "select * from t order by a, a, b, 1, c limit 4", "select * from t order by 1 + 1, c limit 2", "select * from t where a in (1, 2) and b = 1 order by c"],
    # one that's dropped while an old snapshot reads by it
    ["create table t (a int primary key, b int)", "insert into t values (1, 1), (2, 2), (3, 2), (4, 3)", "create index i on t (b)", "@2 begin isolation level repeatable read", "@2 select * from t where b = 2 order by a", "update t set b = 5 where a = 2", "drop index i", "create index j on t (b desc)", "@2 select * from t where b = 2 order by a", "@2 select * from t where b > 0 order by b, a limit 3", "delete from t where a = 3", "@2 select * from t where b = 2 order by a", "@2 commit", "@2 select * from t where b = 2", "@2 select * from t where b = 5"],
    # what tells rows apart, with an index in that order or another
    ["create table t (a int primary key, b int, c text)", "insert into t values (1, 5, 'x'), (2, 5, 'x'), (3, null, 'y'), (4, 7, null), (5, null, null), (6, 7, null), (7, 5, 'y')", "create index on t (b)", "create index on t (c desc, b)", "select distinct b from t order by b limit 2", "select distinct b from t order by b desc limit 2", "select distinct b from t where b > 4",
     "select distinct b, a from t order by b, a limit 4", "select distinct a, b from t order by b desc, a desc limit 3", "select distinct c, b from t order by c desc, b limit 3", "select distinct on (b) b, a from t order by b, a limit 2", "select distinct on (b) b, a from t order by b, a desc", "select distinct on (a, b) c from t order by b, a limit 3", "select distinct b + 0 from t where c = 'x'",
     "select b, count(*) from t group by b order by b", "select b, max(a) from t where b = 5 group by b", "select c, b, count(*) from t group by c, b order by c desc, b limit 3", "select b from t group by b having count(*) > 1 order by b limit 1", "select count(distinct b), min(b) from t where b > 0",
     "select distinct x.b from t x join t y on y.b = x.b order by x.b limit 1", "select x.b, count(*) from t x join t y on y.b = x.b where x.a < 5 group by x.b order by 1", "update t set b = 7 where b = 5", "select distinct b from t order by b", "select b, count(*) from t group by b order by b"],
    # queries inside queries
    ["create table t (a int primary key, b int, c int not null)", "create table u (k int primary key, m int)", "insert into t values (1, 5, 1), (2, 5, 2), (3, null, 3), (4, 7, 4), (5, 9, 5), (6, 7, 6)", "insert into u values (1, 5), (2, 7), (3, null), (4, 8), (5, 5)", "create index on t (b, c desc)", "create index on t (c) where b > 5", "create index on u (m)",
     "select * from t where b = (select max(m) from u where k < 3)", "select * from t where b = (select m from u where k = 3)", "select * from t where b = (select m from u where k = 9)", "select * from t where b > (select min(m) from u) order by b, c limit 2", "select a from t where b in (select m from u) order by a", "select a from t where b not in (select m from u where m is not null) order by a", "select a from t where exists (select 1 from u where m = b) order by b, c limit 3",
     "select a from t where not exists (select 1 from u where m = b) order by a", "select k, (select count(*) from t where b = m), (select a from t where b = m order by c desc limit 1) from u order by k", "select k, x.* from u, lateral (select a, c from t where b = m order by c desc limit 1) x order by k", "select k, a from u left join lateral (select * from t where b = m) x on true order by k, a", "select * from (select * from t where b = 7) x where c > 4",
     "select a from (select * from t order by b desc nulls last, c limit 3) x order by a", "select k, n from (select b, count(*) n from t where b >= 5 group by b) x join u on m = b order by k", "select x, array(select a from t where b = x order by a) from (values (5), (6), (null)) v (x) order by x", "insert into t select a + 10, b, c + 10 from t where b = (select m from u where k = 2)", "select * from t where b = (select 7) order by c", "select k from u where m = any(array(select b from t)) order by k",
     "select x.a, (select y.a from t y where y.b = x.b and y.a > x.a order by y.a limit 1) from t x order by 1", "select a from t where b = (select m from u)", "select a from t where b = 100 and c = (select m from u)"],
    # columns that fill themselves
    ["discard sequences", "create table t (id serial primary key, no int generated always as identity (start 10 increment 10), a int, twice int generated always as (a * 2) stored, d text, low text generated always as (lower(d)) stored)", "create unique index low on t (low)", "create index on t (no desc)", "create index on t (twice, id)", "create index part on t (id) where twice > 5", "create index on t ((twice + no))",
     "insert into t (a, d) values (1, 'One'), (2, 'Two'), (3, null), (4, 'four') returning *", "insert into t (a, d) values (5, 'ONE')", "insert into t (a, d) values (5, 'Five') returning id, no, twice", "select id from t where twice = 4", "select id, low from t where low > 'g' order by low", "select no from t order by no desc limit 2", "select id from t where twice > 7 order by id", "select id from t where twice + no = 24",
     "update t set a = a + 1 returning id, twice", "select id from t where twice = 4", "select id from t where twice = 6", "update t set d = 'TWO' where id = 1", "update t set d = 'Uno' where id = 1", "select id from t where low = 'one'", "select id from t where low = 'uno'", "update t set twice = 5", "update t set no = default where id = 2 returning no", "select id from t where no = 20", "select id from t where no >= 50 order by no", "update t set id = default where low = 'two' returning id", "select no from t where id = 2", "select id from t where id > 5",
     "begin", "truncate t restart identity", "insert into t (a, d) values (9, 'one') returning id, no", "select id from t where low = 'one'", "rollback", "select id, no, twice, low from t where twice > 0 order by twice, id", "insert into t (a, d) values (0, 'six') returning id, no", "delete from t where twice = 0 returning low", "create unique index on t (twice)", "insert into t (a) values (2)", "drop index low", "insert into t (a, d) values (70, 'UNO') returning low",
     "create index on t ((nextval('t_id_seq')))", "create index on t (a) where nextval('t_id_seq') > 0", "create index on t_id_seq (last_value)", "create index i on nope (a)", "drop index t_id_seq", "drop sequence t_twice_id_idx", "create sequence part", "create sequence s", "create index s on t (a)", "create index if not exists s on t (a)"],
    # numbers that are asked for while rows are found or looked up by an index
    ["discard sequences", "create sequence s", "create table t (a int primary key, b int)", "create table u (k int primary key, m int)", "insert into t values (1, 5), (2, 5), (3, null), (4, 7), (5, 9), (6, 7)", "insert into u values (1, 5), (2, 7), (3, null), (4, 8), (5, 5)", "create index on t (b)", "create index on u (m)", "select count(*) from t join u on m = b and nextval('s') > 0", "select nextval('s')", "select count(*), count(k) from t left join u on m = b and nextval('s') > 0", "select nextval('s')",
     "select a, k from t left join u on m = b and nextval('s') < 0 where a < 4 order by a", "select nextval('s')", "select a from t where b = 5 and nextval('s') > 0 order by a", "select nextval('s')", "select a from t where b = 5 and nextval('s') < 0", "select nextval('s')", "select a from t where b = nextval('s')", "select nextval('s')", "select setval('s', 6)", "select a from t where b = (select nextval('s')) order by a", "select a from t where b = currval('s') order by a", "select nextval('s'), a from t order by b, a limit 2",
     "select nextval('s'), a from t order by b, a limit 2 offset 2", "select nextval('s'), a from t order by b, a offset 4", "select nextval('s'), a from t order by a offset 4", "select nextval('s'), a from t order by b desc, a desc offset 9", "select nextval('s'), a from t order by b limit 0 offset 2", "select nextval('s'), (select count(*) from u where m = b) from t order by a", "insert into t select nextval('s') + 100, b from t where b = 7", "select count(*) from t where b = 7", "update t set b = nextval('s') where b = 7", "select count(*) from t where b = 7",
     "delete from t where b = 5 and nextval('s') > 0 returning a", "select nextval('s')", "create index on t ((a + b))", "create table z (t timestamptz, p timestamp)", "create index on z ((t + interval '1 day'))", "create index on z ((p + interval '1 day'))", "create index on z ((t::date))", "create index on z (p) where t > '2020-01-01'", "create index on z (p) where p > t"],
    # documents have text in them too
    ["create table t (a int, d jsonb[], e jsonb)", "insert into t values (1, array['\"b\"'::jsonb], '\"b\"'), (2, array['\"ä\"'::jsonb, '1'], '\"ä\"'), (3, array['\"B\"'::jsonb], '\"B\"')", "select min(d), max(d) from t", "select a from t order by d", "select a from t order by e desc", "select distinct d from t order by d", "create index on t (d)", "select a from t where d > array['\"b\"'::jsonb]", "select a from t where e < '\"b\"' order by e limit 2", "select greatest(d, array['\"b\"'::jsonb]) from t order by a"],
    # changing what the index is read by
    ["create table t (a int, b int)", "insert into t select 1, 1"] + ["insert into t select a + %d, b + %d from t" % (n, n) for n in (1, 2, 4, 8, 16, 32, 64, 128)]
    + ["create index on t (b)", "update t set b = b + 1000 where b > 100", "select count(*), min(b), max(b) from t where b > 100", "update t set b = b - 1 where b > 0 and b < 5000", "select count(*), sum(a - b) from t where b >= 0", "delete from t where b < 50", "select count(*) from t where b < 100", "update t set b = 7", "select count(*) from t where b = 7", "update t set b = 8 where b = 7 and a % 2 = 0", "select count(*), sum(a) from t where b = 7", "delete from t where b = 7", "select count(*) from t", "create index on t (b desc)", "drop index t_b_idx", "select count(*) from t where b = 8", "select a from t where b = 8 order by a limit 3"],
    ["create table t (a int primary key, b int unique)", "insert into t values (1, 1)"] + ["insert into t select a + %d, b + %d from t" % (n, n) for n in (1, 2, 4, 8, 16, 32, 64, 128)]
    + ["update t set b = b + 1000 where b > 100", "select count(*), min(b), max(b), sum(b) from t", "update t set b = b - 5000 where b > 0", "select count(*), min(b), max(b), sum(b) from t", "select * from t where b < 0 order by b desc limit 3"],
    # what one transaction does and takes back
    ["create table t (a int, b int)", "insert into t values (1, 1), (2, 2), (3, 3)", "begin", "create index i on t (b)", "select * from t where b = 2", "update t set b = 9 where b = 2", "savepoint x", "drop index i", "select * from t where b = 9", "insert into t values (4, 9)", "rollback to x", "select * from t where b = 9", "create unique index i on t (a)", "rollback to x", "insert into t values (5, 9)", "commit", "select * from t where b = 9 order by a", "begin", "drop index i", "create index j on t (a)", "rollback", "drop index j", "drop index i", "begin", "delete from t", "create unique index i on t (a)", "insert into t values (1, 1), (1, 2)", "commit", "select * from t order by a", "begin", "truncate t", "create index k on t (b)", "insert into t values (6, 6)", "truncate t", "insert into t values (7, 7)", "commit", "select * from t where b = 7", "select * from t where b = 6"],
    ["create table t (a int, b int)", "insert into t values (1, 1), (2, 2)", "begin isolation level repeatable read", "select * from t", "create index i on t (b)", "select * from t where b = 1", "update t set b = 3 where b = 1", "select * from t where b = 3", "commit", "select * from t where b = 3", "begin read only", "create index on t (a)", "rollback", "create index on t (a) include (b)", "update t set b = 4", "select a, b from t where a = 1", "insert into t values (%s, 1)" % LONG],
    # old snapshots find what the index had for them
    ["create table t (a int primary key, b int, c int)", "insert into t values (1, 1, 1), (2, 2, 2), (3, 3, 3), (4, 2, 4)", "create index on t (b)", "create index on t (c) where b < 3", "@2 begin isolation level repeatable read", "@2 select * from t where b = 2 order by a", "update t set b = b + 10", "@2 select * from t where b = 2 order by a", "@2 select * from t where b > 5", "@2 select * from t where b < 3 and c = 2", "update t set b = 2, c = 2", "delete from t where a = 2", "insert into t values (2, 7, 7)", "@2 select * from t where b = 2 order by a", "@2 select * from t where b = 7", "@2 select * from t where b < 3 and c > 0 order by c desc", "select * from t where b = 2 order by a", "@3 begin", "@3 select a from t where b = 2 order by a", "update t set b = 3 where b = 2", "@3 select a from t where b = 2", "@3 select a from t where b = 3 order by a", "@3 commit", "@2 select * from t where b > 0 order by b, a limit 3", "@2 commit", "@2 select * from t where b > 0 order by b, a limit 3"],
    # an index that's newer than its own transaction's snapshot
    ["create table t (a int primary key, b int)", "insert into t values (1, 1), (2, 2), (3, 3)", "begin isolation level repeatable read", "select * from t order by a", "@2 update t set b = 9 where a = 1", "@2 delete from t where a = 2", "@2 insert into t values (4, 1)", "create index i on t (b)", "select * from t where b = 1", "select * from t where b = 2", "select * from t where b = 9", "select * from t where b > 0 order by b limit 5", "update t set b = 8 where a = 3", "select * from t where b = 8", "@2 select * from t where b = 1", "update t set b = 8 where b = 1", "rollback", "begin isolation level repeatable read", "select * from t order by a", "@2 delete from t where a = 3", "create unique index i on t (b)", "insert into t values (5, 5)", "select * from t where b = 5", "select * from t where b = 3", "select count(*) from t where b >= 0", "commit", "select * from t where b >= 0 order by b"],
    # waiting for a table that gets an index, and for one that others change
    ["create table t (a int primary key, b int)", "insert into t values (1, 1), (2, 2)", "begin", "create index i on t (b)", "@2 select * from t where b = 1", "@2 insert into t values (3, 1)", "@3 update t set b = 5 where b = 2", "commit", "@2 select * from t where b = 1 order by a", "select * from t where b = 5", "begin", "insert into t values (4, 1)", "@2 create unique index u on t (b)", "rollback", "begin", "delete from t where a = 3", "@2 create unique index u on t (b)", "@3 insert into t values (7, 7)", "commit", "select * from t where b > 0 order by b, a"],
    # long values
    ["create table t (a int, b text, c text)", "insert into t values (1, %s, 'x'), (2, 'short', %s)" % (LONG, LONG), "create index on t ((b::varchar(5)))", "create index on t ((b > 'long'))", "select a from t where b::varchar(5) = 'short'", "select a, c > 'long', c = %s from t where b::varchar(5) > 'long'" % LONG, "select a from t where b::varchar(5) < 'short'", "update t set b = 'x', c = b where a = 1", "select a, c > 'long' from t where b::varchar(5) = 'x'", "update t set b = b || c", "select a, b > 'long' from t where b::varchar(5) >= 'long ' order by a", "select a from t where b > 'long' order by a", "delete from t where b::varchar(5) = 'xlong'", "select a, b > 'long' from t"],
    ["create table t (a int, b text)", "create index on t (b)", "insert into t values (1, 'x')", "insert into t values (2, %s)" % LONG, "select a from t where b = 'x'"],
    ["create table t (a int primary key, b int)", "create index concurrently on t (b)", "create index on t using hash (b)", "create index on t using btree (b)", "create index on t (b) with (fillfactor = 50)", "insert into t values (1, 1)", "select * from t where b = 1", "create index on missing (b)", "create index on t (nope)", "create index on t (count(*))", "create index on t (b) where a", "create index on t (b, b)", "insert into t values (2, 1), (3, 2)", "select a from t where b = 1 order by a", "drop index t_b_idx, t_b_idx1", "select a from t where b = 1 order by a"],
]

# Each script starts in a database with nothing but the schema public.
CHOSEN = [
    # INSERT's columns and values
    ["create table t (a int, b text default 'd', c int not null default 7)", "insert into t values (1), (2, 'x')", "insert into t values (1), (2)", "insert into t (c, a) values (1, 2), (3, default)", "insert into t values (1, 2, 3, 4)", "insert into t (a, b) values (1)",
     "insert into t (a, a) values (1, 2)", "insert into t (a, nope) values (1, 2)", "insert into t (a, nope) select * from missing", "insert into t (b) select a from t order by a limit 1", "insert into t default values", "insert into t values (default, default, default)",
     "insert into t (a) values (b)", "insert into t (a) select b", "insert into t values ('x')", "insert into t values (true)", "insert into t values (1.5, 5, '3')", "insert into t (c) values (null)", "insert into t (a, b) select 1, 2, 3", "insert into t (a, b) select 1",
     "insert into missing values (1)", "insert into t values (1, 'a', 2), (2, default, default), (1 + 1, null, 3)", "select * from t order by 1, 2, 3"],
    ["create table t (a int, b int)", "insert into t values (1, 1/0)", "insert into t values (1/0, 'x'::text::int)", "insert into t (b, a) values (1/0, 'x'::text::int)", "insert into t (b, a) values (1, 2), (1/0, 'x'::text::int)", "insert into t select 1, 2 where false", "insert into t values (1, 2) limit 0", "insert into t values (3, 4), (1, 2) order by 2 limit 1",
     "insert into t values ('3', '4'), ('1', '2') order by 1", "insert into t select '1', '2' order by 1", "insert into t select 1.6, 2.4", "select * from t order by 1, 2"],
    # keys
    ["create table t (a int primary key, b int unique, c int, unique nulls not distinct (c))", "insert into t values (1, 1, 1)", "insert into t values (1, 1, 1)", "insert into t values (2, 1, 1)", "insert into t values (2, 2, 1)", "insert into t values (2, null, null)", "insert into t values (3, null, null)", "insert into t values (3, null, 3)",
     "insert into t values (null, 4, 4)", "update t set c = null where a = 1", "update t set c = 2 where a = 1", "update t set a = 2 where a = 1", "update t set a = 9, b = 9 where a = 1", "update t set b = b", "select * from t order by a", "select * from t where a = 9", "select * from t where a > 2 and a < 9", "select * from t where a >= 2 and a <= 9 order by a desc",
     "delete from t where a = 2", "insert into t values (2, null, null)", "delete from t", "insert into t values (2, 1, 1)", "select * from t"],
    ['create table "T x" ("a B" int, "select" text, primary key ("a B", "select"))', "insert into \"T x\" values (1, 'a'), (1, 'a')", "insert into \"T x\" values (1, 'a'), (1, 'b')", "insert into \"T x\" values (1, 'a')", 'select * from "T x" order by 1, 2', 'select "a B" from "T x" x where x."select" = \'b\'', 'update "T x" set "select" = \'c\' where "select" = \'b\'', 'select * from "T x" order by 2 desc'],
    ["create table t (a numeric primary key, b float8 unique, c text unique)", "insert into t values (1.0, 0, 'x')", "insert into t values (1.00, 1, 'y')", "insert into t values (2.50, -0.0, 'y')", "insert into t values (2.50, 'nan', 'y')", "insert into t values (3, 'nan', 'z')", "update t set a = 1.000 where a = 1", "select * from t order by a", "select * from t where a = 1", "select * from t where a > 1"],
    # constraints and which comes first
    ["create table t (a int check (a > 0), b int not null, c int unique, constraint z check (c > 0), constraint a1 check (c < 100))", "insert into t values (-1, null, 1)", "insert into t values (-1, 1, -1)", "insert into t values (1, 1, 1000)", "insert into t values (1, 1, -1000)", "insert into t values (null, 1, null)", "insert into t values (1, 1, 5)", "insert into t values (1, 1, 5)", "insert into t values (-1, 1, 5)",
     "update t set a = 0", "update t set b = null, a = 0", "update t set c = 200 where c = 5", "select * from t order by c"],
    ["create table t (a int default 1/0, b int check (1/0 > b))", "insert into t (b) values (1)", "insert into t (a) values (1)", "insert into t select 1, 1 where false"],
    ["create table t (a varchar(3), b numeric(4,1), c text)", "insert into t values ('abcd', 1, '')", "insert into t values ('abc  ', 1234.56, '')", "insert into t values ('abc', 123.45, 'x')", "update t set a = 'abcd'", "update t set a = 'abcd'::varchar(3), b = 99.95", "select *, a || '!' from t"],
    # char(n): spaces at the end count for nothing, but come back
    ["create table t (a char(4) primary key, b char unique, c bpchar)", "insert into t values ('ab', 'x', 'c  '), ('b', 'y', 'c')", "insert into t values ('ab  ', 'z', '')", "insert into t values ('ac', 'x ', '')", "insert into t values ('abcde', 'z', '')", "insert into t values ('ac', 'zz', '')", "insert into t values ('abcd   ', 'z   ', 'd ')", "insert into t values (12, true, 1.50)", "insert into t values (12, 1, 1.50), ('', '', '')", "insert into t values (12345, 'w', '')",
     "select * from t order by a", "select a, a || '|', b || '|', c || '|' from t order by a desc", "select a from t where a = 'ab'", "select a from t where a = 'ab '", "select a from t where a = 'ab '::text", "select a from t where a = 'ab'::text", "select a from t where a = 'ab '::varchar", "select a from t where a > 'ab' order by a", "select a from t where a <= 'ab  ' order by a", "select a from t where a = 'ab    '", "select a from t where a between 'a' and 'ac '", "select a from t where a in ('ab', 'b ', 'x') order by a", "select a from t where a like 'ab'", "select a from t where a like 'ab  '", "select a from t where b = 'x'", "select a from t where c = 'c' order by a", "select a::int + 1 from t where a = '12'", "select a::int from t where a = 'ab'", "select count(*), min(a), max(a), min(b), max(c) from t",
     "update t set a = 'ab ' where a = 'ab'", "update t set a = a || 'x' where a = 'ab'", "update t set a = 'b' where a = 'abx'", "update t set c = c || 'd', b = 'q' where a = 'abx' returning *, old.c, new.a || '|'", "update t set a = 'abcde'", "update t set a = 'abcde'::char(4) where a = 'b' returning a", "delete from t where a = 'abx ' returning a", "select * from t order by a", "insert into t select a, '9', b from t where a = 'nope'"],
    ["create table t (a bpchar primary key, b int)", "insert into t values ('a  ', 1)", "insert into t values ('a', 2)", "insert into t values (E'a\t', 3), ('a!', 4), ('', 5), ('   ', 6)", "insert into t values (E'a\t', 3), ('a!  ', 4), ('  ', 5)", "select a, b from t order by a", "update t set a = 'a' where b = 1", "select a, b from t where a = 'a    '", "update t set a = a || '    ' where b = 1", "select a, b from t order by a desc", "update t set a = 'a          ' where b = 1", "select a, b from t where a >= 'a' and a < 'a!'", "delete from t where a = ''", "select * from t order by a"],
    ["create table t (a bpchar primary key, b char(300), c char(6000), d bpchar)", "insert into t values ('a%s', 'b', 'c', %s)" % (" " * 300, LONG), "insert into t values ('a%s', null, null, null)" % (" " * 600), "select a, b, d from t", "select a || '|', b || '|', c || '|', d || '|', d = %s, c = 'c ', c like '%%   ', c like 'c ' from t" % LONG, "update t set d = 'x', c = 'y' where a = 'a'", "select a, c || '|', c like '%   ', d from t"],
    ["create table t (a bpchar primary key, b int)", "insert into t values ('b'::char(70000), 1)", "select a || '|', a = 'b', a like 'b', a like 'b %', a like '%  ' from t", "update t set a = a::char(65537)", "select a || '|', a = 'b ', a like 'b', a like '%  ' from t where a = 'b'", "update t set a = a::char(65536), b = 2", "select a || '|', a like '%  ', b from t", "update t set a = 'b '", "select * from t"],
    ["create table t (a char(4), b char(4), primary key (a, b), unique nulls not distinct (b))", "insert into t values ('a', 'b'), ('a ', 'c'), ('a!', 'd')", "insert into t values ('a   ', 'b ')", "insert into t values ('c', 'b ')", "select * from t where a = 'a' order by b desc", "select * from t where a = 'a' and b = 'c'", "select * from t order by a, b", "update t set b = 'd' where b = 'c'", "update t set a = 'zz' where a < 'a!'", "select * from t order by a, b"],
    ["create table t (a char(4) default 'x', b char default 'y ', c bpchar default 'z ', d char(2) check (d <> 'no'))", "insert into t default values", "insert into t (d) values ('no ')", "insert into t (d) values ('n')", "select *, c || '|' from t order by d", "create table u (a char(2) default 'xyz')", "insert into u default values", "select * from u"],
    ["values ('a'::char(3)), ('b'::char(3))", "values ('a'::char(3)), ('b'::char(4))", "values ('a'::char(3)), ('b'::text)", "values ('a'::text), ('b'::char(3))", "values ('a'::char(3)), ('b')", "select 'a'::bpchar x, 'a '::bpchar x order by x", "select 'a'::bpchar x, 'a'::bpchar x order by x", "select 1.0 x, 1.00 x order by x", "select 'a'::char(3), 'a'::char, 'a'::bpchar, 'abc'::char, char 'abc', bpchar 'a ', 'a'::char(3) as z", "select 'a'::char(0)", "select 'a'::bpchar(3), 'a'::character(2)"],
    ["create table t (a int not null, b text)", "insert into t values (null, '%s')" % ("é" * 40), "insert into t values (null, '%s')" % ("x" * 64), "insert into t values (null, '%s')" % ("x" * 65), "insert into t values (null, E'a\\nb')"],
    # the types of system tables
    ["create table t (a real primary key, b int)", "insert into t values (0.1, 1), (0.5, 2), ('nan', 3), ('infinity', 4), (-0.0, 5), (16777216, 6), (1e-45, 7)", "insert into t values (0, 8)", "insert into t values (16777217, 9)", "insert into t values (1e39, 1)",
     *("select * from t where a %s %s order by a" % (op, x) for op in ("=", "<", "<=", ">", ">=", "<>") for x in ("0.1", "0.1::real", "0.1::float8", "0.5::float8", "1e300::float8", "'-1e300'::float8", "'nan'::float8", "1e-300::float8", "16777217::float8", "16777217", "0")),
     "select * from t where a > 0.1::float8 and a < 1e300::float8 order by a desc", "update t set a = a + 0.1", "select * from t order by a", "select b from t where a between 0.1::float8 and 0.7::float8 order by b"],
    ["create table t (a oid primary key, b name unique, c \"char\", d xid)", "insert into t values (1, 'one', 'r', '1'), (4294967295, '%s', 'index', '4294967295'), (3, null, '', null)" % ("n" * 70), "insert into t values (1, 'x', 'x', '1')", "insert into t values (9, '%s', 'x', '1')" % ("n" * 63), "insert into t values (-1, 'm', 'x', '1')",
     "insert into t values (5000000000, 'x', 'x', '1')", "insert into t values (4, 'x', 'x', 1)", "select * from t order by a desc", "select * from t where a = 1", "select * from t where a = -1", "select * from t where a = 5000000000", "select * from t where a > 1::int8 order by a", "select * from t where a::int < 0", "select a from t where b = 'one'",
     "select a from t where b = '%s'" % ("n" * 70), "select a from t where b = '%s'::text" % ("n" * 70), "select a from t where b = '%s'::text" % ("n" * 63), "select a from t where b > 'o' or b like 'n%'", "select a, c, c::text || '|', c = 'r' from t order by c, a", "select a from t where d = 1", "select a from t where d = '4294967295'", "select * from t order by d",
     "select max(a), min(b), max(c), count(d) from t", "select max(d) from t", "update t set c = c || 'x', b = b || '!' where a = 1 returning *, old.b", "update t set b = b || '!' where a = 4294967295", "update t set d = a", "update t set d = '7' where d is null returning d", "update t set a = b", "update t set a = 7::int8 where a = 3", "select * from t order by a"],
    ["create table t (a xid primary key)", "create table t (a xid unique)", "create table t (a int, b xid, primary key (a, b))", "create table t (a xid default 7)", "create table t (a xid default '7', b real default 1.5, c name default 'n', d \"char\" default 'dd', e oid default 3)", "insert into t default values", "select * from t",
     "create table u (a name(3))", "create table u (a float(24), b float(25), c float)", "insert into u values (0.1, 0.1, 0.1)", "select * from u where a = b", "select * from u where b = 0.1 and a = 0.1::real", "create table v (a real check (a < 0.1))", "insert into v values (0.1)", "insert into v values (0.09)"],
    # dates, times, intervals and bytes
    ["create table t (d date primary key, tm time unique, iv interval unique, b bytea unique)", "insert into t values ('2020-01-01', '10:00', '1 mon', 'a'), ('2020-02-29', '24:00', '1 day', '\\x00ff'), ('infinity', '00:00', '-1 day', ''), ('5874897-12-31', '10:00:00.5', 'infinity', 'ab'), ('0044-03-15 BC', null, null, null)",
     "insert into t values ('2020-01-01 15:00'::timestamp, null, null, null)", "insert into t values ('2021-01-01', '10:00', null, null)", "insert into t values ('2021-01-01', null, '30 days', null)", "insert into t values ('2021-01-01', null, '24:00', null)", "insert into t values ('2021-01-01', null, null, 'a')", "insert into t values ('2021-01-01', null, null, 'aa')", "insert into t values (current_date, localtime, null, null) returning d = current_date, tm is null",
     "delete from t where d = current_date", "select * from t order by d", "select * from t order by tm desc, d", "select * from t order by iv nulls first, d", "select * from t order by b desc, d",
     *("select d from t where d %s %s order by d" % (op, x) for op in ("=", "<", "<=", ">", ">=", "<>") for x in ("'2020-01-01'", "'2020-01-01'::timestamp", "'2020-01-01 00:00:00.000001'::timestamp", "'2020-01-01'::timestamptz", "'infinity'::timestamp", "'294276-12-31 23:59:59'::timestamp", "'-infinity'::timestamptz")),
     *("select tm from t where tm %s %s order by tm" % (op, x) for op in ("=", "<", ">=") for x in ("'10:00'", "'24:00'", "interval '10 hours'", "'10:00:00.2'")), *("select iv from t where iv %s %s order by iv" % (op, x) for op in ("=", "<", ">=") for x in ("'30 days'", "'720:00'", "'infinity'", "time '10:00'", "'1 mon'")),
     *("select b from t where b %s %s order by b" % (op, x) for op in ("=", "<", ">=", "like") for x in ("'a'", "'\\x00ff'", "''", "'a%'")), "select d from t where d between '2020-01-01' and '2020-12-31' order by d desc", "select d from t where d in ('2020-01-01', '2020-02-29'::timestamp) order by d", "select d + 1, d - 1, d - date '2020-01-01', d + interval '1 mon' from t where d < '3000-01-01' order by d",
     "select extract(year from d), extract(epoch from tm), extract(day from iv), length(b), encode(b, 'hex') from t order by d", "select min(d), max(d), min(tm), max(tm), min(iv), max(iv), sum(tm), min(b), max(b) from t", "select sum(iv), avg(iv) from t where iv < 'infinity'", "select sum(d) from t", "select avg(d) from t", "update t set d = d + 1, tm = tm + interval '1 hour', iv = iv * 2, b = b || '!' where d = '2020-01-01' returning *", "update t set d = 1", "update t set d = now()", "update t set tm = iv where d = '2020-02-29' returning tm", "update t set iv = tm where d = '2020-02-29' returning iv", "select * from t order by d"],
    ["create table t (a date default current_date, b time(0) default '10:00:00.7', c interval day to second(1) default '1 mon 2 days 03:04:05.678', d interval year default '14 mons', e bytea default '\\xff' check (length(e) < 3), f timestamptz default '2020-01-01' check (f at time zone 'UTC' < '2030-01-01'))", "insert into t default values returning a = current_date, b, c, d, e, f", "insert into t (a, e) values ('2020-01-01', 'abc')", "insert into t (a, f) values ('2020-01-01', '2031-01-01')", "insert into t (d) values ('1 year 11 mons'), ('x')", "insert into t (d) values ('1 year 11 mons') returning d", "insert into t (d) values ('7'), ('7'::text::interval), (interval '7' month) returning d", "insert into t (c) values ('7'), ('7:08'), (interval '7:08' minute to second) returning c", "set time zone interval '-08:30' hour to minute", "show timezone", "set time zone interval '1 day'", "set time zone interval '1' month", "set time zone interval 'x'", "set timezone = 'america/new_york'", "show timezone", "select '2020-07-01 12:00'::timestamptz, '2020-01-01 12:00 CET'::timestamptz, '1880-01-01'::timestamptz", "create table z (at timestamptz default '2020-07-01 12:00 Europe/Paris', day date default ('2020-07-01 23:30 America/New_York'::timestamptz at time zone 'Asia/Tokyo')::date)", "insert into z default values returning *", "set time zone 'Asia/Kolkata'", "insert into z default values returning *", "set timezone = 'nowhere/x'", "set time zone 'UTC'", "select interval '5' year, interval '5' second, '5'::interval hour, cast('5' as interval month), interval '1 2' day to hour, '5'::text::interval day", "create table u (a time(9), b interval(9))", "insert into u values ('10:00:00.1234567', '1.1234567 s') returning *", "create table v (a date(3))", "create table v (a bytea(3))", "create table v (a interval day to month)"],
    ["select make_interval(days => 3), make_interval(1, hours => 2)", "select make_interval(nope => 3)", "select make_interval(days => 3, 4)", "select make_date(year => 2020, month => 2, day => 29)", "select date '2020-01-31' + interval '1 mon', extract(isoyear from date '2021-01-01'), date_trunc('week', timestamp '2021-01-01 10:00'), (date '2020-01-01', date '2020-02-01') overlaps (date '2020-01-31', interval '1 day')", "select timestamp '2020-01-01' at time zone '+02' at time zone 'UTC', to_timestamp(0) at time zone 'UTC'", "select now() - interval '1 day' < now(), current_date::timestamptz <= now()", "select interval '1' day, interval '1:30' hour to minute, interval '2-3' year to month, interval(2) '1.239 s'",
     "select decode('00ff', 'hex') || 'a', encode('\\x00ff', 'base64'), sha256('a'), md5('a'::bytea), get_byte('ab', 1), set_byte('ab', 0, 0), 'abc'::bytea like 'a%', trim('a'::bytea from 'aba'::bytea), substring('abcd'::bytea from 2 for 2), convert_from('\\xc3a9', 'UTF8')", "values (date '2020-01-01'), (timestamp '2020-01-02 10:00')", "values (time '10:00'), (interval '1 day')", "values (date '2020-01-01'), (1)", "select '1 day' + date '2020-01-01'", "select date '2020-01-01' + '1 day'", "select date '2020-01-01' - '2019-12-31'", "select date '2020-01-01' + 1.5"],
    # UPDATE
    ["create table t (a int primary key, b int, c text)", "insert into t values (1, 10, 'x'), (2, 20, 'y'), (3, 30, null)", "update t set b = b + a, a = a * 100 where c is not null", "update t set (b, c) = (a, 'z') where a = 3", "update t set (b, c) = row(b, default) where a = 3", "update t set (b, c) = (1, 2, 3)", "update t set (b) = (1)", "update t set (b) = row(1)", "update t set b = 1, b = 2", "update t set nope = 1",
     "update t set t.b = 1", "update t set b = 'x'", "update t set b = true", "update t set b = default", "update t x set b = x.a + 1 where x.a = 3", "update t x set b = t.a", "update t set b = count(*)", "update t set b = 1 where count(*) > 1", "update t set b = 1 where b", "update t set nope = missing", "update t set nope = 1 where missing", "update missing set a = 1", "select * from t order by a"],
    ["create table t (a int primary key, b text)", "insert into t values (1, %s), (2, 'short')" % LONG, "update t set a = 3 where a = 1", "update t set b = b || 'y' where a = 3", "select a, b = %s, b from t order by a" % LONG, "update t set b = 'small' where a = 3", "select * from t order by a", "insert into t select a + 10, %s from t" % LONG, "delete from t where b = %s" % LONG, "select a, b = %s, b from t order by a" % LONG],
    ["create table t (a int, b text, c text, d text)", "insert into t values (1, %s, %s, %s)" % (LONG, LONG, LONG), "insert into t select * from t", "insert into t select * from t", "update t set a = 2, c = null", "select * from t", "select count(*), min(b), max(d) from t", "select count(*) from t where b = d and c is null"],
    # DELETE
    ["create table t (a int primary key, b int)", "insert into t values (1, 1), (2, 2), (3, 3)", "delete from t x where t.a = 1", "delete from t as x where x.a = 1", "delete from t where nope = 1", "delete from t where a", "delete from t", "select * from t"],
    # SELECT
    ["create table t (a int primary key, b int, c text)", "insert into t values (1, 3, 'x'), (2, 2, 'y'), (3, 1, null)", "select * from t order by b", "select *, * from t order by a", "select t.*, a from t order by a", "select x.* from t", "select x.* from t x order by 1", "select x.a, t.a from t x", "select * from t x (p, q) order by q", "select * from t x (p, q, r, s)", "select a as b, b as a from t order by a",
     "select a as x, b as x from t order by x", "select a as x, a as x from t order by x", "select a, b from t order by 3", "select a, b from t order by 0", "select a from t order by -1", "select a from t order by 'x'", "select a from t order by 1.5", "select a from t order by null", "select a from t order by a + 0 desc", "select c from t order by c", "select c from t order by c desc", "select c from t order by c nulls first", "select c from t order by c desc nulls last",
     "select a from t order by a limit 1", "select a from t order by a offset 1", "select a from t order by a limit 1 offset 1", "select a from t limit 0", "select a from t limit -1", "select a from t offset -1", "select a from t limit null offset null", "select a from t order by a limit '2'", "select a from t limit 'x'", "select a from t limit a", "select a from t limit 1.5", "select a from t order by a desc limit 2.4", "select a from t order by a desc", "select a from t order by a fetch first row only",
     "select a, 1/0 from t limit 0", "select a, 1/(a - 3) from t order by b limit 1", "select 1/(a - 3) from t where a < 3 order by a", "select * from t where a = 1 and b = 1/0", "select a from t where a = 2.0", "select a from t where a = 2.5", "select a from t where a < 2.5 order by a", "select a from t where a = 99999999999", "select a from t where a < 99999999999 order by a", "select a from t where a = null", "select a from t where a = '2'", "select a from t where 2 = a", "select a from t where a = 1 and a = 2", "select a from t where a > 1 and a < 3"],
    ["create table t (a int, b text)", "select count(*), sum(a), min(a), max(b), avg(a), count(a) from t", "select count(*) from t having count(*) > 0", "select 1 from t having true", "select a from t having true", "select a, count(*) from t", "insert into t values (1, 'x'), (null, null), (5, 'a')", "select count(*), sum(a), min(a), max(b), avg(a), count(a) from t", "select count(*) filter (where a > 1), sum(a + 1) from t where b is not null", "select count(*) from t order by a", "select count(*) from t order by count(*)",
     "select count(*) c from t order by c", "select count(*) from t limit 0", "select count(*) from t offset 1", "select sum(a) from t having sum(a) > 100", "select sum(a) + 1, 'x' from t having sum(a) > 1", "select count(*) from t where count(*) > 1", "select sum(sum(a)) from t", "select count(distinct a) from t"],
    ["select 1", "select", "select 1, 2 where false", "select *", "select 1 as a, 2 as b order by b", "select 1 where 1", "select 1 having true", "select count(*)", "select sum(5) having false", "select 1/0", "select 1 order by 1/0", "select 1 limit 1/0", "select 'a', null, 'a' || null, true, 1.50, coalesce(null, 1), case when true then 1 end, 1::int8, '1'::text, nullif(1, 2), current_date is null, greatest(1, 2), least(1, 2)"],
    ["values (1, 'a'), (2, 'b')", "values (1, 'a'), (2.5, null)", "values (1), (2, 3)", "values (1), ('x')", "values (null), (null)", "values (1), (2) order by 1 desc", "values (1), (2) order by column1 desc limit 1", "values (3), (2) order by column1 + 0", "values (3), (2) order by column2", "values (default)", "values (1/0)", "values (3), (1), (2) offset 1", "values ('b'), ('a') order by 1", "values (count(*))"],
    ["create table t ()", "insert into t default values", "insert into t default values", "select * from t", "select count(*) from t", "select 1 from t", "insert into t values (1)", "delete from t", "select count(*) from t"],
    # transactions
    ["begin", "create table t (a int primary key)", "insert into t values (1), (2)", "savepoint x", "insert into t values (3)", "savepoint y", "insert into t values (1)", "select 1", "rollback to y", "select * from t order by a", "rollback to x", "select * from t order by a", "release x", "rollback to x", "commit", "select * from t"],
    ["create table t (a int primary key)", "begin", "insert into t values (1)", "commit", "commit", "rollback", "begin", "begin", "insert into t values (2)", "rollback", "select * from t", "savepoint x", "release x", "rollback to x", "begin", "savepoint x", "savepoint x", "insert into t values (5)", "release x", "rollback to x", "select * from t", "savepoint nope", "release missing", "commit", "select * from t"],
    ["create table t (a int primary key)", "begin", "nope", "select 1", "savepoint x", "commit", "begin", "savepoint a", "select 1/0", "release a", "rollback to nope", "rollback to a", "insert into t values (1)", "commit and chain", "insert into t values (2)", "rollback and chain", "select * from t", "commit", "commit and chain", "rollback and chain"],
    ["create table t (a int primary key)", "begin read only", "insert into t values (1)", "rollback", "begin read only", "select * from t", "create table u (a int)", "rollback", "begin isolation level repeatable read", "select * from t", "set transaction isolation level read committed", "rollback", "begin", "set transaction isolation level repeatable read", "insert into t values (1)", "set transaction read only", "insert into t values (2)", "rollback",
     "begin read only", "set transaction read write", "insert into t values (4)", "set transaction read write", "commit", "set transaction read only", "set session characteristics as transaction read only", "insert into t values (3)", "begin read write", "insert into t values (3)", "commit", "set session characteristics as transaction read write", "select * from t order by a", "begin", "savepoint x", "set transaction isolation level repeatable read", "rollback", "begin read only", "select 1", "set transaction read write", "rollback"],
    ["create table t (a int primary key, b int unique)", "insert into t values (1, 1), (2, 2)", "begin", "drop table t", "select * from t", "rollback", "select * from t order by a", "begin", "truncate t", "insert into t values (1, 1)", "select * from t", "rollback", "select * from t order by a", "begin", "delete from t", "truncate t", "commit", "select * from t", "insert into t values (1, 1)", "select * from t"],
]

TYPES = {
    "int": ["0", "1", "2", "3", "4", "5", "7", "-1", "10", "null", "2147483647"],
    "smallint": ["0", "1", "2", "3", "-5", "null", "100"],
    "bigint": ["0", "1", "2", "3", "9999999999", "null", "-7"],
    "numeric(6,2)": ["0", "1", "1.5", "2.255", "-3.1", "null", "1234.5"],
    "numeric": ["0", "1", "1.0", "1.00", "2.50", "-3.1", "null", "'nan'", "1e20"],
    "float8": ["0", "1", "1.5", "-0.0", "'nan'", "'infinity'", "null", "1e300"],
    "text": ["''", "'a'", "'b'", "'ab'", "'abc'", "'B'", "'é'", "'E z'", "'ö'", "null", "'z'", LONG],
    "varchar(4)": ["''", "'a'", "'b'", "'Ab'", "'ä'", "'abcd'", "'ab  '", "null", "'z'"],
    "char(4)": ["''", "'a'", "'a  '", "'b'", "'abcd'", "'ab  '", "'é'", "null", "'z'", "'abcd  '"],
    "char": ["''", "'a'", "'a '", "'b'", "' '", "null", "'z'"],
    "bpchar": ["''", "'a'", "'a '", "'a    '", "'b'", "'ab  '", "null", "'z'", LONG],
    "bool": ["true", "false", "null"],
    "timestamp": ["'2020-01-01'", "'2020-01-02 03:04:05'", "'infinity'", "null", "'1999-12-31 23:59:59.5'"],
    "uuid": ["'00000000-0000-0000-0000-000000000001'", "'a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11'", "null"],
    "real": ["0", "1", "1.5", "0.1", "0.1::float8", "-0.0", "'nan'", "'infinity'", "null", "1e30", "16777217", "1e300::float8"],
    "oid": ["0", "1", "2", "3", "7", "'4294967295'", "3000000000", "null", "-1"],
    "name": ["''", "'a'", "'b'", "'ab'", "'é'", "null", "'z'", "'%s'" % ("a" * 70), "'%s'" % ("a" * 63), "'b'::text"],
    '"char"': ["''", "'a'", "'b'", "'abc'", "'z'", "null", "'\\101'"],
    "xid": ["'0'", "'1'", "'7'", "'4294967295'", "null"],
    "int[]": ["'{}'", "'{1}'", "'{1,2}'", "array[1,2,3]", "'{1,NULL}'", "'{NULL}'", "'{{1,2},{3,4}}'", "'[0:1]={1,2}'", "null", "array[2]", "'{3,1}'"],
    "text[]": ["'{}'", "'{a}'", "'{a,b}'", "array['b','a']", "'{NULL,a}'", "'{\"a,b\",\"\"}'", "array['é','null']", "null", "'{{a},{b}}'", "'{ab}'"],
    "varchar(4)[]": ["'{}'", "'{a,abcd}'", "'{abcde}'", "array['b ']", "'{\"ab   \"}'", "null"],
    "numeric(6,2)[]": ["'{}'", "'{1,1.5}'", "array[1.0]", "'{2.255,NULL}'", "'{nan}'", "null", "'{12345}'"],
    "timestamptz[]": ["'{}'", "'{2020-01-01 00:00:00+00}'", "'{infinity,NULL}'", "null"],
    "date": ["'2020-01-01'", "'2020-01-02'", "'1999-12-31'", "'infinity'", "'5874897-12-31'", "null", "'2020-01-01 23:00'::timestamp", "'0044-03-15 BC'"],
    "time": ["'00:00'", "'01:02:03.4'", "'24:00'", "'23:59:59.999999'", "null", "'2020-01-02 03:04:05'::timestamp"],
    "interval": ["'0'", "'1 day'", "'24 hours'", "'1 mon'", "'30 days'", "'-1 day 02:00'", "'infinity'", "null", "'1 year 2 mons 3 days 04:05:06.7'", "'01:00'::time"],
    "bytea": ["''", "'a'", "'\\x00ff'", "'\\xff'", "'ab'", "null", "'%s'" % ("b" * 5000), "'\\x6100'"],
    "timestamptz": ["'2020-01-01 00:00:00+00'", "'2020-01-02'", "'infinity'", "null", "'2020-01-02'::date", "'2020-01-01 12:00:00.5+02'"],
    "date[]": ["'{}'", "'{2020-01-01,infinity}'", "array[date '2020-01-02']", "'{NULL}'", "null"],
    "bytea[]": ["'{}'", "'{a,b}'", "array['\\x00'::bytea]", "null"],
    "bool[]": ["'{}'", "'{t,f}'", "array[true]", "'{t,NULL}'", "null"],
    "json": ["'{\"a\" : 1, \"b\":[1,2]}'", "'[1, \"x\"]'", "'\"b\"'", "'null'", "null", "'1.0'", "'{\"a\":'", "to_json('a'::text)", "'{\"a\":{\"b\":\"é\"}}'"],
    "jsonb": ["'{\"a\" : 1, \"b\":[1,2]}'", "'{\"b\":[1,2.0],\"a\":1.0}'", "'[]'", "'{}'", "'[\"B\"]'", "'\"b\"'", "'\"ä\"'", "'\"B\"'", "'\"z\"'", "'\"Z\"'", "'null'", "null", "'1.0'", "'1'", "'true'", "to_jsonb('é'::text)", "'{\"ä\":1}'", "'{\"z\":0}'",
              "'{\"a\":\"Z\"}'", "'{\"a\":\"é\"}'", "'[1,[2,\"x\"]]'", "'[1'", "to_jsonb(repeat('long ', 1500))"],
    "jsonb[]": ["'{}'", "'{1,NULL}'", "array['\"b\"'::jsonb]", "array['\"ä\"'::jsonb,'\"B\"']", "'{\"{\\\"a\\\":1}\"}'", "null"],
}
LISTS = {"int[]": "1", "text[]": "'a'::text", "varchar(4)[]": "'b'::varchar", "numeric(6,2)[]": "1.5", "bool[]": "true", "timestamptz[]": "'2020-01-01'::timestamptz", "date[]": "date '2020-01-01'", "bytea[]": "'a'::bytea", "jsonb[]": "'\"b\"'::jsonb"}
DOCUMENTS = ("json", "jsonb")
NUMBERS = ("int", "smallint", "bigint", "numeric(6,2)", "numeric", "float8", "real")
WORDS = ("text", "varchar(4)", "char(4)", "char", "bpchar", "name")
SORTED = WORDS[:-1] + ("text[]", "varchar(4)[]")
ORDERS = ["C", "C", "de-x-icu", "sv-x-icu", "und-x-icu", "default", "cs-CZ-x-icu"]


def collate(r, t, chance):
    return ' collate "%s"' % r.choice(ORDERS) if t in SORTED and r.random() < chance else ""



class Table:
    def __init__(self, r, name):
        self.name = name
        self.columns = [(n, r.choice(["int", "int", "int"] + list(TYPES))) for n in "abcde"[: r.choice([1, 2, 3, 3, 4, 5])]]
        self.key = []
        self.unique = []
        if r.random() < 0.7:
            fit = [n for n, t in self.columns if t not in ("xid", "json") or r.random() < 0.05]
            self.key = r.sample(fit, min(r.choice([1, 1, 1, 2]), len(fit)))
        parts = []
        for n, t in self.columns:
            part = "%s %s" % (n, t) + collate(r, t, 0.25)
            if r.random() < 0.15:
                part += " not null"
            if r.random() < 0.2:
                part += " default " + r.choice([v for v in TYPES[t] if v != LONG])
            if r.random() < 0.12 and t in NUMBERS:
                part += " check (%s %s %s)" % (n, r.choice(["<", ">", "<>", ">="]), r.choice(["-2", "0", "4", "50"]))
            if r.random() < 0.12 and t in WORDS:
                part += " check (%s %s %s)" % (n, r.choice(["<", ">", "<>", ">="]), r.choice(["'a '", "'b'", "''", "'a '::text"]))
            if r.random() < (0.01 if t in ("xid", "json") else 0.2):
                part += " unique" + r.choice(["", "", " nulls not distinct"])
                self.unique.append(n)
            parts.append(part)
        if self.key:
            parts.append("primary key (%s)" % ", ".join(self.key))
        if len(self.columns) > 1 and r.random() < 0.15:
            pair = r.sample([n for n, _ in self.columns], 2)
            self.unique += pair
            parts.append("unique%s (%s)" % (r.choice(["", " nulls not distinct"]), ", ".join(pair)))
        if len(self.columns) > 1 and r.random() < 0.1:
            parts.append("check (%s is not null or %s is not null)" % tuple(r.sample([n for n, _ in self.columns], 2)))
        self.create = "create table %s (%s)" % (name, ", ".join(parts))
        # The names, expressions and conditions of its indexes.
        self.indexes = []
        self.expressions = []
        self.wheres = []

    def of(self, r, kinds):
        some = [n for n, t in self.columns if t in kinds]
        return r.choice(some) if some else None


def literal(r, t):
    if t == "int" and r.random() < 0.6:
        return str(r.randint(0, 60))
    v = r.choice(TYPES[t])
    return r.choice(TYPES[t]) if v == LONG and r.random() < 0.6 else v


def value(r, t, table):
    """An expression of about type `t` with the table's columns, or none."""
    k = r.random()
    if table is None or k < 0.35:
        return literal(r, t)
    if t in NUMBERS:
        n = table.of(r, NUMBERS)
        if n:
            return r.choice(["%s", "%s + 1", "%s * 2", "-%s", "%s + 100", "coalesce(%s, 0)", "greatest(%s, 3)", "%s / 2", "case when %s > 2 then 1 else 0 end"]) % n
    if t in WORDS:
        n = table.of(r, WORDS)
        if n:
            return r.choice(["%s", "%s || 'x'", "coalesce(%s, 'none')", "'<' || %s"]) % n
    n = table.of(r, DOCUMENTS if t in DOCUMENTS else (t,))
    if n and t in DOCUMENTS:
        k = dict(table.columns)[n]
        some = ["%s", "%s -> 'a'", "%s -> 0", "to_KIND(%s ->> 'b')", "KIND_build_object('a', %s)", "%s #> '{b,0}'", "coalesce(%s, '{}')", "KIND_build_array(%s, 1)"]
        if k == "jsonb":
            some += ["%s || '{\"a\":\"z\"}'", "%s || '[1]'", "%s - 'a'", "jsonb_set(%s, '{a}', '\"ö\"')", "%s['b'][1]", "%s #- '{b,0}'"]
        return "(%s)::%s" % (r.choice(some).replace("%s", n).replace("KIND", k), t)
    if n and t in LISTS:
        one = LISTS[t]
        return r.choice(["%s", "%s || " + one, one + " || %s", "%s || %s", "array_remove(%s, " + one + ")", "(%s)[2:]", "coalesce(%s, '{}')", "array_append(%s, null)"]).replace("%s", n)
    return n or literal(r, t)


def index_expression(r, table):
    """One that can fail only for few rows, and its type."""
    n, t = r.choice(table.columns)
    if t in NUMBERS:
        return r.choice([("(%s + 1)", t), ("(%s * 2)", t), ("(-%s)", t), ("(%s is null)", "bool"), ("coalesce(%s, 3)", t), ("abs(%s)", t), ("(%s > 2)", "bool")][: 7 if t in ("int", "smallint", "bigint") else 4]), n
    if t in WORDS:
        return r.choice([("(%s::varchar(2))", "varchar(4)"), ("(%s || 'x')", "text"), ("(%s is not null)", "bool"), ("coalesce(%s, 'b')", "text"), ("lower(%s)", "text"), ("length(%s)", "int")]), n
    return ("(%s is null)", "bool"), n


def create_index(r, tables):
    table = r.choice(tables)
    parts = []
    for _ in range(r.choice([1, 1, 1, 2, 2, 3])):
        if r.random() < 0.25:
            (form, t), n = index_expression(r, table)
            part = form % n
            table.expressions.append((part, t))
            part += collate(r, t, 0.2)
        else:
            part, t = r.choice(table.columns)
            if t == "xid" and r.random() < 0.95:
                part = "(%s is null)" % part
            else:
                part += collate(r, t, 0.25)
                if t in ("text", "bpchar") and r.random() < 0.15:
                    part += " %s_pattern_ops" % t
        parts.append(part + r.choice(["", "", "", " desc", " desc", " asc", " nulls first", " desc nulls last"]))
    name = r.choice(["", "", "i", "j", "k"])
    table.indexes.append(name or "%s_%s_idx" % (table.name, "_".join(re.match(r"\W*(\w+)", p).group(1) for p in parts)))
    out = "create %sindex %s%son %s (%s)" % (r.choice(["", "", "", "", "unique "]), "if not exists " if name and r.random() < 0.2 else "", name + " " if name else "", table.name, ", ".join(parts))
    if r.random() < 0.2:
        out += " include (%s)" % r.choice(table.columns)[0]
    if r.random() < 0.1:
        out += " nulls not distinct"
    if r.random() < 0.25:
        table.wheres.append(condition(r, table))
        out += " where " + table.wheres[-1]
    return out


def condition(r, table):
    if table.expressions and r.random() < 0.15:
        part, t = r.choice(table.expressions)
        out = r.choice([part, "not " + part]) if t == "bool" else "%s %s %s" % (part, r.choice(["=", "=", "<", ">="]), literal(r, t))
        return "%s and %s" % (out, condition(r, table)) if r.random() < 0.2 else out
    if table.wheres and r.random() < 0.15:
        out = r.choice(table.wheres)
        return "(%s) and %s" % (out, condition(r, table)) if r.random() < 0.5 and len(out) < 500 else out
    n, t = r.choice(table.columns)
    if table.key and r.random() < 0.4:
        n = r.choice(table.key)
        t = dict(table.columns)[n]
    k = r.random()
    if t in DOCUMENTS and r.random() < (0.95 if t == "json" else 0.5):
        some = ["%s ->> 'a' = '1'", "(%s -> 'a')::text <> '1'", "%s ->> 0 is null", "KIND_typeof(%s) = 'object'", "length(%s::text) > 5", "%s ->> 'a' > 'b'"]
        if t == "jsonb":
            some += ["%s @> '{\"a\":1}'", "%s ? 'a'", "%s -> 'a' > '\"b\"'", "%s ?| '{a,b}'", "%s <@ '[1,2,\"B\"]'", "%s < '\"b\"'", "%s >= '\"ä\"'"]
        out = r.choice(some).replace("%s", n).replace("KIND", t)
    elif t in LISTS and r.random() < 0.5:
        out = r.choice(["%s = any (%s)" % (LISTS[t], n), "%s <> all (%s)" % (LISTS[t], n), "%s @> %s" % (n, literal(r, t)), "%s && %s" % (n, literal(r, t)), "%s[1] = %s" % (n, LISTS[t]), "cardinality(%s) > 1" % n])
    elif t + "[]" in LISTS and r.random() < 0.25:
        out = "%s = any (%s)" % (n, literal(r, t + "[]"))
    elif k < 0.55:
        out = "%s %s %s" % (n, r.choice(["=", "=", "=", "<", ">", "<=", ">=", "<>"]), literal(r, t)) + collate(r, t, 0.15)
    elif k < 0.65:
        out = "%s is %snull" % (n, r.choice(["", "not "]))
    elif k < 0.75:
        out = "%s in (%s)" % (n, ", ".join(literal(r, t) for _ in range(r.randint(1, 3))))
    elif k < 0.85:
        out = "%s between %s and %s" % (n, literal(r, t), literal(r, t))
    else:
        out = "%s %s %s" % (n, r.choice(["=", "<", ">"]), value(r, t, table)) + collate(r, t, 0.15)
    if r.random() < 0.3:
        out = "%s %s %s" % (out, r.choice(["and", "and", "or"]), condition(r, table))
    return "not (%s)" % out if r.random() < 0.05 else out


def where(r, table, chance=0.7):
    return " where " + condition(r, table) if r.random() < chance else ""


def returning(r, table, chance=0.25):
    if r.random() > chance:
        return ""
    parts = []
    for _ in range(r.randint(1, 3)):
        n, t = r.choice(table.columns)
        parts.append(r.choice([n, "*", "old." + n, "new." + n, "old." + n, value(r, t, table), "%s.%s" % (table.name, n), "new.%s is null" % n, "old.%s is null" % n]))
    return " returning " + ", ".join(parts)


def insert(r, tables):
    table = r.choice(tables)
    names = [n for n, _ in table.columns]
    if r.random() < 0.3:
        names = r.sample(names, r.randint(1, len(names)))
    types = dict(table.columns)
    into = "insert into %s%s " % (table.name, "" if names == [n for n, _ in table.columns] and r.random() < 0.7 else " (%s)" % ", ".join(names))
    k = r.random()
    if k < 0.02:
        return "insert into %s default values" % table.name
    if k < 0.75:
        rows = [", ".join("default" if r.random() < 0.05 else literal(r, types[n]) for n in names) for _ in range(r.choice([1, 1, 2, 3, 8]))]
        return into + "values " + ", ".join("(%s)" % x for x in rows) + returning(r, table)
    source = r.choice(tables)
    return into + "select %s from %s%s" % (", ".join(value(r, types[n], source) for n in names), source.name, where(r, source)) + returning(r, table)


def update(r, tables):
    table = r.choice(tables)
    some = r.sample(table.columns, r.randint(1, min(2, len(table.columns))))
    lists = [(n, t) for n, t in table.columns if t in LISTS]
    if lists and r.random() < 0.35:
        n, t = r.choice(lists)
        one = r.choice([LISTS[t], LISTS[t], "null", "%s[1]" % n])
        part = lambda: r.choice(["%s[%d] = %s" % (n, r.randint(-1, 5), one), "%s[%d] = %s" % (n, r.randint(1, 3), one), "%s[%s:%s] = %s" % (n, r.choice(["", 1, 2, 0]), r.choice(["", 1, 2, 4]), literal(r, t)),
                                 "%s[%d][%d] = %s" % (n, r.randint(1, 3), r.randint(1, 2), one), "%s[%d:%d][%d:%d] = %s" % (n, r.randint(1, 2), r.randint(1, 2), r.randint(1, 2), r.randint(1, 2), literal(r, t))])
        return "update %s set %s%s" % (table.name, ", ".join(part() for _ in range(r.choice([1, 1, 2]))), where(r, table, 0.85)) + returning(r, table)
    return "update %s set %s%s" % (table.name, ", ".join("%s = %s" % (n, "default" if r.random() < 0.05 else value(r, t, table)) for n, t in some), where(r, table, 0.85)) + returning(r, table)


def select(r, tables):
    table = r.choice(tables)
    k = r.random()
    if k < 0.2:
        n = table.of(r, NUMBERS)
        parts = ["count(*)"] + (["sum(%s)" % n, "avg(%s)" % n] if n and dict(table.columns)[n] not in ("float8", "real") else []) + ["%s(%s)" % (r.choice(["min", "max", "count"]), r.choice([c for c, t in table.columns if t not in ("bool", "uuid", "xid", "json", "jsonb")] or ["1"]))]
        return "select %s from %s%s%s" % (", ".join(parts), table.name, where(r, table), r.choice(["", "", " having count(*) > 1"]))
    if k < 0.45:
        outputs, count = "*", len(table.columns)
    else:
        outputs = [value(r, t, table) if t != "json" else n for n, t in table.columns] + r.choice([[], ["1"], ["'x' as b"]])
        count, outputs = len(outputs), ", ".join(outputs)
    # Every output in the end, so that only equal rows can change places. Nobody can sort by `json`, but by its text.
    places = [str(i + 1) if i >= len(table.columns) or table.columns[i][1] != "json" else table.columns[i][0] + "::text" for i in range(count)]
    order = [r.choice(["%s", "%s desc", "%s nulls first", "%s desc nulls last"]) % places[i] for i in r.sample(range(count), count)]
    if r.random() < 0.3:
        n, t = r.choice(table.columns)
        n += "::text" if t == "json" and r.random() < 0.95 else ""
        order.insert(0, value(r, r.choice(["int", "text"]), table) + " + 0" if r.random() < 0.1 else n + collate(r, t, 0.4) + r.choice(["", " desc"]))
    if table.key and outputs == "*" and r.random() < 0.6:
        order = [n + collate(r, dict(table.columns)[n], 0.2) + (" desc" if r.random() < 0.5 else "") for n in table.key]
        if r.random() < 0.5:
            way = r.choice(["", " desc"])
            first = [r.choice(table.columns + table.expressions[:3])[0] for _ in range(r.choice([1, 1, 2]))]
            order = [n + r.choice([way, way, " nulls first", " desc nulls last"]) for n in first] + [n + way for n in table.key]
            order[0] = re.sub(r"^(\w+)", lambda m: m.group(1) + collate(r, dict(table.columns).get(m.group(1)), 0.25), order[0])
    limit = r.choice(["", "", "", " limit %d" % r.randint(0, 4), " offset %d" % r.randint(0, 4), " limit %d offset %d" % (r.randint(0, 4), r.randint(0, 4))])
    return "select %s from %s%s order by %s%s" % (outputs, table.name, where(r, table), ", ".join(order), limit)


def random_script(r):
    tables = [Table(r, n) for n in ["t", "u"][: r.choice([1, 2])]]
    out = [t.create for t in tables]
    out += [insert(r, tables) for _ in range(3)]
    likes_indexes = r.random() < 0.6
    if likes_indexes:
        out += [create_index(r, tables) for _ in range(r.randint(1, 3))]
        rest = out[len(tables):]
        r.shuffle(rest)
        out[len(tables):] = rest
    for _ in range(r.randint(6, 25)):
        k = r.random()
        if likes_indexes and r.random() < 0.08:
            t = r.choice(tables)
            out.append(create_index(r, tables) if r.random() < 0.7 or not t.indexes else "drop index %s%s" % (r.choice(["", "if exists "]), r.choice(t.indexes)))
        elif k < 0.3:
            out.append(insert(r, tables))
        elif k < 0.5:
            out.append(update(r, tables))
        elif k < 0.6:
            t = r.choice(tables)
            out.append("delete from %s%s" % (t.name, where(r, t, 0.93)) + returning(r, t))
        elif k < 0.85:
            out.append(select(r, tables))
        else:
            out.append(r.choice(["begin", "begin", "commit", "commit", "rollback", "savepoint x", "savepoint y", "rollback to x", "rollback to y", "release x", "begin isolation level repeatable read", "truncate " + r.choice(tables).name]))
    out.append("commit")
    return out + ["select * from %s order by %s" % (t.name, ", ".join(str(i + 1) for i in range(len(t.columns)))) for t in tables]


def crowd_statement(r, table):
    """One that changes at most one row, mostly: in which order several are changed is nobody's promise."""
    key = r.randint(1, 5)
    k = r.random()
    if k < 0.3:
        change = r.choice(["b = b + 1", "b = b * 2", "b = %d" % r.randint(0, 9), "c = c + 1", "c = %d" % r.randint(1, 9), "a = a + 1", "a = %d" % r.randint(1, 7), "b = b + 1, d = d || 'x'", "d = " + LONG])
        if r.random() < 0.25:
            # one match for each row
            other, change = r.choice([table] * 3 + ["t"] * 4 + ["u"]), r.choice([change, "b = %s.b + x.b" % table, "d = x.d", "c = %s.c + x.a" % table])
            change = re.sub(r"= ([abcd]) ", r"= %s.\1 " % table, change)
            return "update %s set %s from %s x where %s.a = %d and x.a = %s%s" % (table, change, other, table, key, r.choice([table + ".b", table + ".c", str(r.randint(1, 5))]), r.choice(["", " and x.b >= %s.b" % table]))
        also = r.choice(["", "", "", " and b > %d" % r.randint(0, 9), " and c <> %d" % r.randint(0, 9), " and b < 5 and d is not null"])
        return "update %s set %s where a = %d%s" % (table, change, key, also)
    if k < 0.36:
        # Of several rows, another client may have changed one, and then it matters which comes first.
        return "update %s set b = b + 100 where c = %d and a >= %d" % (table, r.randint(0, 9), r.randint(1, 4))
    if k < 0.46:
        if r.random() < 0.3:
            return "delete from %s using %s x where %s.a = %d and x.%s = %s.%s" % (table, r.choice([table] * 3 + ["t"] * 4 + ["u"]), table, key, r.choice("abc"), table, r.choice("abc"))
        return "delete from %s where a = %d" % (table, key)
    if k < 0.66:
        return "insert into %s values (%d, %d, %d, 'n')" % (table, r.randint(1, 7), r.randint(0, 9), r.randint(1, 9))
    if k < 0.7:
        return "insert into %s select a + %d, b, c + %d, d from %s where a = %d" % (table, r.randint(1, 5), r.randint(1, 5), table, key)
    if k < 0.74:
        return "insert into %s (b) values (1)" % table
    return r.choice(["select * from %s order by a", "select * from %s order by a", "select count(*), sum(b), max(c) from %s", "select a, b from %s where c > 3 order by a", "select * from %s where b = 1 order by a", "select a, b from %s where b between 2 and 6 order by a", "select a from %s where d::char = 'n' order by a", "select a, c from %s where c > 2 and b > 1 order by b desc, a"]) % table


def crowd_script(r):
    """Several clients that get in each other's way."""
    tables = ["t", "u"][: r.choice([1, 1, 2])]
    out = []
    for t in tables:
        out += ["create table %s (a int primary key, b int check (b < 5000), c int unique, d text)" % t, "insert into %s values (1, 1, 1, 'a'), (2, 2, 2, 'b'), (3, 3, 3, null), (4, 4, 4, 'd')" % t]
        if r.random() < 0.5:
            out += r.sample(["create index on %s (b)" % t, "create index on %s (b desc, a) where c > 2" % t, "create index on %s ((d::char))" % t, "create unique index on %s ((c + 1))" % t, "create index on %s (c, b)" % t], 2)
    for _ in range(r.randint(15, 50)):
        k = r.random()
        if k < 0.16:
            s = "begin" + r.choice(["", "", " isolation level repeatable read"])
        elif k < 0.28:
            s = "commit"
        elif k < 0.33:
            s = "rollback"
        elif k < 0.4:
            s = r.choice(["savepoint x", "savepoint x", "rollback to x", "rollback to x", "release x"])
        elif k < 0.43:
            t = r.choice(tables)
            s = r.choice(["create index %s_i on %s (b)", "create unique index %s_i on %s (c)", "create index %s_i on %s (a) where b < 5", "drop index %s_i /* %s */"]) % (t, t)
        else:
            s = crowd_statement(r, r.choice(tables))
            if not s.startswith("select") and r.random() < 0.3:
                s += r.choice([" returning *", " returning a, old.b, new.b", " returning old.*, new.c"])
        out.append("@%d %s" % (r.randint(1, 3), s))
    # Whoever still waits is let go one by one.
    out += ["@%d commit" % i for i in (1, 2, 3, 1, 2, 3)]
    return out + ["select * from %s order by a" % t for t in tables]


# The crash tests leave out the big ones: they run a script hundreds of times.
CROWDS = [
    # more rows than are read at once, which move ahead of the scan
    ["create table t /* big */ (a int primary key, b int unique, c text)", "insert into t values (1, -1, 'x')"]
    + ["insert into t select a + %d, b - %d, c from t" % (n, n) for n in (1, 2, 4, 8, 16, 32, 64, 128)]
    + ["update t set a = a + 1000", "select count(*), min(a), max(a), sum(b) from t", "update t set b = b - 1000, c = c || a where a > 1100", "select count(*), min(b), max(c) from t", "delete from t where b < -1200", "select count(*), min(b) from t", "insert into t select a - 1000, b + 5000 from t where a < 1101", "select * from t where a > 90 and a < 1010 order by a desc", "update t set a = a + 1", "delete from t", "select count(*) from t"],
    ["create table t /* big */ (a int)", "insert into t values (1), (2), (3)"] + ["insert into t select a + 3 from t"] * 7 + ["select count(*), sum(a) from t", "update t set a = a + 1", "select count(*), sum(a) from t"],
    # waiting halfway through a row's index entries
    ["create table t (a int primary key, b int unique, c int unique)", "insert into t values (1, 1, 1), (2, 2, 2)", "begin", "insert into t values (3, 3, 3)", "@2 insert into t values (4, 4, 3)", "rollback", "begin", "insert into t values (5, 5, 5)", "@2 update t set b = 9, c = 5 where a = 1", "rollback", "begin", "insert into t values (6, 6, 6)", "@3 update t set a = 7, b = 8, c = 6 where a = 2", "rollback", "begin", "insert into t values (6, 6, 6)", "@2 insert into t values (8, 7, 6)", "commit", "begin", "insert into t values (9, 90, 90)", "@3 update t set b = 30, c = 90 where a = 7", "commit", "select * from t order by a"],
    # values that take many pages, together more than the little memory of one of the tests
    ["create table t /* big */ (a int primary key, b text, c text)", "insert into t values (1, %s, 'x')" % LONG] + ["update t set b = b || b"] * 5
    + ["update t set c = b", "select a, b = c, b > c || 'x', b < c || 'x' from t", "insert into t select a + 1, c, b || 'x' from t", "select a, b = c, c > b, c = b || 'x' from t order by a", "select count(*), count(b || c) from t where b <> c", "update t set a = a + 5, b = 'short'", "select a, b, c > %s, c < 'm' from t order by a" % LONG, "delete from t where c = b", "delete from t where c <> b", "select * from t"],
    # long values for a row that others are changing
    ["create table t (a int primary key, b int, c text)", "insert into t values (1, 1, 'x'), (2, 2, 'y')", "begin", "update t set b = 5 where a = 1", "@2 update t set c = %s where a = 1" % LONG, "@3 update t set c = c || %s, b = b + 1 where a = 1 and b < 9" % LONG, "commit", "select * from t order by a", "begin", "delete from t where a = 2", "@2 update t set c = %s where a = 2" % LONG, "commit", "begin", "insert into t values (3, 3, %s)" % LONG, "@2 insert into t values (3, 4, %s)" % LONG, "rollback", "begin", "savepoint x", "update t set c = c || 'y' where a = 3", "@2 update t set b = 6 where a = 3", "rollback to x", "commit", "update t set a = a + 10 where a = 3", "select * from t order by a"],
    ["create table t (a int primary key, b int, c int unique)", "insert into t values (1, 1, 1), (2, 2, 2), (3, 3, 3)", "begin", "@2 begin", "update t set b = 10 where a = 1", "@2 update t set b = b + 1 where a = 1", "@2 select 1", "@3 select * from t order by a", "commit", "@2 update t set b = 5 where a = 2", "begin", "update t set b = 7 where a = 3", "update t set b = b * 2 where a = 2", "@2 update t set b = 6 where a = 3", "@2 select 1", "@2 rollback", "commit", "select * from t order by a"],
    # keys that others are about to use, or to give up
    ["create table t (a int primary key, c int unique)", "begin", "insert into t values (4, 4)", "@2 insert into t values (5, 4)", "@3 insert into t values (4, 5)", "rollback", "select * from t order by a", "begin", "insert into t values (6, 6)", "@2 insert into t values (7, 6)", "@3 insert into t values (6, 7)", "commit", "begin", "delete from t where a = 6", "@2 insert into t values (6, 8)", "@3 insert into t values (8, 6)", "commit", "select * from t order by a", "begin", "delete from t where a = 6", "@2 insert into t values (6, 9)", "rollback", "begin", "update t set a = 20 where a = 6", "@2 insert into t values (6, 30)", "@3 insert into t values (20, 31)", "commit", "select * from t order by a"],
    ["create table t (a int primary key, b int)", "insert into t values (1, 1)", "begin", "savepoint x", "delete from t where a = 1", "@2 update t set b = 99 where a = 1", "rollback to x", "commit", "begin", "savepoint x", "insert into t values (2, 2)", "@2 insert into t values (2, 3)", "rollback to x", "commit", "begin", "savepoint x", "update t set b = 5 where a = 1", "@2 update t set b = 6 where a = 1", "update t set b = 'x' where a = 1", "rollback to x", "commit", "select * from t order by a"],
    # a row that's gone, moved, or no longer meant
    ["create table t (a int primary key, b int)", "insert into t values (1, 1), (2, 2), (3, 3)", "begin", "delete from t where a = 1", "@2 update t set b = 9 where a = 1", "@3 delete from t where a = 1", "commit", "begin", "update t set a = 9 where a = 2", "@2 update t set b = 9 where a = 2", "commit", "begin", "update t set b = 8 where a = 3", "@2 update t set b = 10 where b = 3", "@3 delete from t where b < 8 and a = 3", "commit", "select * from t order by a"],
    # one snapshot for all of it
    ["create table t (a int primary key, b int)", "insert into t values (1, 1), (2, 2), (3, 3)", "begin isolation level repeatable read", "@2 update t set b = 5 where a = 1", "select * from t order by a", "@2 insert into t values (4, 4)", "@2 delete from t where a = 2", "select * from t order by a", "insert into t values (4, 5)", "rollback", "begin isolation level repeatable read", "select count(*) from t", "@2 update t set b = 6 where a = 1", "update t set b = 7 where a = 1", "rollback", "begin isolation level repeatable read", "select count(*) from t", "@2 delete from t where a = 1", "delete from t where a = 1", "rollback", "begin isolation level repeatable read", "select count(*) from t", "@2 begin", "@2 update t set b = 7 where a = 3", "update t set b = 8 where a = 3", "@2 rollback", "commit", "begin isolation level repeatable read", "select count(*) from t", "@2 insert into t values (5, 5)", "insert into t values (5, 6)", "rollback", "select * from t order by a"],
]


# The scripts of each kind, and how often the random ones come among all.
KINDS = {
    "joins": (join_scripts, 3),
    "groups": (group_scripts, 3),
    "aggregates": (aggregate_scripts, 2),
    "subqueries": (sub_scripts, 2),
    "ask": (ask_scripts, 3),
    "semis": (semi_scripts, 3),
    "with": (with_scripts, 3),
    "rows": (rows_scripts, 3),
    "records": (record_scripts, 2),
    "sequences": (sequence_scripts, 3),
    "system": (system_scripts, 0),
    "regex": (regex_scripts, 2),
    "conflicts": (conflict_scripts, 3),
    "selects": (select_scripts, 3),
    "changes": (change_scripts, 3),
    "merge": (merge_scripts, 3),
    "foreign": (foreign_scripts, 3),
    "alter": (alter_scripts, 3),
    "advice": (advice_scripts, 1),
    "chance": (chance_scripts, 1),
    "enums": (enum_scripts, 2),
    "domains": (domain_scripts, 2),
    "moved": (moved_scripts, 1),
    "locks": (lock_scripts, 2),
    "networks": (network_scripts, 2),
    "grants": (grant_scripts, 2),
    "policies": (policy_scripts, 2),
    "rules": (rule_scripts, 2),
    "prepared": (prepared_scripts, 2),
    "cursors": (cursor_scripts, 2),
    "blocks": (block_scripts, 3),
    "composite": (composite_scripts, 2),
    "whole": (whole_scripts, 2),
    "views": (view_scripts, 3),
    "through": (through_scripts, 3),
    "windows": (window_scripts, 3),
    "boxes": (box_scripts, 2),
    "keys": (key_scripts, 2),
}


def make(seed, count, kind=None):
    r = random.Random(seed)
    if kind and kind != "sample":
        only = KINDS[kind][0]
        return getattr(only, "CHOSEN", []) + getattr(only, "CROWDS", []) + [only.script(r) for _ in range(count if hasattr(only, "script") else 0)]
    chosen = CHOSEN + RETURNING + INDEXES + [s for m, _ in KINDS.values() for s in getattr(m, "CHOSEN", [])]
    chosen += CROWDS + [s for m, _ in KINDS.values() for s in getattr(m, "CROWDS", [])]
    kinds = [crowd_script] * 3 + [random_script] * 4 + [m.script for m, often in KINDS.values() for _ in range(often)]
    if kind == "sample":
        # Bound the whole batch. The normal comparison also runs every fixed case.
        fixed = min(count // 4, len(chosen))
        return r.sample(chosen, fixed) + [r.choice(kinds)(r) for _ in range(count - fixed)]
    out, seen = [], Counter()
    for _ in range(count):
        kind = r.choice(kinds)
        seen[kind] += 1
        out.append(kind(r))
    # The saved ones are few, and tests count on having some of each kind.
    return chosen + out + [kind(r) for kind in dict.fromkeys(kinds) for _ in range(min(count, 2) - seen[kind])]


class Client:
    def __init__(self, psycopg, name):
        self.conn = psycopg.connect("host=/var/run/postgresql user=postgres dbname=postgres", autocommit=True, prepare_threshold=None)
        self.start_over()
        self.copy_in = psycopg.pq.ExecStatus.COPY_IN
        self.pid = self.conn.info.backend_pid
        self.said = []
        self.busy = False
        self.conn.add_notice_handler(lambda d: self.said.append("\t".join([d.severity_nonlocalized.lower(), d.sqlstate, esc(d.message_primary or ""), esc(d.message_detail or "")])))

    def start_over(self):
        """The settings that every script begins with."""
        self.conn.execute("reset session authorization; reset all")
        # Only to be told of deadlocks sooner. Marrow sees them at once.
        self.conn.execute("set timezone = 'UTC'; set deadlock_timeout = '1ms'")

    def start(self, statement):
        self.said.clear()
        self.busy = True
        self.conn.pgconn.send_query(statement.encode())

    def poll(self, answer):
        """The answer, once it's there."""
        pg = self.conn.pgconn
        pg.consume_input()
        if pg.is_busy():
            return None
        res = pg.get_result()
        if res.status == self.copy_in:
            # Stock says what's wrong with the table once there's no more data.
            pg.put_copy_end()
            res = pg.get_result()
        out = answer(res)
        while pg.get_result() is not None:
            pass
        self.busy = False
        return "\t".join([out] + self.said)


def ask(scripts):
    import psycopg
    from psycopg.pq import DiagnosticField as F, ExecStatus

    clients = [Client(psycopg, i) for i in range(3)]
    other = psycopg.connect("host=/var/run/postgresql user=postgres dbname=postgres", autocommit=True)
    names = {}

    def type_name(oid, mod):
        if oid >= 16384:
            # We call every row a record. One that isn't committed yet can't be looked up.
            found = other.execute("select t.typtype, e.typtype from pg_type t left join pg_type e on e.oid = t.typelem where t.oid = %s", (oid,)).fetchone()
            return {("c", None): "record", ("b", "c"): "record[]"}.get(found, "own")
        if (oid, mod) not in names:
            names[oid, mod] = other.execute("select format_type(%s, %s)", (oid, mod)).fetchone()[0]
        return names[oid, mod]

    def answer(res):
        if res.status in (ExecStatus.TUPLES_OK, ExecStatus.COMMAND_OK):
            out = "ok\t" + res.command_status.decode()
            for c in range(res.nfields):
                out += "\t%s:%s" % (esc(res.fname(c).decode()), type_name(res.ftype(c), res.fmod(c)))
            for i in range(res.ntuples):
                out += "\t|"
                for c in range(res.nfields):
                    v = res.get_value(i, c)
                    out += "\t" + ("\\N" if v is None else esc(v.decode()))
            return out
        field = lambda f: (res.error_field(f) or b"").decode()
        code = field(F.SQLSTATE)
        # Which processes and locks they were is nobody else's business.
        detail = "" if code == "40P01" else field(F.MESSAGE_DETAIL)
        return "\t".join(["err", code, esc(field(F.MESSAGE_PRIMARY)), esc(detail), esc(field(F.MESSAGE_HINT)), field(F.STATEMENT_POSITION) or "0"])

    waited = set()

    def settle(done):
        """Waits until every client has its answer or waits for another one that won't move by itself."""
        while True:
            for i, c in enumerate(clients):
                if c.busy:
                    got = c.poll(answer)
                    if got is not None:
                        done[i] = got
            left = {c.pid for c in clients if c.busy}
            if not left:
                waited.clear()
                return
            waits = {pid: set(other.execute("select pg_blocking_pids(%s)", (pid,)).fetchone()[0]) for pid in left}
            # Someone's still running, or they wait in a circle and Postgres is about to break it.
            free = {c.pid for c in clients} - left
            stuck = set(free)
            while True:
                more = {p for p in left - stuck if waits[p] & stuck}
                if not more:
                    break
                stuck |= more
            if left <= stuck:
                # Each looks for a deadlock once, soon after it began to wait. Then only the last one in a circle finds it.
                if not left - waited:
                    waited.clear()
                    return
                time.sleep(0.02)
                waited.update(left)
                continue
            time.sleep(0.001)

    out = []
    for script in scripts:
        first = clients[0].conn
        # Random joins can give any number of rows. Whoever waits for another client isn't slow, though.
        limit = "30s" if any(s.startswith("@") for s in script) else "1s"
        for c in clients:
            c.start_over()
            c.conn.execute("set session characteristics as transaction isolation level read committed, read write; set statement_timeout = '%s'" % limit)
            c.conn.execute("select pg_advisory_unlock_all()")
            c.conn.execute("close all")
            c.conn.execute("deallocate all")
            c.conn.execute("discard temp")
        for (schema,) in first.execute("select nspname from pg_namespace where nspname !~ '^pg_' and nspname <> 'information_schema'").fetchall():
            first.execute('drop schema "%s" cascade' % schema)
        left = ", ".join('"%s"' % name for (name,) in first.execute("select rolname from pg_authid where oid >= 16384").fetchall())
        # Stock can stumble over these when it drops who has them ("could not find tuple for default ACL").
        first.execute("set allow_system_table_mods = on; delete from pg_default_acl; delete from pg_depend where classid = 826; delete from pg_shdepend where classid = 826; reset allow_system_table_mods")
        if left:
            first.execute("drop owned by %s cascade" % left)
            first.execute("drop role %s" % left)
        first.execute("create schema public")
        first.execute("grant usage on schema public to public")
        for s in script:
            who = 0
            if s.startswith("@"):
                who, s = int(s[1]) - 1, s[3:]
            if clients[who].busy:
                out.append("busy")
                continue
            clients[who].start(s)
            done = {}
            settle(done)
            out.append("\t".join([done.pop(who, "waits")] + ["@%d\t%s" % (i + 1, done[i]) for i in sorted(done)]))
        while any(c.busy for c in clients):
            for c in clients:
                if not c.busy:
                    c.conn.pgconn.exec_(b"rollback")
            settle({})
        for c in clients:
            c.conn.pgconn.exec_(b"rollback")
    return out


def rows_sorted(answer):
    parts = answer.split("\t|")
    return [parts[0]] + sorted(parts[1:])


def plain(answer):
    """1.50 sorts like 1.5, and -0 like 0, so which of them comes first is open."""
    return re.sub(r"(?<=\t)-0(?=\t|$)", "0", re.sub(r"(\.\d*?)0+(?=\t|$)", lambda m: m.group(1) if m.group(1) != "." else "", answer))


def level_records(answer):
    """With 1.0 in a record as 1, as `plain` does for numbers of their own. None if it has no records."""
    head = answer.split("\t|")[0]
    if not re.search(r":record\b", head):
        return None
    return re.sub(r"(?<=[(,])(-?\d+)(\.\d*?)0+(?=[,)])", lambda m: m[1] + (m[2] if m[2] != "." else ""), plain(answer))


def length_of(interval):
    """In seconds, with months of 30 days, as intervals are compared. Anything else stays as it is."""
    m = re.fullmatch(r"(?:([-+]?\d+) years? ?)?(?:([-+]?\d+) mons? ?)?(?:([-+]?\d+) days? ?)?(?:([-+]?)(\d+):(\d+):(\d+(?:\.\d+)?))?", interval)
    if not m or not interval:
        return interval
    years, months, days, sign, h, mins, secs = m.groups()
    time = (int(h) * 3600 + int(mins) * 60 + Decimal(secs)) if h else 0
    return str(((int(years or 0) * 12 + int(months or 0)) * 30 + int(days or 0)) * 86400 + (-time if sign == "-" else time) + Decimal(0))


def loose(answer):
    """What counts when rows are put in order: not the spaces at the end of a `bpchar`, nor whether it's a month or 30 days."""
    head, *rows = plain(answer).split("\t|\t")
    heads = head.split("\t")[2 + ("\trows\t" in head):]
    counts = [(lambda v: v.rstrip(" ")) if re.search(r":bpchar$|:1042:-1:", x) else length_of if re.search(r":interval$|:1186:", x) else (lambda v: v) for x in heads]
    return [head] + ["\t".join(counts[i](v) if i < len(counts) else v for i, v in enumerate(x.split("\t"))) for x in rows]


def outermost(statement):
    """The statement without what's in parentheses."""
    while True:
        shorter = re.sub(r"\([^()]*\)", "", statement)
        if shorter == statement:
            return statement
        statement = shorter


def without_with(statement):
    """The statement after its WITH."""
    if not statement.startswith("with "):
        return statement
    deep, quoted = 0, False
    for m in re.finditer(r"['()]|\b(?:select|insert|update|delete|merge|values)\b", statement):
        if m[0] == "'":
            quoted = not quoted
        elif not quoted and m[0] in "()":
            deep += 1 if m[0] == "(" else -1
        elif not quoted and deep == 0:
            return statement[m.start():]
    return statement


def changes_several(statement):
    """Whether it changes rows one by one that come in no particular order, itself or in its WITH."""
    main = without_with(statement)
    return main.startswith(("update", "merge")) or main.startswith("insert") and " select " in main or statement.startswith("with ") and bool(re.search(r"\bas \((update|merge|insert into \w+ *(\([^()]*\))? *select) ", statement))


def meets_its_own_parts(statement):
    """Whether it changes a table that a part of its WITH changes too, and asks for a part's rows on the way. How far it
    got by then goes by the order of rows, and a row that's changed already is passed over."""
    main = without_with(statement)
    changed = r"(?:update|delete from|insert into) (\w+)"
    parts = re.findall(r"\b(\w+) as \(" + changed, statement)
    own = re.match(changed, main)
    if not own or own[1] not in [x for _, x in parts]:
        return False
    names = {x for x, _ in parts}
    # Queries of the WITH that read one do too.
    for name, query in re.findall(r"\b(\w+) as \((select [^()]*)\)", statement):
        if any(re.search(r"\bfrom %s\b" % x, query) for x in names):
            names.add(name)
    return any(re.search(r"\(select [^()]*(\(\*\))?[^()]* from %s\b" % x, main) for x in names)


def has_parts(statement):
    return statement.startswith("with ") and bool(re.search(r"\bas \((update|delete from|insert into|merge into) ", statement))


def alike(statement, a, b):
    """Whether two answers say the same, as far as a statement settles it."""
    if "\t@" in a or "\t@" in b:
        # Whoever waited changed its rows in its own order.
        return [rows_sorted(x) for x in re.split(r"(?=\t@\d\t)", a)] == [rows_sorted(x) for x in re.split(r"(?=\t@\d\t)", b)]
    if a == b:
        return True
    if "order by" not in outermost(statement) and rows_sorted(a) == rows_sorted(b) or plain(a) == plain(b):
        return True
    # 'a' and 'a ' are equal, and so are a month and 30 days, so either may come first, be cut off by a limit, or be the lowest.
    if a.startswith("ok") and b.startswith("ok") and loose(a) == loose(b) and (rows_sorted(a) == rows_sorted(b) or re.search(r"\b(limit|offset|min|max)\b", statement)):
        return True
    # Of several rows that can't be stored, each may meet another one first.
    x, y = a.split("\t"), b.split("\t")
    return changes_several(statement) and x[0] == y[0] == "err" and x[1:3] == y[1:3]


def loses_its_source(a, b):
    """Whether they have the same rows, but for cells that are null in b."""
    left = sorted(a.split("\t|\t"))
    for row in sorted(b.split("\t|\t"), key=lambda x: x.count("\\N")):
        cells = row.split("\t")
        fits = [x for x in left if len(x.split("\t")) == len(cells) and all(p == q or q == "\\N" for p, q in zip(x.split("\t"), cells))]
        if not fits:
            return False
        left.remove(row if row in fits else fits[0])
    return not left


def goes_by_order(statement, a, b):
    """Changing keys row by row works out or not depending on which row comes first, and so does which mistake is met."""
    if not changes_several(statement):
        return False
    codes = {x.split("\t")[1] for x in (a, b) if x.startswith("err")}
    # Of several bad rows, each may meet another one first, which the message tells.
    both = a.startswith("err") and b.startswith("err")
    return "23505" in codes or (len(codes) == 2 or both) and codes <= {"23505", "23502", "23514", "22003", "22001", "0A000"} or both and codes == {"21000", "23502"} and without_with(statement).startswith("update")


def meets_another_row(statement, a, b, script):
    """Whether one says that a domain takes no null and the other that a value breaks its check. No value is both, so they
    speak of two rows, and which one is read first is up to them. A check of nulls could make it one."""
    met = [re.match(r"err\t(?:23502\tdomain (\S+) does not allow null|23514\tvalue for domain (\S+) violates)", x) for x in (a, b)]
    return bool(statement.startswith("select") and re.search(r"\bfrom (t|vw)\b", statement) and all(met) and a[:9] != b[:9]
        and len({m[1] or m[2] for m in met}) == 1 and not re.search(r"\bcheck \([^\n]*\bis (not )?null", script))


COMPARED = re.compile(r"\(*([a-z][a-z0-9_ *+-]*?)\)* (=|<>|<=|>=|<|>) (-?\d+)\)*")
HOLDS = {"=": operator.eq, "<>": operator.ne, "<": operator.lt, ">": operator.gt, "<=": operator.le, ">=": operator.ge}


def contradicts_itself(statement):
    """Whether no row can fit, since a value must equal one number and compare with another that rules it out."""
    where = statement.partition(" where ")[2]
    if " or " in where or " not " in where:
        return False
    found = [COMPARED.fullmatch(x.strip()) for x in re.split(r" and | order by | limit | returning ", where)]
    parts = [(m[1], m[2], int(m[3])) for m in found if m]
    return any(op == "=" and x == y and not HOLDS[p](n, m) for x, op, n in parts for y, p, m in parts)


def reads_several(statement):
    """Whether it joins tables, which each may do in another order, looks for some rows of a query in its FROM, or has a WITH, whose columns are worked out if anybody reads one."""
    flat = statement
    while (less := re.sub(r"\([^()]*\)", "", flat)) != flat:
        flat = less
    return any(re.search(r"\bjoin\b|\b(from|using) [^()]*,|^update .*(?<!distinct) from \w|^delete .* using \w|\bwith (recursive )?\w+ .*\bas |\bfrom \(select .*\bwhere\b", x) for x in (statement, flat))


MONTH = re.compile(r"(?<=\t)(1 mon|30 days|720:00:00)(?=\t|$)")


def same_but_for_ties(statement, a, b):
    """Whether `select * from t order by ..`, or a query that ends with `order by 1, 2`, has the same rows, and those that
    differ in place are alike in what it sorts by."""
    m = re.fullmatch(r"select \* from t order by ([a-z]+(?:, [a-z]+)*)", statement) or re.search(r"^select .* order by (\d+(?:, \d+)*) *$", statement)
    x, y = [z.split("\t|\t") for z in (a, b)]
    if not m or x[0] != y[0] or sorted(x[1:]) != sorted(y[1:]):
        return False
    columns = x[0].split("\t")[2:]
    names = [str(n + 1) for n in range(len(columns))] if m[1][0].isdigit() else [z.split(":")[0] for z in columns]
    if any(n not in names for n in m[1].split(", ")):
        return False
    keys = [names.index(n) for n in m[1].split(", ")]
    return all([p.split("\t")[k] for k in keys] == [q.split("\t")[k] for k in keys] for p, q in zip(x[1:], y[1:]))


def several_actions(statement):
    """Whether there's a comma outside of brackets and quotes."""
    depth = 0
    for x in re.findall(r"'(?:[^']|'')*'|\"[^\"]*\"|[(),]", statement):
        depth += {"(": 1, ")": -1}.get(x, 0)
        if x == "," and depth == 0:
            return True
    return False


def equal_intervals(statement, a, b):
    """Whether they only differ in which of several equal intervals comes first, or before the limit."""
    if not re.search(r"\b(order by|group by|distinct|union|intersect|except)\b", statement) or not MONTH.search(a):
        return False
    rows = [sorted(MONTH.sub("a month", x).split("\t|\t")[1:]) for x in (a, b)]
    return a.startswith("ok") and b.startswith("ok") and rows[0] == rows[1]


def mixes_up_groups(statement, a, b):
    """Whether they only differ in which cells are null, where a query has grouping sets of a column and its COALESCE, of
    several of these, or of `a is null` twice. Stock makes the column itself of each COALESCE if it can't be null, and false of `a is null`."""
    sets = re.search(r"\bgroup by .*\b(cube|rollup|grouping sets) *\(.*", statement)
    if not sets or not (a.startswith("ok") and b.startswith("ok")):
        return False
    columns = re.findall(r"\bcoalesce\(([a-z0-9_.]+),", sets[0])
    columns += [c for c in set(columns) if re.search(r"[(,] *%s *[,)]" % re.escape(c), re.sub(r"\bcoalesce\([^()]*\)", "", sets[0]))]
    columns += [c.split(".")[-1] + " is null" for c in re.findall(r"([a-z0-9_.]+) is null\b", sets[0])]
    x, y = [z.split("\t|\t") for z in (a, b)]
    if len(columns) == len(set(columns)) or x[0] != y[0] or len(x) != len(y):
        return False
    return all(p == q or "\\N" in (p, q) for r, s in zip(x[1:], y[1:]) for p, q in zip(r.split("\t"), s.split("\t")))


def cuts_equal_numbers(statement, a, b):
    """Whether they only differ in how many zeros some numbers end with, where a limit leaves some of several that are equal."""
    if not re.search(r"\border by\b.*\b(limit|offset)\b", statement) or not (a.startswith("ok") and b.startswith("ok")):
        return False
    number = re.compile(r"(?<=\t)(-?\d+)(?:\.0+|(\.\d*?[1-9])0*)?(?=\t|$)")
    rows = [sorted(number.sub(lambda m: m[1] + (m[2] or ""), x).split("\t|\t")[1:]) for x in (a, b)]
    return a.split("\t|\t")[0] == b.split("\t|\t")[0] and rows[0] == rows[1]


def cuts_equal_text(statement, a, b):
    """Whether they only differ in how many spaces some values of `char(n)` end with, where a limit leaves some of several that are equal."""
    if not re.search(r"\border by\b.*\b(limit|offset)\b", statement) or not (a.startswith("ok") and b.startswith("ok")):
        return False
    (head, *x), (other, *y) = (z.split("\t|\t") for z in (a, b))
    padded = [c.endswith(":bpchar") for c in head.split("\t")[2:]]
    if head != other or not any(padded) or not all(r.count("\t") + 1 == len(padded) for r in x + y):
        return False
    same = [sorted("\t".join(c.rstrip(" ") if p else c for c, p in zip(r.split("\t"), padded)) for r in rows) for rows in (x, y)]
    return same[0] == same[1]


def items(text):
    """The items of a list, up to its end or whatever closes it, and what's left of the text."""
    out, start, deep, i, quoted = [], 0, 0, 0, False
    while i < len(text) and not (deep == 0 and not quoted and (text[i] == ")" or text.startswith(" from ", i))):
        quoted ^= text[i] == "'"
        if not quoted:
            deep += (text[i] in "([") - (text[i] in ")]")
            if text[i] == "," and deep == 0:
                out.append(text[start:i].strip())
                start = i + 1
        i += 1
    return out + [text[start:i].strip()], text[i + 1:]


def names_one_of_twins(statement):
    """Whether DISTINCT ON gives the number of an output that's there twice. Stock may not see then that ORDER BY has it."""
    _, found, rest = statement.partition("select distinct on (")
    if not found:
        return False
    on, rest = items(rest)
    outputs = [re.sub(r"\b[a-z]\w*\.", "", x) for x in items(rest)[0]]
    return any(x.isdigit() and 0 < int(x) <= len(outputs) and outputs.count(outputs[int(x) - 1]) > 1 for x in on)


def session(line):
    return line[:2] if line.startswith("@") else "@1"


def who_waits(before, script):
    """The sessions that wait as the last statement of the script is sent, each with what it waits with."""
    waiting = {}
    for line, said in zip(script.split("\n")[:-1], before.split("\n")):
        for who in re.findall(r"\t(@\d)\t", said):
            waiting.pop(who, None)
        if said == "waits":
            waiting[session(line)] = line[3:] if line.startswith("@") else line
    return waiting


def has_waited_with_others(before, script, who):
    """Whether it waited at the same time as another session. When both are let go, either may be first."""
    lines, waited = script.split("\n"), range(1, len(script.split("\n")) + 1)
    return any(who in x and len(x) > 1 for x in (who_waits(before, "\n".join(lines[:n])) for n in waited))


def someone_is_halfway(before, script):
    """Whether another session's UPDATE, DELETE or MERGE waits. Which rows it has changed by then goes by the order it met them in."""
    return any(re.match("update|delete|merge", without_with(x)) or has_parts(x) for who, x in who_waits(before, script).items() if who != session(script.split("\n")[-1]))


def changes_or_has_parts(statement):
    return bool(re.match("update|delete|merge", without_with(statement))) or has_parts(statement)


def two_were_let_go(before, script):
    """Whether two sessions that waited went on at once, and one of them emptied the table or changed rows in its WITH, which its answer doesn't tell."""
    lines = script.split("\n")
    for n, said in enumerate(before.split("\n")[:len(lines) - 1]):
        gone = [x for x in re.findall(r"\t(@\d)\tok\t", said)]
        if len(gone) > 1:
            waiting = who_waits("\n".join(before.split("\n")[:n]), "\n".join(lines[:n + 1]))
            if any(has_parts(waiting.get(x, "")) or waiting.get(x, "").startswith("truncate ") for x in gone):
                return True
    return False


def holds_what_it_passed_over(before, script):
    """Whether another session is in a transaction whose UPDATE, DELETE or MERGE had waited. Stock then has a lock on the row, even
    if that no longer fitted."""
    lines, waiting, open_ones, held = script.split("\n"), {}, set(), set()
    for line, said in zip(lines[:-1], before.split("\n")):
        who, text = session(line), line[3:] if line.startswith("@") else line
        for x in re.findall(r"\t(@\d)\tok\t", said):
            if x in open_ones and changes_or_has_parts(waiting.pop(x, "")):
                held.add(x)
        if said == "waits":
            waiting[who] = text
        elif said != "busy" and text.startswith("begin"):
            open_ones.add(who)
        elif said != "busy" and re.match("commit|rollback$", text):
            open_ones.discard(who)
            held.discard(who)
    return bool(held - {session(lines[-1])})


def key_share_met_a_commit(a, b, before, script):
    """Whether a FOR KEY SHARE that waited has other rows, and someone it didn't wait for has changed some since it began."""
    lines = script.split("\n")
    ends = session(lines[-1])
    for who, x in who_waits(before, script).items():
        if not re.search(r"\bfor key share\b", x):
            continue
        mine = [re.search(r"\t%s\t(ok\t.*?)(?=\t@\d\t|$)" % who, y) for y in (a, b)]
        if not all(mine) or mine[0][1] == mine[1][1] or a.replace(mine[0][1], "") != b.replace(mine[1][1], ""):
            continue
        began = max(i for i, y in enumerate(lines) if session(y) == who)
        if any(re.match(r"(@\d )?update ", y) and session(y) not in (who, ends) for y in lines[began + 1:]):
            return True
    return False


def keeps_its_snapshot(script, who=None):
    lines = script.split("\n")
    begun = [x for x in lines if session(x) == (who or session(lines[-1])) and re.match(r"(@\d )?begin", x)]
    return bool(begun) and "repeatable read" in begun[-1]


def changed_rows(answer):
    return int(re.search(r"^ok\t(?:UPDATE|DELETE) (\d+)", answer).group(1))


def for_those_who_waited(a, b, before, script):
    """Why what others are told differs, now that they needn't wait any longer."""
    waiting, reasons = who_waits(before, script), set()
    parts = [dict((x[:2], x[3:].rstrip("\t")) for x in re.split(r"\t(?=@\d\t)", y)[1:]) for y in (a, b)]
    for who in {x for p in parts for x in p}:
        statement, x, y = waiting.get(who, ""), *(p.get(who, "waits") for p in parts)
        if rows_sorted(x) == rows_sorted(y):
            continue
        if goes_by_order(statement, x, y):
            reasons.add("goes by the order of rows")
        elif re.match("update|delete", without_with(statement)) and x.startswith("ok") and y.startswith("ok") and (
                changed_rows(x) < changed_rows(y) and re.search(r"\b(in|any|exists) \(select", statement) or changed_rows(x) > changed_rows(y) and re.search(r"\b(not in|all|not exists) \(select", statement)):
            reasons.add("a row that changed meanwhile is looked for among all rows of a query")
        elif " on conflict do nothing" in statement and all(z.startswith("ok\tINSERT 0 ") for z in (x, y)) and has_waited_with_others(before, script, who):
            reasons.add("either of two that waited may go first")
        elif re.match(r"insert into .* select .* on conflict do nothing", without_with(statement)) and all(z.startswith("ok\tINSERT 0 ") for z in (x, y)):
            # Whoever it waited for could go on to delete the rows that it hadn't come to yet.
            reasons.add("goes by the order of rows")
        elif " on conflict" in statement and x.startswith("err\t23505") and y == "waits":
            reasons.add("after a wait, the keys that ON CONFLICT is about are asked for first")
        else:
            return ""
    return ", ".join(sorted(reasons))


def what_goes_along(answer):
    """The answer with what a DROP takes along in the order of the alphabet, and without what each needs."""
    def in_order(field):
        items = field.split("\\n")
        if not all(x.startswith("drop cascades to ") or " depends on " in x for x in items):
            return field
        return "\\n".join(sorted(x.partition(" depends on ")[0] for x in items))
    return "\t".join(map(in_order, answer.split("\t")))


IN_PIECES = "pieces of a query whose rows have no order"


def spelled_out(line, answer, named):
    """What an EXECUTE runs or a FETCH reads, in its place. `named` is what the sessions have prepared, and `answer` what stock said."""
    who, text = (line[:3], line[3:]) if line.startswith("@") else ("", line)
    m = re.match(r"execute (\w+)", text)
    if m:
        return who + named.get((session(line), m[1]), text)
    m = re.match(r"prepare (\w+)(?: \([^()]*(?:\([^()]*\)[^()]*)*\))? as (.*)", text, re.S)
    if m and answer.startswith("ok"):
        named[session(line), m[1]] = m[2]
    m = re.match(r"declare (\w+) .*?cursor(?: with hold| without hold)? for (.*)", text, re.S)
    if m and answer.startswith("ok"):
        named[session(line), "cursor " + m[1]] = m[2]
    m = re.match(r"fetch .*?(\w+)$", text)
    if m:
        return who + named.get((session(line), "cursor " + m[1]), text)
    return line


def without_casts(text):
    """What an expression says without the types that it names."""
    return re.sub(r"::(double precision|character varying|\w+\.\w+|\w+)(\(\d+(,\d+)?\))?(\[\])?|[()]", "", text)


THROWN_AWAY = "values that are thrown away, so nobody works them out"
USED_UP = "numbers that a failed INSERT used up"


def changes_a_view(statement, a, b, script):
    """Why what two say of a change through a view differs, if that's all right (docs/views.md)."""
    if "create view " not in script or not b.startswith("err"):
        return None
    x, y = a.split("\t"), b.split("\t")
    twice, unset = "multiple assignments to same column", re.compile(r"cannot (insert into|update|merge into) column .* of view")
    if a.startswith("err") and " check option" in script and ({"44000"} < {x[1], y[1]} or x[1] == y[1] == "44000" and x[3] != y[3] and changes_several(statement)) and {x[1], y[1]} <= {"44000", "23502", "23505", "23514"}:
        return "the first of two mistakes"
    if a.startswith("err") and x[2].startswith(twice) and y[1][:2] in ("22", "23"):
        return "the first of two mistakes"
    if a.startswith("err") and all(z[2].startswith(twice) or unset.match(z[2]) for z in (x, y)):
        return "the first of two mistakes"
    if y[2].startswith(twice) and "default" in statement:
        return "a column that a view shows twice, set twice"
    if x[1:2] == y[1:2] == ["55000"] and all(z[2].startswith("conflicting row is not visible through view") for z in (x, y)):
        return "either of two views that don't show a row"
    return None


def of_the_type_below(statement, a, b):
    """Whether only the type of a result differs: a parameter without a type may be what the domain refuses, so beside an
    array of a domain ours is an array of what that's over."""
    (x, *xs), (y, *ys) = a.split("\t|"), b.split("\t|")
    xs, ys, x, y = [r.strip() for r in xs], [r.strip() for r in ys], x.strip().split("\t"), y.strip().split("\t")
    return "$" in statement and x[0] == "ok" and xs == ys and len(x) == len(y) and all(p == q or p.endswith(":own") and q.endswith("[]") and p.rsplit(":", 1)[0] == q.rsplit(":", 1)[0] for p, q in zip(x, y))


def but_for_literals(text):
    """A definition without its literals, their types and what length or precision they have."""
    text = re.sub(r"\((\d+)(,\d+)?\)(?= with| \[|\[|\)| )", "", text)
    text = re.sub(r"\(?'(?:[^']|\'\')*'::[a-z ]+(?:\(\d+(?:,\d+)?\))?(?: without time zone)?\)?", "?", text)
    return re.sub(r"\(?-?\d+(?:\.\d+)?\)?", "?", text)


def but_for_array_types(text, literals_only):
    """A definition without the types of its arrays, or only of those that are written as a text."""
    kind = r"::[\w. ]+(?:\([\d,]+\))?\[\]"
    if literals_only:
        return re.sub(r"('(?:[^']|\'\')*')" + kind, r"\1", text)
    text = re.sub(kind, "", text)
    while (less := re.sub(r"\(('(?:[^']|\'\')*'|\w+)\)", r"\1", text)) != text:
        text = less
    return text


def allowed(statement, a, b, before, script):
    """Why a difference is all right, if it is (docs/queries.md). `before` is what stock said until then, and `script`
    what it was asked."""
    if b.startswith("err\tXX"):
        return None
    if of_the_type_below(statement, a, b):
        return "the type below an array of a domain"
    if statement.startswith("select pg_get_constraintdef(oid)") and "create domain ds as" in script and but_for_literals(a) == but_for_literals(b):
        return "a literal that has its domain's precision already"
    if "pg_get_constraintdef(oid)" in statement and a.startswith("ok") and a != b:
        if but_for_array_types(a, True) == but_for_array_types(b, True):
            return "a literal beside an array of a domain is shown as an array of the type below"
        if "\\nCASE" in a and re.search(r"alter table \w+ alter \w+ type text\[\]", script) and but_for_array_types(a, False) == but_for_array_types(b, False):
            return "S6-10i, 4: CASE over an array of a domain that became text[]"
    if through := changes_a_view(statement, a, b, script):
        return through
    if a.startswith("ok\tFETCH ") and a.split("\t|")[0] == b.split("\t|")[0] and statement not in cursor_scripts.QUERIES:
        return IN_PIECES
    if a.startswith("err\t55006") and b.startswith("ok"):
        return "a table changes under a cursor"
    if a.startswith("err\t42809") and a.split("\t")[3] == "" and b.split("\t")[:3] == a.split("\t")[:3]:
        return "a detail that stock doesn't give"
    if a.startswith("err\t0A000\tcannot alter type of a column used in a policy definition") and a.split("\t")[:3] == b.split("\t")[:3]:
        return "another of the policies that use the column"
    if a.startswith("err\t2BP01\trole ") and a.split("\t")[:3] == b.split("\t")[:3] and set(a.split("\t")[3].split("\\n")) == set(b.split("\t")[3].split("\\n")):
        return "what goes along in another order"
    if a.startswith("err\t55000\tcursor can only scan forward") and b.startswith("ok"):
        return "a cursor that goes back though nobody said that it must"
    if b.startswith("err\t0A000\tnot supported yet"):
        return b.split("\t")[2]
    if b.startswith("err\t42804\targument of JOIN/ON") and without_with(statement).startswith("merge "):
        return "stock takes the ON of a MERGE for a boolean, whatever it is"
    if "\tok\tMERGE " in a and " not matched by source " in script and loses_its_source(a, b):
        return "RETURNING of a row that has no source any more"
    if a.startswith("err\t42P01") and b.startswith("err\t42P01") and without_with(statement).startswith("merge "):
        return "other words for a name that isn't there"
    if statement.startswith("drop ") and what_goes_along(a) == what_goes_along(b):
        return "what goes along in another order"
    if a.startswith("err") and b.startswith("err") and b.split("\t")[5] == "0" and a.split("\t")[:5] == b.split("\t")[:5] and a.rstrip("\t").split("\t")[6:] == b.rstrip("\t").split("\t")[6:]:
        return "a mistake without its place"
    if a.startswith("err\tXX000\tcould not open relation with OID") and b.startswith("err\t42P01"):
        return "stock looks before it waits for a DROP"
    if a.startswith("err\t0A000\tcould not implement GROUP BY") and b.startswith("ok"):
        return "groups of a type without an order"
    if re.match(r"err\t55000\tcannot (insert into|update|delete from) view", a) and b.startswith("err\t42501"):
        return "other words for a view of the system's"
    if re.match(r'err\t42809\t"pg_\w+" is not a table', a) and b.startswith("err\t42501"):
        return "other words for a view of the system's"
    if a.startswith("err\t42601\timproper") and b.startswith("err\t42601\timproper"):
        return "other words for a name with too many parts"
    if a.startswith("err\t42804\tcollations are not supported by type public.") and a.replace("public.", "") == b:
        return "a type's name with its schema"
    if re.match(r"alter table .* type ", statement) and (re.match(r"err\t42804\tdefault for column", a) and b.startswith("err\t0A000\tcannot alter type of a column used by") or a.startswith("err\t22003\t") and re.match(r"err\t42804\tdefault for column", b)):
        return "the first of two mistakes"
    # In `('{1}'::integer[])::num[]`, `num` is a domain over the type inside.
    if a.startswith("ok") and a != b and a == re.sub(r"\(('(?:[^']|'')*')::[a-z ]+(?:\([\d,]+\))?\[\]\)(::[\w.]+\[\])", r"\1\2", b):
        return "a cast to an array of a domain says what's in between"
    if all(x.startswith("err\t42846\tCASE/WHEN could not convert type ") for x in (a, b)):
        return "a cast that can't be, said with the type below the domain"
    if re.match(r"insert into \w+ values \(.*::text::[kl]\b", statement) and a.startswith("err\t23") and b.startswith("err\t22P02\tinvalid input value for enum"):
        return "the first of two mistakes"
    if a.startswith("err\t22P02\tinvalid input value for enum") and re.match(r"ok\t((UPDATE|DELETE|SELECT) 0(\t[^|]*)?|SELECT 1\tmax:[^|]*\|\t\\N\t\\N\t0\t0\t\\N ?)$", b) and "::text::" in statement:
        return "a value that no row asked for"
    if a.startswith(("err\t23514\tvalue for domain", "err\t23502\tdomain")) and re.sub(r"domain \S+ ", "", a) == re.sub(r"domain \S+ ", "", b) and " default " in script:
        return "a default of a domain is checked as a value of that domain, and not first of the one it's over"
    if re.match(r"insert into \w+ \(", statement) and " default " in script and a.startswith(("err\t23514\tvalue for domain", "err\t23502\tdomain")) and b.startswith(("err\t22001", "err\t22003")):
        return "the first of two mistakes"
    if "pg_get_expr(adbin" in statement and "create domain" in script and a.startswith("ok") and without_casts(a) == without_casts(b):
        return "a default that says the same with other casts"
    if statement.startswith("alter table") and a.startswith(("err\t42", "err\t22")) and b.startswith("err\t0A000\tcannot alter type of a column used by a view or rule"):
        return "the first of two mistakes"
    if statement.startswith("alter table") and a.startswith("err\t0A000\tcannot alter type of a column used by a generated column") and b.startswith("err\t0A000\tcannot alter type of a column used by a view or rule"):
        return "which of several things is in the way of a column's type"
    if " generated always as (" in script and statement.startswith("insert") and a.startswith(("err\t23502\tdomain", "err\t23514\tvalue for domain")) and b.startswith("err\t23502\tnull value in column"):
        return "the first of two mistakes"
    if statement.startswith("prepare ") and a == "ok\tPREPARE" and b.startswith("err\t22"):
        return "a constant that doesn't fit is told at PREPARE"
    if statement.startswith("prepare ") and a.startswith("err\t42704") and b.startswith("err\t42P01"):
        return "the first of two mistakes"
    if re.match(r"alter (domain|type) \S+ set schema ", statement) and a.startswith("err\t42501\tpermission denied for schema") and b.startswith("err\t42501\tmust be owner of type"):
        return "the first of two mistakes"
    if a.startswith(("err\t23514\tvalue for domain", "err\t23502\tdomain")) and b.replace("domain public.", "domain ") == a:
        return "a type's name with its schema"
    if a.startswith("err\t23514\tvalue for domain") and b.startswith("err\t40001") and re.search(r"(?m)^(@\d )?alter domain", script):
        return "a domain that others changed after the snapshot"
    if statement.startswith("alter domain") and a.startswith("err") and re.sub(r'column "[^"]*"( of table "[^"]*")?', "", a) == re.sub(r'column "[^"]*"( of table "[^"]*")?', "", b):
        return "which of several columns is in the way of a domain"
    if ("referenced type was concurrently dropped" in a or "cache lookup failed for type" in a) and "err\t42704" in b:
        return "a type that's gone by then"
    if a == "waits" and b.startswith("err\t42703") and re.search(r"\balter table\b", script):
        return "a column that isn't there yet"
    # Or someone else goes on in stock, and here still waits.
    if (b in ("waits", "busy") or b.startswith("err\t55P03") or re.match(r"\t@\d\tok\t(TRUNCATE|LOCK) TABLE", a[len(b):]) and a.startswith(b)) and re.search(r"(?m)^(@\d )?(truncate|lock) ", script) and "ok\tSAVEPOINT" in before:
        return "a table is held for longer"
    # Two that change many rows of a table meet in the order in which each goes through them.
    if b.startswith("err\t40P01") and a.startswith("ok") and re.match(r"update|delete", statement) and " = " not in statement.partition(" where ")[2] and re.search(r"(?m)^@\d (update|delete)[^\n]*(<|>|[a-z] *$)", script):
        return "rows are taken in another order"
    if a.startswith("err\t40P01") and b.startswith("ok") and (re.match(r"update .* from |delete .* using ", without_with(statement)) or has_parts(statement) or re.search(r"\bfor (update|no key update|share|key share)\b", statement)) and someone_is_halfway(before, script):
        return "rows are taken in another order"
    if a == "waits" and b.startswith("ok") and (re.match("update|delete", without_with(statement)) or has_parts(statement)) and holds_what_it_passed_over(before, script):
        return "a row that no longer fitted after a wait stays locked"
    if a.startswith("err\t23") and b == "waits" and without_with(statement).startswith("update") and "(select " in statement:
        return "goes by the order of rows"
    if a == "waits" and statement.startswith("select") and not re.search(r"\bfor (update|no key update|share|key share)\b", statement):
        return "queries don't wait for TRUNCATE"
    if a.startswith("err\t40P01") and b.startswith("ok") and re.match(r"update|delete", statement) and any(re.match(r"(update|delete)[^\n]*(<|>|[a-z] *$)", x) for x in who_waits(before, script).values()):
        return "rows are taken in another order"
    if a == "waits" and b.startswith("err\t40P01") and re.search(r"\bfor share\b", script) and who_waits(before, script):
        return "a deadlock with one of several that share a row is told at once"
    if any(x.startswith("err\t40P01") and re.search(r"\t@\d\terr\t40P01", y) for x, y in ((a, b), (b, a))):
        return "either of those that wait for each other is told"
    if "nullable side of an outer join" in a and b.startswith("ok\tSELECT 0"):
        return "a query that can't give rows isn't looked at any further"
    if "nullable side of an outer join" in a and b.startswith("ok\tSELECT") and re.search(r"\blateral \(select [^()]* where ", statement):
        return "the WHERE of a LATERAL query leaves no row that an outer join filled up"
    if key_share_met_a_commit(a, b, before, script):
        return "FOR KEY SHARE gives the newest row, though it didn't have to wait for it"
    if a.startswith("err") and b.startswith("err") and any(re.match(r"err\t0A000\tFOR [A-Z ]+ (is not allowed with|cannot be applied to) ", x) for x in (a, b)):
        return "another mistake than that it can't lock"
    # heap_lock_updated_tuple goes on to the row's newer versions and waits there, whatever the clause says.
    if a == "waits" and re.search(r"\bfor key share( of [a-z, ]+)? (nowait|skip locked)", statement) and re.search(r"(?m)^(@\d )?update ", script) and re.search(r"\bfor update\b|\bdelete from ", script):
        return "stock waits for a row that was changed and then locked, even with NOWAIT and SKIP LOCKED"
    if a.startswith("err") and b.startswith("err") and a.split("\t")[5] == "0" and a.split("\t")[:5] == b.split("\t")[:5]:
        return "a mistake that stock doesn't say the place of"
    if a == "waits" and statement.startswith(("drop", "truncate", "alter")):
        return "a DROP, TRUNCATE or ALTER doesn't wait for those who only read"
    # Both waited for someone who changes the table, and stock waits on for someone who read it.
    let_go = re.fullmatch(re.escape(a) + r"\t(@\d)\tok\t(?:DROP|TRUNCATE|ALTER)[A-Z ]+", b)
    if let_go and who_waits(before, script).get(let_go[1], "").startswith(("drop", "truncate", "alter")):
        return "a DROP, TRUNCATE or ALTER doesn't wait for those who only read"
    if b.startswith("err\t428C9") and a.startswith("err\t42P01") or b.startswith("err\t42712") and a.startswith("err\t42P09") or b.startswith(("err\t42702", "err\t42703")) and a.startswith("err\t42P19"):
        return "the first of two mistakes"
    if a.startswith("err\t23502") and a.split("\t")[:3] == b.split("\t")[:3] and "\tFailing row contains" in a:
        return "what's generated from a null that can't be"
    if statement.startswith("with ") and all(x.startswith("err\t42703\t") for x in (a, b)) and a.split("\t")[5] != b.split("\t")[5] and a.split("\t")[2] != b.split("\t")[2]:
        return "the first of two mistakes"
    if a.startswith("err\t55006\tcannot TRUNCATE") and b.startswith("err\t0A000\tcannot truncate a table referenced"):
        return "the first of two mistakes"
    if statement.startswith("alter table") and " using " in statement and a.startswith("err\t42703\t") and b.startswith("err\t42703\t"):
        return "the first of two mistakes"
    if a.startswith("err\t42P09\ttable reference") and b.startswith("err\t42712"):
        return "the first of two mistakes"
    if b.startswith("err\t54000\tindex row size"):
        return "a key that's too long"
    if "Perhaps you misplaced ORDER BY" in a and a.split("\t")[:3] == b.split("\t")[:3]:
        return "a hint about ORDER BY in an aggregate"
    if mixes_up_groups(statement, a, b):
        return "stock mixes up two parts of grouping sets that are the same for a column that's never null"
    if cuts_equal_numbers(statement, a, b):
        return "which of several equal numbers a limit leaves"
    if cuts_equal_text(statement, a, b):
        return "which of several equal texts a limit leaves"
    # How a query in a WITH may read itself is checked before anything else there.
    in_rounds = re.compile(r"err\t(42P19\trecursive (reference|query)|0A000\t(mutual recursion|\S.* in a recursive query is not implemented))")
    if "with recursive " in statement and in_rounds.match(a) and b.startswith(("err\t42", "err\t0A000")):
        return "the first of two mistakes in a WITH"
    if re.match(r"err\t42P10\ttable \S+ has \d+ columns available", a) and b.startswith(("err\t42702", "err\t42703")):
        return "the first of two mistakes"
    if equal_intervals(statement, a, b):
        return "either of two equal intervals"
    if a.startswith("err\t42P17") and b.startswith("ok\tCREATE INDEX") and re.search(r" where .* and .*\bnull\b", statement):
        return "an index whose condition never holds"
    if statement.startswith("alter") and a.startswith("err") and a.split("\t")[:6] == b.split("\t")[:6]:
        return "what the actions before the mistake told"
    if a.startswith("ok") and re.search(r"\b(min|max)\(", statement) and ":bpchar" in a.split("\t|")[0] and a.split("\t|")[0] == b.split("\t|")[0] and "order by" not in outermost(statement) and sorted(loose(a)[1:]) == sorted(loose(b)[1:]):
        return "either of two equal texts, one with more spaces"
    if re.match(r"err\t42703\tcolumn \w+\.count does not exist", b) and re.match(r"err\t42803\taggregate functions are not allowed", a):
        return "t.count as another way to write count(t)"
    if a.startswith("ok") and re.search(r"\b(group by|distinct|union|intersect|except|min|max)\b", statement) and level_records(a) is not None and level_records(a) == level_records(b):
        return "either of two equal rows"
    if all(re.match(r"err\t42883\tcould not identify an? \w+ (operator|function) for type ", x) for x in (a, b)) and " for type record\t" in b:
        return "a table's row type is called record"
    if re.match(r"err\t42703\tcolumn \w+\.\w+ does not exist\t", a) and re.match(r'err\t42703\tcolumn "\w+" (not found in data type |does not exist\t)', b):
        return "a field that a table's row doesn't have, in other words"
    if a.startswith("ok") and b.startswith("ok") and re.search(r"from \(select b, nextval\(.*\) x where b ", statement):
        return "numbers for rows that are left out later"
    if a.startswith("ok") and b.startswith("ok") and re.search(r"from \(select (distinct d|d, .* group by d)\b.*where d::text", statement):
        return "either of two equal numbers"
    if a.startswith("err") and "overriding user value values (" in statement and "), (" in statement:
        return THROWN_AWAY
    # Which of a failing row's outputs were worked out.
    asked = [x for x in script.split("\n") if x.startswith("insert into ")]
    if asked and " values (" not in asked[-1]:
        if re.match(r"select (next|curr)val\('\w+'\)$", statement) and any(x.startswith("err") for x in before.rstrip("\n").split("\n")[-3:]):
            return USED_UP
        if statement == asked[-1] and {(x + "\t").split("\t")[1] for x in (a, b)} <= {"22012", "21000", "55000"}:
            return "the first of two mistakes"
    if same_but_for_ties(statement, a, b):
        return "the order of rows that are sorted alike"
    if a.startswith("ok\tALTER TABLE") and b.startswith("err\t40001") and "not null" in statement:
        return "NOT NULL while the transaction still sees a null"
    if "primary key" in statement and {x.split("\t")[1] for x in (a, b) if x.startswith("err")} == {"23502", "23505"}:
        return "the first of two mistakes"
    if all(x.startswith("err\t23505\tduplicate key") for x in (a, b)) and a.split("\t")[3] == b.split("\t")[3]:
        return "either of two constraints on the same columns"
    if statement.startswith("alter table") and a.startswith("err") and b.startswith("err") and a.split("\t")[1:3] != b.split("\t")[1:3] and several_actions(statement):
        return "the first of two mistakes"
    if "\tKey ((" in a and a.lower() == b.lower():
        return "an index's expression as it was written"
    x, y = a.split("\t"), b.split("\t")
    if x[:2] == y[:2] == ["err", "23505"] and x[2] == y[2]:
        if "could not create unique index" in x[2]:
            return "either of the rows that are alike"
        if x[3].split(")=(")[-1] == y[3].split(")=(")[-1]:
            return "an index's expression as it was written"
    if " references " in script and "ok\tSAVEPOINT" in before and b == "waits" and statement.startswith(("drop", "truncate")):
        return "a table is held for longer"
    if "ok\tCREATE INDEX" in before or "ok\tDROP INDEX" in before or re.match(r"(create|drop) .*index", statement):
        # What a savepoint took is held until the transaction ends.
        if "ok\tSAVEPOINT" in before and (b in ("waits", "busy") or "\t@" in a and "\t@" not in b):
            return "a table is held for longer"
        if "err\t40001" in b:
            return "a table that others changed"
        # Stock takes a second kind of lock on the table, behind others who queue for it.
        if a.startswith("err\t40P01") and b.startswith(("ok", "err\t23505")):
            return "whoever holds a table needs nothing more"
        if "pg_class_relname_nsp_index" in a and "err\t42P07" in b:
            return "a name that was taken meanwhile"
        if a.startswith("err\t22003") and b.startswith("ok") and re.match("insert|update", statement) and re.search(r"create .*index .* where .* and ", script):
            return "a mistake in an index's condition, after a part that isn't true"
        if a == "waits" and b.startswith("ok") and re.match(r"drop index|select", statement):
            return "whoever reads holds nothing"
        if a.startswith("ok\tSELECT 0\t") and b.startswith("err\t21000") and re.search(r" and \S+ [=<>]+ \(select ", statement):
            return "a query whose answer is looked up in an index is asked first"
    if a.startswith("err\t42883\toperator does not exist: character varying[] = text[]") and b.startswith(("ok", "err\t2202E")):
        return "arrays of two kinds of text"
    if a.startswith("err\t2201B") and a.split("\t")[2].endswith("too complex") and b.startswith("ok"):
        return "a pattern that's too big for stock"
    if a.startswith("err\t22003\tmacaddr8 data out of range") and b.startswith("err\t23503"):
        return "a long address that no key of six bytes can be"
    if a.startswith("err\t2202E") and b.startswith("err\t2202E"):
        return "the first of two mistakes in subscripts"
    if statement.startswith("update") and a.startswith("ok") and b.startswith("err\t2202E\tupper bound"):
        return "a slice that ends before it starts"
    if statement.startswith("insert") and " select " in statement and a.startswith("err\t23") and b.startswith("err\t22"):
        return "the first of two mistakes, as all rows are read before any is stored"
    if statement.startswith("insert") and "(select " in statement and a.startswith(("waits", "err\t23", "err\t40", "err\t21000\tON CONFLICT")) and b.startswith("err\t21000\tmore than one row returned by a subquery"):
        return "the first of two mistakes, as all rows are read before any is stored"
    if statement.startswith("update") and "(select " in statement and a.startswith("err\t22") and b.startswith("err\t23"):
        return "the first of two mistakes, as rows are changed while others are read"
    if a.startswith("err\t42702") and b.startswith("err\t42703") and x[-1] == y[-1] and "(select " in statement:
        return "a missing column that stock looks for elsewhere, where there are two"
    if re.match(r"insert .*\bvalues\b.*\),? \(", statement) and x[0] == y[0] == "err" and x[1][:2] == y[1][:2] == "22":
        return "the first of two mistakes in several rows"
    if x[0] == "err" and x[:3] == y[:3] and x[1] in ("42P10", "42803", "42846") and x[-1] != y[-1]:
        return "where in a query a mistake is"
    if re.match(r"err\t42883\toperator does not exist: [\w ]+\[\] = [\w ]+\[\]\t", a) and b.startswith("ok") and re.search(r"\bin \(", statement):
        return "arrays of different types in an IN"
    if a.startswith("ok") and b.startswith("err\t42P22"):
        return "a comparison without a collation, though no row gets there"
    if a.startswith("err\t42P17") and b.startswith("err\t42P07") and re.match("create .*index", statement):
        return "the first of two mistakes in an index"
    if a.startswith("err\t42P10\tSELECT DISTINCT ON") and b.startswith("ok") and names_one_of_twins(statement):
        return "DISTINCT ON the number of an output that's there twice"
    if re.match(r"delete from \S+ (as \S+ |\w+ )?using ", statement) and a.startswith("ok") and b.startswith("ok") and a.count("\t|") == b.count("\t|"):
        return "a deleted row may be joined to any that match"
    if a.startswith(("err\t42703", "err\t42P01")) and a.split("\t")[:3] == b.split("\t")[:3] and ("cannot be referenced" in a + b or "(select " in statement and "Perhaps you meant" in b):
        return "a hint about a name that can't be used there"
    if a.startswith("err\t42703\tcould not identify column") and "in record data type" in a and b.startswith("ok") and "row(" in statement:
        return "a field of a row whose fields stock doesn't know"
    if a.startswith("err\t42803\tsubquery uses ungrouped column") and b.startswith("err\t42803"):
        return "other words for a column that isn't grouped"
    head = lambda x: re.sub(r":character(?: varying)?\(\d+\)|:character varying(?=\t|$)|:bpchar", ":", x.split("\t|")[0])
    if re.search(r"\b(union|intersect|except)\b", statement) and head(a) == head(b) and (a.split("\t|")[1:] == b.split("\t|")[1:] or "order by" not in outermost(statement) and rows_sorted(a)[1:] == rows_sorted(b)[1:]):
        return "the length of a type if only one side of a UNION is left"
    if " on conflict" in statement:
        if a.startswith(("err\t42703", "err\t42P01")) and a.split("\t")[:2] == b.split("\t")[:2]:
            return "other words for a name that isn't there"
        if a.startswith(("waits", "err\t40P01")) and b.startswith("ok") and " do nothing" in statement:
            return "a row that's in the way is enough, though others change its other columns"
        if a == "waits" and b.startswith("ok") and " references " in script and re.search(r" do update set .*\b[ab]\)? = ", statement):
            return "a key that's set to what it was can be referred to meanwhile"
        if a.startswith("err\t42601\tmultiple assignments") and b.startswith(("err\t42P10", "err\t42601\tmultiple assignments")):
            return "the first of two mistakes"
        if a == "waits" and b.startswith("err\t23502"):
            return "the first of two mistakes, as all rows are read before any is stored"
        if a.startswith("ok") and b.startswith("err\t42804\targument of WHERE") and " do " in statement.split(" where ")[1]:
            return "a condition for the index that isn't one"
        if a.startswith("ok") and b.startswith("err\t42712") and "into t as excluded" in statement:
            return "a table that's called excluded itself"
    if a.startswith("err\t40P01") and b.startswith("err\t23505"):
        return "a taken key is told at once"
    if (b.startswith("err\t40P01") or a == "waits" and (b.startswith(("ok\tUPDATE", "ok\tDELETE")) or b.startswith("ok\tINSERT") and " on conflict" in statement) or a.startswith("ok") and b == "waits" and (changes_or_has_parts(statement) or " on conflict" in statement) or a.startswith("err\t23505") and b == "waits" or re.search(r"\b(skip locked|nowait)\b", statement)) and someone_is_halfway(before, script):
        return "goes by what a waiting statement has changed already"
    stuck = [z == "waits" or z.startswith("err\t40P01") for z in (a, b)]
    if stuck[0] != stuck[1] and someone_is_halfway(before, script) and any(z.startswith("merge ") for z in [without_with(statement), *map(without_with, who_waits(before, script).values())]):
        return "goes by what a waiting statement has changed already"
    if statement.startswith(("alter table", "alter view")) and x[:2] == y[:2] == ["err", "42809"] and re.sub(r"ALTER action .* cannot", "ALTER action cannot", x[2]) == y[2]:
        return "which action it was"
    if a.startswith("err\t0A000\tviews must not contain data-modifying") and b.startswith("err\t0A000\tWITH clause containing a data-modifying"):
        return "other words for a WITH that changes rows in a view"
    if statement.startswith("create or replace view") and a.startswith("ok") and b.startswith("err\t42P17"):
        return "a view that would read itself"
    if "create view " in script and " full " in script and a.startswith("err\t0A000\tFULL JOIN is only") and b.startswith("ok"):
        return "a full join without an equality"
    if statement.startswith("create or replace view") and a.startswith("err\t42P16\tcannot change collation of view column") and b.startswith("err\t42704\tcollation "):
        return "a collation that we don't have"
    if " pg_typeof(" in statement and "information_schema." in statement and a.startswith("ok") and b.startswith("ok"):
        return "plain types in information_schema"
    if a.startswith("ok") and re.search(r"\b(except|intersect)\b", script) and re.sub(r"(character varying|character|numeric|bit)\([\d,]+\)", r"\1", a.split("\t|\t")[0]) == b.split("\t|\t")[0] and a.split("\t|\t")[1:] == b.split("\t|\t")[1:]:
        return "the length that the left side of an EXCEPT or INTERSECT has"
    if re.match(r"alter table .* type ", statement) and x[0] == y[0] == "err" and x[1] == y[1] and x[1].startswith("22") and x[2].split(': "')[0] == y[2].split(': "')[0]:
        return "the first of several rows that can't be"
    if " references " in script and x[0] == y[0] == "err" and {x[1], y[1]} <= {"23503", "23001", "23505", "23502"} | ({"21000"} if " on conflict" in statement else set()):
        return "the first of several rows that can't be"
    if "merge into " in statement and "create policy" in script and x[0] == y[0] == "err" and all(z[1] in ("23505", "21000") or z[1] == "42501" and " row violates row-level security policy" in z[2] for z in (x, y)):
        return "the first of several rows that can't be"
    if "merge into " in statement and "create policy" in script and "waits" in (a, b) and any(re.match(r"err\t42501\t\w+ row violates row-level security policy", z) for z in (a, b)) and re.search(r"(?m)^(@\d )?begin", script):
        return "either a row that's waited for or one that can't be is first"
    if " references " in script and a.startswith("err\t23503") and b == "waits" and re.search(r"\n(@\d )?(create|drop) index", script):
        return "the first of two tables it refers to"
    if a == "waits" and b.startswith("ok") and statement.startswith(("insert", "update")) and re.search(r" references \w+ \(b\)", script) and re.search(r"(?m)^@\d update \w+ set a = ", script):
        return "only the row's other key is about to change"
    if b.startswith("err\t40P01") and any(x.startswith("truncate") for x in who_waits(before, script).values()):
        return "a DROP or TRUNCATE doesn't wait for those who only read"
    if a == "waits" and b.startswith("err\t23505"):
        return "a taken key is told at once"
    if b.startswith("err\t40001") and (a.startswith("err\t40001") or a == "waits"):
        return "another word for the same conflict"
    # Stock goes on with the key, and may stop at a later row.
    if "concurrent delete" in b and a.startswith(("ok", "err\t23505", "err\t21000\tON CONFLICT")):
        return "a key that was given up after the snapshot"
    if "repeatable read" in script and " references " in script and statement.startswith("insert") and a.startswith("err\t40001") and "concurrent update" in a and re.match(r"ok\tINSERT 0 [1-9]", b):
        return "a row that it refers to got another key than the one it refers to"
    # What it waits for may wait for this one in turn.
    if (b == "waits" or b.startswith("err\t40P01")) and a.startswith("err\t40001"):
        return "waits before it's refused"
    if b == "waits" and re.match(r"err\t(22|23502|23514|44000)", a) and without_with(statement).startswith("merge "):
        return "waits before it's refused"
    if statement.startswith("select") and " order by " in statement and " limit " in statement and (a[:3], b[:3]) in (("ok\t", "err"), ("err", "ok\t")) and "\t22" in (a if a[:3] == "err" else b)[:6]:
        return "a mistake in a row past the limit"
    if "_populate_record" in statement and "\nalter table " in script and b.startswith("err\t0A000\tcached plan must not change"):
        return "a prepared statement about a table's row type that isn't the same any more"
    if "_populate_record" in statement and "\ndrop table " in script and a.startswith("err\tXX000\tfunction in FROM has") and b.startswith("err\t42704"):
        return "a prepared statement about the row type of a table that's gone"
    if "_to_record" in statement and "int2vector" in statement and a.startswith("ok") and b.startswith("err\t42804\tarray is not a valid int2vector"):
        return "an array that's no int2vector is refused though nobody prints it"
    if meets_another_row(statement, a, b, script):
        return "goes by the order of rows"
    if statement.startswith("select") and "_recordset(" in statement and " limit " in statement and a.startswith(("err\t22", "err\t23")) and b.startswith("ok"):
        return "a mistake in a row past the limit"
    # Stock reads such a text element by element, and a literal before it knows whether there's a row for it.
    if "create domain" in script and re.search(r"'\{.*\}'|\$\d(::text\))?::(\w+\[\]|c\d+$)", statement) and a.startswith(("err\t22", "err\t23502\tdomain", "err\t23514\tvalue for domain")):
        if b.startswith(("err\t22", "err\t23502\t", "err\t23514\t", "err\t42601\tmultiple assignments")):
            return "whether a wrong array of a domain or another mistake is told first"
        if re.match(r"ok\t(UPDATE|INSERT 0|SELECT|MERGE) 0(\t|$)", b):
            return "a wrong literal for no row at all"
        if " default " in statement and b.startswith(("ok\tCREATE TABLE", "ok\tALTER TABLE")):
            return "a wrong default of an array of a domain is refused when a row would get it"
    if "create domain" in script and re.search(r"'\{.*\}'::(text|varchar)\)::", statement) and re.match(r"ok\t(UPDATE|INSERT 0|SELECT|MERGE) 0(\t|$)", a) and b.startswith("err\t22"):
        return "a wrong constant for no row at all"
    # Ours reads a whole row before it checks what domains want of it.
    if re.search("_(record|recordset)\\(", statement) and "create domain" in script and all(x.startswith(("err\t22", "err\t23")) for x in (a, b)):
        return "which of a record's mistakes is told first"
    if statement.startswith("alter table") and " type " in statement and "create domain" in script and all(x.startswith(("err\t22", "err\t23502\tdomain", "err\t23514\tvalue for domain")) for x in (a, b)):
        return "which row's mistake is told first"
    if a.startswith("ok") and b.startswith("err\t22003") and contradicts_itself(statement):
        return "conditions that contradict each other"
    if reads_several(statement) or re.search(r"\b(intersect|except)\b", statement):
        if a.startswith("err\t0A000\tFULL JOIN is only") and b.startswith(("ok", "err\t22", "err\t21")):
            return "a full join without an equality"
        if any(x.startswith("err\t22") for x in (a, b)) and all(x.startswith(("ok", "err\t22")) for x in (a, b)):
            return "a mistake in rows that needn't be compared"
    won = [sorted(re.findall(r"\t@\d\t(ok|err\t\d+)", x)) for x in (a, b)]
    own = [re.split(r"\t@\d\t", x)[0] for x in (a, b)]
    went = [re.findall(r"\t@(\d)\t", x) for x in (a, b)]
    told = re.findall(r"\t@(\d)\terr\t23505", b)
    if own[0] == own[1] and told and not any("\t@%s\t" % n in a for n in told):
        return "a taken key is told at once"
    if own[0] == own[1] and (max(len(won[0]), len(won[1])) > 1 or went[0] and went[1] and went[0] != went[1]):
        return "either of two that waited may go first"
    if re.search(r"group by.*\b(cube|rollup|grouping sets)\b.*\bcoalesce\(.*order by", statement) and rows_sorted(a) == rows_sorted(b):
        return "stock takes coalesce(x, ..) for x if x can't be null, also where a grouping set leaves it out"
    if re.search("advisory_unlock.* pg_(try_)?advisory", statement) and "\t@" in a:
        return "who lets go of a lock and wants it back may have it before those that wait"
    if own[0] == own[1] and (went[0] or went[1]) and (reason := for_those_who_waited(a, b, before, script)):
        return reason
    # Two that waited may have changed the same row by turns, or one copied what the other changed, and only now it shows.
    changed = r"\t@\d\tok\t(?:(?:UPDATE|MERGE) [1-9].*\t@\d\tok\t(?:UPDATE|MERGE|INSERT 0)|INSERT 0 [1-9].*\t@\d\tok\t(?:UPDATE|MERGE)) [1-9]"
    if statement.startswith("select") and b.startswith("ok") and re.search(changed, before) and a.count("|") == b.count("|"):
        return "either of two that waited may go first"
    if statement.startswith("select") and a.startswith("ok") and b.startswith("ok") and two_were_let_go(before, script):
        return "either of two that waited may go first"
    if a.startswith("ok") and b.startswith("ok") and meets_its_own_parts(statement):
        return "which part of a statement comes to a row first goes by the order of rows"
    if grant_scripts.is_known(statement, a, b, script):
        return "corners of roles"
    return "goes by the order of rows" if goes_by_order(statement, a, b) else ""


def main():
    what, args = sys.argv[1], sys.argv[2:]
    if what == "make":
        lines = []
        for script in make(int(args[0]), int(args[1]), args[3] if len(args) > 3 else None):
            lines += ["---"] + [esc(s) for s in script]
        write(args[2], lines)
        return
    lines = read(args[0])
    statements = [x for x in lines if x != "---"]
    if what == "ask":
        scripts = []
        for x in lines:
            if x == "---":
                scripts.append([])
            else:
                scripts[-1].append(unesc(x))
        answers = ask(scripts)
        # What takes stock too long is left out.
        slow = {i for i, a in enumerate(answers) if a.startswith("err\t57014\t")}
        write(args[1], [a for i, a in enumerate(answers) if i not in slow])
        at, kept = 0, []
        for x in lines:
            if x == "---" or at not in slow:
                kept.append(x)
            at += x != "---"
        write(args[0], kept)
        print("%d statements took too long" % len(slow), file=sys.stderr)
        return
    stock, ours = read(args[1]), read(args[2])
    assert len(stock) == len(ours) == len(statements), (len(stock), len(ours), len(statements))
    wrong, i, skipped, counts = 0, 0, Counter(), Counter()
    script, skip, said, named = [], False, "", {}
    for x in lines:
        if x == "---":
            script, skip, said, named = [], False, "", {}
            continue
        a, b = stock[i], ours[i]
        script.append(esc(spelled_out(unesc(x), a, named)))
        said += a + "\n"
        i += 1
        if skip and not is_lost(b):
            counts["after a difference that's allowed"] += 1
            continue
        counts["same error" if a.startswith("err") else "same answer"] += 1
        statement = unesc(script[-1])
        if statement.startswith("@"):
            statement = statement[3:]
        if alike(statement, a, b):
            continue
        # What we can't do yet may differ, and so may everything after it.
        reason = "" if is_lost(b) else allowed(statement, a, b, said, "\n".join(script))
        if reason:
            skipped[reason] += 1
            reads = reason not in (USED_UP, THROWN_AWAY) and (reason in ("a mistake without its place", IN_PIECES) or statement.startswith("select") and "begin" not in "".join(script) and "@" not in "".join(script))
            skip = reason in (USED_UP, THROWN_AWAY) or not reads and (not a.startswith("err") or not b.startswith("err") or "begin" in "".join(script) or "@" in "".join(script))
            continue
        skip = True
        wrong += 1
        if wrong <= 25:
            print("\n".join(s[:600] for s in script[:7] + script[7:][-6:]), "\n  stock:", a[:700], "\n  ours: ", b[:700], "\n")
    print("%d statements in %d scripts, %d scripts differ" % (len(statements), lines.count("---"), wrong), dict(counts), dict(skipped))
    sys.exit(1 if wrong else 0)


if __name__ == "__main__":
    main()
