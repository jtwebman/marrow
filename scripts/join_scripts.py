"""Scripts about joins for sql_diff.py: some chosen ones, and random ones with up to five tables."""

TYPES = {
    "int": ["0", "1", "2", "3", "4", "5", "null", "-1"],
    "bigint": ["0", "1", "2", "3", "4", "null", "9999999999"],
    "smallint": ["0", "1", "2", "3", "null", "-1"],
    "numeric": ["0", "1", "1.0", "1.00", "2", "2.50", "3", "'nan'", "null"],
    "float8": ["0", "-0.0", "1", "2", "1.5", "0.1", "'nan'", "'infinity'", "null"],
    "real": ["0", "-0.0", "1", "2", "1.5", "0.1", "'nan'", "'infinity'", "null"],
    "text": ["''", "'a'", "'b'", "'ab'", "'a '", "null"],
    "varchar(4)": ["''", "'a'", "'b'", "'ab'", "'a '", "null"],
    "char(3)": ["''", "'a'", "'b'", "'ab'", "'a '", "null"],
    "bpchar": ["''", "'a'", "'a  '", "'b'", "null"],
    "name": ["''", "'a'", "'b'", "'ab'", "null"],
    "bool": ["true", "false", "null"],
    "timestamp": ["'2020-01-01'", "'2020-03-29 02:30'", "'infinity'", "null"],
    "timestamptz": ["'2020-01-01'", "'2020-03-29 02:30'", "'infinity'", "null"],
    "date": ["'2020-01-01'", "'2020-03-29'", "'infinity'", "'5874897-12-31'", "null"],
    "time": ["'00:00'", "'02:30'", "'24:00'", "null"],
    "interval": ["'1 mon'", "'30 days'", "'720:00'", "'0'", "null"],
    "bytea": ["''", "'a'", "'\\x00ff'", "null"],
    "uuid": ["'00000000-0000-0000-0000-000000000001'", "'a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11'", "null"],
    "xid": ["'0'", "'1'", "'2'", "null"],
    "oid": ["0", "1", "2", "3", "null"],
}
KINDS = [("int", "bigint", "smallint", "numeric", "float8", "real", "oid"), ("text", "varchar(4)", "char(3)", "bpchar", "name"), ("timestamp", "timestamptz", "date"), ("xid", "int")]
OFTEN = ["int", "int", "int", "int", "bigint", "smallint", "numeric", "float8", "real", "text", "char(3)", "bpchar"]


def kin(a, b):
    return a == b or any(a in k and b in k for k in KINDS)


class Made:
    """A table as the scripts make it."""

    def __init__(self, r, name):
        self.name = name
        self.columns = [(n, r.choice(OFTEN if r.random() < 0.9 else list(TYPES))) for n in "abcde"[: r.randint(1, 4)]]
        if r.random() < 0.3:
            self.columns[-1] = (r.choice("xyz"), self.columns[-1][1])
        self.key = []
        fit = [n for n, t in self.columns if t != "xid"]
        if fit and r.random() < 0.65:
            self.key = r.sample(fit, min(r.choice([1, 1, 2, 3]), len(fit)))
        parts = [n + " " + t + (" not null" if r.random() < 0.15 else "") for n, t in self.columns]
        if self.key:
            parts.append("primary key (%s)" % ", ".join(self.key))
        self.create = "create table %s (%s)" % (name, ", ".join(parts))

    def index(self, r):
        names = r.sample([n for n, _ in self.columns], min(r.choice([1, 1, 1, 2]), len(self.columns)))
        n, t = r.choice(self.columns)
        part = r.choice(["", "", "", " where %s is not null" % n, " where %s >= %s" % (n, r.choice(TYPES[t][:2]))])
        return "create index on %s (%s)%s" % (self.name, ", ".join(x + r.choice(["", "", " desc", " nulls first"]) for x in names), part)

    def rows(self, r):
        """Rows one at a time, so that a bad one doesn't lose the others."""
        many = r.choice([0, 1, 3, 6, 10])
        return ["insert into %s values (%s)" % (self.name, ", ".join(r.choice(TYPES[t]) for _, t in self.columns)) for _ in range(many)]


class Item:
    """A part of a FROM: its text, which names go with which columns, and its own columns."""

    def __init__(self, text, named, columns):
        self.text, self.named, self.columns = text, named, columns


def values_list(r):
    """VALUES, whose first row says what the types are."""
    types = [r.choice(OFTEN) for _ in range(r.randint(1, 3))]
    cast = lambda t, first: ("%s::" + t if first else "%s") % r.choice(TYPES[t])
    rows = ["(%s)" % ", ".join(cast(t, i == 0) for t in types) for i in range(r.choice([1, 2, 3, 5]))]
    return "values " + ", ".join(rows), [("column%d" % (i + 1), t) for i, t in enumerate(types)]


# Equal values of these can look different, so it isn't certain which one is shown.
LOOK_ALIKE = ("numeric", "float8", "real", "char(3)", "bpchar")


def same_types(r, tables, types, depth):
    """A query whose columns go with these types."""
    k = r.random()
    if k < 0.2:
        return "values " + ", ".join("(%s)" % ", ".join(r.choice(TYPES[t]) for t in types) for _ in range(r.choice([1, 2, 4])))
    if k < 0.3 and depth < 3:
        return "(%s)" % set_query(r, tables, depth + 1, types)[0]
    item, parts = sources(r, tables, 1, [], depth + 1)
    outputs = []
    for t in types:
        fits = [c for c in (column(r, item) for _ in range(12)) if c[1] == t or kin(c[1], t) and (t in LOOK_ALIKE or c[1] not in LOOK_ALIKE) and r.random() < 0.3]
        outputs.append(fits[0][0] if fits else r.choice(TYPES[t]) if r.random() < 0.5 else "null")
    if r.random() < 0.01:
        outputs.append("1")
    return "select %s from %s%s" % (", ".join(outputs), item.text, conditions(r, item, parts))


def set_query(r, tables, depth, types=None):
    """UNION and the like, and the columns it gives."""
    item, parts = sources(r, tables, 1, [], depth + 1)
    if types is None:
        first = [column(r, item) for _ in range(r.choice([1, 1, 2, 2, 3]))]
        types = [t for _, t in first]
    else:
        first = [("%s::%s" % (r.choice(TYPES[t]), t), t) for t in types]
    names = r.sample("abcdefgh", len(first))
    text = "select %s from %s%s" % (", ".join("%s as %s" % (x, n) for (x, _), n in zip(first, names)), item.text, conditions(r, item, parts))
    for _ in range(r.choice([1, 1, 1, 2, 3])):
        plain = all(t not in LOOK_ALIKE for t in types)
        op = r.choice(["union", "union all", "union distinct", "intersect", "intersect all", "except", "except all"]) if plain else "union all"
        text += " %s %s" % (op, same_types(r, tables, types, depth))
    k = r.random()
    if k < 0.45 and "xid" not in types:
        text += " order by " + ", ".join(r.choice([str(i + 1), names[i]]) + r.choice(["", " desc", " nulls first"]) for i in r.sample(range(len(names)), len(names))) + r.choice(["", "", " limit 3", " limit 2 offset 1", " offset 2"])
    return text, list(zip(names, types))


def query(r, tables, depth):
    """A query with a name for each output, and what those are."""
    if r.random() < 0.12:
        return values_list(r)
    if r.random() < 0.15:
        return set_query(r, tables, depth)
    item, parts = sources(r, tables, r.choice([1, 1, 1, 2]), [], depth + 1)
    outputs = [column(r, item) for _ in range(r.choice([1, 2, 2, 3, 4]))]
    k = r.random()
    if k < 0.12 and parts == 1 and len(set(n for n, _ in item.columns)) == len(item.columns):
        return "select * from " + item.text + conditions(r, item, parts), item.columns
    if k < 0.24 and not any(t in LOOK_ALIKE for _, t in outputs[:-1]):
        by, over = outputs[:-1], outputs[-1][0]
        text = "select %s from %s%s%s" % (", ".join([x for x, _ in by] + ["count(%s)" % over]), item.text, conditions(r, item, parts), " group by " + ", ".join(x for x, _ in by) if by else "")
        names = ["g%d" % i for i in range(len(by))] + ["count"]
        text = text.replace("select ", "select " + ", ".join(["%s as %s" % (x, n) for (x, _), n in zip(by, names)] + [""]), 1).replace(", ".join([x for x, _ in by] + ["count("]), "count(", 1) if by else text
        return text, [(n, t) for n, (_, t) in zip(names, by)] + [("count", "bigint")]
    names = r.sample("abcdefgh", len(outputs))
    shown = ["%s as %s" % (x, n) for (x, _), n in zip(outputs, names)]
    columns = [(n, t) for n, (_, t) in zip(names, outputs)]
    if r.random() < 0.1:
        shown.append("1 / 0 as bad")
    text = "select %s%s from %s%s" % ("distinct " if k < 0.34 and "1 / 0" not in shown[-1] and not any(t == "xid" or t in LOOK_ALIKE for _, t in columns) else "", ", ".join(shown), item.text, conditions(r, item, parts))
    if k > 0.75:
        order = [str(i + 1) if t != "xid" else "%s::text" % outputs[i][0] for i, (_, t) in enumerate(columns)]
        text += " order by " + ", ".join(x + r.choice(["", " desc"]) for x in order) + r.choice(["", " limit 2", " limit 3 offset 1", " offset 1"])
    return text, columns


def derived(r, tables, used, depth):
    text, columns = query(r, tables, depth)
    alias = "q%d" % len(used)
    used.append(alias)
    text = "(%s) %s" % (text, alias)
    if r.random() < 0.2:
        names = r.sample("abcdefg", r.randint(1, len(columns)))
        text += " (%s)" % ", ".join(names)
        columns = [(names[i] if i < len(names) else n, t) for i, (n, t) in enumerate(columns)]
    return Item(text, {alias: columns}, columns)


# Makes a function that gives rows, while a script is made that is to have some.
CALLS = None


def leaf(r, tables, used, depth=0):
    if CALLS and r.random() < 0.4:
        return CALLS(used)
    if r.random() < 0.15 and depth < 3:
        return derived(r, tables, used, depth)
    t = r.choice(tables)
    alias, columns, text = t.name, list(t.columns), t.name
    if t.name in used and r.random() < 0.97 or r.random() < 0.3:
        alias = "x%d" % len(used)
        text += r.choice([" ", " as "]) + alias
        if r.random() < 0.15:
            names = r.sample("abcdefg", r.randint(1, len(columns)))
            text += " (%s)" % ", ".join(names)
            columns = [(names[i] if i < len(names) else n, t) for i, (n, t) in enumerate(columns)]
    used.append(alias)
    return Item(text, {alias: columns}, columns)


def column(r, item, bare=0.12):
    """A way to name a column, and its type."""
    names = [n for n, _ in item.columns]
    alone = [c for c in item.columns if names.count(c[0]) == 1 or r.random() < 0.05]
    if alone and r.random() < bare or not item.named:
        return r.choice(alone or item.columns)
    name = r.choice(list(item.named))
    n, t = r.choice(item.named[name])
    return name + "." + n, t


def pair(r, left, right):
    """Two columns that can be compared, mostly."""
    for _ in range(20):
        (x, t), (y, u) = column(r, left), column(r, right)
        if kin(t, u) or r.random() < 0.004:
            break
    else:
        return None
    return x, y, t


# Makes a condition with a query in it, while a script is made that is to have some.
ASK = None


def test(r, item):
    if ASK and r.random() < 0.3:
        return ASK(item)
    x, t = column(r, item)
    k = r.random()
    if k < 0.45:
        return "%s %s %s" % (x, r.choice(["=", "=", "<", ">", ">=", "<>"]), r.choice(TYPES[t][:-1] if "null" == TYPES[t][-1] else TYPES[t]))
    if k < 0.7:
        return "%s is %snull" % (x, r.choice(["", "not "]))
    if k < 0.75:
        return r.choice(["true", "false", "null", "1 = 1", "1 = 2"])
    if k < 0.85:
        got = pair(r, item, item)
        return "%s %s %s" % (got[0], r.choice(["=", "<", "is distinct from"]), got[1]) if got else "true"
    if k < 0.92:
        return "coalesce(%s, %s) = %s" % (x, r.choice(TYPES[t]), r.choice(TYPES[t]))
    return "(%s or %s)" % (test(r, item), test(r, item))


def on(r, left, right):
    parts = []
    both = Item("", {**left.named, **right.named}, left.columns + right.columns)
    for _ in range(r.choice([0, 1, 1, 1, 1, 1, 2])):
        got = pair(r, left, right)
        if got:
            x, y, t = got
            if t in KINDS[0] and r.random() < 0.12:
                x += r.choice([" + 1", " * 2", " - 1"])
            parts.append("%s %s %s" % (x, r.choice(["="] * 9 + ["<", ">=", "<>"]), y))
    if not parts or r.random() < 0.3:
        parts.append(test(r, both))
    r.shuffle(parts)
    return " and ".join(parts)


def merged(left, right, names):
    a, b = dict(left.columns), dict(right.columns)
    return [(n, a.get(n, b.get(n, "int"))) for n in names] + [c for c in left.columns if c[0] not in names] + [c for c in right.columns if c[0] not in names]


def join(r, left, right):
    kind = r.choice(["join", "inner join", "left join", "left outer join", "left join", "right join", "full join"])
    named = {**left.named, **right.named}
    k = r.random()
    common = [n for n, t in left.columns if any(n == m and (kin(t, u) or r.random() < 0.02) for m, u in right.columns)]
    if k < 0.08:
        return Item("%s cross join %s" % (left.text, right.text), named, left.columns + right.columns)
    if k < 0.16:
        return Item("%s natural %s %s" % (left.text, kind, right.text), named, merged(left, right, common))
    if k < 0.36 and common:
        names = r.sample(common, r.randint(1, len(common))) if r.random() < 0.98 else common + ["a"]
        alias = ""
        if r.random() < 0.15:
            alias = " as j%d" % len(named)
            named["j%d" % len(named)] = [c for c in merged(left, right, names)][: len(names)]
        return Item("%s %s %s using (%s)%s" % (left.text, kind, right.text, ", ".join(names), alias), named, merged(left, right, names))
    return Item("%s %s %s on %s" % (left.text, kind, right.text, on(r, left, right)), named, left.columns + right.columns)


def from_item(r, tables, used, count, depth=0):
    if count == 1:
        return leaf(r, tables, used, depth)
    first = r.randint(1, count - 1) if r.random() < 0.4 else count - 1
    left = from_item(r, tables, used, first, depth)
    right = from_item(r, tables, used, count - first, depth)
    if count - first > 1 or first > 1 and r.random() < 0.2:
        right.text = "(%s)" % right.text if count - first > 1 else right.text
    out = join(r, left, right)
    if r.random() < 0.1:
        out.text = "(%s)" % out.text
        if r.random() < 0.6:
            alias = "k%d" % len(used)
            used.append(alias)
            columns = out.columns
            if r.random() < 0.3 and columns:
                names = r.sample("abcdefgh", min(r.randint(1, 3), len(columns)))
                columns = [(names[i] if i < len(names) else n, t) for i, (n, t) in enumerate(columns)]
                alias += " (%s)" % ", ".join(names)
            out = Item(out.text + " as " + alias, {alias.split(" ")[0]: columns}, columns)
    return out


def sources(r, tables, most=5, used=None, depth=0):
    """What follows FROM, as one item that has all its names."""
    used = [] if used is None else used
    count = r.choice([n for n in (2, 2, 2, 3, 3, 4, 5) if n <= most] or [1])
    parts = []
    while count > 0:
        n = r.randint(1, count) if r.random() < 0.3 else count
        parts.append(from_item(r, tables, used, n, depth))
        count -= n
    named, columns = {}, []
    for p in parts:
        named.update(p.named)
        columns += p.columns
    return Item(", ".join(p.text for p in parts), named, columns), len(parts)


def conditions(r, item, parts):
    out = []
    for _ in range(max(parts - 1, r.choice([0, 0, 1, 2]))):
        got = pair(r, item, item) if parts > 1 and r.random() < 0.8 else None
        out.append("%s = %s" % got[:2] if got else test(r, item))
    return " where " + " and ".join(out) if out else ""


def select(r, tables):
    item, parts = sources(r, tables)
    tail = " from %s%s" % (item.text, conditions(r, item, parts))
    k = r.random()
    if k < 0.3:
        x, t = column(r, item)
        return "select count(*), count(%s)%s%s" % (x, ", min(%s), max(%s)" % (x, x) if t not in ("bool", "uuid", "xid") else "", tail)
    if k < 0.6:
        star = "*" if r.random() < 0.7 or not item.named else ", ".join("%s.*" % n for n in r.sample(list(item.named), min(len(item.named), 2)))
        return "select " + star + tail
    outputs = [column(r, item)[0] for _ in range(r.randint(1, 4))]
    if r.random() < 0.15:
        outputs.append(r.choice(["1", "coalesce(%s, null)" % outputs[0], outputs[0] + " is null"]))
    text = "select " + ", ".join(outputs) + tail
    if r.random() < 0.5:
        order = [str(i + 1) + r.choice(["", "", " desc", " nulls first"]) for i in r.sample(range(len(outputs)), len(outputs))]
        if r.random() < 0.3:
            order.insert(0, column(r, item)[0])
        text += " order by " + ", ".join(order) + r.choice(["", " limit 3", " limit 4 offset 1", " offset 2"])
    return text


def fitting(r, columns, t):
    """A column or value that can be stored in a column of type `t`."""
    some = [n for n, u in columns if kin(t, u) and t not in ("name", "xid")]
    return r.choice(some) if some and r.random() < 0.8 else r.choice(TYPES[t])


def change(r, tables):
    """An UPDATE .. FROM or DELETE .. USING. Which of several matches counts is anyone's guess, so what comes of it only
    has values of another table if each row has at most one match."""
    target = r.choice(tables)
    name = r.choice([target.name, target.name, "y0"])
    own = [(name + "." + n, t) for n, t in target.columns]
    one = [t for t in tables if t.key and all(any(kin(u, v) for _, v in own) for n, u in t.columns if n in t.key)]
    seen = own
    if one and r.random() < 0.6:
        other = r.choice(one)
        item, parts = Item(other.name + " z0", {"z0": other.columns}, other.columns), 1
        seen = own + [("z0." + n, t) for n, t in other.columns]
        tests = ["z0.%s = %s" % (n, r.choice([c for c, v in own if kin(dict(other.columns)[n], v)])) for n in other.key]
        if r.random() < 0.4:
            tests.append(test(r, Item("", {name: target.columns, "z0": other.columns}, [])))
    else:
        item, parts = sources(r, tables, 3, [name])
        whole = Item("", {name: target.columns, **item.named}, target.columns + item.columns)
        tests = [test(r, whole) for _ in range(r.choice([0, 1, 1]))]
        got = pair(r, Item("", {name: target.columns}, []), item)
        if got and r.random() < 0.9:
            tests.append("%s = %s" % got[:2])
    r.shuffle(tests)
    where = " where " + " and ".join(tests) if tests else ""
    back = ""
    if r.random() < 0.4:
        back = " returning " + ", ".join(r.choice(seen)[0] if r.random() < 0.7 else r.choice(["old.", "new."]) + r.choice(target.columns)[0] for _ in range(r.randint(1, 3)))
        if seen is not own and r.random() < 0.3:
            back = " returning *"
    label = target.name + ("" if name == target.name else " " + name)
    if r.random() < 0.35:
        return "delete from %s using %s%s%s" % (label, item.text, where, back)
    some = r.sample(target.columns, r.randint(1, min(2, len(target.columns))))
    if r.random() < 0.8:
        some = [c for c in some if c[0] not in target.key] or some
    return "update %s set %s from %s%s%s" % (label, ", ".join("%s = %s" % (n, fitting(r, seen, t)) for n, t in some), item.text, where, back)


def script(r):
    tables = [Made(r, n) for n in "tuvw"[: r.randint(1, 4)]]
    out = [t.create for t in tables]
    for t in tables:
        out += t.rows(r)
    if r.random() < 0.6:
        out += [t.index(r) for t in tables for _ in range(r.randint(0, 2))]
    for _ in range(r.randint(6, 14)):
        k = r.random()
        if k < 0.2:
            out.append(change(r, tables))
        elif k < 0.25:
            t = r.choice(tables)
            item, parts = sources(r, tables, 3)
            out.append("insert into %s select %s from %s%s" % (t.name, ", ".join(column(r, item)[0] for _ in t.columns), item.text, conditions(r, item, parts)))
        else:
            out.append(select(r, tables))
    return out + ["select * from " + t.name for t in tables]


TABLES = [
    "create table t (a int primary key, b int, c text)",
    "create table u (a int primary key, d int, e text)",
    "create table v (b int, d bigint, f text)",
    "insert into t values (1, 10, 'x'), (2, 20, 'y'), (3, null, 'z'), (5, 10, null)",
    "insert into u values (2, 10, 'p'), (3, 20, 'q'), (4, null, 'r'), (5, 10, 'x')",
    "insert into v values (10, 1, 'one'), (10, 2, 'two'), (null, 3, 'three'), (30, null, 'x')",
]

CHOSEN = [
    # rows looked up in indexes
    TABLES + [
        "create index on t (b, a desc)", "create index on u (d)", "create index on v (d) where f <> 'two'", "create index on v (lower(f))", "create index on t (c desc)", "create index on u ((d / 10))",
        "select * from u join t on t.b = u.d where u.a = 2 order by t.a", "select * from u left join t on t.b = u.d order by u.a, t.a desc limit 4", "select * from u left join t on t.b = u.d where u.a = 2 order by t.a desc limit 1", "select * from t left join u on u.a = t.a order by t.b, t.a desc limit 3", "select * from t join u on u.a = t.a order by t.c desc limit 2",
        "select * from u join v on v.d = u.a and v.f <> 'two'", "select * from t join v on lower(v.f) = t.c", "select * from t left join v on lower(v.f) = t.c order by t.a", "select * from t join u on u.d / 10 = t.a order by t.a, u.a", "select * from u join t on t.b between u.d - 10 and u.d order by u.a, t.a", "select * from v left join u on u.d = v.b left join t on t.b = u.d order by v.d, u.a, t.a",
        "update t set b = t.b + 10 from u where u.d = t.b and u.a = 2 returning t.a, t.b", "update t set b = u.d from u where u.a = t.a", "select * from t order by b, a", "update u set d = u.d + 10 from t where t.b = u.d and t.a = 2", "select * from u order by d, a", "delete from t using u where t.b = u.d and u.a = 3 returning *", "select count(*) from t join u on t.b = u.d", "select * from t order by a",
    ],
    ["create table t (a int primary key, b float8, c date, d timestamp, e name)", "create table u (a int primary key, b real, c timestamp, d date, e text)", "create index on t (b)", "create index on t (c)", "create index on t (d)", "create index on t (e)", "create index on u (b)", "create index on u (c)", "create index on u (d)", "create index on u (e)",
        "insert into t values (1, 0.1, '2020-01-01', '2020-01-01 00:00', 'x'), (2, 0.1::real, '2020-01-02', '2020-01-02 10:00', 'y'), (3, 'nan', 'infinity', '-infinity', ''), (4, null, null, null, null), (5, -0.0, '2020-01-03', '2020-01-03', 'x')",
        "insert into u values (1, 0.1, '2020-01-01 00:00', '2020-01-01', 'x'), (2, 0, '2020-01-02 10:00', '2020-01-02', 'z'), (3, 'nan', 'infinity', '-infinity', ''), (4, null, null, null, null), (5, 1e30, '2020-01-03', '2020-01-03', 'x')",
        *["select t.a, u.a from %s order by 1, 2" % x for k in "bcde" for x in ("t left join u on u.%s = t.%s and t.a < 9" % (k, k), "u left join t on t.%s = u.%s and u.a < 9" % (k, k), "t join u on t.%s = u.%s where t.a = 2" % (k, k), "u join t on t.%s < u.%s where u.a = 5" % (k, k), "t join u on t.%s <= u.%s where t.a = 2" % (k, k))]],
    TABLES + [
        "select * from t, u where t.a = u.a", "select * from t cross join u", "select * from t inner join u on true", "select * from t left join u on t.a = u.a and u.d = 10",
        "select * from t left join u on t.a = u.a where u.d = 10", "select * from t left join u on t.a = u.a where u.a is null", "select * from t right join u on t.b = u.d", "select * from t full join u on t.b = u.d and t.a = u.a",
        "select * from t full join u on t.a = u.a where t.a is null or u.a is null", "select * from t full join u using (a)", "select a, t.a, u.a from t full join u using (a)", "select a from t left join u using (a) order by a desc",
        "select * from t natural join u", "select * from t natural full join v", "select * from t natural join u natural join v", "select * from v natural join v w", "select * from (select 1) x natural join t", "select * from t natural left join (u join v using (d))",
        "select b, t.b, v.b from t right join v using (b)", "select t.*, x.* from t join u as x using (a)", "select x.* from (t join u using (a)) as x", "select t.* from (t join u using (a)) as x", "select x.a, x.p, x.q from (t join u using (a)) as x (p, q)", "select x.q from (t join u using (a)) as x (p, q)",
        "select * from (t join u using (a)) as x (a, b, c, d, e, f)", "select * from t join u using (a) as j where j.a > 2", "select j.* from t join u using (a) as j", "select j.b from t join u using (a) as j", "select * from t join u using (a) as t", "select j.a, t.b from (t join u using (a) as j)", "select j.a from (t join u using (a) as j) as k",
        "select count(*) from t, u, v", "select count(*), sum(t.a), min(u.e) from t left join u on t.b = u.d left join v on v.b = t.b", "select t.a from t join (u join v on u.a = v.d) on t.a = u.a", "select * from t left join (u left join v on u.a = v.d) on t.b = v.b", "select * from (t left join u on t.a = u.a) left join v on u.a = v.d where v.f is null",
        # functions that are null for a null, and one that isn't
        "select * from t left join u on t.a = u.a where abs(u.d) > 0", "select * from t left join u on t.a = u.a where length(concat(u.e, 'x')) = 1", "select * from t full join u on t.a = u.a where abs(t.b) > abs(u.d)", "select * from t join u on abs(t.a) = length(u.e)", "select * from t left join u on lower(t.c) = lower(u.e)", "select * from t full join u on upper(t.c) = upper(u.e)",
        # arrays: ANY can't hold for a null, but ALL can when there are no elements
        "select * from t left join u on t.a = u.a where u.d = any (array[t.b, 10])", "select * from t left join u on t.a = u.a where u.d = all (array[]::int[])", "select * from t left join u on t.a = u.a where u.d <> all (array[t.b])", "select * from t left join u on t.a = u.a where 10 = any (array[u.d, t.b])", "select * from t left join u on t.a = u.a where 10 = any (u.d || array[t.b])", "select t.a, u.a from t join u on array[t.a, 1] = array[u.a, 1]", "select null::int || array[1], array[1] || null::int, array[1] || null::int[], null::int[] || null::int[]", "select t.a, t.b || array[u.d], array[t.b] || u.d from t left join u on t.a = u.a", "select t.a, u.a from t full join u on array[t.b] = array[u.d]", "select t.a, u.a from t join u on t.a = any (array[u.a, u.d])",
        "select * from t left join u on false", "select * from t join u on null", "select * from t full join u on false", "select * from t right join u on t.a = 1", "select * from t left join u on t.a = 1 and u.a = 2", "select * from t left join u on t.a > 1 where t.b = 10", "select x.a, y.a from t x join t y on x.a < y.a and x.b = y.b",
    ],
    # arrays in tables: as keys, and parts of them set from another table
    ["create table t (a int primary key, xs int[], w text[])", "create table u (xs int[] primary key, n int)", "insert into t values (1, '{1,2}', '{a,b}'), (2, '{1,NULL}', null), (3, null, '{}'), (4, '{}', '{c}'), (5, '[0:1]={1,2}', '{x,NULL}')",
        "insert into u values ('{1,2}', 10), ('{1,NULL}', 20), ('{}', 30), ('{7}', 40)",
        "select t.a, u.n from t join u on t.xs = u.xs order by 1", "select t.a, u.n from t join u using (xs) order by 1", "select t.a, u.n from t full join u on t.xs = u.xs order by 1, 2", "select t.a, u.n from t left join u on u.n = any (t.xs || 10) order by 1, 2", "select t.a, u.n from t join u on t.xs[1] = u.xs[1] order by 1, 2",
        "update t set xs[2] = u.n, w[1] = 'n' from u where t.xs = u.xs returning t.*, u.*", "update t set xs[3] = u.n, xs[4] = t.a from u where u.n = 30 + t.a * 10", "select * from t order by a", "delete from t using u where u.n = any (t.xs) returning t.a, u.n", "select * from t order by a"],
    # names and their mistakes
    TABLES + [
        "select a from t, u", "select t.b, d from t, u, v", "select * from t, t", "select * from t join t on true", "select * from t, u t", "select * from t x, u x", "select * from t x join (u x join v on true) on true", "select * from t join u on a = 1", "select * from t join u on t.a = u.a and v.b = 1, v",
        "select * from t, u join v on t.a = v.d", "select * from t, u join v on a = v.d", "select * from t left join u on x.a = 1", "select * from t join u using (b)", "select * from t join u using (nope)", "select * from u join t using (b)", "select * from t join u using (a, a)", "select * from (t join u on true) join v using (a)", "select * from (t join u on true) natural join t x",
        "select * from t join v using (c)", "select * from t join u on t.a = u.e", "select * from t join u on t.b", "select * from t join u on count(*) = 1", "select * from t x join u on t.a = 1", "select t.a from t x, u", "select nope from t, u", "select t.nope from t, u", "select x.nope from (t join u using (a)) x", "select nope.a from t, u", "select u.a from t join (u join v on true) as j on true",
        "select * from t join u on t.a = u.a where e = 1", "select * from t join nope on true", "select * from t join u on t.x = 1 join nope on true", "select * from nope join nada on true", "select t, u from t, u", "select nope.* from t, u", "select t.d from t, u", "select e.a from t, u", "select B from t, u", "select x.a from (t join u using (a)) as x (p)", "select tt.a from t join u using (a)",
        "select * from (t join u on t.a = u.a) x where x.a = 1", "select t.a from (t join u on t.a = u.a) x", "select t.a from t join u using (a) group by t.a", "select a + 1, a from t join u using (a) order by a", "select t.a from t left join u using (a) order by u.a, a", "select * from t, lateral u", "select * from t join v on t.b = v.b and t.c = v.f and 1", "select * from t join u on (select true)",
    ],
    # what merged columns are
    [
        "create table a (x int, y varchar(4), z char(3))", "create table b (x bigint, y text, z char(5))", "create table c (x numeric, y char(4), z text)",
        "insert into a values (1, 'ab', 'q'), (2, 'cd', 'r'), (null, 'n', 'n')", "insert into b values (1, 'ab', 'q'), (3, 'ef', 's')", "insert into c values (1.00, 'ab', 'q  '), (2.0, 'gh', 'r')",
        "select * from a join b using (x)", "select * from a left join b using (x)", "select * from a right join b using (x)", "select * from a full join b using (x)", "select * from a full join b using (x, y, z)", "select * from a full join c using (x)", "select * from a full join b using (x) full join c using (x)", "select * from a full join b using (z)", "select * from a full join c using (z)", "select * from c full join b using (z)",
        "select * from a full join c using (y)", "select * from b natural join c", "select x, a.x is null, b.x is null from a full join b using (x) where x is not null", "select x from a full join b using (x) where x = 3", "select x from a full join b using (x) where x > 1 and b.x is null", "select x + 1 from a full join b using (x)", "select count(x), max(x) from a full join c using (x)",
    ],
    # keys that are equal without looking so, and those that never are
    [
        "create table n (i int, b bigint, m numeric, f float8, r real, t text, c char(4), p bpchar, w timestamp, z timestamptz, d date, o time, v interval, e bytea)",
        "insert into n values (0, 0, 0.00, -0.0, 0, '', '', '  ', '2020-01-01', '2020-01-01', '2020-01-01', '00:00', '1 mon', 'a'), (1, 1, 1.0, 1, 1, 'a', 'a', 'a   ', 'infinity', 'infinity', 'infinity', '24:00', '30 days', ''), (2, 2, 'nan', 'nan', 'nan', 'a ', 'a ', 'a ', '-infinity', '-infinity', '-infinity', '10:00', '720:00', '\\x00'), (3, 9999999999, 1.10, 1.1, 1.1, 'b', 'b', 'b', null, null, '5874897-12-31', null, 'infinity', 'A'), (null, null, null, null, null, null, null, null, null, null, null, null, null, null), (16777217, 16777217, 16777217, 16777217, 16777216, 'c', 'c', 'c ', '2020-01-01 00:00:01', '2020-01-01 00:00:01', '2020-01-02', '00:00:01', '0', '\\x0000')",
    ]
    + ["select x.i, y.i from n x join n y on x.%s = y.%s" % (a, b) for k in ("ibmfr", "tcp", "wzd", "o", "v", "e") for a in k for b in k]
    + ["select x.i, y.i from n x full join n y on x.%s = y.%s" % (a, b) for a, b in ("mf", "rf", "cp", "tc", "im", "wd", "dz", "vv")]
    + ["select x.i, y.i from n x join n y on x.i = y.i::xid", "select x.i, y.i from n x join n y on x.f = -y.f", "select x.i, y.i from n x join n y on x.t || '' = y.c", "select x.i, y.i from n x join n y on x.i is not distinct from y.i", "select x.i, y.i from n x join n y on (x.i, x.t) = (y.i, y.t)"],
    # keys with a column of another type
    [
        "create table k (a float8, b text, primary key (a, b))", "create table i (a int primary key)", "create table s (a smallint primary key)", "create table n (a numeric primary key)", "create table r (a real primary key)", "create table g (a bigint, f real, d float8, m numeric, x xid, y text, z name)",
        "insert into k values (1.5, 'a'), (1.5, 'b'), (2, 'a'), (0.1, 'a'), ('nan', 'z')", "insert into i values (-1), (0), (1), (2), (3)", "insert into s values (-1), (0), (1), (2), (32767)", "insert into n values (1.50), (2.0), (0.1), ('nan')", "insert into r values (0.1), (1.5), (2), ('nan')",
        "insert into g values (1, 1.5, 1.5, 1.5, '1', 'a', 'b'), (2, 2, 2, 2.00, '4294967295', 'b', 'a'), (100000, 0.1, 0.1, 0.1, '3', 'z', 'z'), (3000000000, 'nan', 'nan', 'nan', '0', '', '')",
    ]
    + ["select g.a, %s.* from g join %s on %s.a = g.%s" % (t, t, t, c) for t in "kisnr" for c in "afdm"]
    + ["select g.a, i.a from g join i on i.a = g.x", "select g.a, k.* from g join k on k.a = g.f and k.b = g.y", "select g.a, k.* from g join k on k.a = g.d and k.b = g.z", "select g.a, k.* from g join k on k.a = g.f and k.b > g.y", "select g.a, k.* from g left join k on k.a < g.f and k.b = 'a'", "select g.a, k.* from g right join k on k.a = g.f and k.b = g.y"],
    # which mistake is met, if any
    TABLES + [
        "select * from t join u on t.a = u.a where 1 / (t.a - 2) > 5", "select * from t join u on 1 / 0 = t.a", "select * from t join u on t.a = u.a and 1 / 0 = 1 where false", "select 1 / 0 from t join u on 2 / 0 = 1", "select * from t left join u on t.a = u.a where 1 / 0 = 1 and false", "select 1 / t.a from t join u on t.a = u.a limit 1 / 0", "select * from t, u where t.a = u.a and t.b / (t.a - 1) > 0", "select * from t, u where false and 1 / 0 = 1", "select * from t, u limit -1",
    ],
    # changes
    TABLES + [
        "update t set b = d, c = e from u where t.a = u.a returning *", "update t x set b = x.b + 1 from u where x.a = u.a returning x.*, u.e", "update t set b = u.d from u where t.a = u.a and u.d is null", "update t set b = 0 from u", "update t set b = 0 from u where false returning *", "update t set b = x.b from t x where x.a = t.a + 1 returning old.*, new.*", "update t set b = 1 from u t", "update t set b = 1 from t", "update t set b = 1 from t x returning old.b, x.b",
        "update t x set b = 1 from t returning x.b, t.b", "update t set b = 1 from u where a = 2", "update t set b = a from u", "update t set b = 1 from u where a = 2 returning a", "update t set d = 1 from u", "update t set b = 1 from u join v on t.a = v.d", "update t set b = v.d from u join v on u.a = v.d where t.a = u.a returning t.a, v.*", "update t set b = 1 from nope", "update nope set b = 1 from nada", "update t set t.b = 1 from u",
        "update t set a = a + 10 from v where t.b = v.b returning old.a, new.a", "update t set a = t.a + 10 from v where t.b = v.b returning old.a, new.a", "update t set a = t.a + 1 from u where t.a = u.a + 0", "select * from t", "update v set f = t.c from t where t.b = v.b and t.a < 10 returning f, old.f, c", "update v set b = 1 / (v.b - 30) from t", "update v set b = 1 from u where u.a = v.d returning *", "select * from v",
        "update t set b = 1 from u old where t.a = old.a returning old.*", "update t set b = 1 from u where t.a = u.a returning with (old as u) u.a", "update t set b = 1 from u where t.a = u.a returning with (new as o, old as o) o.a", "update t set b = 1 from u where t.a = u.a returning with (old as o) o.b, u.*, new.b", "update t set b = 1 from u where t.a = u.a returning nope", "update t set b = nope from u", "update t set b = u.nope from u where nope = 1", "update t set b = 1 from (select 1) x",
    ],
    TABLES + [
        "delete from t using u where t.a = u.a and u.d = 10 returning *", "delete from t using t", "delete from t using t x where x.a = t.a + 1 returning t.*, x.a", "delete from t x using t where x.a = t.a and x.b is null", "delete from v using t, u where t.b = v.b and u.d = t.b returning v.d, old.f, new.f", "delete from v using u left join t using (a) where v.d = u.a returning v.*", "delete from v using v x where v.d < x.d returning *", "delete from t using nope", "delete from t using u where a = 1", "delete from t using u where t.a = u.a returning a", "delete from t using u",
        "select * from t", "select * from u", "select * from v",
        "insert into t select u.a, v.b, u.e from u join v on u.a = v.d", "insert into t select t.a + 100, u.d, v.f from t full join u using (a) left join v on true where t.a is not null and v.d = 1", "insert into u select x.a + 10, y.d, 'new' from u x, u y where x.a = y.a returning *", "insert into u (a) select nope from u x, t", "insert into u (a) select e from t, t x", "insert into u (a) select t.c from t, u x", "insert into u (a) select x.a from u x join u y on x.a = y.a returning x.a", "select * from u",
    ],
]

# Rows that others change while a change with a join waits for them.
KEPT = ["create table t (a int primary key, b int, c int)", "create table u (a int primary key, t int, n int)", "insert into t values (1, 1, 1), (2, 2, 2), (3, 3, 3)", "insert into u values (1, 1, 10), (2, 1, 20), (3, 2, 30), (4, 9, 40)"]
CROWDS = [
    KEPT + ["@1 begin", "@1 update t set b = 5 where a = 1", "@2 update t set c = c + n from u where u.a = 1 and u.t = t.a returning *", "@1 commit", "@1 select * from t order by a"],
    # nothing matches any more
    KEPT + ["@1 begin", "@1 update t set b = 5 where a = 1", "@2 update t set c = c + n from u where u.t = t.a and u.a = 2 and t.b = 1 returning *", "@1 commit", "@1 select * from t order by a"],
    # only one of the matches still does
    KEPT + ["@1 begin", "@1 update t set b = 20 where a = 1", "@2 update t set c = c + n from u where u.t = t.a and (t.b = 1 or t.b = u.n) returning *", "@1 commit", "@1 select * from t order by a"],
    KEPT + ["@1 begin", "@1 update t set b = 10 where a = 1", "@2 update t set c = c + n from u where u.t = t.a and (t.b = 1 or t.b = u.n) returning *", "@1 commit", "@1 select * from t order by a"],
    KEPT + ["@1 begin", "@1 update t set b = 20 where a = 1", "@2 delete from t using u where u.t = t.a and (t.b = 1 or t.b = u.n) returning *", "@1 commit", "@1 select * from t order by a"],
    # none of several matches does
    KEPT + ["@1 begin", "@1 update t set b = 5 where a = 1", "@2 update t set c = c + n from u where u.t = t.a and (t.b = 1 or t.b = u.n) returning *", "@3 delete from t using u where u.t = t.a and (t.b = 1 or t.b = u.n) returning *", "@1 commit", "@1 select * from t order by a"],
    # the other table's rows stay as they were
    KEPT + ["@1 begin", "@1 update t set b = 5 where a = 1", "@1 update u set n = 99", "@2 update t set c = n from u where u.t = t.a and u.a = 1 returning *", "@1 commit", "@1 select * from t order by a"],
    KEPT + ["@1 begin", "@1 delete from t where a = 1", "@2 update t set c = n from u where u.t = t.a and u.a < 2 returning *", "@1 commit"],
    KEPT + ["@1 begin", "@1 update t set b = 5 where a = 1", "@2 begin isolation level repeatable read", "@2 update t set c = n from u where u.t = t.a and u.a = 1 returning *", "@1 commit", "@2 rollback"],
    KEPT + ["@1 begin", "@1 update t set b = 5 where a = 1", "@2 begin isolation level repeatable read", "@2 delete from t using u where u.t = t.a and u.a = 1", "@1 rollback", "@2 commit", "@1 select * from t order by a"],
    KEPT + ["@1 begin", "@1 update t set b = b + 1 where a = 1", "@2 begin", "@2 update t set b = b + 1 from u where u.t = t.a and u.n = 10", "@3 update t set b = b + 1 from u where u.t = t.a and u.n = 20", "@1 commit", "@2 commit", "@1 select * from t order by a"],
    KEPT + ["@1 begin", "@1 update t set b = 5 where a = 1", "@2 update t set a = t.a + 10, b = n from u where u.t = t.a and u.a = 1 returning old.*, new.*", "@1 commit", "@1 select * from t order by a"],
]
