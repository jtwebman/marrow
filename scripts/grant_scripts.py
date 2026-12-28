"""Scripts about whose things are, and who's a member of whom, for scripts/sql_diff.py."""

import re

WHO = ["ann", "bob", "carl", "dora"]
MAKE = ["create role %s superuser%s" % (n, " noinherit" if n == "carl" else "") for n in WHO]
SEE = ["select relname, relkind, pg_get_userbyid(relowner) from pg_class where relnamespace = 'public'::regnamespace and relkind <> 'i' order by 1",
       "select nspname, pg_get_userbyid(nspowner) from pg_namespace where nspname like 's_' order by 1",
       "select typname, pg_get_userbyid(typowner) from pg_type where typnamespace = 'public'::regnamespace and typtype = 'e' order by 1"]
BONDS = ["select pg_get_userbyid(roleid), pg_get_userbyid(member), pg_get_userbyid(grantor), admin_option, inherit_option, set_option from pg_auth_members where roleid >= 16384 order by 1, 2, 3"]
IS = ["select current_user, session_user, user, current_role, current_setting('role'), current_setting('session_authorization'), current_setting('is_superuser')"]
END = ["rollback", "reset session authorization", "drop owned by ann, bob, carl, dora cascade", "drop role ann, bob, carl, dora", "select rolname from pg_authid where oid >= 16384"]

CHOSEN = [
    # whoever makes something owns it, with what goes along
    MAKE + ["create table t0 (a serial primary key, b int generated always as identity)", "set role ann", "create table t1 (a serial primary key, b int generated always as identity)", "create index on t1 (b)", "create sequence q1", "create type e1 as enum ('x')",
            "create schema s1", "create schema authorization bob", "create schema s2 authorization carl", "create table s2.t (a serial)"] + SEE + ["select relname, pg_get_userbyid(relowner) from pg_class where relnamespace = 's2'::regnamespace order by 1",
            "select nspname, pg_get_userbyid(nspowner) from pg_namespace where nspname in ('ann', 'bob', 'public') and nspname <> 'public' order by 1", "select relname, pg_get_userbyid(relowner) from pg_class where relname in ('t1_pkey', 't1_b_idx', 't0_pkey') order by 1", "drop schema bob"] + END,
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
]


def script(r):
    out = list(MAKE)
    objects = ["table t1", "table t2", "sequence q1", "type e1", "schema s1"]
    for _ in range(r.randint(8, 25)):
        k = r.random()
        a, b = r.choice(WHO), r.choice(WHO)
        if k < 0.2:
            s = r.choice(["create table t1 (a serial primary key, b int)", "create table t2 (a int, b int default 1)", "create sequence q1", "create type e1 as enum ('x')", "create schema s1", "create schema s1 authorization " + a, "create table s1.t (a int)"])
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


def is_known(statement, a, b, script):
    """Differences that are all right."""
    lines = lambda x: [sorted(y.split("\\n")) for y in x.split("\t")]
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
