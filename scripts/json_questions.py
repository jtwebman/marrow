"""Random questions about json and jsonb for scripts/expr_diff.py."""
import random

KEYS = ["a", "b", "aa", "", "é", 'q"', "1", "-1", "0", "a b", "\\", "\t"]
SCALARS = ["null", "true", "false", "0", "-0.00", "1", "1.0", "1.50", "-7", "1e3", "12345678901234567890.5", "1E-3", '""', '"a"', '"b"', '"é"', '"q\\""', '"\\u00e9\\n"', '"1"', '"x\\\\y"']
BROKEN = ["", " ", "{", "[1,]", '{"a"}', "{a:1}", "'a'", "tru", "1.", "01", '"\\u0000"', '"\\ud800"', "[1 2]", "{\"a\":1,}", "nul", '"\\x"', "1 2", "NaN"]
VALUES = ["i2", "i4", "i8", "f8", "num", "txt", "vc", "b", "ts", "tz", "u", "ch", "bp", "r4", "ob", "nm", "qc", "xd", "dt", "tm", "iv", "by", "ip", "nt", "mc", "m8", "nn", "null", "null::int", "'x'::text", "1.50", "'{1,null}'::int[]",
          "'{{a,\"b c\"},{NULL,\"q\\\"\"}}'::text[]", "'{}'::int[]", "'[0:1]={t,f}'::bool[]", "'1 2'::int2vector", "array[tz]", "array[num, 1.0]", "array[f8]", "'NaN'::float4", "'infinity'::date"]
WAYS = ["use_json_null", "delete_key", "return_target", "raise_exception", "nope"]


def quoted(s):
    return ("E'" if "\\" in s else "'") + s.replace("\\", "\\\\").replace("'", "''") + "'"


class Json:
    def __init__(self, r):
        self.r = r

    def document(self, depth=3):
        r = self.r
        k = r.random()
        if depth == 0 or k < 0.35:
            return r.choice(SCALARS)
        gap = lambda: r.choice(["", "", " ", "  ", "\n"])
        inner = [self.document(depth - 1) for _ in range(r.choice([0, 1, 1, 2, 3, 5]))]
        if k < 0.65:
            return "[" + ",".join(gap() + x + gap() for x in inner) + "]"
        key = lambda: '"' + r.choice(KEYS[:4] if r.random() < 0.7 else KEYS).replace("\\", "\\\\").replace('"', '\\"').replace("\t", "\\t") + '"'
        return "{" + ",".join(gap() + key() + gap() + ":" + gap() + x + gap() for x in inner) + "}"

    def of(self, t, depth=2):
        """An expression of type json or jsonb."""
        r = self.r
        k = r.random()
        if depth == 0 or k < 0.6:
            text = r.choice(BROKEN) if r.random() < 0.02 else self.document()
            return "%s::%s" % (quoted(text), t) if r.random() < 0.95 else "(%s::text)::%s" % (quoted(text), t)
        if k < 0.63:
            return "null::" + t
        if k < 0.68:
            return "(%s)::%s" % (self.of("jsonb" if t == "json" else "json", depth - 1), t)
        if k < 0.75:
            return "to_%s(%s)" % (t, r.choice(VALUES))
        if k < 0.8:
            return self.build(t)
        if k < 0.9 or t == "json":
            return "(%s)" % self.get(t, depth, False)
        return "(%s)" % self.change(depth)

    def build(self, t):
        r = self.r
        n = r.choice([0, 1, 2, 2, 3, 4])
        if r.random() < 0.4:
            return "%s_build_array(%s)" % (t, ", ".join(self.any(t) for _ in range(n)))
        if r.random() < 0.15:
            text = lambda: "'{%s}'%s" % (",".join(r.choice(["a", "b", '"x y"', "NULL", "1", "é"]) for _ in range(r.choice([0, 1, 2, 2, 4]))), r.choice(["", "::text[]"]))
            rows = "'{{a,1},{b,NULL}}'::text[]"
            return "%s_object(%s)" % (t, r.choice([text(), text() + ", " + text(), rows, rows + ", " + rows, "'{{a,b,c}}'", "'{{{a,b}}}'"]))
        pairs = [x for _ in range(n) for x in (r.choice(["'a'", "'b'", "txt", "i4", "num", "b", "tz", "dt", "f8", "'é'::text", "null", "'1'::json" if r.random() < 0.1 else "'k'"]), self.any(t))]
        return "%s_build_object(%s)" % (t, ", ".join(pairs[:-1] if pairs and r.random() < 0.03 else pairs))

    def any(self, t):
        return self.of(self.r.choice(["json", "jsonb"]), 0) if self.r.random() < 0.25 else self.r.choice(VALUES)

    def path(self):
        r = self.r
        return "'{%s}'%s" % (",".join(r.choice(["a", "b", "aa", "0", "1", "-1", "-2", "5", "2147483648", '""', "x"] + (["NULL"] if r.random() < 0.3 else [])) for _ in range(r.choice([0, 1, 1, 2, 3]))), r.choice(["", "::text[]"]))

    def get(self, t, depth, text):
        r = self.r
        base = self.of(t, depth - 1)
        k = r.random()
        more = ">" if text else ""
        if k < 0.65:
            key = r.choice([quoted(r.choice(KEYS)), quoted(r.choice(KEYS)) + "::text", "0", "1", "-1", "(-3)", "5", "i4", "txt", "null", "i2", "2147483647"])
            return "%s ->%s %s" % (base, more, key)
        if k < 0.85:
            return "%s #>%s %s" % (base, more, self.path())
        if k < 0.92 or text or t == "json":
            return "%s_extract_path%s(%s)" % (t, "_text" if text else "", ", ".join([base] + [r.choice(["'a'", "'b'", "'0'", "'-1'", "txt", "null"]) for _ in range(r.choice([0, 1, 2]))]))
        return "(%s)%s" % (base, "".join("[%s]" % r.choice(["'a'", "0", "-1", "1", "i4", "'b'", "txt", "null", "1.5", "i8", "0:1"] if r.random() < 0.3 else ["'a'", "0", "1", "'b'"]) for _ in range(r.choice([1, 1, 2]))))

    def change(self, depth):
        r = self.r
        a = self.of("jsonb", depth - 1)
        flag = lambda: r.choice(["", "", ", true", ", false", ", b"])
        return r.choice([
            lambda: "%s || %s" % (a, self.of("jsonb", depth - 1)), lambda: "%s - %s" % (a, r.choice(["'a'", "'b'::text", "0", "-1", "1", "'{a,b}'::text[]", "'{a,NULL}'::text[]", "txt", "i4", "null"])),
            lambda: "%s #- %s" % (a, self.path()), lambda: "jsonb_set(%s, %s, %s%s)" % (a, self.path(), self.of("jsonb", 0), flag()), lambda: "jsonb_insert(%s, %s, %s%s)" % (a, self.path(), self.of("jsonb", 0), flag()),
            lambda: "jsonb_set_lax(%s, %s, %s, %s, %s)" % (a, self.path(), r.choice(["null", self.of("jsonb", 0)]), r.choice(["true", "false", "null"]), r.choice([quoted(r.choice(WAYS)), "null"])),
            lambda: "jsonb_strip_nulls(%s%s)" % (a, flag()), lambda: "jsonb_delete(%s, 'a'::text, %s)" % (a, r.choice(["'b'", "null", "txt"])), lambda: "jsonb_delete_path(%s, %s)" % (a, self.path()),
        ])()

    def validation(self):
        """IS JSON on raw input, or after the database has read a document."""
        r = self.r
        raw = r.choice([self.document(), r.choice(BROKEN), r'{"a":1,"\u0061":2}', '[{"a":1},{"a":2}]'])
        expression = r.choice([quoted(raw), quoted(raw) + "::text", "null", quoted(self.document()) + r.choice(["::json", "::jsonb"])])
        return "(%s) is %sjson%s%s" % (expression, r.choice(["", "not "]),
                                      r.choice(["", " value", " scalar", " object", " array"]),
                                      r.choice(["", " with unique", " with unique keys", " without unique keys"]))

    def other(self):
        """An expression that isn't json."""
        r = self.r
        t = r.choice(["json", "jsonb", "jsonb"])
        one = lambda: self.of("jsonb")
        return r.choice([
            self.validation, lambda: self.get(t, 2, True), lambda: self.get(t, 2, True), lambda: "%s @> %s" % (one(), one()), lambda: "%s <@ %s" % (one(), one()), lambda: "%s ? %s" % (one(), r.choice(["'a'", "'b'", "'1'", "txt", "null"])),
            lambda: "%s ?| %s" % (one(), self.path()), lambda: "%s ?& %s" % (one(), self.path()), lambda: "%s %s %s" % (one(), r.choice(["=", "<>", "<", "<=", ">", ">="]), one()), lambda: "%s_typeof(%s)" % (t, self.of(t)),
            lambda: "%s_array_length(%s)" % (t, self.of(t)), lambda: "jsonb_pretty(%s)" % one(), lambda: "(%s)::%s" % (self.of(t), r.choice(["text", "varchar", "varchar(5)", "bpchar", "name", "int", "int2", "int8", "numeric", "numeric(4,1)", "float8", "float4", "bool", "bytea", "date", '"char"', "json[]"])),
            lambda: "%s in (%s, %s, null)" % (one(), one(), one()), lambda: "%s is distinct from %s" % (one(), one()), lambda: "(%s)::text = (%s)::text" % (self.of(t), self.of(t)), lambda: "%s = any (array[%s, %s])" % (one(), one(), one()),
            lambda: "%s_send(%s)" % (t, self.of(t)), lambda: "array_to_json(%s%s)" % (r.choice([v for v in VALUES if "[" in v or "vector" in v]), r.choice(["", ", true", ", false"])), lambda: "%s || 'x'" % self.of(t), lambda: "length(%s::text)" % self.of(t),
            lambda: "array[%s, %s]" % (one(), one()), lambda: "array[%s]" % self.of("json"), lambda: "%s = %s" % (self.of("json"), self.of(t)), lambda: "array_position(array[%s, %s], %s)" % (one(), one(), one()),
        ])()

    def value(self):
        r = self.r
        k = r.random()
        if k < 0.45:
            return self.of(r.choice(["json", "jsonb", "jsonb"]))
        if k < 0.52:
            a, b = self.of("jsonb"), self.of(r.choice(["jsonb", "jsonb", "json"]))
            return r.choice(["coalesce(%s, %s)", "greatest(%s, %s)", "least(%s, %s)", "nullif(%s, %s)", "case when b then %s else %s end"]) % (a, b)
        return self.other()


def questions(r, count):
    """Which rows, and the query."""
    out = []
    for _ in range(count):
        j = Json(r)
        k = r.random()
        if k < 0.75:
            out.append((str(r.randrange(10)), "select %s from t" % j.value()))
        elif k < 0.85:
            out.append(("all", "select id from t where %s %s to_jsonb(%s)" % (j.of("jsonb", 1), r.choice(["=", "<", ">", "@>", "<@"]), r.choice(["i4", "txt", "num", "b", "f8", "i2"]))))
        elif k < 0.93:
            out.append(("all", "select id, jsonb_build_object('v', %s) -> 'v' from t where to_jsonb(%s) %s %s" % (r.choice(VALUES), r.choice(["i4", "txt", "num", "b"]), r.choice(["<>", "<=", ">="]), quoted(r.choice(SCALARS)))))
        else:
            # Stock doesn't work out what it counts if it can prove that it's never null, and then misses its mistakes.
            out.append(("all", "select count(case when id > 0 then %s end), %s from t" % (j.value(), r.choice(["min(i4)", "max(id)", "count(*)", "max(to_jsonb(i4))"]))))
    return out
