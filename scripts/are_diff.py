"""Compares pkg/are with stock Postgres. Run it through scripts/are-diff.sh.

are_diff.py tables                     print pkg/are/unicode.blood
are_diff.py make SEED COUNT CASES      write random questions
are_diff.py own FOLDER CASES           write questions from Postgres's own tests; FOLDER is its source tree
are_diff.py chars CASES                write questions about every character there is
are_diff.py ask CASES ANSWERS          answer them with stock
are_diff.py compare CASES STOCK OURS   report every difference
are_diff.py sample CASES STOCK OURS    print some of the questions with stock's answers, for the repo
"""
import random
import re
import sys
from collections import Counter

CLASSES = "alnum alpha graph lower print punct space upper".split()


def esc(s):
    return s.replace("\\", "\\\\").replace("\t", "\\t").replace("\n", "\\n").replace("\r", "\\r")


def unesc(s):
    return re.sub(r"\\(.)", lambda m: {"t": "\t", "n": "\n", "r": "\r"}.get(m[1], "\\"), s)


def lit(s):
    return "E'%s'" % s.replace("\\", "\\\\").replace("'", "''") if "\\" in s else "'%s'" % s.replace("'", "''")


# ---- questions ----

NAMES = "alnum alpha ascii blank cntrl digit graph lower print punct space upper xdigit word".split()
LETTERS = "aaabbbccxX"
RARE = "AB01_- \n\téÉßſKkǅǆ日\u0301\u00a0\u2028😀\x01"
FLAGS = ["", "", "", "", "", "", "i", "i", "n", "p", "w", "x", "e", "b", "q", "s", "t", "c", "m", "in", "ix", "nx", "ei", "bn"]


class Maker:
    """A random pattern. `groups` counts the capturing parentheses so far."""

    def __init__(self, r, refs, looks):
        self.r, self.groups, self.refs, self.looks = r, 0, refs, looks
        self.looking = 0

    def chance(self, p):
        return self.r.random() < p

    def char(self):
        return self.r.choice(LETTERS) if self.chance(0.93) else self.r.choice(RARE)

    def branch(self, depth):
        return "".join(self.piece(depth) for _ in range(self.r.choice([0, 1, 1, 2, 2, 3, 4])))

    def pattern(self, depth):
        return "|".join(self.branch(depth) for _ in range(self.r.choice([1, 1, 1, 1, 2, 2, 3])))

    def piece(self, depth):
        if self.chance(0.08):
            return self.condition(depth)
        a = self.atom(depth)
        return a + self.quantifier() if self.chance(0.42) else a

    def quantifier(self):
        r = self.r
        n = r.choice([0, 1, 1, 2, 2, 3])
        q = r.choice(["*", "*", "+", "+", "?", "?", "{%d}" % n, "{%d,}" % n, "{%d,%d}" % (n, n + r.choice([0, 1, 2, 3]))])
        return q + ("?" if self.chance(0.3) else "")

    def condition(self, depth):
        r = self.r
        if self.looks and self.chance(0.6):
            self.looking += 1
            s = r.choice(["(?=", "(?!", "(?<=", "(?<!"]) + self.pattern(depth - 1 if depth > 0 else 0) + ")"
            self.looking -= 1
            return s
        return r.choice(["^", "$", r"\A", r"\Z", r"\m", r"\M", r"\y", r"\Y", "[[:<:]]", "[[:>:]]"])

    def atom(self, depth):
        r = self.r
        k = r.random()
        if depth > 0 and k < 0.4:
            capture = self.chance(0.65)
            if capture and not self.looking:
                self.groups += 1
            return ("(" if capture else "(?:") + self.pattern(depth - 1) + ")"
        if self.refs and k < 0.52 and not self.looking and (self.groups or self.chance(0.05)):
            return "\\%d" % r.randint(1, max(1, self.groups))
        if k < 0.6:
            return "."
        if k < 0.68:
            return self.brackets()
        if k < 0.73:
            return r.choice([r"\w", r"\W", r"\d", r"\D", r"\s", r"\S"])
        if k < 0.75:
            return r.choice([r"\u0061", r"\x62", r"\141", r"\t", r"\n", r"\.", r"\\", r"\e", r"\cA", r"\U00000063", r"\B", r"\x0", r"\0"])
        return re.sub(r"[][\\.*+?(){}|^$]", r"\\\g<0>", self.char())

    def brackets(self):
        r = self.r
        s = "[" + r.choice(["", "", "", "^"]) + r.choice(["", "", "", "", "]", "-"])
        for _ in range(r.choice([1, 1, 2, 3])):
            s += r.choice([self.char, self.char, self.char, lambda: r.choice(["a-c", "b-x", "A-Z", "a-z", "0-9", "à-ÿ", "K-K", "ǅ-ǅ", "!-~"]),
                           lambda: "[:%s:]" % r.choice(NAMES), lambda: r.choice([r"\w", r"\d", r"\s", r"\W", r"\D", r"\S", r"\n", r"\u0062"]),
                           lambda: r.choice(["[=a=]", "[.b.]", "[.hyphen.]", "[=x=]", "[.a.]-c"])])()
        return s + r.choice(["", "", "", "", "", "-"]) + "]"

    def basic(self, depth):
        r = self.r
        out = ""
        for _ in range(r.choice([1, 2, 3, 4])):
            k = r.random()
            if depth > 0 and k < 0.3:
                self.groups += 1
                a = "\\(" + self.basic(depth - 1) + "\\)"
            elif k < 0.36 and self.groups:
                a = "\\%d" % r.randint(1, self.groups)
            elif k < 0.44:
                a = "."
            elif k < 0.5:
                a = self.brackets()
            elif k < 0.6:
                a = r.choice(["^", "$", "\\<", "\\>", "+", "?", "|", "{", "}", "(", ")", "\\.", "\\n"])
            else:
                a = self.char()
            if self.chance(0.35):
                a += r.choice(["*", "*", "\\{1,2\\}", "\\{2\\}", "\\{0,\\}", "\\{,2\\}"])
            out += a
        return out


def mangled(r, s):
    """The pattern with a few of its characters taken out, doubled, or replaced."""
    s = list(s) or ["a"]
    for _ in range(r.choice([1, 1, 2, 3])):
        i = r.randrange(len(s))
        s[i] = r.choice(["", s[i] * 2, r.choice("()[]{}*+?|\\^$.-,:=!<#0123456789 xa&\n"), r.choice(["[[:", ":]]", "[.", ".]", "[=", "=]", "{1,", "(?", "***", "***:", "***=", "(?i)", "(?q)", "(?e)", "(?b)", "(?x)", "\\u00", "\\1", "\\12", "\\x", "{256}", "{2,1}", "[b-a]", "#", "(?#"])])
    return "".join(s)


def text_for(r, pattern):
    """A text that has a chance to match: letters of the pattern's kind, often repeated."""
    n = r.choice([0, 1, 2, 3, 4, 5, 6, 8, 12, 20, 20, r.choice([60, 200])])
    literal = [c for c in re.sub(r"\\.|[][(){}*+?.|^$:=!<,]", "", pattern)] + list("ab")
    out = ""
    while len(out) < n:
        k = r.random()
        if k < 0.45:
            out += r.choice("abc")
        elif k < 0.75:
            out += r.choice(literal)
        elif k < 0.85 and out:
            i = r.randrange(len(out))
            out += out[i:i + r.choice([1, 2, 3])]
        elif k < 0.95:
            out += r.choice(LETTERS)
        else:
            out += r.choice(RARE)
    return out


HARD = [
    # Stock's own rules about which preference a branch gets, and empty rounds.
    ("a*(b|abb)c*", "abbc"), ("(a|ab)(c|bcd)(d*)", "abcd"), ("(a*)(ab)*(b*)", "abb"), ("(a+?)(b*)", "aabb"), ("(?:a+?|b)c*", "aaccb"), ("()*\\1", "a"),
    ("(a*)*", "aab"), ("(a*)+", "aab"), ("(a|b*)*", "abba"), ("(a?){3}", "aa"), ("((a)|(b))*", "ab"), ("(?:(a)|b)*", "ab"), ("(a){0}\\1", "a"), ("(a{0}|b)\\1", "bb"),
    ("(.*)(\\d+)(.*)", "abc01234xyz"), ("(.*?)(\\d+)(.*)", "abc01234xyz"), ("(?:(.*?)(\\d+)(.*)){1,1}", "abc01234xyz"), ("^(\\w+)\\s\\1$", "ab ab"),
    ("(^|a)b", "ab"), ("(?:x|(a))*\\1", "xaa"), ("(a\\1)", "a"), ("(\\1a)", "a"), ("((a)\\2){2,3}", "aaaaaa"), ("(a|(b))\\2*", "bbb"), ("(?=(a))a", "a"),
    ("x(?!y).", "xyxz"), ("(?<=a+)b", "aab"), ("(?<!a)b", "abcb"), ("(?<=(?<!b)a)c", "bacac"), ("[[:<:]]a", "ba a"), ("a{0,255}b", "aaab"),
    ("(((((((((((a)))))))))))\\11", "aa"), ("(a)\\10", "a\x08"), ("***:(?b)a\\(b", "a(b"), ("***=a.b", "a.b"), ("(?q)a.b", "aab a.b"), ("(?e)a\\db", "adb"),
    ("(?x) a b # c", "ab"), ("(?n)^b$.a", "a\nb\na"), ("a{,3}", "a{,3}"), ("a{", "a{"), ("[a-c-e]", "a"), ("[]a]+", "a]"), ("[a-]+", "a-"), ("[[.-.]]", "-"),
    ("a||b", "ab"), ("(|a)+", "aaa"), ("(|a)*", "aaa"), ("(a|)+", "aaa"), ("(?:a?)*?b", "aab"), ("(?:a?)*?$", "aab"), ("(a*?)*?$", "aa"), ("\\y\\w+\\y", "ab cd"),
    ("ǅ", "ǅǆǄ"), ("[ǅ]", "ǅǆǄ"), ("[ǅ-ǅ]", "ǅǆǄ"), ("K", "kK\u212a"), ("[a-z]", "\u212aK"), ("ß", "ßẞ"), ("(ſ)\\1", "ſSsſ"),
]


def make(seed, count):
    r = random.Random(seed)
    out = []
    ask = lambda *a: out.append("\t".join([a[0]] + [esc(str(x)) for x in a[1:]]))
    for p, t in HARD:
        for flags in ("", "i", "n"):
            for c in "uC":
                ask("all", c, t, p, flags)
        ask("substring", "u", t, p, "")
    for i in range(count):
        m = Maker(r, r.random() < 0.35, r.random() < 0.3)
        flags = r.choice(FLAGS)
        depth = r.choice([0, 1, 1, 2, 2, 3, 3, 4])
        p = m.basic(depth) if "b" in flags or "e" in flags else m.pattern(depth)
        k = r.random()
        if k < 0.12:
            p = mangled(r, p)
        elif k < 0.15:
            p = r.choice(["(?i)", "(?n)", "(?x)", "(?p)", "(?w)", "(?e)", "(?q)", "(?b)", "(?in)", "(?s)", "***:", "***=", "***:(?i)", "(?t)", "(?c)", "(?m)", "(?z)", "(?i"]) + p
        t = text_for(r, p)
        c = "C" if r.random() < 0.15 else "u"
        k = r.random()
        if k < 0.7:
            ask("all", c, t, p, flags)
            continue
        if r.random() < 0.03:
            flags += r.choice(["g", "z", "é", "G", "1", "gx"])
        start = r.choice([1, 1, 1, 2, 3, 5, 30, r.choice([0, -1])])
        n = r.choice([1, 1, 2, 3, 0, r.choice([-1, 7])])
        group = r.choice([0, 0, 1, 1, 2, 3, r.choice([-1, 9])])
        if k < 0.82:
            with_ = "".join(r.choice(["x", "\\1", "\\2", "\\&", "\\\\", "\\", "é", "[", "]", "\\9", "\\0", "\\x"]) for _ in range(r.randint(0, 4)))
            if r.random() < 0.6:
                ask("regexp_replace", c, t, p, flags, 1, r.choice([0, 0, 0, 1, 2]), with_)
            else:
                ask("regexp_replace", c, t, p, flags, start, n, with_)
        elif k < 0.86:
            q = r.choice(["regexp_like", "regexp_match", "regexp_split_to_array", "regexp_split_to_array", "substring"])
            ask(q, c, t, p, flags)
        elif k < 0.88:
            ask("regexp_count", c, t, p, flags, start)
        elif k < 0.91:
            ask("regexp_instr", c, t, p, flags, start, n, r.choice([0, 0, 1, 1, 2]), group)
        elif k < 0.94:
            ask("regexp_substr", c, t, p, flags, start, n, group)
        else:
            s = "".join(r.choice(["a", "b", "c", "%", "_", "|", "*", "+", "?", "(", ")", "[", "]", "^", "-", "\\", "\\\"", "#\"", "#", ".", "$", "{2}", "é", "[^]a]", "[[:alpha:]_]", "[a\\]", "\\d"]) for _ in range(r.randint(0, 9)))
            escape = r.choice([None, None, "#", "", "\\", "é", "ab", "a", "%", "^"])
            ask("similar", s, *([] if escape is None else [escape]))
    return out


def own(folder):
    """The patterns and texts of Postgres's own tests: src/test/regress/sql/regex.sql and src/test/modules/test_regex."""
    out = []
    ask = lambda *a: out.append("\t".join([a[0]] + [esc(str(x)) for x in a[1:]]))
    string = r"(E?)'((?:[^']|'')*)'"
    value = lambda e, s: unescaped(s.replace("''", "'")) if e else s.replace("''", "'")
    for name in ("sql/test_regex.sql", "sql/test_regex_utf8.sql"):
        text = open("%s/src/test/modules/test_regex/%s" % (folder, name), encoding="utf8").read()
        for m in re.finditer(r"from test_regex\(\s*%s,\s*%s,\s*'([^']*)'\)" % (string, string), text):
            p, t, flags = value(m[1], m[2]), value(m[3], m[4]), m[5]
            # Not what a pattern can be told to do in SQL: no start or end of the text, and a made-up equivalence class.
            if set(flags) & set("^$+"):
                continue
            ours = "".join(f for f in flags if f in "bqinpwx")
            # In SQL, a plain extended pattern can only be had by asking for it in the pattern.
            if "e" in flags:
                p = "(?e)" + p
            ask("all", "u", t, p, ours)
            ask("all", "C", t, p, ours)
            ask("regexp_replace", "u", t, p, ours, 1, 0, "<\\&|\\1|\\2|\\3>")
    text = open("%s/src/test/regress/sql/regex.sql" % folder, encoding="utf8").read()
    for m in re.finditer(r"%s\s*(~\*?|!~\*?)\s*%s" % (string, string), text):
        ask("all", "u", value(m[1], m[2]), value(m[4], m[5]), "i" if "*" in m[3] else "")
    for m in re.finditer(r"(?:regexp_match(?:es)?|substring)\(\s*%s(?:\s*,\s*| from )%s(?:\s*,\s*'(\w*)')?\)" % (string, string), text):
        ask("all", "u", value(m[1], m[2]), value(m[3], m[4]), (m[5] or "").replace("g", ""))
    return out


def chars():
    """Every character against every class, and every one that has another case against its relatives."""
    out = []
    ask = lambda *a: out.append("\t".join([a[0]] + [esc(str(x)) for x in a[1:]]))
    everything = [c for c in range(1, 0x110000) if not 0xD800 <= c < 0xE000]
    for at in range(0, len(everything), 16384):
        t = "".join(map(chr, everything[at:at + 16384]))
        # Beyond this there's nothing but private use and unassigned characters.
        if at > 0x24000 and at < 0xD0000 or at > 0xE8000 and at < 0x100000:
            continue
        for n in NAMES:
            for c in "uC":
                ask("regexp_replace", c, t, "[^[:%s:]]+" % n, "", 1, 0, "-")
    relatives = {}
    for c in everything:
        for k in {chr(c).lower(), chr(c).upper(), chr(c).title(), chr(c).casefold()}:
            relatives.setdefault(k, set()).add(chr(c))
    for c in map(chr, everything):
        near = set().union(*(relatives[k] for k in {c.lower(), c.upper(), c.title(), c.casefold()}))
        if len(near) == 1:
            continue
        t = "".join(sorted(near | {c, "a", "s", "k", "i", "I"}))
        ask("regexp_replace", "u", t, c, "i", 1, 0, "*")
        ask("regexp_replace", "u", t, "[%s-%s]" % (c, c), "i", 1, 0, "*")
        ask("regexp_replace", "u", t, "(.)\\1", "i", 1, 0, "<\\1>")
    return out


def unescaped(s):
    simple = {"n": "\n", "t": "\t", "r": "\r", "b": "\b", "f": "\f"}

    def one(m):
        e = m[1]
        if e[0] in "xuU":
            return chr(int(e[1:], 16))
        return chr(int(e, 8)) if e[0] in "01234567" else simple.get(e, e)
    return re.sub(r"\\(u[0-9a-fA-F]{4}|U[0-9a-fA-F]{8}|x[0-9a-fA-F]{1,2}|[0-7]{1,3}|.)", one, s, flags=re.S)


# ---- stock ----

class Stock:
    def __init__(self):
        import psycopg
        self.pq = psycopg.pq
        self.conn = self.pq.PGconn.connect(b"host=127.0.0.1 user=postgres dbname=postgres client_encoding=UTF8")
        assert self.conn.status == self.pq.ConnStatus.OK, self.conn.error_message
        self.conn.notice_handler = None
        self.run("set statement_timeout = '3s'")

    def run(self, sql):
        """The first column of every row, or an error as an answer."""
        r = self.conn.exec_(sql.encode())
        if r.status not in (self.pq.ExecStatus.TUPLES_OK, self.pq.ExecStatus.COMMAND_OK):
            D = self.pq.DiagnosticField
            get = lambda f: esc((r.error_field(f) or b"").decode("utf8", "replace"))
            return "err\t%s\t%s\t%s" % (get(D.SQLSTATE), get(D.MESSAGE_PRIMARY), get(D.MESSAGE_HINT))
        return [None if (v := r.get_value(i, 0)) is None else v.decode() for i in range(r.ntuples)]

    def answer(self, q):
        f = [unesc(x) for x in q.split("\t")]
        if f[0] == "similar":
            return self.one("select similar_to_escape(%s)" % ", ".join(lit(x) for x in f[1:]), lambda v: esc(v))
        name, c, t, p, flags = f[:5]
        t, p = lit(t), lit(p) + (' collate "C"' if c == "C" else "")
        more = "".join(", " + x for x in f[5:])
        shown = lambda v: "null" if v is None else "=" + esc(v)
        listed = "select x from unnest(%s) with ordinality u(x, i) order by i"
        if name == "all":
            return self.places(t, p, lit(flags))
        if name == "substring":
            return self.one("select substring(%s from %s)" % (t, p), shown)
        if name == "regexp_replace":
            return self.one("select regexp_replace(%s, %s, %s, %s, %s, %s)" % (t, p, lit(f[7]), f[5], f[6], lit(flags)), shown)
        if name == "regexp_like":
            return self.one("select regexp_like(%s, %s, %s)" % (t, p, lit(flags)), str)
        if name == "regexp_count":
            return self.one("select regexp_count(%s, %s%s, %s)" % (t, p, more, lit(flags)), str)
        if name == "regexp_instr":
            return self.one("select regexp_instr(%s, %s, %s, %s, %s, %s, %s)" % (t, p, f[5], f[6], f[7], lit(flags), f[8]), str)
        if name == "regexp_substr":
            return self.one("select regexp_substr(%s, %s, %s, %s, %s, %s)" % (t, p, f[5], f[6], lit(flags), f[7]), shown)
        assert name in ("regexp_match", "regexp_split_to_array")
        rows = self.run(listed % ("%s(%s, %s, %s)" % (name, t, p, lit(flags))))
        if isinstance(rows, str):
            return rows
        return "ok\t" + ("".join(shown(v) + "\t" for v in rows) if rows else "null")

    def one(self, sql, show):
        rows = self.run(sql)
        return rows if isinstance(rows, str) else "ok\t" + show(rows[0])

    def places(self, t, p, flags):
        rows = self.run("select regexp_count(%s, %s, 1, %s)" % (t, p, flags))
        if isinstance(rows, str):
            return rows
        count = int(rows[0])
        at = "regexp_instr(%s, %s, 1, n, 0, %s, g) || '-' || regexp_instr(%s, %s, 1, n, 1, %s, g)" % (t, p, flags, t, p, flags)
        out = []
        if count:
            # How many groups there are, from an array that has at least one element.
            groups = self.run("select cardinality(m) from regexp_match(%s, %s, %s) m" % (t, p, flags))
            if isinstance(groups, str):
                return groups
            groups = int(groups[0])
            rows = self.run("select case g when 0 then n || ' ' else n || '.' || g || ' ' end || %s from generate_series(1, %d) n, generate_series(0, %d) g order by g > 0, n, g" % (at, min(count, 20), groups))
            if isinstance(rows, str):
                return rows
            out = rows
        return "\t".join(["ok"] + out + [str(count)])


def compare(cases, stock, ours):
    assert len(cases) == len(stock) == len(ours), (len(cases), len(stock), len(ours))
    seen, bad = Counter(), []
    for q, s, o in zip(cases, stock, ours):
        kind = "ok" if s.startswith("ok") else s.split("\t")[2]
        if s.startswith("ok\t0"):
            kind = "no match"
        if "statement timeout" in s:
            seen["too slow for stock"] += 1
            continue
        # Our limits are wider.
        if s.endswith("regular expression is too complex\t") and o.startswith("ok"):
            seen["too complex for stock"] += 1
            continue
        seen[kind] += 1
        if not same(q, s, o):
            bad.append("%s\n  stock %s\n  ours  %s" % (q[:900], s[:500], o[:500]))
    for b in sorted(bad, key=len)[:40]:
        print(b)
    print("compared: %s" % ", ".join("%s %d" % x for x in seen.most_common()))
    print("differences: %d" % len(bad))
    return len(bad)


def same(q, s, o):
    if s == o:
        return True
    # `regexp_instr` can't tell a pattern without groups from one with a single one.
    if q.startswith("all") and s.startswith("ok"):
        return [x for x in s.split("\t") if not re.match(r"\d+\.1 ", x)] == o.split("\t")
    return False


def sample(cases, stock, ours):
    """All of a small set. Else a few of each kind, and more of those with several matches or groups. Leaves out what stock can't tell from another answer."""
    out, taken = [], Counter()
    for q, s, o in zip(cases, stock, ours):
        if s != o and not same(q, s, o) or len(q) + len(s) > 300:
            continue
        if len(cases) < 5000:
            out += [q, o]
            continue
        f = q.split("\t")
        answer = s.split("\t")[2] if s.startswith("err") else min(s.count("\t"), 8)
        kind = (f[0], f[1] if f[0] != "similar" else "", f[4] if f[0] == "all" else "", answer)
        k = kind if taken[kind] < 3 else "more"
        if k == "more" and (taken[k] >= 4000 or s.count("\t") < 4):
            continue
        taken[k] += 1
        out += [q, o]
    return out


# ---- tables ----

def tables():
    """What stock says of each character: its classes, and its other case."""
    import psycopg
    c = psycopg.connect("host=127.0.0.1 user=postgres dbname=postgres", autocommit=True)
    points = "generate_series(1, 1114111) i where i not between 55296 and 57343"
    print("""// Which characters are letters, digits and so on, and their other case: asked of PostgreSQL 19, whose tables come from Unicode 17.
// Portions Copyright (c) 1996-2026, PostgreSQL Global Development Group
// See licenses/postgresql.txt.
// Generated by `scripts/are-diff.sh tables`. Don't edit by hand.
namespace are

/// Ranges of characters: the first in the low 21 bits, and how many follow it in the rest.""")
    for name in CLASSES:
        rows = c.execute("select min(i), max(i) from (select i, i - row_number() over (order by i) as g from %s and chr(i) ~ '[[:%s:]]') x group by g order by 1" % (points, name)).fetchall()
        words = []
        for a, b in rows:
            while a <= b:
                n = min(b - a, 2047)
                words.append(a | n << 21)
                a += n + 1
        table("IN_" + name.upper(), words)
    print("""
/// Characters whose other case is a fixed distance away: the first, how many, the step between them, and the distance.""")
    for name in ("lower", "upper"):
        rows = c.execute("select i, ascii(%s(chr(i))) from %s and %s(chr(i)) <> chr(i) order by 1" % (name, points, name)).fetchall()
        runs = []
        for i, to in rows:
            d = to - i
            if runs:
                first, n, step, delta = runs[-1]
                last = first + (n - 1) * step
                if d == delta and (n == 1 and i - last <= 2 or n > 1 and i - last == step):
                    runs[-1] = (first, n + 1, i - last, delta)
                    continue
            runs.append((i, 1, 1, d))
        table("TO_" + name.upper(), [w for first, n, step, d in runs for w in (first, n, step, d % 2 ** 32)])


def table(name, words):
    print("priv const %s: [u32; %d] = [" % (name, len(words)))
    for i in range(0, len(words), 16):
        print("    " + ", ".join("0x%x" % w for w in words[i:i + 16]))
    print("]")


def read(path):
    return open(path, encoding="utf8", newline="\n").read().split("\n")[:-1]


def write(path, lines):
    with open(path, "w", encoding="utf8", newline="\n") as f:
        f.write("".join(x + "\n" for x in lines))


def main(args):
    sys.stdout.reconfigure(encoding="utf8", newline="\n")
    if args[0] == "tables":
        tables()
    elif args[0] == "make":
        write(args[3], make(int(args[1]), int(args[2])))
    elif args[0] == "own":
        write(args[2], own(args[1]))
    elif args[0] == "chars":
        write(args[1], chars())
    elif args[0] == "ask":
        s = Stock()
        write(args[2], [s.answer(q) for q in read(args[1])])
    elif args[0] == "compare":
        sys.exit(1 if compare(*map(read, args[1:4])) else 0)
    elif args[0] == "sample":
        for line in sample(*map(read, args[1:4])):
            print(line)


if __name__ == "__main__":
    main(sys.argv[1:])
