"""Scripts with keys of 512 to 1,005 bytes, which need pages of 8 KB, for sql_diff.py."""

PAGES = " /* pages of 8 KB */"


def long(n, size):
    """An expression for a text of `size` letters that depends on `n`, and mostly differs from the next one at its end."""
    return "rpad('%s', %d - length(%s::text), 'long') || %s" % ("abc"[size % 3], size, n, n)


# A key takes 1,014 bytes with the number of its row, so up to 1,009 letters. Stock takes longer ones, so those come last.
CHOSEN = [
    ["create table t (a int, b text)" + PAGES, "create index on t (b)", "insert into t select n, rpad('', 525 + n, 'x') from generate_series(1, 480) n", "select count(*), sum(a) from t where b >= rpad('', 900, 'x')",
     "select a from t where b = rpad('', 1005, 'x')", "select a from t order by b desc limit 3", "select a from t where b < rpad('', 512, 'x') order by b", "update t set b = b || 'y' where a % 100 = 0 returning a, length(b)", "delete from t where b between rpad('', 600, 'x') and rpad('', 800, 'x')",
     "select a, length(b) from t where b > rpad('', 595, 'x') order by b limit 9", "select count(*) from t", "insert into t values (1000, rpad('', 1012, 'x'))", "select count(*) from t"],
    ["create table t (b text primary key, n int)" + PAGES, "insert into t select %s, n from generate_series(1, 200) n" % long("n", 900), "insert into t values (%s, 0)" % long("77", 900), "insert into t values (%s, 0) on conflict (b) do update set n = -1 returning n, length(t.b)" % long("77", 900),
     "select n from t where b in (%s, %s, 'x') order by n" % (long("5", 900), long("191", 900)), "begin", "delete from t where n < 100", "select min(b) = %s, count(*) from t" % long("100", 900), "rollback", "select x.n, y.n from t x join t y on x.b = y.b where x.n < 4 order by 1", "update t set b = 'k' || b where n > 195",
     "select n from t where b > 'k' order by b desc", "delete from t", "select count(*) from t"],
    ["create table t (a text, b text, c int, unique (a, b))" + PAGES, "insert into t select %s, %s, n from generate_series(1, 90) n" % (long("n % 9", 450), long("n", 480)), "select count(*), min(c) from t where a = %s" % long("4", 450), "select c from t where a = %s order by b limit 4" % long("4", 450),
     "insert into t select a, b, 0 from t where c = 5", "insert into t select a, null, 0 from t where c = 5 returning c, length(a)", "create index on t (b desc, a, c) where c > 40", "select c from t where b < %s and c > 40 order by b desc, a, c limit 5" % long("60", 480), "drop index t_b_a_c_idx", "delete from t where a = %s returning c" % long("7", 450)],
]

SIZES = [500, 511, 512, 513, 640, 700, 800, 900, 950]


def some(r):
    n = r.randrange(12)
    return "null" if n == 11 else "'%s'" % r.choice(["", "a", "b", "c", "z"]) if n > 8 else long("%d" % r.randrange(60), r.choice(SIZES))


def where(r):
    n = r.randrange(9)
    if n < 3:
        return " where b %s %s" % (r.choice(["=", "<", ">=", ">"]), some(r))
    if n == 3:
        return " where b between %s and %s" % (some(r), some(r))
    if n == 4:
        return " where b in (%s, %s, %s)" % (some(r), some(r), some(r))
    if n == 5:
        return " where b is null"
    if n == 6:
        return " where a %s %d" % (r.choice(["=", "<", ">"]), r.randrange(60))
    if n == 7:
        return " where c = %d and b > %s" % (r.randrange(4), some(r))
    return ""


def line(r):
    n = r.randrange(17)
    if n < 3:
        first = r.randrange(200)
        return "insert into t select n, %s, n %% 4 from generate_series(%d, %d) n%s" % (long("n", r.choice(SIZES)), first, first + r.randrange(60), r.choice(["", " on conflict do nothing", " returning a, length(b)"]))
    if n == 3:
        return "insert into t values (%d, %s, %d)" % (r.randrange(300), some(r), r.randrange(4))
    if n == 4:
        return "update t set b = %s%s returning a, length(b)" % (r.choice(["b || 'x'", "left(b, 700)", "rpad(b, 940, 'x')", "'c' || left(b, 900)", some(r)]), where(r))
    if n == 5:
        return "update t set c = c + 1" + where(r)
    if n in (6, 7):
        return "delete from t%s returning a" % where(r)
    if n == 8:
        return r.choice(["begin", "commit", "rollback", "savepoint s", "rollback to s", "release s"])
    if n == 9:
        return r.choice(["create index i on t (b desc, a)", "create index i on t (c, b)", "create unique index i on t (b)", "create index i on t (left(b, 800)) where c > 1", "create index i on t (b) include (c)", "drop index if exists i"])
    if n == 10:
        return "select b = lag from (select b, a, (select max(y.b) from t y where y.b < x.b) as lag from t x%s) z order by a, b limit 5" % where(r)
    if n == 11:
        return "select x.a, y.a from t x join t y on x.b = y.b and x.a < y.a order by 1, 2 limit 9"
    if n == 12:
        return "select length(b), count(*) from t%s group by b order by b, 2 limit 7" % where(r)
    if n == 13:
        return "select count(*), length(min(b)), length(max(b)) from t" + where(r)
    return "select a, length(b), left(b, 1), right(b, 3) from t%s order by b%s, a, c limit %d" % (where(r), r.choice(["", " desc", " nulls first"]), 1 + r.randrange(20))


def script(r):
    out = ["create table t (a int, b text%s, c int%s)%s" % (r.choice(["", "", " unique", " primary key"]), r.choice(["", "", ", unique (c, b)"]), PAGES)]
    out += [r.choice(["create index on t (b)", "create index on t (b, a)", "create index on t (c, b desc)", "insert into t values (1, 'a', 1)"])]
    return out + [line(r) for _ in range(8 + r.randrange(16))]
