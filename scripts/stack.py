"""How much of its stack does a statement need that nests as deep as it may?

stack.py PROGRAM [NAME..]. PROGRAM is `sql_diff`, built with --release, on Linux. It fails if one needs more than half of the
8 MB that each thread of the server has, at its limit or anywhere beyond it. With --kb N, that's N KB in place of half.
What a query is taken to need is in pkg/run/stack.blood.
"""
import resource, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

SETUP = ["create table t (a int primary key)", "insert into t values (1), (2)"]
PLENTY = 1 << 20  # KB


def wrap(before, inside, after):
    return lambda n: before * n + inside + after * n


def repeat(first, more, last=""):
    return lambda n: first + more * n + last


def with_queries(before, after):
    """Queries of a WITH that read each other. Each nests by itself too."""
    def make(n):
        more = "".join(", q%d (x) as (select (%sselect x from q%d%s))" % (i, before * n, i - 1, after * n) for i in range(1, 60))
        return "with q0 (x) as (select 1)" + more + " select x from q59"
    return make


def views(count, before, after):
    """`count` views that read each other. Each nests by itself too."""
    def make(n):
        more = ["create view v%d as select (%sselect x from v%d%s) as x" % (i, before * n, i - 1, after * n) for i in range(1, count)]
        return ["create view v0 as select 1 as x"] + more + ["select x from v%d" % (count - 1)]
    return make


def tables(count, before, inside, after):
    """`count` tables on each level."""
    names, ones = ", ".join("t j%d" % i for i in range(count)), " and ".join("j%d.a = 1" % i for i in range(count))
    return wrap(before.replace("TABLES", names).replace("ONES", ones), inside, after.replace("TABLES", names).replace("ONES", ones))


def odd_columns(n):
    """Another column changes its type on each level, so that no two of these UNIONs are one step."""
    return " union all ".join("select " + ", ".join("1.5" if i == at else "1" for i in range(n + 1)) for at in range(n + 1))


def reaching(n):
    """Each query reads from all those around it."""
    out = "select 0" + "".join(" + t%d.a" % i for i in range(n))
    for i in reversed(range(n)):
        out = "select (%s) from t t%d where t%d.a = 1" % (out, i, i)
    return out


SHAPES = {
    # Queries in each other.
    "scalar": wrap("select (", "select 1", ")"),
    "where in": wrap("select a from t where a in (", "select 1", ")"),
    "exists": wrap("select a from t where a = 1 and exists (", "select 1", ")"),
    "from": wrap("select * from (", "select 1", ") q"),
    "lateral": wrap("select q.* from t left join lateral (", "select 1", ") q on true where t.a = 1"),
    "in and group": wrap("select max(x) from (select a x from t where a in (", "1", ") group by a order by a limit 1) q"),
    "in a join": wrap("select max(x) from (select t.a x from t left join t u on t.a = u.a and u.a in (", "1", ") where t.a = 1) q"),
    "count": wrap("select count(*) from (", "select 1", ") q group by 1 > 0 having count(*) = 1"),
    "window": wrap("select max(x) over () from (select a x from t where a in (", "1", ")) q"),
    "9 windows": wrap("select greatest(" + ", ".join("max(x) over (order by y + %d)" % i for i in range(9)) + ") x, 1 y from (", "select a x, a y from t", ") q"),
    "windows": lambda n: "select greatest(%s) from t" % ", ".join("sum(a) over (order by a + %d)" % i for i in range(n)),
    "limit": wrap("select a from t limit (", "select 1", ")"),
    "values": wrap("select * from (values ((", "select 1", "))) q"),
    "with": wrap("with q as (", "select 1", ") select * from q"),
    "recursive": wrap("with recursive q (n) as (", "select 1", " union all select n + 1 from q where n < 1) select n from q"),
    "correlated": wrap("select (select count(*) from t where a = (", "1", "))"),
    "reaching": reaching,
    "insert": lambda n: "insert into t values ((%s) + 8)" % wrap("select (", "select 1", ")")(n),
    "update": lambda n: "update t set a = a where a in (%s) returning a" % wrap("select max(x) from (select a x from t where a in (", "1", ")) q")(n),
    # Queries whose depths add up, though the text of each isn't deep.
    "withs scalar": with_queries("select (", ")"),
    "withs except": with_queries("select 2 except (select 1 except (", "))"),
    "withs from in": with_queries("select max(x) from (select a x from t where a in (", ")) q"),
    "withs count": with_queries("select count(*) from (", ") q group by 1 > 0 having count(*) = 1"),
    "views scalar": views(8, "select (", ")"),
    "views from in": views(5, "select max(x) from (select a x from t where a in (", ")) q"),
    "views count": views(20, "select count(*) from (", ") q group by 1 > 0 having count(*) = 1"),
    "views function": views(10, "select g from generate_series(1, (", ")) g"),
    "views json": views(20, "select json_array_length(json_build_array((", ")))"),
    "views except": views(10, "select 1 except (select 2 except (", "))"),
    # UNION, INTERSECT and EXCEPT.
    "union": wrap("(", "select 1", " union select 1)"),
    "union all": repeat("select 1", " union all select 1"),
    "except": wrap("select 2 except (", "select 1", ")"),
    "except, limit": wrap("select 2 except all (", "select 1", " limit 5)"),
    "excepts": repeat("select 1", " except all select 2"),
    "intersect": wrap("select 1 intersect (", "select 1", ")"),
    "union, limit": wrap("(", "select 1", " union select 1 limit 5)"),
    "union, order": wrap("(", "select 1", " union all select 1 order by 1 limit 1)"),
    "union of types": odd_columns,
    "union, outer": lambda n: "select (select max(x) from (select t.a x%s) q) from t where a = 1" % (" union all select t.a" * n),
    "union of in": wrap("select max(x) from (select 1 x union all select a from t where a in (", "1", ")) q"),
    # Functions that give rows.
    "function": lambda n: "select " + wrap("generate_series(1, ", "1", ")")(n),
    "function in from": lambda n: "select " + wrap("(select * from generate_series(1, ", "1", "))")(n),
    "function beside": lambda n: "select " + wrap("(select sum(x)::int from unnest(array[1]) with ordinality u (x, n), generate_series(n::int, ", "1", ") y)")(n),
    "json function": lambda n: "select " + wrap("(select value::int from json_array_elements_text(json_build_array(", "1", ")))")(n),
    # Joins. Each step is in the next one.
    "joins": lambda n: "select 1 from t" + "".join(" join t t%d on t%d.a = t.a" % (i, i) for i in range(n)) + " where t.a = 1",
    "left joins": lambda n: "select 1 from t" + "".join(" left join t t%d on t%d.a = t.a" % (i, i) for i in range(n)) + " where t.a = 1",
    "20 tables, exists": tables(20, "select 1 x from TABLES where ONES and exists (", "select 1 x", " limit 1)"),
    "100 tables, scalar": tables(100, "select 1 x from TABLES where ONES and (", "select 1 x", " limit 1) = 1"),
    "250 tables, from": tables(250, "select 1 x from TABLES, (", "select 1 x", " limit 1) q where ONES and q.x = 1"),
    "50 left joins": wrap("select 1 x from (", "select 1 x", " limit 1) q" + "".join(" left join t j%d on j%d.a = q.x" % (i, i) for i in range(50))),
    "update from": lambda n: "update t set a = t.a from t t0" + "".join(" join t t%d on t%d.a = t0.a" % (i + 1, i + 1) for i in range(n)) + " where t.a = t0.a",
    "merge": lambda n: "merge into t using (select t0.a from t t0" + "".join(" left join t t%d on t%d.a = t0.a" % (i + 1, i + 1) for i in range(n)) + ") s on s.a = t.a when matched then do nothing",
    # Expressions.
    "parentheses": lambda n: "select " + wrap("1 + (", "1", ")")(n),
    "and, or": lambda n: "select a from t where " + wrap("a = 1 and (a = 2 or (", "true", "))")(n),
    "case": lambda n: "select a from t where 1 = " + wrap("case when a = 1 then ", "1", " else 2 end")(n),
    "subscript": lambda n: "select " + wrap("(array[1])[", "1", "]")(n),
    "json": lambda n: "select " + wrap("jsonb_build_object('a', ", "1", ")")(n),
    "row": lambda n: "select a from t where a = 1 and " + wrap("row(", "a", ")")(n) + " = " + wrap("row(", "a", ")")(n),
}


def answer(program, script, kb):
    """The last line that it says, the first error, or None if it ends early."""
    def small():
        resource.setrlimit(resource.RLIMIT_STACK, (kb * 1024, resource.RLIM_INFINITY))
    lines = SETUP + (script if isinstance(script, list) else [script])
    done = subprocess.run([program], input=("---\n" + "\n".join(lines) + "\n").encode(), capture_output=True, preexec_fn=small)
    if done.returncode:
        return None
    said = [l for l in done.stdout.decode(errors="replace").split("\n") if l][len(SETUP):]
    return next((l for l in said if l.startswith("err")), said[-1])


def between(low, high, is_high, close):
    """Where it changes, if `low` isn't and `high` is."""
    while high - low > close(low):
        middle = (low + high) // 2
        if is_high(middle):
            high = middle
        else:
            low = middle
    return low, high


def look_at(program, name, most):
    make = SHAPES[name]
    first = answer(program, make(1), PLENTY)
    if first is None or first.startswith("err"):
        return name, 0, 0, "it doesn't even work once: %s" % first
    limit, over = between(1, 1100, lambda n: (answer(program, make(n), PLENTY) or "").startswith("err\t54"), lambda _: 1)
    if over == 1100:
        limit = over
    said = answer(program, make(limit), PLENTY)
    _, need = between(64, PLENTY, lambda kb: answer(program, make(limit), kb) is not None, lambda kb: max(8, kb // 50))
    if said is None or said.startswith("err"):
        return name, limit, need, "%d levels: %s" % (limit, said)
    # What's refused was partly read, checked or planned.
    for n in (limit, over, limit + limit // 10, 2 * limit, 5 * limit, 495, 1100):
        if answer(program, make(n), most) is None:
            return name, limit, need, "%d levels need more than %d KB" % (n, most)
    return name, limit, need, ""


def main():
    args = sys.argv[1:]
    most = 4096
    if "--kb" in args:
        at = args.index("--kb")
        most = int(args[at + 1])
        del args[at:at + 2]
    program, names = args[0], args[1:] or list(SHAPES)
    failed = 0
    with ThreadPoolExecutor(4) as pool:
        for name, limit, need, wrong in pool.map(lambda x: look_at(program, x, most), names):
            print("%-20s %4d levels %6d KB %6.1f a level  %s" % (name, limit, need, need / max(1, limit), "FAILED: " + wrong if wrong else "ok"), flush=True)
            failed += bool(wrong)
    print("%d of %d need more than %d KB, or don't work" % (failed, len(names), most) if failed else "all %d leave enough of the stack" % len(names))
    sys.exit(1 if failed else 0)


main()
