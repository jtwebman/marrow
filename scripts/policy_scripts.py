"""Scripts about CREATE POLICY and what it says of tables, for scripts/sql_diff.py."""

WHO = ["ann", "bob", "carl"]
MAKE = ["create role ann", "create role bob", "create role carl"]
THINGS = ["create type mood as enum ('ok', 'sad')", "create table t (a int, b text, who text, m mood)", "create table u (a int)"]
SEE = ["select polname, polrelid::regclass::text, polcmd, polpermissive, array(select case x when 0 then '-' else pg_get_userbyid(x) end from unnest(polroles) x)::text, pg_get_expr(polqual, polrelid), pg_get_expr(polwithcheck, polrelid) from pg_policy order by 2, 1"]
NEEDS = ["select polname, refobjsubid, deptype from pg_depend join pg_policy p on p.oid = objid where classid = 'pg_policy'::regclass and refclassid = 'pg_class'::regclass group by 1, 2, 3 order by 1, 2, 3"]
END = ["rollback", "reset role", "drop owned by ann, bob, carl cascade", "drop role ann, bob, carl", "select rolname from pg_authid where oid >= 16384"]

CHOSEN = [
    MAKE + THINGS + ["create policy p1 on t", "create policy p1 on t", "create policy p2 on t as restrictive for select to ann, bob using (b = 'x' and who = current_user)", "create policy p3 on t for insert to public with check (a > 1)",
                     "create policy p4 on t for update using (m = 'ok') with check (length(b) < 9)", "create policy p5 on t for delete to current_user, session_user, ann, ann using (a > 1 or a is null)", "create policy p6 on t to ann, public, bob", "create policy p7 on t using (null) with check ('true')",
                     "create policy \"P 8\" on u as permissive for all using (a in (1, 2)) with check (a between 1 and 3)"] + SEE + NEEDS
         + ["create policy p on t for insert using (true)", "create policy p on t for insert to nobody using (true)", "create policy p on t for select with check (true)", "create policy p on t for delete using (true) with check (true)", "create policy p on nope to nobody", "create policy p on nope",
            "create policy p on pg_class", "create policy p1 on t using (zz)", "create policy p1 on t to nobody", "create policy p on t using (a)", "create policy p on t using (max(a) > 1)", "create policy p on t using (generate_series(1, a) > 1)", "create policy p on t using (u.a > 1)", "create policy p on s.t",
            "create sequence q", "create policy p on q", "create index i on t (a)", "create policy p on i", "create policy p on t using (t is not null)", "create policy r on t using (row(t.*) is null)"] + SEE + END,
    MAKE + THINGS + ["create policy p1 on t", "create policy p2 on t for select using (b = 'x')", "create policy p3 on t for insert with check (a > 1)", "create policy p4 on t for update to ann using (m = 'ok') with check (m = 'sad')", "create policy p5 on t to ann, bob using (a > 5)", "alter policy p2 on t with check (true)",
                     "alter policy p3 on t using (true)", "alter policy nope on t using (true)", "alter policy nope on t using (zz)", "alter policy p1 on t", "alter policy p1 on t to bob using (a < 3) with check (a < 2)", "alter policy p1 on t with check (a < 1)", "alter policy p2 on t rename to p1", "alter policy p2 on t rename to p2",
                     "alter policy p2 on t rename to \"P 2\"", "alter policy p2 on t rename to x", "alter policy if exists nope on t rename to x", "alter policy if exists nope on nope rename to x", "alter table t rename a to n", "alter table t rename to things", "alter type mood rename to moods", "alter type moods rename value 'ok' to 'fine'"] + SEE + NEEDS
         + ["alter table things alter n type bigint", "alter table things alter n type int", "alter table things alter who type varchar", "alter table things drop b", "alter table things drop b cascade", "drop type moods", "drop type moods cascade"] + SEE + ["alter table things drop who", "alter table things drop n"]
         + ["comment on policy p1 on things is 'one'", "comment on policy nope on things is 'one'", "comment on policy p1 on nope is 'one'", "select obj_description(oid, 'pg_policy') from pg_policy where polname = 'p1'", "drop role ann", "drop owned by ann"] + SEE + ["drop role ann", "drop owned by bob"] + SEE
         + ["select count(*) from pg_description where description = 'one'", "create role ann", "drop policy nope on things", "drop policy if exists nope on things", "drop policy if exists nope on nope", "drop policy if exists nope on s.t", "drop policy p on nope", "drop policy p3 on things cascade", "drop table things"] + SEE + END,
    # whose table it is
    MAKE + ["grant all on schema public to ann, bob", "create table t (a int)", "create policy p on t to ann, bob", "create policy o on t to bob", "alter table t owner to ann", "set role bob", "create policy n on t", "alter policy p on t using (true)", "alter policy p on t rename to n", "drop policy p on t", "drop policy if exists p on t", "drop policy nope on t",
            "drop policy if exists nope on t", "comment on policy p on t is 'x'", "comment on policy nope on t is 'x'", "alter table t disable row level security", "alter table t no force row level security", "drop owned by bob"] + SEE + ["set role ann", "create policy n on t", "alter policy p on t using (a > 1)", "alter policy p on t rename to m", "drop policy n on t",
            "comment on policy m on t is 'x'", "alter table t disable row level security"] + SEE + ["reset role", "reassign owned by bob to carl"] + SEE + ["grant ann to bob", "set role bob", "drop owned by bob"] + SEE + END,
    MAKE + ["create table t (a int)", "begin", "create policy p on t using (a > 1)"] + SEE + ["savepoint a", "drop policy p on t", "create policy q on t"] + SEE + ["rollback to a"] + SEE + ["alter policy p on t rename to z", "commit"] + SEE + ["begin read only", "create policy p on t", "rollback", "begin read only", "drop policy z on t", "rollback"] + END,
    # at the same time
    MAKE + ["create table t (a int)", "begin", "create policy p on t to ann", "@2 drop role ann", "commit"] + SEE + ["@2 drop role ann"] + END,
    MAKE + ["create table t (a int)", "begin", "@2 begin", "@2 select * from t", "@2 commit", "create policy p on t", "@2 create policy p on t", "commit"] + SEE + END,
]


def script(r):
    out = MAKE + THINGS + r.sample(["create policy p on t", "create policy q on t using (a > 1)", "create policy p on u for select to ann, bob using (a is null)", "create policy r on t for insert to bob with check (m = 'ok')"], r.randint(0, 3))
    conditions = ["a > %d" % r.randint(0, 9), "b = 'x'", "who = current_user", "m = 'ok'", "m <> 'sad' and a < 5", "true", "false", "null", "a", "zz = 1", "b like 'x%' or a in (1, 2)", "coalesce(a, 0) = length(b)", "current_setting('app.tenant', true) = who", "(a + 1) * 2 > a", "'2024-01-02'::date > date '2024-01-01'", "u.a = 1"]
    condition = lambda: r.choice(conditions)
    def to():
        return "" if r.random() < 0.4 else " to " + ", ".join(r.choices(WHO + ["public", "current_user", "nobody"], weights=[5, 5, 5, 2, 2, 0.5], k=r.randint(1, 3)))
    policy = lambda: r.choice(["p", "p", "q", "r"])
    table = lambda: r.choice(["t", "t", "t", "u"])
    for _ in range(r.randint(10, 30)):
        k = r.random()
        if k < 0.35:
            command = r.choice(["", "", " for all", " for select", " for insert", " for update", " for delete"])
            using, check = r.random() < 0.6, r.random() < 0.4
            if r.random() < 0.85:
                using, check = using and "insert" not in command, check and "select" not in command and "delete" not in command
            s = "create policy %s on %s%s%s%s%s%s" % (policy(), table(), r.choice(["", "", " as permissive", " as restrictive"]), command, to(), " using (%s)" % condition() if using else "", " with check (%s)" % condition() if check else "")
        elif k < 0.47:
            s = "alter policy %s on %s%s%s%s" % (policy(), table(), to(), r.choice(["", " using (%s)" % condition()]), r.choice(["", "", " with check (%s)" % condition()]))
        elif k < 0.52:
            s = "alter policy %s on %s rename to %s" % (policy(), table(), policy())
        elif k < 0.62:
            s = "drop policy %s%s on %s" % (r.choice(["", "if exists "]), policy(), table())
        elif k < 0.72:
            s = r.choice(["alter table t rename a to n", "alter table t rename n to a", "alter table t drop b", "alter table t drop b cascade", "alter table t add b text", "alter table t drop who cascade", "alter table t alter a type bigint", "alter table t alter a type int", "alter type mood rename value 'ok' to 'fine'",
                          "alter type mood rename value 'fine' to 'ok'", "drop type mood", "drop type mood cascade", "create type mood as enum ('ok', 'sad')", "alter table t add m mood", "drop table u", "create table u (a int)", "alter table u rename to t", "alter table t set schema public"])
        elif k < 0.8:
            s = r.choice(["drop owned by %s", "drop role %s", "create role %s", "alter table t owner to %s"]) % r.choice(WHO)
        elif k < 0.87:
            s = r.choice(["begin", "commit", "rollback", "savepoint a", "rollback to a"])
        else:
            s = r.choice(SEE + SEE + NEEDS)
        out.append(s)
    return out + ["commit"] + SEE + NEEDS + END
