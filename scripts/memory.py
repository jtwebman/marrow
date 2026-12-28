"""Asks for values that are far too big: memory.py PORT SEED SECONDS MEMORY_MB. The server must be process 1."""
import collections, random, sys, threading, time
import psycopg, psycopg.types.json

port, seed, seconds, memory = map(int, sys.argv[1:])
where = f"host=127.0.0.1 port={port} user=postgres"
MB = 1 << 20
# Python can't read numbers as long as some of these.
psycopg.types.json.set_json_loads(len)
FINE = {None, "53200", "54000", "57014"}
seen, wrong, quick, lock = collections.Counter(), [], [0, 0.0, 0], threading.Lock()
slowest = collections.Counter()
until = time.time() + seconds

def peak(name="VmHWM"):
    return next(int(l.split()[1]) for l in open("/proc/1/status") if l.startswith(name)) // 1024

def many(text, n, between=", "):
    return between.join([text] * n)

def text(r, depth):
    size = 1 << r.randrange(24)
    pick = r.randrange(8 if depth else 4)
    if pick == 0: return "c"
    if pick == 1: return f"'x'::char({min(size, 10485760)})::text"
    if pick == 2: return f"c::char({min(size, 10485760)})::text"
    if pick == 3: return f"('1e{r.randrange(131000)}'::numeric + a)::text"
    if pick < 6: return f"({text(r, depth - 1)} || {text(r, depth - 1)})"
    if pick == 6: return f"coalesce({text(r, depth - 1)}, {text(r, depth - 1)})"
    return f"case when b > 0 then {text(r, depth - 1)} else {text(r, depth - 1)} end"

def ask(c, r):
    """One thing that may take much, and how it's named in the counts."""
    x, size = text(r, r.randrange(4)), r.choice([1000, 100_000, MB, 10 * MB, 40 * MB])
    pick = r.randrange(30)
    if pick == 0: return "300 columns", lambda: c.execute(f"select {many(chr(39) * 2 + '::char(10485760)', 300)}").fetchall()
    if pick == 1:
        n = r.choice([2, 10, 100, 300])
        return f"parameter joined {n} times", lambda: c.execute(f"select {many('%(p)s::text', n, ' || ')}", {"p": "p" * size}).fetchall()
    if pick == 2: return "rows", lambda: c.execute(f"select {many(x, r.randrange(1, 40))} from t where a < {r.randrange(400)}").fetchall()
    if pick == 3: return "max", lambda: c.execute(f"select max({x}), min({x}) from t").fetchall()
    if pick == 4: return "sort", lambda: c.execute(f"select a, {x} x from t order by x, a limit 3").fetchall()
    if pick == 5: return "like", lambda: c.execute(f"select count(*) from t where {x} like %s", (many("_", 2000, "%"),)).fetchall()
    if pick == 6: return "insert", lambda: c.execute(f"insert into kept select a, {x} from t where a < 5 returning c").fetchall()
    if pick == 7: return "insert a parameter", lambda: c.execute("insert into kept values (1, %s)", ("q" * size,))
    if pick == 8: return "copy out", lambda: copy_out(c, f"copy (select {x}, {x} from t) to stdout")
    if pick == 9: return "a long query", lambda: c.execute(f"select '{'z' * size}' || c from t where a < 3").fetchall()
    if pick == 10: return "a big tree", lambda: c.execute("select " + many("1", r.choice([1000, 1600, 300_000]))).fetchall()
    if pick == 11: return "a setting", lambda: c.execute(f"set my.name{r.randrange(100)} = '{'s' * min(size, MB)}'")
    if pick == 12: return "a bad number", lambda: c.execute("select %s::text::int", ("7" * size,)).fetchall()
    if pick == 13: return "read it back", lambda: c.execute("select * from kept").fetchall()
    if pick == 15: return "a list to look in", lambda: c.execute("select count(*) from t where a = any(%s)", (list(range(size // 100)),)).fetchall()
    if pick == 16: return "an array of nulls", lambda: c.execute(f"select array_length(array_fill(a, array[{size}]), 1) from t where a < 9").fetchall()
    if pick == 17: return "text taken apart", lambda: c.execute(f"select array_length(string_to_array({x}, null), 1), array_to_string(string_to_array({x}, ','), c) from t where a < 5").fetchall()
    if pick == 18: return "an array read from text", lambda: c.execute("select array_length(%s::int8[], 1)", ("{" + "1," * (size // 2) + "1}",)).fetchall()
    if pick == 19: return "long numbers", lambda: c.execute(f"select array_fill('1e131000'::numeric, array[{size // 100}]) from t where a < 3").fetchall()
    if pick == 20: return "bytes", lambda: c.execute(f"select convert_to({x}, 'utf8'), encode(convert_to({x}, 'utf8'), 'escape') from t where a < 5").fetchall()
    if pick == 22: return "a join by big keys", lambda: c.execute(f"select a, d from t join t y (d, e, f) on {x} = f || 'x'::char({size % 9_999_999 + 1})").fetchall()
    if pick == 23: return "a join of all pairs", lambda: c.execute(f"select a, {x} from t join t y (d, e, f) on d < 9 and {x} > f").fetchall()
    if pick == 24: return "a join with big rows", lambda: c.execute(f"select {many(x, r.randrange(1, 9))}, f from t full join t y (d, e, f) on a = e + d order by f limit 50").fetchall()
    if pick == 25: return "an update with a join", lambda: c.execute(f"update t set c = left({x} || f, 20000) from t y (d, e, f) where a = d and a < 9 returning f, {x}").fetchall()
    if pick == 26: return "json read", lambda: c.execute("select %s::jsonb -> 0", ("[" + "0," * (size // 2) + "1]",)).fetchall()
    if pick == 27: return "json built", lambda: c.execute(f"select jsonb_build_object('k', {x}, 'n', c) || to_jsonb({x}) from t where a < 9").fetchall()
    if pick == 28: return "json with long numbers", lambda: c.execute(f"select ('[' || repeat('1e131071,', {size // 1000}) || a || ']')::jsonb from t where a < 3").fetchall()
    if pick == 29: return "json nested", lambda: c.execute("select jsonb_pretty(%s::jsonb), a from t where a < 3", ("[" * (n := min(size // 2, 16000)) + "]" * n,)).fetchall()
    if pick == 14: return "clear", lambda: c.execute("delete from kept")
    return "an update", lambda: c.execute(f"update t set c = left({x}, 20000) where a = {r.randrange(400)}" if r.randrange(2) else f"update kept set c = {x.replace('b >', 'a >')}")

def copy_out(c, query):
    with c.cursor().copy(query) as rows:
        for _ in rows: pass

def heavy(k):
    r, c = random.Random(seed * 1000 + k), None
    while time.time() < until:
        try:
            if c is None or c.closed:
                c = psycopg.connect(where, autocommit=True)
                c.prepare_threshold = r.choice([None, 0])
            name, run = ask(c, r)
        except psycopg.Error as e:
            with lock: wrong.append(f"can't connect: {e}"[:300])
            time.sleep(1)
            continue
        code, began = None, time.time()
        try:
            if r.randrange(10) == 0:
                t = threading.Timer(r.random() / 5, c.cancel)
                t.start(); run(); t.join()
            else: run()
        except psycopg.Error as e:
            code = e.sqlstate or f"none: {str(e)[:100]}"
        except MemoryError: code = "57014"
        except Exception as e: code = f"none: {type(e).__name__} {str(e)[:100]}"
        with lock:
            seen[name, code] += 1
            slowest[name] = max(slowest[name], time.time() - began)
            if code not in FINE and not (code in ("22003", "22P02") and name == "a bad number") and not (name == "a big tree" and code in ("54011", "54001")) and code not in ("40001", "40P01", "25P02"):
                wrong.append(f"{name}: {code}")
        if r.randrange(20) == 0: c.close()

def light():
    c, i = psycopg.connect(where, autocommit=True), 0
    while time.time() < until:
        i, began = i + 1, time.time()
        try: got = c.execute("select count(*), sum(b) from fixed where a < %s", (i % 100 + 1,)).fetchall()
        except psycopg.Error as e: got = e.sqlstate or str(e)[:200]
        with lock:
            quick[0] += 1; quick[1] = max(quick[1], time.time() - began)
            # When all of a small budget is taken, that can happen to anyone.
            if got == "53200": quick[2] += 1; continue
            if got != [(i % 100 + 1, i % 100 + 1)]: wrong.append(f"the quick one got {got}")
        time.sleep(0.002)

with psycopg.connect(where, autocommit=True) as c:
    c.execute("create table t (a int primary key, b int, c text); create table kept (a int, c text); create table fixed (a int primary key, b int)")
    c.cursor().executemany("insert into t values (%s, 1, %s)", [(i, f"{i}," * (3000 if i % 9 == 0 else 20)) for i in range(400)])
    c.cursor().executemany("insert into fixed values (%s, 1)", [(i,) for i in range(100)])
    print(f"at the start {peak('VmRSS')} MB, most {peak()} MB")
    for columns in (1, 4, 20, 100):
        try: said = f"{sum(len(x) for x in c.execute('select ' + many('%s::char(10000000)' % chr(39).join(['', 'x', '']), columns)).fetchall()[0])} bytes"
        except psycopg.Error as e: said = f"{e.sqlstate} {e}"
        print(f"a row of {columns * 10} MB: {said}, most {peak()} MB")
        if c.closed: wrong.append("a long row closed the connection"); break
all_of_them = [threading.Thread(target=heavy, args=(k,)) for k in range(4)] + [threading.Thread(target=light)]
for t in all_of_them: t.start()
for t in all_of_them: t.join()
for (name, code), n in sorted(seen.items(), key=str): print(f"  {name}: {code or 'fine'} {n}")
print(f"{sum(seen.values())} big ones and {quick[0]} quick ones, the slowest of which took {quick[1]:.2f} s; {quick[2]} were refused")
if quick[2] * 1000 > quick[0]: wrong.append("too many quick ones were refused")
print("slowest big ones: " + ", ".join(f"{k} {v:.1f} s" for k, v in slowest.most_common(6)))
time.sleep(1)
print(f"at the end {peak('VmRSS')} MB, most {peak()} MB, told to use {memory} MB")
for x, n in collections.Counter(wrong).most_common(20): print(f"WRONG: {x} ({n} times)")
sys.exit(1 if wrong or peak() > memory + 16 else 0)
