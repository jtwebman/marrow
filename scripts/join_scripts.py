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
    "uuid": ["'00000000-0000-0000-0000-000000000001'", "'a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11'", "null"],
    "xid": ["'0'", "'1'", "'2'", "null"],
    "oid": ["0", "1", "2", "3", "null"],
}
KINDS = [("int", "bigint", "smallint", "numeric", "float8", "real", "oid"), ("text", "varchar(4)", "char(3)", "bpchar", "name"), ("timestamp", "timestamptz"), ("xid", "int")]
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

    def rows(self, r):
        """Rows one at a time, so that a bad one doesn't lose the others."""
        many = r.choice([0, 1, 3, 6, 10])
        return ["insert into %s values (%s)" % (self.name, ", ".join(r.choice(TYPES[t]) for _, t in self.columns)) for _ in range(many)]


class Item:
    """A part of a FROM: its text, which names go with which columns, and its own columns."""

    def __init__(self, text, named, columns):
        self.text, self.named, self.columns = text, named, columns


def leaf(r, tables, used):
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
    if item.columns and r.random() < bare or not item.named:
        return r.choice(item.columns)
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


def test(r, item):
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


def from_item(r, tables, used, count):
    if count == 1:
        return leaf(r, tables, used)
    first = r.randint(1, count - 1) if r.random() < 0.4 else count - 1
    left = from_item(r, tables, used, first)
    right = from_item(r, tables, used, count - first)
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


def sources(r, tables, most=5, used=None):
    """What follows FROM, as one item that has all its names."""
    used = [] if used is None else used
    count = r.choice([n for n in (2, 2, 2, 3, 3, 4, 5) if n <= most] or [1])
    parts = []
    while count > 0:
        n = r.randint(1, count) if r.random() < 0.3 else count
        parts.append(from_item(r, tables, used, n))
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


def script(r):
    tables = [Made(r, n) for n in "tuvw"[: r.randint(1, 4)]]
    out = [t.create for t in tables]
    for t in tables:
        out += t.rows(r)
    for _ in range(r.randint(6, 14)):
        k = r.random()
        if k < 0.06:
            t = r.choice(tables)
            item, parts = sources(r, tables, 3)
            out.append("insert into %s select %s from %s%s" % (t.name, ", ".join(column(r, item)[0] for _ in t.columns), item.text, conditions(r, item, parts)))
        else:
            out.append(select(r, tables))
    return out


CHOSEN = []
