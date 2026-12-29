"""Scripts that change rows through views, for scripts/sql_diff.py: views of views, with conditions, check options, defaults and
columns that are expressions."""

T = [
    "create table t (id int primary key, a int default 3, b text default 'tb', c int unique)",
    "insert into t values (1, 1, 'x', 1), (2, 2, 'y', 2), (3, 3, null, null), (4, 14, 'w', 4), (5, null, 'v', 5), (6, 6, 'u', null)",
    "create table s (k int, v int)",
    "insert into s values (2, 200), (3, 3), (5, 8), (9, 9), (12, null)",
]
ALL = "select * from t order by id"
ABOUT = [
    "select c.relname, pg_relation_is_updatable(c.oid, false) from pg_class c where relkind = 'v' and relnamespace = 'public'::regnamespace order by 1",
    "select table_name, is_updatable, is_insertable_into, check_option from information_schema.views where table_schema = 'public' order by 1",
]


class View:
    """`columns` are names, whether they're numbers, and whether they're plain columns."""

    def __init__(self, name, columns):
        self.name, self.columns = name, columns

    def some(self, r, number=None, plain=None):
        fits = [c for c in self.columns if number in (None, c[1]) and plain in (None, c[2])]
        return r.choice(fits)[0] if fits else None


def number(r):
    return r.choice(["0", "1", "2", "3", "4", "5", "7", "9", "12", "14", "20", "-1", "null"])


def value(r, view, column, prefix=""):
    name, is_number, _ = column
    if r.random() < 0.12:
        return "default"
    other = view.some(r, is_number)
    if is_number:
        return r.choice([number(r), number(r), number(r), "%s%s + 1" % (prefix, other), "%s%s * 2" % (prefix, other)])
    return r.choice(["'n'", "'long'", "null", "%s%s || 'z'" % (prefix, other)])


def condition(r, view, prefix=""):
    n = view.some(r, True)
    if n is None:
        return "true"
    n = prefix + n
    return r.choice(["%s > 2" % n, "%s < 10" % n, "%s = 3" % n, "%s is not null" % n, "%s in (1, 2, 5, 9)" % n, "%s %% 2 = 0" % n, "%s > 1 and %s < 13" % (n, n), "%s is null or %s <> 4" % (n, n)])


def make_view(r, name, below):
    """A view of the table or of another view, and the statement that makes it."""
    taken = r.sample(below.columns, r.randint(max(1, len(below.columns) - 2), len(below.columns)))
    out, items = [], []
    for c, is_number, _ in taken:
        n = r.choice([c, c, c, c + name[-1]])
        items.append(c if n == c else "%s as %s" % (c, n))
        out.append((n, is_number, True))
    if r.random() < 0.4:
        c, is_number, _ = r.choice(below.columns)
        items.append("%s as e%s" % ("%s + 10" % c if is_number else "upper(%s)" % c, name[-1]))
        out.append(("e" + name[-1], is_number, False))
    if r.random() < 0.08:
        items.append("%s as twice%s" % (taken[0][0], name[-1]))
        out.append(("twice" + name[-1], taken[0][1], True))
    text = "create view %s as select %s from %s" % (name, ", ".join(items), below.name)
    if r.random() < 0.65:
        text += " where " + condition(r, below)
    text += r.choice(["", "", " with check option", " with local check option", " with cascaded check option"])
    return View(name, out), text


def returning(r, view, more=()):
    if r.random() < 0.4:
        return ""
    names = [c[0] for c in view.columns]
    return " returning " + r.choice(["*", "%s.*" % view.name, "old.%s, new.%s" % (r.choice(names), r.choice(names)), ", ".join(r.sample(names, r.randint(1, len(names)))), "old.*, new.*"] + list(more))


def insert(r, view):
    columns = r.sample(view.columns, r.randint(1, len(view.columns)))
    if r.random() < 0.7:
        columns = [c for c in columns if c[2]] or columns
    plain = [c for c in view.columns if c[2]]
    if r.random() < 0.3:
        listed, columns = "", (plain if r.random() < 0.6 else view.columns)[: r.randint(1, len(view.columns))]
    else:
        listed = " (%s)" % ", ".join(c[0] for c in columns)
    k = r.random()
    if k < 0.08:
        return "insert into %s default values" % view.name + returning(r, view)
    if k < 0.2:
        source = " select %s from s where k > 4" % ", ".join(r.choice(["k", "k + 20", "v"]) if c[1] else "'s' || k" for c in columns)
    else:
        rows = []
        for _ in range(r.choice([1, 1, 2, 3])):
            rows.append("(%s)" % ", ".join(r.choice([number(r), str(r.randint(20, 60)), "default"]) if c[1] else r.choice(["'i'", "null", "default"]) for c in columns))
        source = " values " + ", ".join(rows)
    out = "insert into %s%s%s" % (view.name, listed, source)
    if r.random() < 0.5:
        key = r.choice([" (%s)" % view.some(r, True), " (%s)" % view.some(r, True), ""])
        what = r.choice(["nothing", "nothing", "update", "update", "update", "select"])
        if what == "update":
            c = r.choice(view.columns)
            out += " on conflict%s do update set %s = %s" % (key, c[0], value(r, view, c, r.choice(["excluded.", view.name + "."])))
            if r.random() < 0.4:
                out += " where " + condition(r, view, view.name + ".")
        elif what == "select":
            return out + " on conflict%s do select" % key + " returning *"
        else:
            out += " on conflict%s do nothing" % key
    return out + returning(r, view, ["excluded.*"] if " do update" in out else [])


def update(r, view):
    sets = r.sample(view.columns, r.choice([1, 1, 2]) if len(view.columns) > 1 else 1)
    if r.random() < 0.7:
        sets = [c for c in sets if c[2]] or sets
    out = "update %s set %s" % (view.name, ", ".join("%s = %s" % (c[0], value(r, view, c)) for c in sets))
    if r.random() < 0.25 and view.some(r, True):
        n = view.some(r, True)
        return out.replace(" + 1", " + v") + " from s where %s = k" % n + returning(r, view, ["*", "s.*"])
    if r.random() < 0.8:
        out += " where " + condition(r, view)
    return out + returning(r, view)


def delete(r, view):
    out = "delete from %s" % view.name
    if r.random() < 0.25 and view.some(r, True):
        return out + " using s where %s = k" % view.some(r, True) + returning(r, view, ["*"])
    return out + (" where " + condition(r, view) if r.random() < 0.9 else "") + returning(r, view)


def merge(r, view):
    on = view.some(r, True)
    if on is None:
        return delete(r, view)
    whens = []
    for _ in range(r.randint(1, 3)):
        c = r.choice(view.columns)
        columns = [x for x in view.columns if x[2]] or view.columns
        whens.append(r.choice([
            " when matched then update set %s = %s" % (c[0], "v" if c[1] else "'m'"),
            " when matched and %s then update set %s = %s" % (condition(r, view, view.name + "."), c[0], "default" if r.random() < 0.3 else "k + 40" if c[1] else "'mm'"),
            " when matched and v > 5 then delete",
            " when not matched then insert (%s) values (%s)" % (", ".join(x[0] for x in columns), ", ".join("k" if x[1] else "'new'" for x in columns)),
            " when not matched then insert (%s) values (%s)" % (columns[0][0], "k + 30" if columns[0][1] else "'k'"),
            " when not matched by source and %s then delete" % condition(r, view, view.name + "."),
            " when not matched by source then update set %s = default" % c[0],
        ]))
    return "merge into %s using s on %s.%s = k%s" % (view.name, view.name, on, "".join(whens)) + returning(r, view, ["merge_action(), *"])


def script(r):
    out = list(T)
    base = View("t", [("id", True, True), ("a", True, True), ("b", False, True), ("c", True, True)])
    views, below = [], base
    for i in range(r.choice([1, 1, 2, 2, 3])):
        if views and r.random() < 0.15:
            below = base
        view, text = make_view(r, "v%d" % (i + 1), below)
        out.append(text)
        for c in view.columns:
            if r.random() < 0.15:
                out.append("alter view %s alter %s set default %s" % (view.name, c[0], r.choice(["70", "71 + 1"]) if c[1] else "'view'"))
        views.append(view)
        below = view
    if r.random() < 0.3:
        out += ABOUT
    for _ in range(r.randint(8, 25)):
        view = r.choice(views + [views[-1]] * 2)
        s = r.choice([insert, insert, update, update, delete, merge])(r, view)
        if r.random() < 0.15:
            s = "with w as (%s) select count(*) from w" % (s if " returning " in s else s + " returning *")
        out += r.choice([[s, ALL], [s, "select * from %s order by %s" % (view.name, ", ".join(str(i + 1) for i in range(len(view.columns))))], ["begin", s, ALL, r.choice(["rollback", "rollback", "commit"])]])
        if r.random() < 0.05:
            out.append(r.choice(["alter table t alter a set default 8", "alter table t alter b drop default", "alter table t alter c set default 77", "alter view %s alter %s drop default" % (view.name, view.columns[0][0]), "create index on t (a)"]))
    return out + [ALL]


V = T + ["create view v as select id, a, b from t where a < 10", "create view k as select id, a from t where a < 10 with check option"]
CROWDS = [
    # a row that another changes meanwhile: the view may not show it any more
    V + ["begin", "update t set a = 50 where id = 1", "@2 update v set b = 'two' where id = 1 returning *", "commit", ALL,
         "begin", "update t set a = 5 where id = 1", "@2 update v set b = 'two' where id < 3 returning *", "commit", ALL,
         "begin", "update t set a = 9 where id = 2", "@2 update k set a = a + 1 where id = 2 returning *", "commit", ALL,
         "begin", "update t set a = 60 where id = 2", "@2 delete from v where id = 2 returning *", "commit", ALL,
         "begin", "delete from t where id = 1", "@2 delete from v where id = 1 returning *", "commit", ALL],
    # what's in the way of an INSERT is hidden by the time it's there
    V + ["begin", "update t set a = 50 where id = 1", "@2 insert into v values (1, 1, 'n') on conflict (id) do update set b = excluded.b returning *", "commit", ALL,
         "begin", "insert into t values (20, 50)", "@2 insert into v values (20, 1, 'n') on conflict (id) do update set b = excluded.b returning *", "commit", ALL,
         "begin", "insert into t values (21, 5)", "@2 insert into v values (21, 1, 'n') on conflict (id) do update set b = excluded.b returning *", "commit", ALL,
         "begin", "insert into t values (22, 5)", "@2 insert into k values (22, 11) on conflict (id) do nothing", "rollback", ALL],
    V + ["begin", "update t set a = 50 where id = 2", "@2 merge into v using s on id = k when matched then update set b = 'm' when not matched and k > 5 then insert values (k, 1, 'new') returning merge_action(), *", "commit", ALL,
         "begin", "update t set a = 7 where id = 3", "@2 merge into k using s on id = k when matched then update set a = a + 2 returning merge_action(), *", "commit", ALL],
    # locks on the view and on what's below it
    V + ["begin", "update v set b = 'q' where id = 1", "@2 alter table t add z int", "commit", "begin", "update v set b = 'q' where id = 1", "@2 drop view v", "commit", "select * from v",
         "begin", "insert into k values (30, 1)", "@2 create or replace view k as select id, a from t where a < 5", "commit", "select * from k order by id"],
    V + ["begin", "create or replace view k as select id, a from t where a < 3 with check option", "@2 insert into k values (31, 5)", "commit", "begin", "alter table t rename column a to n", "@2 update k set a = 1 where id = 1 returning *", "commit",
         "begin isolation level repeatable read", "select * from k order by id", "@2 update t set n = 0 where id = 2", "update k set a = 2 where id = 2", "rollback", ALL],
]
