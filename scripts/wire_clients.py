"""Talks to apps/wirecheck with psql and psycopg. Run it through scripts/wire_clients.sh."""
import subprocess
import sys

import psycopg

PORT = sys.argv[1]
checked = 0


def check(what, got, want):
    global checked
    checked += 1
    assert got == want, f"{what}: got {got!r}, not {want!r}"


def psql(sql, want, *flags, params="user=postgres", code=0, stdin=""):
    """Runs one psql, and checks what it prints and how it ends."""
    for encryption in ("sslmode=prefer gssencmode=prefer", "sslmode=disable gssencmode=disable"):
        for version in ("3.0", "3.2", "latest"):
            where = f"host=127.0.0.1 port={PORT} dbname=postgres {params} {encryption} max_protocol_version={version}"
            r = subprocess.run(["psql", "-X", "-At", *flags, "-c", sql, where], input=stdin, capture_output=True, text=True, timeout=20)
            check(f"psql {sql} ({encryption}, {version})", (r.returncode, r.stdout + r.stderr), (code, want))


def refused(what, kind, f):
    global checked
    checked += 1
    try:
        f()
    except kind as e:
        return e
    raise AssertionError(f"{what}: no error")


psql("select 1 as n", "1\n")
psql("select 1 as n union all select 2", "1\n2\n")
psql("select 'x'::text as t, null::int4 as n", "x|(null)\n", "-P", "null=(null)")
psql("select 1/0", "ERROR:  division by zero\n", code=1)
psql("selec", 'ERROR:  syntax error at or near "selec"\nLINE 1: selec\n        ^\n', code=1)
psql("do $$ begin raise notice 'hi' using hint = 'wave', detail = 'more'; end $$", "DO\nNOTICE:  hi\nDETAIL:  more\nHINT:  wave\n")
psql("copy t from stdin", "COPY 3\n", stdin="1\n2\n3\n")
psql("copy t from stdin", 'ERROR:  invalid input syntax for type integer: "x"\nCONTEXT:  COPY t, line 2, column n: "x"\n', stdin="1\nx\n", code=1)
psql("copy (select 1 as n union all select 2) to stdout", "1\n2\n")
psql("select 1 as n", "1\n", params="user=plain password=secret")

info = dict(host="127.0.0.1", port=PORT, dbname="postgres", user="postgres")
with psycopg.connect(**info) as db:
    check("server version", db.info.server_version, 190000)
    check("a setting", db.info.parameter_status("TimeZone"), "UTC")
    check("a query", db.execute("select 1 as n").fetchall(), [(1,)])
    check("in a transaction", db.info.transaction_status.name, "INTRANS")
    for binary in (False, True):
        cur = db.cursor(binary=binary)
        for n in (7, -8, 2**31 - 1, None):
            check(f"a parameter, binary {binary}", cur.execute("select %s::int4 as n", (n,), prepare=True).fetchone(), (n,))
        check("the column", (cur.description[0].name, cur.description[0].type_code), ("n", 23))
    e = refused("a division", psycopg.errors.DivisionByZero, lambda: db.execute("select 1/0"))
    check("its message", e.diag.message_primary, "division by zero")
    check("a failed transaction", db.info.transaction_status.name, "INERROR")
    refused("a query after an error", psycopg.errors.InFailedSqlTransaction, lambda: db.execute("select 1 as n"))
    db.rollback()
    check("after rolling back", db.info.transaction_status.name, "IDLE")
    e = refused("every field", psycopg.errors.CheckViolation, lambda: db.execute("do $$ raise $$"))
    d = e.diag
    fields = (d.message_primary, d.message_detail, d.message_hint, d.schema_name, d.table_name, d.column_name, d.datatype_name, d.constraint_name)
    check("the fields", fields, ("bad", "d", "h", "s", "t", "c", "ty", "k"))
    db.rollback()
    with db.cursor() as cur:
        with cur.copy("copy t from stdin") as copy:
            for n in range(1000):
                copy.write_row((n,))
        check("rows copied in", cur.rowcount, 1000)
        with cur.copy("copy (select 1 as n union all select 2) to stdout") as copy:
            check("rows copied out", list(copy.rows()), [("1",), ("2",)])

        def give_up():
            with cur.copy("copy t from stdin") as copy:
                copy.write_row((1,))
                raise RuntimeError("changed my mind")

        refused("a COPY given up", RuntimeError, give_up)
    db.rollback()
    with db.pipeline():
        cursors = [db.execute("select %s::int4 as n", (n,)) for n in range(100)]
        check("a pipeline", [c.fetchone() for c in cursors], [(n,) for n in range(100)])

refused("a wrong password", psycopg.OperationalError, lambda: psycopg.connect(**{**info, "user": "plain", "password": "guess"}))
refused("a missing database", psycopg.OperationalError, lambda: psycopg.connect(**{**info, "dbname": "nowhere"}))
print(f"psql and psycopg {psycopg.__version__}: {checked} checks passed")
