create table t (a int primary key, b text, n numeric(8,2), f float8, ok bool, at timestamp);
insert into t values (1, 'one', 1.5, 0.1, true, '2026-01-02 03:04:05'), (20, null, null, null, null, null), (300, 'a longer text', 12345.67, 1e30, false, '1999-12-31 23:59:59.123');
select * from t order by a;
select b, a from t where a > 1000;
select count(*) from t;
delete from t where a = 1;
update t set b = 'x' returning *;
====
select 1 as "a very wide name", 'x' as y;
select 'left' as l, 2 as r, 'last' as z;
====
select E'two\nlines' as a, 'one' as b, E'\n\nthree' as c;
select 1 as "head
line", 2 as b;
select E'a\nlonger\nb' as only;
====
select 'é' as "naïve", '日本' as b, 'x' as c;
====
begin;
create table t (a int);
insert into t values (1);
commit;
rollback;
begin;
begin;
rollback;
====
create table if not exists t (a int);
create table if not exists t (a int);
drop table if exists nothing;
====
select 1; select 2
; select 'a;b' as "c;d" -- a comment; here
, $x$;$$;$x$ as e /* and; /* here; */ */ ;
====
select a from nothing;
====
create table t (a int primary key, b int check (b > 0));
insert into t values (1, 1);
insert into t values (1, 2);
====
create table t (a int primary key, b int check (b > 0));
insert into t values (1, -1);
====
select 1,
	  nope,
  3;
====
selec 1;
====
select 'abc
====
select 1
====
;;;
====
select '' as "", null as n, ' ' as sp;
====
select 1/0;
====
select 9223372036854775807 as big, -1 as neg, 1.50 as num, 'infinity'::float8 as f;
====
create table e (a int);
select * from e;
select a, a from e;
insert into e select 1 where false;
insert into e values (5) returning a as x, a + 1;
delete from e returning a;
====
select E'a\tb' as tab, E'\x1b[31mred' as esc, E'a\rb' as cr, E'\x01\x7f' as low, U&'\0085\200B\0301' as odd, E'abcdefgh\ti' as t2, E'x\n\ty' as t3;
select 1 as "a	b";
====
create table t (a int primary key, b text);
copy t from stdin; select 'after the data';
1	one; two
2	\N
3	a\tb\\

\.
select 1;
====
create table t (a int primary key, b text);
copy t from stdin;
1	one
\.
select * from t;
copy t to stdout;
copy (select b, a from t) to stdout (format csv, header);
begin; copy t from stdin (format csv, header match);
a,b
2,"two
lines"
3,
\.
rollback; select count(*) from t;
copy t from stdin (on_error ignore);
x	1
4	four
\.
copy t from stdin;
====
create table t (a int primary key, b text);
copy t from stdin;
1	one
1	two
\.
====
create table t (a int primary key, b text);
copy t from stdin;
1	one
2
\.
====
create table p (a int primary key, up int references p);
create table k (i int primary key, a int references p on delete cascade);
copy p from stdin;
1	2
2	3
3	\N
\.
copy k from stdin;
1	1
2	3
3	\N
\.
update p set up = null;
delete from p where a = 3;
select * from k order by i;
begin;
copy k (a, i) from stdin (format csv);
2,4
,5
\.
commit;
select * from k order by i;
copy k from stdin;
6	1
7	9
8	8
\.
====
create table p (a int primary key, up int references p);
copy p from stdin;
1	2
2	3
\.
====
copy nope from stdin;
====
create table t (a int); copy t (b) from stdin;
====
create table t (a int);
insert into t values (0), (1);
copy (select 1 / (a - 1) from t order by a) to stdout;
====
create table t (a int, b text);
copy t from stdin;
1	the input ends here
2	without an end
