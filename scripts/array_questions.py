"""Random questions about arrays for scripts/expr_diff.py."""
import random
import re

ELEMENTS = {
    "bool": ["t", "f"], "int2": ["0", "1", "2", "-1", "32767"], "int4": ["0", "1", "2", "3", "7", "-1", "2147483647"], "int8": ["0", "1", "2", "3", "9223372036854775807"],
    "float8": ["0", "1", "1.5", "NaN", "1e308"], "float4": ["0", "1", "1.5", "NaN"], "numeric": ["0", "1", "1.0", "2.50", "NaN", "12345678901234567890.5"],
    "text": ["", "a", "abc", "b c", "null", "NULL", 'q"', "x,y", "{", "\\", "é", "a%"], "varchar": ["a", "abc", "b", ""], "bpchar": ["a", "a ", "abc", "b"], "name": ["a", "abc", "b"], "char": ["a", "b"],
    "inet": ["1.2.3.4", "1.2.3.4/24", "::1"], "cidr": ["1.2.3.4/32", "1.2.3.0/24", "::/0"], "macaddr": ["08:00:2b:01:02:03", "00:00:00:00:00:00"], "macaddr8": ["08:00:2b:ff:fe:01:02:03", "01:02:03:04:05:06:07:08"],
    "timestamp": ["2020-01-01 00:00:00", "infinity"], "timestamptz": ["2020-01-01 00:00:00+00", "-infinity"], "uuid": ["a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11", "00000000-0000-0000-0000-000000000000"],
    "oid": ["0", "1", "4294967295"], "xid": ["0", "1"],
}
COLUMN = dict(inet="ip", cidr="nt", macaddr="mc", macaddr8="m8", int2="i2", int4="i4", int8="i8", float8="f8", numeric="num", text="txt", varchar="vc", bool="b", timestamp="ts", timestamptz="tz", uuid="u", bpchar="bp", float4="r4", oid="ob", name="nm", char="qc", xid="xd")
USUAL = ["int4"] * 6 + ["text"] * 5 + ["int8", "numeric", "varchar", "float8", "timestamptz", "uuid"]


def named(t):
    return '"char"' if t == "char" else t


def quoted(s):
    return "'" + s.replace("'", "''") + "'"


class Arrays:
    def __init__(self, r, params):
        self.r, self.params = r, params

    def kind(self):
        return self.r.choice(USUAL) if self.r.random() < 0.8 else self.r.choice(list(ELEMENTS))

    def item(self, t, depth=1):
        r, k = self.r, self.r.random()
        if k < 0.35:
            return COLUMN[t]
        if k < 0.45:
            return "null" if r.random() < 0.5 else "null::" + named(t)
        if k < 0.6 and depth > 0:
            return "(%s)[%s]" % (self.array(t, depth - 1), self.subscript())
        if k < 0.65 and self.params:
            return "$%d" % r.randint(1, self.params)
        s = quoted(r.choice(ELEMENTS[t]))
        return s if r.random() < 0.3 else s + "::" + named(t)

    def subscript(self):
        return self.r.choice(["1", "2", "3", "0", "-1", "i4", "id", "null", "'1'", "1.4", "nn"])

    def text(self, t, dims):
        """An array as text, with one or more dimensions and sometimes other first subscripts."""
        r = self.r

        def level(k):
            if k == len(dims):
                if r.random() < 0.12:
                    return "NULL"
                s = r.choice(ELEMENTS[t])
                plain = s and s.upper() != "NULL" and not any(c in s for c in '{},"\\ ') and r.random() < 0.8
                return s if plain else '"%s"' % s.replace("\\", "\\\\").replace('"', '\\"')
            return "{%s}" % ",".join(level(k + 1) for _ in range(dims[k]))

        if 0 in dims:
            return "{}"
        lows = ""
        if r.random() < 0.15:
            starts = [r.randint(-2, 3) for _ in dims]
            lows = "".join("[%d:%d]" % (a, a + n - 1) for a, n in zip(starts, dims)) + "="
        return lows + level(0)

    def dims(self):
        r = self.r
        return [r.randint(0, 4)] if r.random() < 0.75 else [r.randint(1, 3) for _ in range(r.choice([2, 2, 3]))]

    def array(self, t, depth):
        r, k = self.r, self.r.random()
        a = lambda: self.array(t, depth - 1)
        x = lambda: self.item(t, depth - 1)
        cast = "::%s[]" % named(t)
        if depth <= 0 or k < 0.25:
            if self.params and r.random() < 0.2:
                return "$%d%s" % (r.randint(1, self.params), cast)
            if r.random() < 0.05:
                return "null" + cast
            return quoted(self.text(t, self.dims())) + cast
        if k < 0.45:
            return "array[%s]%s" % (", ".join(x() for _ in range(r.randint(0 if r.random() < 0.1 else 1, 4))), "" if r.random() < 0.5 else cast)
        if k < 0.52:
            return "array[%s]" % ", ".join(a() for _ in range(r.randint(1, 3)))
        if k < 0.62:
            bound = lambda: r.choice(["", self.subscript()])
            return "(%s)%s" % (a(), "".join(r.choice(["[%s:%s]" % (bound(), bound()), "[%s:%s]" % (bound(), bound()), "[%s]" % self.subscript()]) for _ in range(r.choice([1, 1, 2]))))
        if k < 0.7:
            return "(%s || %s)" % r.choice([(a(), a()), (a(), x()), (x(), a())])
        if t == "text" and k < 0.76:
            return "string_to_array(%s)" % ", ".join([r.choice([x(), "'a,b,,c'", "'aXXbXX'", "txt || ',z'"]), r.choice(["','", "'XX'", "''", "null", "'a'"])] + (["''"] if r.random() < 0.3 else []))
        f = r.choice(["append", "prepend", "cat", "remove", "replace", "reverse", "sort", "trim", "fill", "cast"])
        if f == "append":
            return "array_append(%s, %s)" % (a(), x())
        if f == "prepend":
            return "array_prepend(%s, %s)" % (x(), a())
        if f == "cat":
            return "array_cat(%s, %s)" % (a(), a())
        if f == "remove":
            return "array_remove(%s, %s)" % (a(), x())
        if f == "replace":
            return "array_replace(%s, %s, %s)" % (a(), x(), x())
        if f == "sort" and t != "xid":
            return "array_sort(%s%s)" % (a(), r.choice(["", ", true", ", false", ", true, false", ", false, true"]))
        if f == "trim":
            return "trim_array(%s, %d)" % (a(), r.randint(-1, 3))
        if f == "fill":
            return "array_fill(%s, array[%s]%s)" % (x(), ", ".join(str(r.randint(0, 3)) for _ in range(r.randint(1, 2))), ", array[%d]" % r.randint(-2, 5) if r.random() < 0.3 else "")
        if f == "cast":
            return "(%s)::%s[]" % (self.array(self.kind(), depth - 1), named(t))
        return "array_reverse(%s)" % a()

    def value(self, depth):
        """Anything that isn't an array."""
        r, t = self.r, self.kind()
        a = lambda: self.array(t, depth)
        k = r.random()
        if k < 0.35:
            return self.condition(depth)
        if k < 0.5:
            return self.item(t, depth)
        return r.choice([
            lambda: "array_length(%s, %s)" % (a(), r.choice(["1", "2", "0", "null"])), lambda: "array_lower(%s, 1)" % a(), lambda: "array_upper(%s, 1)" % a(), lambda: "array_dims(%s)" % a(),
            lambda: "array_ndims(%s)" % a(), lambda: "cardinality(%s)" % a(), lambda: "array_position(%s, %s%s)" % (a(), self.item(t), r.choice(["", "", ", 2", ", null"])),
            lambda: "array_positions(%s, %s)" % (a(), self.item(t)), lambda: "array_to_string(%s, ','%s)" % (a(), r.choice(["", ", '*'"])), lambda: "(%s)::text" % a(),
            lambda: "width_bucket(%s, %s)" % (self.item(t), a()), lambda: "(%s)::text::%s[]" % (a(), named(t)), lambda: "pg_num_nulls(%s, %s)" % (a(), a()),
        ])()

    def condition(self, depth):
        r, t = self.r, self.kind()
        a = lambda: self.array(t, depth)
        k = r.random()
        if k < 0.45:
            op = r.choice(["=", "=", "=", "<>", "<", ">=", ">"]) if r.random() < 0.85 else r.choice(["like", "~~", "not like"])
            array = a()
            if r.random() < 0.15:
                array = quoted(self.text(t, self.dims()))
            elif self.params and r.random() < 0.3:
                array = "$%d" % r.randint(1, self.params)
            s = "%s %s %s (%s)" % (self.item(t), op, r.choice(["any", "any", "all", "some"]), array)
            return "not (%s)" % s if r.random() < 0.1 else s
        if k < 0.65:
            return "%s %s %s" % (a(), r.choice(["@>", "<@", "&&"]), a())
        if k < 0.85:
            return "%s %s %s" % (a(), r.choice(["=", "<>", "<", ">", "<=", ">="]), a())
        return "(%s) is %s" % (a(), r.choice(["null", "not null", "distinct from " + a(), "not distinct from " + a()]))

    def whole(self, depth):
        r, t = self.r, self.kind()
        k = r.random()
        if k < 0.45:
            return self.array(t, depth)
        if k < 0.9:
            return self.value(depth)
        a = lambda: self.array(t, depth - 1)
        return r.choice([lambda: "coalesce(%s, %s)" % (a(), a()), lambda: "greatest(%s, %s)" % (a(), a()), lambda: "nullif(%s, %s)" % (a(), a()), lambda: "case when b then %s else %s end" % (a(), a())])()


def questions(seed, count, rows):
    r = random.Random(seed)
    out = ["\t".join(["sample", "_" + t, "{}", "{%s}" % ",".join('"%s"' % v.replace("\\", "\\\\").replace('"', '\\"') for v in vs), '{"%s",NULL}' % vs[-1].replace("\\", "\\\\").replace('"', '\\"'), "<null>"]).replace("\\", "\\\\") for t, vs in ELEMENTS.items()]
    for _ in range(count):
        n = r.choice([0, 0, 0, 1, 2])
        m = Arrays(r, n)
        types = ["- %d" % r.randrange(60) for _ in range(n)]
        k, depth = r.random(), r.choice([0, 1, 1, 2, 2])
        if k < 0.75:
            q = (str(r.randrange(rows)), "select %s from t" % m.whole(depth))
        elif k < 0.95:
            q = ("all", "select id from t where %s" % m.condition(depth))
        else:
            t = m.kind()
            q = ("all", "select %s(%s) from t" % (r.choice(["min", "max", "count"]), "array[%s, %s]" % (COLUMN[t], COLUMN[t])))
        # Only the parameters that are used, from $1 on.
        used = sorted(set(re.findall(r"\$(\d)", q[1])))
        for i, number in enumerate(used):
            q = (q[0], q[1].replace("$" + number, "$%d" % (i + 1)))
        types = types[:len(used)]
        out.append("\t".join(["q", q[0], q[1].replace("\\", "\\\\"), *types]))
    return out
