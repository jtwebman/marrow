"""Compare stored routines on freshly started servers. Run scripts/serve-diff.sh SEED COUNT routines."""
import random
import sys

import psycopg


def scripts(r, count):
    yield [
        "create table events(n integer)",
        "create procedure log_n(x integer) language sql as 'insert into events values ($1)'",
        "create procedure twice(n integer) language plpgsql as 'begin call log_n(n); call log_n(n+1); end'",
        "begin",
        "call twice(7)",
        "select n from events order by n",
        "rollback",
        "select count(*) from events",
        "create function emit(x integer) returns integer language sql strict as 'insert into events values (x), (x+1) returning n'",
        "select emit(null)",
        "select emit(11)",
        "select n from events order by n",
        "create function first_n() returns int language sql as 'select n from events order by n'",
        "select first_n()",
        "create function first_n(x int) returns int language sql as 'select n from events where n < x order by n'",
        "select first_n(1)",
        "prepare first(int) as select first_n($1)",
        "execute first(99)",
        "create or replace function first_n(x int) returns int language sql as 'select x+1'",
        "execute first(99)",
    ]
    for _ in range(count):
        lang = r.choice(["sql", "plpgsql"])
        strict = r.choice(["strict", "called on null input"])
        a, b = r.randint(-100, 100), r.randint(-100, 100)
        x, y = r.choice(["x", "$1"]), r.choice(["y", "$2"])
        op = r.choice(["+", "-", "*"])
        expr = f"({x} {op} {y}) + ({r.randint(-20, 20)})"
        if lang == "sql":
            body = f"select {expr}"
        else:
            body = f"declare z integer := {expr}; begin if z < 0 then return -z; end if; return z; end"
        yield [
            f"create or replace function sample_pair(x int, y int) returns int language {lang} {strict} as '{body}'",
            f"select sample_pair({a},{b})",
            f"select sample_pair(y=>{a},x=>{b}) as other",
            f"select public.sample_pair(null,{b})",
            f"select sample_pair({a}::smallint, {b} + 1)",
        ]


def ask(conn, sql):
    try:
        with conn.execute(sql) as cur:
            cols = [(c.name, c.type_code) for c in cur.description or ()]
            return cur.statusmessage, cols, cur.fetchall() if cols else []
    except psycopg.Error as e:
        return e.sqlstate, e.diag.message_primary


def compare(seed, count, stock, ours):
    seen = 0
    with psycopg.connect(stock, autocommit=True) as pg, psycopg.connect(ours, autocommit=True) as db:
        for batch in scripts(random.Random(seed), count):
            for sql in batch:
                expected, got = ask(pg, sql), ask(db, sql)
                if len(expected) != 3 or expected != got:
                    raise SystemExit(f"seed {seed}, statement {seen + 1}\n{batch[0]}\n{sql}\nstock {expected}\nmarrow {got}")
                seen += 1
    print(f"Matched {seen} routine statements, seed {seed}")


if __name__ == "__main__":
    compare(int(sys.argv[1]), int(sys.argv[2]), sys.argv[3], sys.argv[4])
