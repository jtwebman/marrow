"""Scripts for sql_diff.py about tables with inet and cidr: how they're kept, sorted, found by an index, joined and cast."""

ADDRESSES = ["1.2.3.4", "1.2.3.4/24", "1.2.3.0/24", "1.2.0.0/16", "1.2.3.5", "0.0.0.0/0", "255.255.255.255", "1.2.3.4/0", "10.0.0.1/8", "10.0.0.0/8", "10.1.0.0/16", "192.168.1.1",
             "::", "::1", "::/0", "::1/64", "2001:db8::/32", "2001:db8::1", "2001:db8::1/32", "::ffff:1.2.3.4", "fe80::1/10", "1:2:3:4:5:6:7:8"]
NETWORKS = ["1.2.3.4", "1.2.3.0/24", "1.2.0.0/16", "1.2.2.0/23", "0.0.0.0/0", "10.0.0.0/8", "10.1.0.0/16", "192.168.1", "10", "::", "::1", "::/0", "2001:db8::/32", "2001:db8::/33", "::ffff:1.2.3.4", "fe80::/10"]

CHOSEN = [
    ["create table t (id int primary key, a inet, n cidr default '10/8')", "insert into t values (1, '1.2.3.4', '1.2.3/24'), (2, '::1/64', '::/0'), (3, null, null)", "insert into t (id, a) values (4, '1.2.3.4/24')", "insert into t values (5, 'x')", "insert into t values (5, '1.2.3', null)",
     "insert into t values (5, null, '1.2.3.4/24')", "insert into t values (5, 1, null)", "select * from t order by id", "insert into t values (6, null, inet '1.2.3.4/24') returning n", "insert into t values (7, cidr '1.2.3.0/24', null) returning a", "insert into t values (8, '1.2.3.4'::text, null)",
     "select a::text, n::text, a::varchar(5), a::name, a || '!', n || '!' from t order by id", "select concat(a, n), format('%s %L', a, n), quote_literal(a) from t order by id", "select to_json(a), to_jsonb(n), row(a, n) from t order by id", "select pg_typeof(a), pg_typeof(n) from t where id = 1"],
    ["create table t (a inet primary key, n cidr unique)", "insert into t values ('1.2.3.4', '1.2.3.4'), ('1.2.3.4/24', '1.2.3.0/24'), ('::1', '::1')", "insert into t values ('1.2.3.4/32', null)", "insert into t values ('1.2.3.5', '1.2.3/24')", "insert into t values ('01.2.3.4', null) on conflict (a) do update set n = '9.9.9.9' returning *",
     "select * from t where a = '1.2.3.4'", "select * from t where n = '1.2.3/24'", "select * from t where n = inet '1.2.3.0/24'", "select * from t where a = cidr '1.2.3.4'", "select * from t where a = n", "select * from t where n in ('1.2.3.4', '::1') order by n", "select * from t where n = any (array['::1']::cidr[])",
     "select * from t where a > '1.2.3.4/24' order by a", "select * from t where n < '::' order by n desc", "select * from t where a between '1.2.3.0/24' and '1.2.3.255' order by a", "update t set a = '1.2.3.4/25' where n = '1.2.3/24' returning *", "delete from t where a = '::1' returning n", "select * from t order by 1"],
    ["create table t (n cidr)", "create index on t (n cidr_ops)", "create index on t (n inet_ops)", "create index on t (n text_ops)", "create table u (a inet, b text)", "create index on u (a inet_ops desc)", "create index on u (a cidr_ops)", "create index on u (b inet_ops)", "create index on u ((a::text))", "create index on u ((a::cidr))",
     "insert into u values ('1.2.3.4/16', 'x'), ('1.2.3.4', 'y')", "select * from u where a::cidr = '1.2/16'", "select * from u where a::text = '1.2.3.4/32'"],
    ["create table t (id int primary key, a inet[], n cidr[])", "insert into t values (1, '{1.2.3.4,::1/3,null}', '{10,::1}'), (2, array['1.2.3.4', null]::inet[], array[cidr '1.2.3.4']), (3, '{}', '{{1.2.3.4},{::}}')", "insert into t values (4, '{x}', null)", "insert into t values (4, null, '{1.2.3.4/8}')", "select * from t order by a", "select * from t order by n desc",
     "select a[1], n[1], a::text[], n::text[] from t order by id", "select unnest(a) from t where id = 1", "select * from t where '1.2.3.4' = any (a) order by id", "select a @> '{1.2.3.4}', a || inet '::', array_position(a, '::1/3') from t order by id", "select array_agg(x order by x) from unnest(array['::', '1.2.3.4', '1.2.3.4/3']::inet[]) x", "select n::inet[], a::cidr[] from t order by id"],
    ["create table p (n cidr primary key)", "create table c (a inet references p, m cidr references p)", "insert into p values ('1.2.3.4'), ('10/8')", "insert into c values ('1.2.3.4', '10/8')", "insert into c values ('10.0.0.1/8', null)", "insert into c values (null, '::1')", "delete from p where n = '10/8'", "select * from c", "select * from c join p on a = n", "select * from c join p on m = n"],
    ["create table t (a inet check (a <> '::'), n cidr generated always as (a::cidr) stored)", "insert into t values ('1.2.3.4/9')", "insert into t values ('::')", "select * from t", "alter table t add b inet default '1.1.1.1'", "select * from t", "alter table t alter b type cidr", "alter table t alter b type text", "select * from t", "alter table t alter b type inet", "alter table t alter b type inet using b::inet", "select * from t"],
    ["select min(a), max(a), count(distinct a), min(a::cidr), pg_typeof(max(a::cidr)) from (values (inet '1.2.3.4'), ('1.2.3.4/8'), ('::'), (null)) t (a)", "select greatest(inet '::', '1.2.3.4'), least(cidr '::', '1.2.3.4'), nullif(cidr '::', inet '::'), coalesce(null, cidr '::1')", "select sum(inet '::')", "select inet '::' + inet '::'", "select inet 1", "select 1::inet", "select inet '::'::int",
     "select cidr '1.2.3.4' = inet '1.2.3.4', cidr '1.2.3.4' is distinct from inet '1.2.3.4', (inet '::', 1) = (cidr '::', 1), (inet '::', 1) < (cidr '::1', 1)", "select inet '::' like 'x'", "select inet(3)", "select inet '::' = '::'::text", "select inet '::' = $1", "select cidr(inet '1.2.3.4/8'), inet(cidr '1.2.3.4'), text(inet '1.2.3.4')", "select 'x'::text::inet", "select '1.2.3.4/8'::text::inet, '1.2/16'::varchar::cidr"],
    ["select oid, typname, typlen, typcategory, typispreferred, typarray, typelem from pg_type where typname in ('inet', 'cidr', '_inet', '_cidr') order by oid", "select typname, typinput, typoutput, typreceive, typsend, typalign, typstorage from pg_type where typname in ('inet', 'cidr') order by oid", "select opcname, opcintype::regtype, opcdefault from pg_opclass where opcname in ('inet_ops', 'cidr_ops') and opcmethod = 403 order by 1",
     "create table t (a inet, n cidr[])", "select attname, format_type(atttypid, atttypmod), attlen, attalign, attstorage from pg_attribute where attrelid = 't'::regclass and attnum > 0 order by attnum", "select column_name, data_type, udt_name from information_schema.columns where table_name = 't' order by ordinal_position", "select 'inet'::regtype, 869::regtype, 'cidr[]'::regtype::oid", "create table u (a inet(3))"],
]


def lit(s):
    return "'%s'" % s


def value(r, of):
    if r.random() < 0.1:
        return "null"
    return lit(r.choice(NETWORKS if of == "cidr" else ADDRESSES))


def condition(r, a="a", n="n"):
    c, of = r.choice([(a, "inet"), (n, "cidr")])
    k = r.random()
    if k < 0.4:
        s = "%s %s %s" % (c, r.choice(["=", "=", "<", "<=", ">", ">=", "<>"]), value(r, of))
    elif k < 0.55:
        s = "%s in (%s)" % (c, ", ".join(value(r, of) for _ in range(r.randint(1, 4))))
    elif k < 0.65:
        s = "%s between %s and %s" % (c, value(r, of), value(r, of))
    elif k < 0.75:
        s = "%s = any (array[%s]::%s[])" % (c, ", ".join(value(r, of) for _ in range(r.randint(1, 4))), r.choice(["inet", "cidr"]) if of == "cidr" else "inet")
    elif k < 0.85:
        s = "%s %s %s::%s" % (c, r.choice(["=", "<", ">=", "is distinct from"]), value(r, "cidr"), r.choice(["inet", "cidr"]))
    elif k < 0.93:
        s = "%s %s %s" % (a, r.choice(["=", "<", ">"]), n)
    else:
        s = "%s is %snull" % (c, r.choice(["", "not "]))
    return s if r.random() < 0.7 else "%s %s %s" % (s, r.choice(["and", "or"]), condition(r, a, n))


def script(r):
    rows = lambda count: ", ".join("(%d, %s, %s)" % (r.randint(1, 5), value(r, "inet"), value(r, "cidr")) for _ in range(count))
    out = ["create table t (k int, a inet, n cidr)", "create table u (k int, a inet, n cidr)"]
    index = ["(a)", "(n)", "(n desc)", "(a desc nulls last, n)", "(n, a)", "(k, n)", "(a) include (n)", "(n) where a > '1.2.3.4'", "((a::cidr))"]
    out += ["create index on %s %s" % (r.choice("ttu"), x) for x in r.sample(index, r.randint(0, 3))]
    out += ["insert into t values " + rows(r.randint(3, 12)), "insert into u values " + rows(r.randint(1, 8))]
    for _ in range(r.randint(3, 8)):
        k = r.random()
        if k < 0.35:
            out.append("select * from t where %s order by a, n, k" % condition(r))
        elif k < 0.45:
            out.append("select %s from t where %s order by 1%s limit 3" % (r.choice(["a", "n", "distinct n", "distinct a"]), condition(r), r.choice(["", " desc"])))
        elif k < 0.55:
            out.append("select %s, count(*), min(a), max(n) from t group by 1 order by 1" % r.choice(["a", "n", "a::cidr", "n::inet", "n::text"]))
        elif k < 0.7:
            out.append("select t.a, t.n, u.a, u.n from t %s u on %s order by 1, 2, 3, 4" % (r.choice(["join", "left join", "full join"]), r.choice(["t.a = u.a", "t.n = u.n", "t.a = u.n", "t.n = u.a", "t.a = u.a and t.n = u.n"])))
        elif k < 0.8:
            out.append("select %s from t %s select %s from u order by 1" % (r.choice(["a", "n"]), r.choice(["union", "union all", "except", "intersect"]), r.choice(["a", "n"])))
        elif k < 0.9:
            out.append("update t set %s = %s where %s" % (*r.choice([("a", value(r, "inet")), ("n", value(r, "cidr")), ("a", "n"), ("n", "a")]), condition(r)))
        else:
            out.append("delete from t where %s" % condition(r))
    return out + ["select * from t order by a, n, k", "select n, a, row_number() over (partition by n order by a) from t order by n, a, 3"]
