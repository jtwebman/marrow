"""Scripts about whose things are, and who's a member of whom, for scripts/sql_diff.py."""

import re

WHO = ["ann", "bob", "carl", "dora"]
MAKE = ["create role %s superuser%s" % (n, " noinherit" if n == "carl" else "") for n in WHO]
SEE = ["select relname, relkind, pg_get_userbyid(relowner) from pg_class where relnamespace = 'public'::regnamespace and relkind <> 'i' order by 1",
       "select nspname, pg_get_userbyid(nspowner) from pg_namespace where nspname like 's_' order by 1",
       "select typname, pg_get_userbyid(typowner) from pg_type where typnamespace = 'public'::regnamespace and typtype in ('d', 'e') order by 1"]
BONDS = ["select pg_get_userbyid(roleid), pg_get_userbyid(member), pg_get_userbyid(grantor), admin_option, inherit_option, set_option from pg_auth_members where roleid >= 16384 order by 1, 2, 3"]
IS = ["select current_user, session_user, user, current_role, current_setting('role'), current_setting('session_authorization'), current_setting('is_superuser')"]
PLAIN = ["create role ann", "create role bob", "create role carl noinherit", "create role dora"]
RIGHTS = ["select relname, relacl::text from pg_class where relnamespace = 'public'::regnamespace and relkind in ('r', 'S') order by 1",
          "select relname, attname, attacl::text from pg_attribute join pg_class c on c.oid = attrelid where relnamespace = 'public'::regnamespace and attacl is not null order by 1, 2",
          "select nspname, nspacl::text from pg_namespace where nspname like 's_' order by 1", "select typname, typacl::text from pg_type where typnamespace = 'public'::regnamespace and typname ~ '^[ed].$' order by 1"]
USUAL = ["select pg_get_userbyid(defaclrole), case when defaclnamespace = 0 then '-' else defaclnamespace::regnamespace::text end, defaclobjtype, defaclacl::text from pg_default_acl order by 1, 2, 3"]
THINGS = ["create table t1 (a int, b int)", "create table t2 (a int, b int)", "create sequence q1", "create type e1 as enum ('x')", "create domain d1 as int", "create schema s1", "create table s1.t (a int)"]
HAS = ["select r, has_table_privilege(r, 't1', 'select') s, has_table_privilege(r, 't1', 'insert, delete with grant option') i, has_any_column_privilege(r, 't1', 'select') c, has_column_privilege(r, 't1', 'a', 'update') u, has_sequence_privilege(r, 'q1', 'usage') q, "
       "has_schema_privilege(r, 's1', 'usage') n, has_type_privilege(r, 'e1', 'usage') t, has_type_privilege(r, 'd1', 'usage') d from unnest(array['ann', 'bob', 'carl', 'dora']) r order by 1"]
END = ["rollback", "reset session authorization", "drop owned by ann, bob, carl, dora cascade", "drop role ann, bob, carl, dora", "select rolname from pg_authid where oid >= 16384"]

CHOSEN = [
    # EXECUTE follows a signature. The invoker also needs rights on the table.
    PLAIN + [
        "create table scores(n integer)",
        "create function score() returns int language sql as 'select min(n) from scores'",
        "create function score(x int) returns int language sql as 'select x'",
        "create procedure record_score(x int) language sql as 'insert into scores values (x)'",
        "revoke execute on all routines in schema public from public",
        "grant bob to ann",
        "grant execute on function score(int) to bob",
        "set role ann", "select score(3)", "select score()", "call record_score(6)", "reset role",
        "grant execute on all routines in schema public to bob",
        "set role ann", "select score()", "call record_score(6)", "reset role",
        "grant select(n), insert(n) on scores to ann",
        "set role ann", "call record_score(9)", "select score()", "reset role",
        "revoke execute on procedure record_score(int) from bob",
        "set role ann", "call record_score(3)", "select score()", "reset role",
        "select n from scores order by n",
    ] + END,
    # whoever makes something owns it, with what goes along
    MAKE + ["create table t0 (a serial primary key, b int generated always as identity)", "set role ann", "create table t1 (a serial primary key, b int generated always as identity)", "create index on t1 (b)", "create sequence q1", "create type e1 as enum ('x')",
            "create schema s1", "create schema authorization bob", "create schema s2 authorization carl", "create table s2.t (a serial)"] + SEE + ["select relname, pg_get_userbyid(relowner) from pg_class where relnamespace = 's2'::regnamespace order by 1",
            "select nspname, pg_get_userbyid(nspowner) from pg_namespace where nspname in ('ann', 'bob', 'public') and nspname <> 'public' order by 1", "select relname, pg_get_userbyid(relowner) from pg_class where relname in ('t1_pkey', 't1_b_idx', 't0_pkey') order by 1", "drop schema bob"] + END,
    # domains
    MAKE + ["create domain d1 as int check (value > 0)", "set role ann", "create domain d2 as d1 constraint c check (value < 9)", "create table t1 (a d2)", "comment on constraint c on domain d2 is 'c'"] + SEE + ["reset role", "alter domain d1 owner to bob", "alter type d2 owner to carl", "alter domain d2 owner to nobody", "alter domain t1 owner to ann", "alter domain nope owner to ann", "alter domain d2 owner to current_user"] + SEE + ["alter domain d2 owner to ann", "drop role bob", "drop role ann", "reassign owned by ann, bob to dora"] + SEE
         + ["drop owned by ann", "drop owned by dora", "alter domain d1 owner to postgres", "drop owned by dora", "create domain d3 as int", "alter domain d3 owner to dora", "create table t2 (a d3, b int)", "insert into t2 values (1, 2)", "drop owned by dora", "drop owned by dora cascade", "select * from t2"] + SEE + END,
    MAKE + ["create schema s1 authorization ann", "set role bob", "create domain s1.d1 as int", "create domain d2 as s1.d1", "create table t1 (a d2, b s1.d1, c int)", "reset role", "drop owned by ann, bob", "drop owned by ann", "drop owned by ann cascade"] + SEE + ["select * from t1", "drop owned by bob cascade"] + SEE + END,
    MAKE + ["create sequence q1", "create domain d1 as int default nextval('q1')", "alter sequence q1 owner to ann", "create table t1 (a d1, b int)", "drop owned by ann", "drop owned by ann cascade"] + SEE + ["insert into t1 values (default, 3) returning b"] + END,
    PLAIN + THINGS + ["grant usage on domain d1 to ann", "grant all on domain d1 to bob with grant option", "grant usage on type d1 to carl", "grant usage on domain e1 to ann", "grant usage on domain t1 to ann", "grant usage on domain int4 to ann", "grant usage on domain nope to ann", "grant usage on type _d1 to ann", "grant select on domain d1 to ann", "grant usage on domain d1, e1 to dora", "revoke usage on domain d1 from public"] + RIGHTS + HAS
          + ["drop role ann", "alter domain d1 owner to carl"] + RIGHTS + HAS + ["alter domain d1 rename to d9", "alter domain d9 rename to d1", "alter domain d1 set not null", "alter domain d1 add constraint c check (value > 0)"] + RIGHTS + ["set role bob", "grant usage on domain d1 to dora", "reset role", "revoke all on domain d1 from bob", "revoke all on domain d1 from bob cascade"] + RIGHTS + ["drop owned by ann"] + RIGHTS + ["drop domain d1", "drop role carl", "create role carl", "create domain d1 as text"] + RIGHTS + END,
    PLAIN + ["alter default privileges grant usage on types to ann with grant option", "alter default privileges revoke usage on types from public", "create domain d1 as int", "create type e1 as enum ('x')"] + RIGHTS + ["drop domain d1", "create domain d1 as int", "drop owned by ann"] + RIGHTS + USUAL + ["alter default privileges grant usage on types to public"] + END,
    # OWNER TO
    MAKE + ["create table t1 (a serial, b int)", "create index i1 on t1 (b)", "create sequence q1", "create type e1 as enum ('x')", "create schema s1", "alter table t1 owner to ann", "alter sequence q1 owner to bob", "alter type e1 owner to carl", "alter schema s1 owner to dora"] + SEE
         + ["alter table t1 owner to ann", "alter table t1 owner to nobody", "alter table t1 owner to public", "alter sequence t1_a_seq owner to bob", "alter sequence t1_a_seq owner to ann", "alter table q1 owner to ann", "alter index i1 owner to bob", "alter index i1 owner to ann",
            "alter table i1 owner to bob", "alter table t1 owner to bob, alter b set not null, owner to carl", "alter sequence q1 owned by t1.b", "alter sequence q1 owner to carl", "alter sequence q1 owned by t1.b", "alter sequence q1 owned by none", "alter table t1 owner to current_user",
            "alter table nothing owner to ann", "alter table if exists nothing owner to ann", "alter schema nothing owner to ann", "alter type nothing owner to ann"] + SEE + ["set role bob", "alter table t1 owner to current_role", "alter schema s1 owner to session_user"] + SEE + END,
    MAKE + ["create table t1 (a int)", "begin", "alter table t1 owner to ann"] + SEE + ["rollback"] + SEE + ["begin", "savepoint a", "alter table t1 owner to ann", "rollback to a", "alter table t1 owner to bob", "commit"] + SEE + END,
    # a role that has something stays
    MAKE + ["set role ann", "create table t1 (a serial)", "create type e1 as enum ('x')", "create schema s1", "reset role", "drop role ann", "drop role bob, ann", "drop table t1", "drop role ann", "drop type e1", "drop schema s1", "drop role ann", "select rolname from pg_authid where oid >= 16384 order by 1", "create role ann superuser"] + END,
    MAKE + ["set role ann", "create table t1 (a int)", "create table t2 (a int)", "reset role", "drop role ann", "drop table t2", "alter table t1 owner to bob", "drop role ann", "create role ann superuser", "alter table t1 rename to t9", "drop role bob"] + SEE + END,
    # all at once
    MAKE + ["set role ann", "create table t1 (a serial)", "create sequence q1", "create type e1 as enum ('x')", "create schema s1", "create table s1.t (a int)", "set role bob", "create table t2 (a int)", "reset role", "create table t3 (a int)", "reassign owned by ann, bob to carl"] + SEE
         + ["reassign owned by carl to carl", "reassign owned by carl to nobody", "reassign owned by nobody to ann", "reassign owned by postgres to ann", "reassign owned by carl to postgres"] + SEE + ["reassign owned by current_user to ann", "drop role carl", "create role carl superuser"] + END,
    MAKE + ["set role ann", "create table t1 (a serial primary key)", "create sequence q1", "create type e1 as enum ('x')", "create schema s1", "create table s1.t (a int)", "set role bob", "create table t2 (a int references t1, b e1, c int default nextval('q1'))", "create table s1.b (a int)", "reset role", "drop owned by ann",
            "drop owned by ann restrict", "drop owned by ann cascade"] + SEE + ["select * from t2", "drop owned by postgres", "drop owned by nobody", "drop owned by ann"] + END,
    MAKE + ["set role ann", "create table t1 (a serial primary key)", "create table t2 (a int references t1)", "create schema s1", "create table s1.t (a int)", "reset role", "drop owned by ann"] + SEE + END,
    # roles in roles
    MAKE + ["grant ann to bob", "grant ann to bob", "grant ann to bob with admin option", "grant ann to bob with inherit false, set false", "grant ann to carl"] + BONDS + ["grant ann to bob with admin false, set true"] + BONDS
         + ["grant bob to ann", "grant ann to ann", "grant carl to ann", "grant bob to dora", "grant dora to ann", "grant nobody to ann", "grant ann to nobody", "grant ann to public", "grant ann to dora with nonsense true", "grant ann, bob to carl, dora"] + BONDS
         + ["revoke set option for ann from bob", "revoke inherit option for ann from bob", "revoke admin option for ann from bob"] + BONDS + ["revoke ann from bob", "revoke ann from bob", "revoke nobody from ann", "revoke ann from nobody", "revoke ann, bob from dora, carl"] + BONDS + END,
    # who gave it
    MAKE + ["grant ann to bob with admin option", "grant ann to carl granted by bob", "grant ann to carl"] + BONDS + ["revoke ann from bob", "revoke admin option for ann from bob", "revoke ann from carl", "grant ann to dora granted by carl", "grant ann to carl with admin option granted by bob",
            "grant ann to dora granted by carl", "grant ann to bob with admin option granted by dora", "grant ann to dora with admin option granted by carl", "grant ann to bob with admin option granted by dora", "grant ann to bob granted by dora"] + BONDS + ["drop role bob", "drop role carl",
            "revoke admin option for ann from bob cascade"] + BONDS + ["revoke ann from bob granted by dora"] + BONDS + END,
    MAKE + ["grant ann to bob with admin option", "grant ann to carl with admin option", "grant ann to dora granted by bob", "grant ann to bob with admin option granted by carl", "revoke ann from bob"] + BONDS + ["revoke ann from bob granted by carl", "revoke ann from bob granted by carl cascade"] + BONDS + END,
    MAKE + ["grant ann to bob with admin option", "grant ann to carl granted by bob", "drop role ann"] + BONDS + ["create role ann superuser", "grant ann to bob with admin option", "grant ann to carl granted by bob", "drop role bob, carl"] + BONDS + ["create role bob superuser", "create role carl superuser"] + END,
    MAKE + ["create role eve superuser in role ann, bob role carl admin dora"] + BONDS + ["alter group eve drop user carl, dora"] + BONDS + ["alter group eve add user ann", "alter group ann add user eve", "alter group eve add user bob, carl", "alter group eve drop user bob", "alter group eve drop user bob"] + BONDS
         + ["drop role eve", "create role eve superuser role eve", "create role eve superuser in role nobody", "create role eve superuser role nobody", "select count(*) from pg_authid where rolname = 'eve'"] + END,
    MAKE + ["begin", "grant ann to bob"] + BONDS + ["savepoint a", "revoke ann from bob"] + BONDS + ["rollback to a"] + BONDS + ["rollback"] + BONDS + END,
    # who one is
    MAKE + IS + ["set role ann"] + IS + ["show role", "set role none"] + IS + ["set session authorization bob"] + IS + ["set role ann"] + IS + ["set session authorization carl"] + IS + ["set role ann", "reset session authorization"] + IS + ["set role bob", "reset all"] + IS + ["set role 'none'", "set role \"none\"", "set role nobody",
            "set session authorization nobody", "set session authorization none", "set role to default"] + IS + ["select set_config('role', 'ann', false)"] + IS + ["select set_config('session_authorization', 'bob', false)"] + IS + ["select set_config('role', 'nobody', false)", "select set_config('role', 'none', false)", "discard all"] + IS + END,
    MAKE + ["begin", "set local role ann"] + IS + ["commit"] + IS + ["begin", "set role ann", "savepoint a", "set role bob"] + IS + ["rollback to a"] + IS + ["set local session authorization carl"] + IS + ["commit"] + IS + ["begin", "set session authorization dora", "rollback"] + IS + ["set local role ann"] + IS + END,
    MAKE + ["set role ann", "alter role ann rename to eve", "drop role ann", "set session authorization bob", "set role ann", "alter role bob rename to eve", "drop role bob", "@2 drop role carl", "@2 create role carl superuser", "@2 alter role ann rename to eve"] + IS + ["create table t1 (a int)"] + SEE + ["@2 alter role eve rename to ann"] + IS + END,
    MAKE + ["create table t1 (a int)", "create schema ann", "create table ann.t1 (b int)", "select * from t1", "set role ann", "select * from t1", "create table t2 (a int)", "reset role", "select * from t2", "select * from t1", "drop schema ann cascade"] + END,
    MAKE + ["create table t1 (a text default current_user, b text default session_user)", "set role ann", "insert into t1 default values", "set session authorization bob", "insert into t1 default values", "set role ann", "insert into t1 default values", "select * from t1"] + END,
    # at the same time
    MAKE + ["begin", "@2 set role ann", "@2 begin", "@2 create table t1 (a int)", "drop role ann", "@2 commit", "rollback"] + SEE + ["@2 reset role"] + END,
    MAKE + ["create table t1 (a int)", "begin", "alter table t1 owner to ann", "@2 drop role ann", "commit"] + END,
    # rights on objects: who gave what to whom, in which order
    PLAIN + THINGS + ["grant select on t1 to ann", "grant select, insert on t1 to ann, bob", "grant all on t1 to carl", "grant all privileges on table t1 to dora with grant option", "grant update on t1 to public", "grant update on t1 to public with grant option", "grant usage on t1 to ann", "grant execute on t1 to ann", "grant nonsense on t1 to ann",
             "grant set on t1 to ann", "grant select on nothing to ann", "grant select on t1 to nobody", "grant select on q1 to ann", "grant insert, select on q1 to ann", "grant usage on sequence q1 to bob", "grant usage on sequence t1 to bob", "grant all on q1 to carl", "grant all on sequence q1 to dora", "grant usage on schema s1 to ann", "grant all on schema s1 to bob with grant option",
             "grant select on schema s1 to ann", "grant usage on schema nope to ann", "grant usage on type e1 to ann", "grant all on type e1 to bob", "revoke all on type e1 from public", "grant usage on type _e1 to ann", "grant usage on type nope to ann", "grant select on t1, t2, nothing to ann"] + RIGHTS + HAS
          + ["revoke insert on t1 from ann", "revoke all on t1 from bob, carl", "revoke select on t2 from ann", "revoke grant option for select on t1 from dora", "revoke all on q1 from ann, bob", "revoke all on schema s1 from bob", "revoke update on t1 from public", "revoke all on t1 from postgres", "revoke all on t1 from nobody"] + RIGHTS + HAS + END,
    PLAIN + THINGS + ["grant select (a), update (b) on t1 to ann", "grant all (a) on t1 to bob", "grant insert (a, b), references (b) on t1 to carl with grant option", "grant delete (a) on t1 to ann", "grant select (nope) on t1 to ann", "grant select (a) on q1 to ann", "grant select (a) on schema s1 to ann", "grant select (a, a), select (a) on t1 to dora", "grant select, update (a) on t1 to dora"]
          + RIGHTS + HAS + ["revoke select (a) on t1 from ann", "revoke all (a) on t1 from bob", "revoke insert on t1 from carl", "revoke select on t1 from dora", "revoke select (b) on t1 from dora"] + RIGHTS + HAS + ["alter table t1 drop column a"] + RIGHTS + ["alter table t1 add a text"] + RIGHTS + END,
    # who may give, and whose name it's in
    PLAIN + THINGS + ["grant select, insert on t1 to ann with grant option", "set role ann", "grant select on t1 to bob", "grant select, update on t1 to bob", "grant update on t1 to bob", "grant all on t1 to carl", "grant insert on t1 to dora with grant option", "revoke select on t1 from bob", "revoke update on t1 from bob", "grant select on t2 to bob", "revoke select on t2 from bob", "grant select (a) on t1 to dora",
             "grant update (a) on t1 to dora", "set role dora", "grant insert on t1 to carl", "grant insert (b) on t1 to carl", "grant insert on t1 to ann with grant option", "grant select on t1 to carl", "reset role"] + RIGHTS + HAS + ["revoke insert on t1 from ann", "revoke grant option for insert on t1 from ann", "revoke insert on t1 from ann cascade"] + RIGHTS + HAS + ["revoke grant option for select on t1 from ann cascade"] + RIGHTS + END,
    PLAIN + THINGS + ["grant select on t1 to ann with grant option", "grant ann to bob", "grant ann to carl", "set role bob", "grant select on t1 to dora", "grant select on t1 to dora granted by ann", "grant select on t1 to dora granted by bob", "grant select on t1 to dora granted by carl", "revoke select on t1 from dora granted by ann", "set role carl", "grant select on t1 to dora", "grant select on t1 to dora granted by ann", "reset role",
             "grant select on t1 to dora granted by ann", "grant insert on t1 to dora granted by ann", "grant insert on t1 to dora granted by bob", "grant insert on t1 to dora granted by dora"] + RIGHTS + HAS + END,
    # the owner
    PLAIN + THINGS + ["alter table t1 owner to ann"] + RIGHTS + HAS + ["set role ann", "grant select on t1 to bob with grant option", "revoke all on t1 from ann", "grant insert on t1 to ann", "set role bob", "grant select on t1 to carl, ann", "reset role"] + RIGHTS + HAS + ["alter table t1 owner to bob"] + RIGHTS + HAS + ["alter table t1 owner to carl", "alter table t1 owner to postgres"] + RIGHTS + HAS
          + ["grant select (a) on t1 to ann, dora", "alter table t1 owner to dora"] + RIGHTS + ["reassign owned by dora to ann"] + RIGHTS + HAS + END,
    # roles with rights can't go
    PLAIN + THINGS + ["grant select on t1 to ann", "grant usage on schema s1 to ann", "grant usage on type e1 to ann", "grant usage on q1 to ann", "grant update (b) on t1 to ann", "drop role ann", "drop owned by ann"] + RIGHTS + ["drop role ann", "grant select on t1 to bob with grant option", "grant select on t1 to carl granted by bob", "drop role bob", "drop role carl", "drop owned by carl", "drop owned by bob"] + RIGHTS + ["drop role bob, carl", "create role ann", "create role bob", "create role carl"] + END,
    PLAIN + THINGS + ["grant select on t1 to ann", "drop table t1", "grant usage on schema s1 to ann", "drop schema s1 cascade", "grant usage on type e1 to ann", "drop type e1", "grant all on q1 to ann", "drop sequence q1", "grant select (a) on t2 to ann", "alter table t2 drop a", "drop role ann", "create role ann"] + END,
    PLAIN + THINGS + ["grant select on all tables in schema public to ann", "grant all on all sequences in schema public, s1 to bob", "grant all on all tables in schema public, s1 to carl with grant option", "grant execute on all functions in schema public to ann", "grant select on all tables in schema nope to ann", "grant usage on all tables in schema public to ann"] + RIGHTS + ["select relacl::text from pg_class where relname = 't'", "revoke all on all tables in schema public, s1 from ann, carl"] + RIGHTS + END,
    PLAIN + THINGS + ["begin", "grant select on t1 to ann", "savepoint a", "grant insert on t1 to ann", "revoke select on t1 from ann"] + RIGHTS + ["rollback to a"] + RIGHTS + ["rollback"] + RIGHTS + ["begin", "grant select on t1 to ann", "@2 drop role ann", "commit", "begin", "grant select on t1 to bob", "@2 grant select on t1 to dora", "commit"] + RIGHTS + END,
    PLAIN + ["grant connect on database postgres to ann", "grant all on database postgres to bob", "grant create on database nope to ann", "grant select on database postgres to ann", "select datacl::text from pg_database where datname = 'postgres'", "select r, has_database_privilege(r, 'postgres', 'create'), has_database_privilege(r, 'postgres', 'connect') from unnest(array['ann', 'bob', 'carl']) r order by 1", "drop role ann",
             "revoke all on database postgres from ann, bob", "revoke temp on database postgres from public", "select datacl::text from pg_database where datname = 'postgres'", "select has_database_privilege('ann', 'postgres', 'temp')", "grant temp on database postgres to public"] + END,
    # what new objects get
    PLAIN + ["alter default privileges grant select on tables to ann", "alter default privileges in schema public grant insert on tables to ann, bob", "alter default privileges grant usage on sequences to bob", "alter default privileges revoke usage on types from public", "alter default privileges grant usage on schemas to ann with grant option", "alter default privileges revoke execute on functions from public",
             "alter default privileges in schema public grant usage on schemas to ann", "alter default privileges in schema nope grant select on tables to ann", "alter default privileges grant connect on tables to ann", "alter default privileges grant usage on tables to ann", "alter default privileges for role nobody grant select on tables to ann", "alter default privileges for role dora grant all on tables to carl",
             "alter default privileges grant select on tables to public with grant option"] + USUAL + THINGS + ["create table t3 (a serial, b int generated always as identity)"] + RIGHTS + HAS + ["select relacl::text from pg_class where relname = 't'", "alter table t1 add c serial"] + RIGHTS + ["drop role ann", "drop role carl", "drop owned by carl"] + USUAL + ["alter default privileges revoke select on tables from ann",
             "alter default privileges revoke usage on sequences from bob", "alter default privileges grant usage on types to public", "alter default privileges grant execute on functions to public", "alter default privileges revoke all on schemas from ann", "alter default privileges in schema public revoke all on tables from ann, bob"] + USUAL + END,
    PLAIN + ["create schema s1", "alter default privileges for role ann in schema s1, public grant select on tables to bob", "alter default privileges for role ann in schema s1 revoke select on tables from bob"] + USUAL + ["alter default privileges for role ann, bob in schema s1 grant all on tables to dora"] + USUAL + ["drop schema s1"] + USUAL + ["drop role bob", "drop role ann", "drop owned by ann"] + USUAL + END,
    PLAIN + ["alter default privileges revoke all on tables from postgres", "create table t1 (a int)"] + RIGHTS + USUAL + ["alter default privileges grant all on tables to postgres"] + USUAL + ["grant all on schema public to ann, bob", "alter default privileges for role ann grant select on tables to bob", "set role ann", "create table t2 (a serial)", "set role bob", "alter default privileges for role ann grant select on tables to carl",
             "alter default privileges grant select on tables to carl", "create table t3 (a int)", "reset role"] + RIGHTS + USUAL + END,
    PLAIN + ["select nspname, nspacl::text from pg_namespace where nspname in ('pg_catalog', 'information_schema') order by 1", "select relname, relacl::text from pg_class where relname in ('pg_class', 'pg_authid', 'pg_type') order by 1", "select has_table_privilege('ann', 'pg_class', 'select'), has_table_privilege('ann', 'pg_authid', 'select'), has_table_privilege('ann', 'pg_class', 'insert')",
             "select has_schema_privilege('ann', 'pg_catalog', 'usage'), has_schema_privilege('ann', 'pg_catalog', 'create'), has_type_privilege('ann', 'int4', 'usage'), has_type_privilege('public', 'text[]', 'usage'), has_function_privilege('ann', 'lower(text)'::text::regprocedure, 'execute')", "select has_schema_privilege('ann', 999999, 'usage'), has_table_privilege('ann', 999999, 'select')",
             "select pg_has_role('ann', 'bob', 'member')", "grant ann to bob with inherit false", "select pg_has_role('bob', 'ann', 'member'), pg_has_role('bob', 'ann', 'usage'), pg_has_role('bob', 'ann', 'set'), pg_has_role('bob', 'ann', 'member with admin option')"] + END,
]


# What roles that aren't superusers get to see and do. t1 has something of everything, and t2 refers to it.
SAFE = PLAIN + ["create sequence q1", "create table t1 (a int primary key, b int unique check (b < 100), c text not null default 'c', d serial)", "create table t2 (a int references t1 on delete cascade, b int default nextval('q1'))", "create table t3 (a int generated always as identity, b int, unique (a, b))",
                "create index on t1 (b, c)", "create type e1 as enum ('x')", "create schema s1", "create table s1.t (a int)", "create type s1.e as enum ('y')", "create sequence s1.q", "insert into t1 (a, b) values (1, 1), (2, 2), (3, 3)", "insert into t2 values (1, 1), (3, 3)", "insert into t3 (b) values (7)"]
READS = ["select * from t1", "select a from t1 order by a", "select b from t1 order by b", "select count(*) from t1", "select 1 from t1 limit 1", "select a from t1 where c = 'c' order by a", "select a from t1 order by c, a", "select a from t1 group by a having max(c) = 'c' order by a", "select t1.* from t1", "select x.b from t1 x order by 1",
         "select x.a from t1 x join t2 y on x.a = y.a order by 1", "select a from t1 join t2 using (a) order by 1", "select 1 from t1 natural join t2", "select a, count(*) over (order by b) from t1 order by a", "select (select max(b) from t1)", "select exists (select from t1 where b = 1)", "select 1 where 1 in (select b from t1)",
         "with x as (select b from t1) select 1", "with x as (select b from t1) select count(*) from x", "select 1 from (select b from t1) x limit 1", "select a from t1 union select b from t1 order by 1", "select x from t2, lateral (select t1.a x from t1 where t1.a = t2.a) y order by 1", "values ((select a from t1 where a = 1))",
         "select a from t1 where a = 1 for update", "select a from t1 where a = 1 for share", "select t2.a from t1, t2 where t1.a = t2.a and t1.a = 1 for key share of t2", "select tableoid::regclass from t1 limit 1", "select ctid is null from t1 limit 1", "table t2", 
         "select b from t3", "select * from s1.t", "select 'y'::s1.e", "select 's1.t'::regclass", "select to_regclass('s1.t')", "select to_regtype('s1.e')", "select 'x'::e1", "select a from t1 where false", "select rolname from pg_authid where oid = 10", "select count(*) from pg_shadow", "select umoptions from pg_user_mapping", "select rolname, rolsuper, rolpassword from pg_roles where rolname = 'ann'"]
WRITES = ["insert into t1 (a, b) values (9, 9)", "insert into t1 (a) values (9)", "insert into t1 values (10, 10, 'x', 10)", "insert into t1 (a, b, d) values (11, 11, 1)", "insert into t1 (a, b, d) values (1, 50, 1)", "insert into t1 (a, b, d) values (12, 1, 1)", "insert into t1 (a, b, d) values (13, 500, 1)", "insert into t1 (a, b, c, d) values (13, 13, null, 1)",
          "insert into t1 (a, b, d) values (14, 14, 1) returning a", "insert into t1 (a, b, d) values (15, 15, 1) returning c", "insert into t1 (a, b, d) values (1, 60, 1) on conflict do nothing", "insert into t1 (a, b, d) values (1, 61, 1) on conflict (a) do nothing", "insert into t1 (a, b, d) values (1, 62, 1) on conflict (b) do update set b = excluded.b",
          "insert into t1 (a, b, d) values (1, 63, 1) on conflict (a) do update set b = excluded.b", "insert into t1 (a, b, d) values (1, 64, 1) on conflict (a) do update set c = 'z' where t1.b > 0", "insert into t1 (a, b, d) values (1, 64, 1) on conflict on constraint t1_pkey do nothing", "insert into t1 (a, b, d) select a + 20, b + 20, 1 from t1 where a < 3",
          "insert into t2 values (77)", "insert into t2 (a, b) values (1, 5)", "insert into t2 (a) values (1)", "insert into t3 (b) values (8)", "insert into t3 (b) values (9) returning b", "insert into t2 default values", "insert into s1.t values (1)",
          "update t1 set b = 70 where a = 1", "update t1 set b = 71", "update t1 set b = b + 1 where a = 1", "update t1 set b = 2 where a = 1", "update t1 set b = 200 where a = 1", "update t1 set c = null where a = 2", "update t1 set c = 'n'", "update t1 set b = default", "update t1 set a = 5 where a = 1", "update t1 set b = 72 where a = 2 returning b", "update t1 set b = 73 where a = 2 returning old.c",
          "update t2 set b = t1.b from t1 where t1.a = t2.a", "update t2 set a = 78", "delete from t1", "delete from t1 where a = 1", "delete from t1 where a = 2 returning a", "delete from t2 using t1 where t1.a = t2.a and t1.c = 'c'", "delete from t2", "with x as (delete from t1 where a = 3 returning b) select count(*) from x", "with x as (insert into t2 values (1, 1)) select 1",
          "truncate t1", "truncate t1 cascade", "truncate t2", "truncate t3 restart identity"]
WAYS = ["select nextval('q1')", "select currval('q1')", "select setval('q1', 40)", "select setval('q1', 41, false)", "select lastval()", "select nextval('s1.q')", "select nextval('t1_d_seq')", "select pg_get_serial_sequence('t1', 'd')", "create table own (a int)", "create table s1.own (a int)", "create schema own", "create index on t1 (d)", "create sequence own", "create type own as enum ('o')",
        "create table s1.own (a int references t1)", "alter table t1 add x int", "alter table t1 drop c", "alter table t1 rename to own", "alter table t1 rename a to own", "alter table t1 alter b drop not null", "alter table t1 owner to ann", "alter table t1 set schema s1", "alter sequence q1 restart", "alter sequence q1 rename to own", "alter type e1 add value 'own'", "alter type e1 rename to own",
        "alter schema s1 rename to own", "alter index t1_pkey rename to own", "drop table t2", "drop table s1.t", "drop index t1_b_c_idx", "drop sequence q1", "drop type e1 cascade", "drop schema s1 cascade", "comment on table t1 is 'own'", "comment on column t1.a is 'own'", "comment on schema s1 is 'own'", "grant select on t1 to ann", "grant all on t1 to public", "revoke select on t1 from public",
        "vacuum t1", "analyze t1", "vacuum t1_pkey", "analyze pg_class", "analyze t1 (c)", "alter default privileges grant select on tables to ann", "alter default privileges for role bob grant select on tables to ann", "reassign owned by bob to ann", "drop owned by bob", "create role eve", "alter role bob superuser", "alter role ann superuser", "alter role ann createrole", "alter role bob rename to eve",
        "drop role bob", "grant bob to ann", "grant ann to bob", "set role bob", "set role postgres", "set session authorization postgres", "select set_config('role', 'postgres', false)", "select set_config('session_authorization', 'bob', false)", "alter role ann password 'x'", "alter role bob password 'x'", "alter role postgres password 'x'"]
LOCKS = ["begin", "savepoint a"] + [x for m in ["access share", "row share", "row exclusive", "share", "access exclusive"] for x in ("lock table t1 in %s mode" % m, "rollback to a")] + ["lock table t1, t2", "rollback"]
FREE = ["listen c1", "notify c1, 'x'", "select pg_notify('c1', 'y')", "unlisten *", "select pg_try_advisory_lock(1), pg_advisory_unlock(1)", "show search_path", "select current_setting('is_superuser')", "select pg_relation_size('t1') > 0", "select pg_database_size(current_database()) > 0", "select pg_get_constraintdef(oid) from pg_constraint where conname = 't1_pkey'",
        "select relname from pg_class where relname like 't_' order by 1", "select attname from pg_attribute where attrelid = 't1'::regclass and attnum > 0 order by attnum", "select table_name from information_schema.tables where table_schema = 'public' order by 1", "select has_table_privilege('t1', 'select'), has_schema_privilege('s1', 'usage')"]
SOME = ["grant select (a, b, d), insert (a, b, d), update (a, b, d) on t1 to ann", "grant all on t2 to ann"]
AS = ["set role ann"]
OVER = ["rollback", "reset session authorization", "select a, b, c from t1 order by a", "select * from t2 order by a, b", "drop schema if exists s1, own cascade", "drop owned by ann, bob, carl, dora cascade", "drop role if exists ann, bob, carl, dora, eve", "select rolname from pg_authid where oid >= 16384"]
PLANS = ["prepare p%d as %s" % (i, x) for i, x in enumerate(["select b from t1 where a = 2", "select count(*) from t1", "insert into t1 (a, b, d) values (31, 31, 1) returning a", "update t1 set b = 32 where a = 2", "delete from t1 where a = 31", "select nextval('q1')", "select a from t1 where a = 2 for update"])]
RUNS = ["execute p%d" % i for i in range(7)]
CURSORS = ["begin", "declare c1 cursor for select b from t1 order by a", "fetch 1 from c1"]

LIMITED = [
    PLAIN + ["create table docs (k text, d jsonb)", "insert into docs values ('x','{}')", "grant update (d) on docs to ann",
             "set role ann", "update docs set d['n']='2'", "update docs set d[k]='3'", "update docs set d['n']='4' returning d",
             "reset role", "grant select (k) on docs to ann", "set role ann", "update docs set d[k]='5'", "reset role", "select d from docs"],
    SAFE + AS + READS + OVER,
    SAFE + AS + WRITES + OVER,
    SAFE + AS + WAYS + OVER,
    SAFE + AS + LOCKS + FREE + OVER,
    # one column is missing
    SAFE + SOME + AS + READS + OVER,
    SAFE + SOME + AS + WRITES + OVER,
    SAFE + SOME + ["grant usage on q1 to ann"] + AS + WAYS + LOCKS + FREE + OVER,
    SAFE + ["grant all on t1, t2, t3 to ann", "grant all on all sequences in schema public to ann", "grant usage on schema s1 to ann"] + AS + READS + WRITES + LOCKS + OVER,
    SAFE + ["grant all on t1, t2, t3 to ann", "grant all on schema public, s1 to ann"] + AS + WAYS + OVER,
    # the right goes while it's in use
    SAFE + SOME + ["grant usage on q1 to ann", "grant delete on t1 to ann"] + AS + PLANS + RUNS + ["@2 revoke all on t1 from ann", "@2 revoke all (a, b, d) on t1 from ann", "@2 revoke all on q1 from ann"] + RUNS + ["select currval('q1')", "@2 grant select (a, b) on t1 to ann"] + RUNS + ["@2 grant ann to bob", "@2 revoke all (a, b) on t1 from ann"] + RUNS + OVER,
    SAFE + SOME + AS + CURSORS + ["@2 revoke all (a, b, d) on t1 from ann", "fetch 1 from c1", "savepoint a", "select b from t1", "rollback to a", "reset role", "fetch 1 from c1", "commit"] + OVER,
    SAFE + SOME + AS + ["begin isolation level repeatable read", "select b from t1 order by b", "@2 revoke all (a, b, d) on t1 from ann", "savepoint a", "select b from t1 order by b", "rollback to a", "select a from t2 order by a", "commit"] + OVER,
    # by way of another role, who inherits or doesn't
    SAFE + ["grant select on t1 to bob", "grant insert on t2 to carl", "grant bob to ann, carl", "grant carl to ann with inherit false"] + AS + PLANS + RUNS[:2] + ["select a from t1 order by a", "insert into t2 values (1, 1)", "@2 revoke bob from ann"] + RUNS[:2] + ["select a from t1 order by a", "@2 grant bob to ann", "@2 alter role bob rename to eve"] + RUNS[:2] + OVER,
    SAFE + ["grant select on t1 to bob", "grant bob to ann", "set session authorization ann", "set role bob"] + PLANS + RUNS[:3] + ["set role none"] + RUNS[:2] + ["@2 revoke bob from ann"] + RUNS[:2] + ["set role bob", "begin isolation level repeatable read", "select a from t1", "rollback", "reset role", "set role postgres"] + OVER,
    # the owner changes, and a superuser stops being one
    SAFE + ["alter table t1 owner to ann"] + AS + PLANS + RUNS[:5] + ["@2 alter table t1 owner to bob"] + RUNS + ["alter table t1 add x int", "select a from t1"] + OVER,
    SAFE + ["alter role ann superuser", "set session authorization ann"] + PLANS + RUNS[:3] + ["@2 alter role ann nosuperuser"] + RUNS + ["select a from t1", "create role eve", "drop table t2", "set role postgres", "select nextval('q1')", "truncate t1 cascade", "vacuum t1"] + OVER,
    SAFE + ["set role ann"] + PLANS[:2] + ["reset role"] + RUNS[:2] + AS + RUNS[:2] + OVER,
    # foreign keys: they work as the owner, and tell nothing
    SAFE + ["alter table t2 owner to bob", "create sequence q2", "alter table t2 alter b set default nextval('q2')", "alter table t2 add c int references t1 on delete set default on update set default default nextval('q2')", "grant select, delete, update on t1 to ann", "insert into t2 values (2, 2, 2)", "grant usage on q2 to ann"] + AS + ["delete from t1 where a = 2", "update t1 set a = 90 where a = 3"] + ["reset role", "grant usage on q2 to bob"] + AS + ["delete from t1 where a = 2", "delete from t1 where a = 1"] + OVER,
    SAFE + ["grant insert on t2 to ann", "grant references on t1 to bob", "grant create on schema public to ann, bob", "grant references (b) on t1 to ann"] + AS + ["insert into t2 values (1, 1)", "insert into t2 values (99, 1)", "create table own (a int references t1)", "create table own (a int references t1 (b))", "insert into own values (99)", "insert into own values (1)", "set role bob", "create table own2 (a int references t1)", "insert into own2 values (99)", "insert into own2 values (2)", "reset role", "delete from t1 where a = 2"]
         + ["set role ann", "drop table own", "drop table own2", "reset role", "drop table own2"] + OVER,
    # what's one's own
    SAFE + ["grant create on schema public to ann"] + AS + ["create table own (a serial primary key, b int generated always as identity, c e1, d int default nextval('q1'))", "insert into own (c) values ('x')", "insert into own (c, d) values ('x', 1) returning a, b", "alter table own add x int", "create index on own (x)", "alter table own rename to own3", "grant select on own3 to bob", "alter table own3 owner to bob", "alter table own3 set schema s1", "vacuum own3", "analyze own3",
            "comment on table own3 is 'mine'", "truncate own3 restart identity", "select nextval('own3_a_seq')", "alter sequence own3_a_seq restart", "create type own as enum ('o')", "alter type own add value 'p'", "revoke usage on type own from public", "set role bob", "select a from own3", "insert into own3 (c) values ('x')", "create table bobs (a own)", "set role ann", "drop table own3", "drop type own"] + OVER,
    SAFE + ["revoke usage on type e1 from public", "revoke usage on schema public from public", "grant create on schema s1 to ann", "grant usage on schema s1 to ann"] + AS + ["select a from t1", "select a from public.t1", "create table s1.own (a public.e1)", "create table s1.own (a int)", "set search_path = public, s1", "select current_schemas(false)", "select * from own", "create table own2 (a int)", "select 'own2'::regclass", "drop table own, own2",
            "select pg_table_is_visible('s1.t'::regclass)", "reset role", "grant usage on schema public to public", "reset search_path"] + OVER,
    # whoever may make roles
    SAFE + ["alter role ann createrole", "create role root superuser"] + AS + ["create role eve", "create role fay superuser", "create role fay createdb", "create role fay replication", "create role fay bypassrls", "create role fay createrole login", "alter role eve createdb", "alter role eve superuser", "alter role eve nosuperuser", "alter role eve login", "alter role bob login", "alter role root login", "alter role root nosuperuser", "alter role eve rename to eva",
            "alter role bob rename to ben", "drop role bob", "drop role eva", "drop role root", "grant root to ann", "grant bob to ann", "grant fay to bob", "set role fay", "create role gil", "set role ann", "revoke fay from bob", "drop role fay", "create role hal in role bob", "create role hal role bob", "drop role hal", "reset role", "drop role if exists fay, eve, eva, hal, gil, root"] + BONDS + OVER,
    # the database itself
    SAFE + ["revoke connect on database postgres from public", "grant create on database postgres to bob"] + AS + ["select pg_database_size('postgres')", "create schema own", "set role bob", "create schema own", "create table own.t (a int)", "drop schema own cascade", "reset role", "grant connect on database postgres to public", "revoke create on database postgres from bob"] + OVER,
]
DOMS = ["create domain d1 as int check (value > 0)", "create domain d2 as text default 'a' constraint c2 check (value <> 'b')", "create domain d3 as e1", "create domain d4 as int default nextval('q1')", "create domain d5 as d1", "revoke usage on type e1, d1, d2, d3, d4, d5 from public",
        "create table t4 (a d1, b d2, c int)", "insert into t4 values (1, 'x', 5), (2, 'y', -6)", "create table t5 (a int, b d4)", "create table mine (a int, b d1, c text)", "alter table mine owner to ann"]
USES = ["select 5::d1", "select '{1}'::d1[]", "select (-5)::d1", "select 'x'::d3", "select a, b from t4 order by a", "insert into t4 (c) values (1)", "insert into t4 (a) values (-1)", "update t4 set a = c", "update t4 set a = c where c > 0", "update t4 set b = 'b'", "insert into t4 (a) select c from t4", "insert into t5 (a) values (1)", "prepare pd (d1) as select $1", "execute pd (-1)"]
MAKES = ["create table own (a d1)", "create table own (a d1[])", "create table own (a d3)", "create table own (a d5)", "create domain own as d1", "create domain own as e1", "create domain own as d1[]", "create domain own as int check (value::d1 > 0)", "create domain own as int default 5::d1", "create domain own as int", "create domain s1.own as int", "create domain nope.own as int", "create table own (a int check (a::d1 > 0))", "create table own (a int default 5::d1)",
         "alter table mine add x d1", "alter table mine alter a type d1", "alter table mine alter b set default 5", "alter table mine add check (b > 0)", "alter table mine add check (a::d1 > 0)", "alter table mine alter c set default 'x'::e1", "alter table mine alter a type text using a::d1::text"]
OWNS = ["alter domain d1 set default 5", "alter domain d1 drop default", "alter domain d1 set not null", "alter domain d1 drop not null", "alter domain d1 add check (value < 100)", "alter domain d2 drop constraint c2", "alter domain d2 rename constraint c2 to k", "alter domain d2 validate constraint c2", "alter domain d1 rename to own", "alter domain d1 owner to bob", "alter type d1 rename to own", "drop domain d1", "drop domain if exists d5", "drop type d5",
        "comment on domain d1 is 'own'", "comment on constraint c2 on domain d2 is 'own'", "grant usage on domain d1 to bob", "revoke usage on domain d1 from bob", "alter domain nope set not null", "alter domain d1 set schema s1"]
apart = lambda all: ["begin", "savepoint a"] + [y for x in all for y in (x, "rollback to a")] + ["rollback"]
GONE = ["reset role", "drop table t4, t5, mine", "drop domain d5, d4, d3, d2, d1"]
LIMITED += [
    SAFE + DOMS + AS + apart(USES + MAKES + OWNS) + GONE + OVER,
    SAFE + DOMS + ["grant all on t4, t5 to ann", "grant create on schema public to ann"] + AS + apart(USES + MAKES + OWNS) + GONE + OVER,
    SAFE + DOMS + ["grant all on t4, t5 to ann", "grant usage on q1 to ann", "grant create on schema public, s1 to ann", "grant usage on type e1, d1, d3, d5 to ann"] + AS + apart(USES + MAKES + OWNS) + GONE + OVER,
    SAFE + DOMS + ["alter domain d%d owner to ann" % i for i in range(1, 6)] + ["grant create on schema public to ann", "grant select, insert on t4 to ann"] + AS + apart(USES + MAKES + OWNS) + GONE + OVER,
    # the right to a type goes, and so does its owner
    SAFE + DOMS + ["grant create on schema public to ann", "grant usage on type d1 to ann"] + AS + ["create domain own as d1", "create table own2 (a own, b d1)", "insert into own2 values (1, 1)", "@2 revoke usage on type d1 from ann", "insert into own2 values (2, 2)", "insert into own2 values (0, 2)", "alter domain own add constraint k check (value < 9)", "insert into own2 values (9, 2)", "create domain own3 as d1", "create domain own3 as own", "alter table own2 add c d1", "grant usage on domain own to bob", "@2 alter domain own owner to bob", "alter domain own drop constraint k", "drop domain own", "select * from own2 order by a", "drop table own2", "drop domain own3", "reset role", "drop domain own"] + GONE + OVER,
]
CHOSEN += LIMITED

# What settings a role begins with. No script logs in: that's for `pkg/front/front_tests.blood`.
HABIT = "select (select rolname from pg_authid where oid = setrole), setdatabase = 0, x from pg_db_role_setting, unnest(setconfig) x order by 1, 2, 3"
WHOSE = ["alter role ann", "alter role ann", "alter role bob", "alter role root", "alter role current_user", "alter role session_user", "alter role all", "alter user ann in database postgres", "alter role all in database postgres", "alter database postgres", "alter role eve", "alter role ann in database nodb"]
HABITS = ["set work_mem to '1MB'", "set work_mem = 2048", "set work_mem to default", "set work_mem to 'x'", "set work_mem to 1", "set search_path to a, \"B c\", '$user'", "set search_path from current", "set datestyle to iso, dmy", "set time zone 'Europe/Paris'", "set time zone local", "set timezone to 'Nowhere/Land'",
          "set role to bob", "set role bob", "set role none", "set role to 'nobody'", "set role to default", "set zip to 1", "set my.own to 'm'", "set my.own to 'n'", "set \"a b.c\" to 1", "set server_version to 1", "set is_superuser to on", "set max_connections to 1", "set default_transaction_read_only to on",
          "set statement_timeout to '1min'", "set lock_timeout from current", "set application_name to 'a=b, \"c\"'", "set names 'utf8'", "reset work_mem", "reset search_path", "reset role", "reset my.own", "reset zip", "reset server_version", "reset all", "reset time zone", "set local work_mem to 1", "reset transaction_read_only"]
CLEAN = ["rollback", "reset session authorization", HABIT, "alter role all reset all", "alter database postgres reset all", "alter role postgres reset all", "drop role if exists ann, bob, carl, dora, eve, root", HABIT]
ROLES = PLAIN + ["alter role ann createrole", "create role root superuser", "grant bob to ann with admin option"]
CHOSEN += [ROLES + ["set lock_timeout to 5000"] + ["%s %s" % (w, x) for x in HABITS] + [HABIT] + CLEAN for w in WHOSE[1:]]
CHOSEN += [ROLES + ["set session authorization " + me] + ["%s %s" % (w, x) for w in WHOSE[1:] for x in HABITS[:3] + ["set role bob", "set my.own to 1", "reset my.own", "reset all"]] + CLEAN for me in ["ann", "bob", "root"]]
CHOSEN += [ROLES + ["alter role bob set work_mem to 512", "begin", "alter role bob reset all", HABIT, "savepoint a", "alter role bob set lock_timeout to 7", "rollback to a", HABIT, "commit", "alter role bob set work_mem to 512", "alter role bob rename to eve", HABIT, "alter role eve nosuperuser", "drop role eve", HABIT, "begin read only", "alter role ann set work_mem to 512"] + CLEAN]


def habits_script(r):
    out = list(ROLES)
    for _ in range(r.randint(10, 30)):
        k = r.random()
        if k < 0.75:
            s = "%s %s" % (r.choice(WHOSE), r.choice(HABITS))
        elif k < 0.85:
            s = r.choice(["set role " + r.choice(["ann", "bob", "root"]), "reset role", "set session authorization ann", "reset session authorization"])
        elif k < 0.93:
            s = r.choice(["begin", "commit", "rollback", "savepoint a", "rollback to a"])
        else:
            s = r.choice(["drop role bob", "create role bob", HABIT])
        out.append(s)
    return out + CLEAN


def limited_script(r):
    """Roles with a few rights, which others change while they try what there is."""
    out = list(SAFE)
    columns = lambda: ", ".join(sorted(r.sample("abcd", r.randint(1, 3))))
    def deal(way, to):
        what = r.choice(["select", "insert", "update", "delete", "select, insert", "all", "select (%s)" % columns(), "insert (%s)" % columns(), "update (%s)" % columns(), "select (%s)" % columns()])
        on = "t1" if "(" in what else r.choice(["t1", "t1", "t1", "t2", "t3", "all tables in schema public", "all sequences in schema public"])
        if "sequences" in on:
            what = r.choice(["usage", "select", "update", "all"])
        return "%s %s on %s %s %s" % (way, what, on, to, r.choice(["ann", "ann", "bob", "public"]))
    for _ in range(r.randint(1, 5)):
        out.append(deal("grant", "to"))
    if r.random() < 0.3:
        out.append("grant bob to ann" + r.choice(["", " with inherit false"]))
    if r.random() < 0.15:
        out.append("alter table %s owner to %s" % (r.choice(["t1", "t2"]), r.choice(["ann", "bob"])))
    out += [r.choice(["set role ann", "set session authorization ann"])] + r.sample(PLANS, 3)
    for _ in range(r.randint(15, 40)):
        k = r.random()
        if k < 0.35:
            s = r.choice(READS)
        elif k < 0.65:
            s = r.choice(WRITES)
        elif k < 0.75:
            s = r.choice(RUNS)
        elif k < 0.8:
            s = r.choice(WAYS[:8] + FREE)
        elif k < 0.9:
            s = "@2 " + r.choice([deal("grant", "to"), deal("revoke", "from"), deal("revoke", "from"), "grant bob to ann", "revoke bob from ann"])
        elif k < 0.94:
            s = r.choice(["set role bob", "set role ann", "reset role", "set role carl"])
        else:
            s = r.choice(["begin", "commit", "rollback", "begin isolation level repeatable read"])
        out.append(s)
    return out + OVER


def script(r):
    k = r.random()
    if k < 0.1:
        return habits_script(r)
    if k < 0.4:
        return limited_script(r)
    if k < 0.7:
        return rights_script(r)
    out = list(MAKE)
    objects = ["table t1", "table t2", "sequence q1", "type e1", "domain d1", "type d1", "schema s1"]
    for _ in range(r.randint(8, 25)):
        k = r.random()
        a, b = r.choice(WHO), r.choice(WHO)
        if k < 0.2:
            s = r.choice(["create table t1 (a serial primary key, b int)", "create domain d1 as int", "create domain d1 as int default 5", "create table t2 (a d1, b int)", "create table t2 (a int, b int default 1)", "create sequence q1", "create type e1 as enum ('x')", "create schema s1", "create schema s1 authorization " + a, "create table s1.t (a int)"])
        elif k < 0.3:
            s = "alter %s owner to %s" % (r.choice(objects), r.choice([a, a, "postgres", "current_user", "session_user"]))
        elif k < 0.42:
            s = "grant %s to %s%s%s" % (a, b, r.choice(["", "", " with admin option", " with admin true, inherit false", " with set false", " with admin false"]), r.choice(["", "", " granted by " + r.choice(WHO)]))
        elif k < 0.52:
            s = "revoke %s%s from %s%s%s" % (r.choice(["", "", "admin option for ", "set option for "]), a, b, r.choice(["", "", " granted by " + r.choice(WHO)]), r.choice(["", " cascade"]))
        elif k < 0.62:
            s = r.choice(["set role " + a, "set role " + a, "reset role", "set session authorization " + a, "reset session authorization"])
        elif k < 0.67:
            s = r.choice(["reassign owned by %s to %s" % (a, b), "drop owned by %s%s" % (a, r.choice(["", " cascade"]))])
        elif k < 0.72:
            s = "drop role " + a
        elif k < 0.77:
            s = "create role %s superuser%s" % (a, r.choice(["", " in role " + b, " admin " + b]))
        elif k < 0.82:
            s = r.choice(["begin", "commit", "rollback", "savepoint a", "rollback to a"])
        elif k < 0.9:
            s = r.choice(BONDS)
        else:
            s = r.choice(SEE + IS)
        out.append(s)
    return out + ["commit"] + SEE + BONDS + IS


def rights_script(r):
    """Roles that may do little, and what they're given."""
    out = PLAIN + THINGS
    some = lambda all: ", ".join(r.sample(all, r.randint(1, 2)))
    to = lambda: r.choice([r.choice(WHO), r.choice(WHO), some(WHO), "public"])
    for _ in range(r.randint(10, 30)):
        k = r.random()
        table = r.choice(["t1", "t1", "t2", "t1, t2", "q1", "all tables in schema public"])
        rights = r.choice([some(["select", "insert", "update", "delete"]), "all", "select", some(["select (a)", "update (a, b)", "insert (b)", "all (b)"])])
        if k < 0.35:
            s = "grant %s on %s to %s%s%s" % (rights, table, to(), r.choice(["", " with grant option", " with grant option"]), r.choice(["", "", "", " granted by " + r.choice(WHO)]))
        elif k < 0.55:
            s = "revoke %s%s on %s from %s%s%s" % (r.choice(["", "", "grant option for "]), rights, table, to(), r.choice(["", "", "", " granted by " + r.choice(WHO)]), r.choice(["", " cascade"]))
        elif k < 0.62:
            s = "%s %s to %s" % ("grant", r.choice(["usage on schema s1", "all on schema s1", "usage on type e1", "usage on type d1", "all on domain d1", "usage on q1", "all on sequence q1"]), to())
        elif k < 0.67:
            s = "revoke %s from %s" % (r.choice(["usage on schema s1", "all on schema s1", "usage on type e1", "usage on type d1", "all on domain d1", "usage on q1", "all on sequence q1"]), to())
        elif k < 0.72:
            s = r.choice(["grant %s to %s", "revoke %s from %s"]) % (r.choice(WHO), r.choice(WHO))
        elif k < 0.82:
            s = r.choice(["set role " + r.choice(WHO), "set role " + r.choice(WHO), "reset role"])
        elif k < 0.86:
            out.append("reset role")
            s = "alter %s owner to %s" % (r.choice(["table t1", "table t2", "domain d1"]), r.choice(WHO))
        elif k < 0.92:
            s = "alter default privileges %s%s %s on tables %s %s" % (r.choice(["", "for role " + r.choice(WHO) + " "]), r.choice(["", "in schema public "]), *r.choice([("grant select", "to"), ("grant all", "to"), ("revoke all", "from"), ("revoke select", "from")]), to())

        elif k < 0.95:
            s = "drop owned by %s" % r.choice(WHO)
        else:
            s = r.choice(HAS)
        out.append(s)
    return out + ["reset role"] + RIGHTS + USUAL + HAS + ["create table t3 (a int)"] + RIGHTS[:1]


def is_known(statement, a, b, script):
    """Differences that are all right."""
    if a.startswith("err\tXX000\tcould not find tuple for default ACL"):
        return True
    # Which of the things that one may not touch is told first, and whether a column's table is called a relation.
    if all(re.match(r"err\t42501\t(permission denied for table|must be owner of (table|relation)) ", x) for x in (a, b)):
        return True
    # Ours says when the first password shuts the server to those without one.
    if b == a + "\tnotice\t00000\tfrom now on, whoever connects to this database's server needs a password\t":
        return True
    # Why one may not change a role: there can be several reasons.
    if all(x.startswith("err\t42501\tpermission denied to alter role\t") for x in (a, b)):
        return True
    # A part of WITH that nobody reads takes the rights here too.
    if re.match(r"(prepare p\d+ as |execute p\d+)?with x as \(select [^()]*\) select 1$", statement) and b.startswith("err\t42501\tpermission denied for table"):
        return True
    lines = lambda x: [sorted(y.split("\\n")) for y in x.split("\t")]
    # Revoking rights on a table by someone who may not, stock warns once more for every column, its own among them.
    by_name = lambda x: re.sub(r"\{([^{}]*)\}", lambda m: "{%s}" % ",".join(sorted(m.group(1).split(","))), x)
    # Lists of rights in another order, which only says when who got what.
    if "acl" in statement and by_name(a) == by_name(b):
        return True
    # Two that change the rights on one thing at once: ours wait for each other.
    if "XX000\ttuple concurrently updated" in a:
        return True
    # Stock takes a default that leaves even the owner nothing for none at all.
    if "relacl" in statement and re.search("alter default privileges .*revoke all", script) and b.count("{}") > a.count("{}"):
        return True
    a = re.sub(r'\twarning\t0100[67]\t[^\t]*for column "[^\t]*" of relation "[^\t]*"\t[^\t]*', "", a) if " (" not in statement and ("revoke" in statement or statement.startswith("drop owned")) else a
    if a.split("\t") == b.split("\t"):
        return True
    if " (a)" in statement and " on q1" in statement:
        return b.startswith(("err\t0A000", "err\t42501"))
    # Of several tables, any of those that one may not change can be told, and in any order.
    if " all tables " in statement or statement.startswith("drop owned"):
        if all(re.match(r"err\t42501\tpermission denied for (table|column)", x) for x in (a, b)):
            return True
        told = lambda x: sorted(re.findall(r"warning\t\w+\t[^\t]*", x))
        if a.startswith("ok") and b.startswith("ok") and told(a) == told(b):
            return True
    # With two mistakes in one statement, either can be told.
    if statement.startswith(("grant ", "revoke ")) and " granted by " in statement and a.startswith(("err\t42P01", "err\t42703")) and b.startswith("err\t42501"):
        return True
    if " granted by " in statement and "only supports USAGE" in a and "must inherit privileges" in b:
        return True
    if " to public with grant option" in statement and sorted(x.split("\t")[1] for x in (a, b)) == ["0LP01", "42501"]:
        return True
    if " all tables " in statement and b.startswith("err\t0LP01\tgrant options cannot be granted back") and a.startswith("err\t42501"):
        return True
    # Whoever may give only rights that columns don't have can't revoke all in stock, because of a column that every table has.
    # With several tables, the next one may be refused here for a reason of its own.
    of = re.match(r'err\t42501\tpermission denied for column "tableoid" of relation "(\w+)"', a)
    if statement.startswith(("revoke ", "drop owned ")) and of and (b.startswith(("ok\tREVOKE", "ok\tDROP OWNED")) or re.match(rf'err\t42501\tpermission denied for table (?!{of[1]}\b)', b)):
        return True
    # Objects that a role has, or that would go along, are told in another order.
    if a.startswith("err\t2BP01") and lines(a) == lines(b):
        return True
    # The role and the thing are both missing, and either can be told. Or the one thing that others need is named.
    if " owner to " in statement and all(re.match(r"err\t(42704|42P01|3F000)\t", x) for x in (a, b)):
        return True
    if statement.startswith("drop owned") and a.split("\t")[3:] == b.split("\t")[3:] and a.startswith("err\t2BP01"):
        return True
    # A role that's to be a member of itself isn't there yet when we look.
    if re.match(r"create role (\w+) .*\b\1\b", statement) and a.startswith("err\t0LP01") and b.startswith("err\t42704"):
        return True
    # Stock's setting keeps the name that the role had when it was taken on.
    return "current_setting('role')" in statement and " rename to " in script
