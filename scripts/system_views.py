"""Prints pkg/catalog/stock_views.blood: the queries of pkg/catalog/system_views.sql with the columns of stock Postgres 19's own
views. Fails if one gives other rows than stock's view does there, for some tables of our own. See scripts/system-tables.sh."""

import re
import sys

import psycopg

from system_tables import NOTICE, quoted
from system_scripts import MADE

TYPES = {"character varying": "varchar", "boolean": "bool", "bigint": "int8", "integer": "int4", "smallint": "int2",
         "timestamp with time zone": "timestamptz", "double precision": "float8"}
# The types behind information_schema's domains: that's what clients get to see, too. `~` is for text that sorts by its language.
COLUMNS = """with recursive t (of, typmod, base) as (select oid, -1, oid from pg_type union all
        select t.of, case when x.typtypmod >= 0 then x.typtypmod else t.typmod end, x.typbasetype from t join pg_type x on x.oid = t.base where x.typtype = 'd')
    select a.attname::text, format_type(t.base, case when a.atttypmod >= 0 then a.atttypmod else t.typmod end), a.attcollation
    from pg_attribute a join t on t.of = a.atttypid join pg_type b on b.oid = t.base and b.typtype <> 'd' where a.attrelid = %s::regclass and a.attnum > 0 order by a.attnum"""
# Postgres's own roles and extensions, which Marrow doesn't have.
OTHERS = {"pg_catalog.pg_available_extension_versions", "pg_catalog.pg_available_extensions", "information_schema.enabled_roles", "pg_catalog.pg_roles"}
MORE = [
    """create table every (a smallint, b int, c bigint, d real, e float8, f numeric, g numeric(7), h numeric(9, 4), i numeric(3, -2), j varchar, k varchar(9), l char(4), m text, n name,
        o date, p time, q time(2), r timetz(1), s timestamp(0), t timestamptz, u interval, v interval(2), w interval day to second(3), x interval year, y bit(5), z varbit(7), aa varbit, ab bytea, ac bool,
        ad uuid, ae json, af int[], ag varchar(3)[], ah text collate "C", ai text collate "de-x-icu", aj oid, ak "char", al inet)""",
    "create table child (x int references t, y varchar(5), z int, w uuid references app.t on delete cascade on update set null, foreign key (y) references t (b) match full on delete restrict on update set default)",
    "create table pair (p int, q int, primary key (q, p), unique (p, q) deferrable initially deferred)", "create table other (r int, s int, constraint two foreign key (r, s) references pair (p, q), constraint turned foreign key (s, r) references pair (q, p) not enforced)",
    "select nextval('s')",
    "create domain pos as int not null default 3 constraint more check (value > 0)", "create domain small as pos check (value < 100)", "create domain word as varchar(5) collate \"C\" not null", "create domain price as numeric(9, 4)", "create domain spans as interval second(2)", "create domain at as timestamp(3)[]", "create domain bits as bit(7)",
    "create type mood as enum ('sad', 'ok')", "create domain feeling as mood default 'ok'", "create domain app.own as text[] collate \"C\"", "create domain words as text", "create table typed (a pos, b small not null, c word, d price, e spans, f at, g bits, h feeling, i app.own, j words, k pos[], l char(3), m mood)",
    "create view seen as select id, a as word from t where b is not null", "create view \"Above it\" as select s.id, p.p from seen s join pair p on p.q = s.id", "create view app.far as select id from app.t with check option",
    "create role ann", "create role \"B o\"\"b\"", "create role carl login", "grant ann to carl with admin option", "grant ann to \"B o\"\"b\"",
    "grant select on t, seen to ann", "grant select (id), update (id, a) on t to \"B o\"\"b\" with grant option", "grant insert, delete on seen to public", "grant all on bare to carl", "revoke select on bare from postgres", "alter table plain owner to carl",
    "create policy one on t for select to ann, carl using (id > 1)", "create policy two on t as restrictive with check (id < 9)", "create policy three on t for update using (true) with check (id < 9)",
]
OWN = "('public', 'app')"
SCHEMA_OF = {"schemaname", "table_schema", "constraint_schema", "sequence_schema", "object_schema", "schema_name", "domain_schema", "specific_schema"}


def queries():
    out, name = {}, None
    for line in open("pkg/catalog/system_views.sql", encoding="utf8"):
        head = re.fullmatch(r"-- (\w+\.\w+)\n", line)
        if head:
            name = head[1]
            out[name] = ""
        elif name:
            out[name] += line
    return {k: " ".join(v.split()) for k, v in out.items()}


def main():
    sys.stdout.reconfigure(newline="\n")
    with psycopg.connect("host=127.0.0.1 user=postgres dbname=postgres", autocommit=True) as conn:
        # Stock shows its counts of scans after a second or so, and we have none.
        conn.execute("set track_counts = off")
        for sql in MADE + MORE:
            conn.execute(sql)
        out = [NOTICE + "namespace catalog", "",
               "/// A view of Postgres's own, with our query for it. The columns are as in `StockTable`, with `~` behind those that sort by the",
               "/// database's language.",
               "priv struct StockView { schema: str, name: str, id: u32, columns: str, query: str }", ""]
        views = queries()
        rows = []
        for full, body in views.items():
            schema, name = full.split(".")
            [(oid,)] = conn.execute("select %s::regclass::oid::int4", [full]).fetchall()
            columns, shown, names = conn.execute(COLUMNS, [full]).fetchall(), [], []
            for column, of, collation in columns:
                base = re.sub(r"\(\d+\)", "", of)
                size = re.search(r"\(\d+\)", of)
                array = base.endswith("[]")
                base = base.removesuffix("[]")
                shown.append(f"{column} {'_' if array else ''}{TYPES.get(base, base)}{size[0] if size else ''}{'~' if collation == 100 else ''}")
                by = ' collate "C"' if collation == 950 and base != "name" else ""
                names.append((sql_name(column), of, by))
            if body:
                query = f"select {', '.join(f'({n}::{of}){by} as {n}' for n, of, by in names)} from ({body}) q ({', '.join(n for n, _, _ in names)})"
            else:
                query = f"select {', '.join(f'(null::{of}){by} as {n}' for n, of, by in names)} where false"
            compare(conn, full, query, [n for n, _, _ in names])
            rows.append(f"    StockView {{ schema: \"{schema}\", name: \"{name}\", id: {oid}, columns: {quoted(', '.join(shown))}, query: {quoted(query)} }}")
        print("\n".join(out + [f"priv const STOCK_VIEWS: [StockView; {len(rows)}] = ["] + rows + ["]"]))


def sql_name(name):
    return f'"{name}"' if name in ("table", "column", "order") else name


def compare(conn, full, query, names):
    if full in OTHERS:
        return
    keys = [n for n in names if n in SCHEMA_OF]
    where = f" where {keys[0]}::text in {OWN}" if keys else " where groname !~ '^pg_'" if "groname" in names else " where role_name !~ '^pg_'" if "role_name" in names else ""
    ask = lambda source: sorted(repr(r) for r in conn.execute(f"select * from {source} v{where}").fetchall())
    stock, ours = ask(full), ask(f"({query})")
    if stock != ours:
        print(f"{full}: {len(stock)} rows in stock, {len(ours)} in ours", file=sys.stderr)
        for r in [f"  only stock: {x}" for x in stock if x not in ours][:3] + [f"  only ours:  {x}" for x in ours if x not in stock][:3]:
            print(r[:1500], file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
