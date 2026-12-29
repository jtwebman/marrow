"""Asks stock Postgres and `marrow serve` the same things over the network, and reports every difference in what a client
hears: rows, column types and sizes, tags, errors with all their fields, notices, and whether a transaction is open.
Run it through scripts/serve-diff.sh.

serve_diff.py SEED COUNT STOCK OURS     the last two are connection strings
"""
import random
import sys
from collections import Counter

import psycopg
from psycopg.pq import DiagnosticField as F, ExecStatus

import sql_diff
from sql_diff import alike, allowed, esc, rows_sorted

# What stock says about where in its own code it was, and what only a later step brings.
FIELDS = [F.SEVERITY_NONLOCALIZED, F.SQLSTATE, F.MESSAGE_PRIMARY, F.MESSAGE_DETAIL, F.MESSAGE_HINT]
CHOSEN = [
    ["", ";", " ; ; ", "-- nothing", "select 1; ", "select 1;;select 2", "; select 3"],
    ["create table t (a int primary key); insert into t values (1); insert into t values (1); insert into t values (2)", "select * from t", "create table t (a int primary key)", "insert into t values (1); select 1/0; insert into t values (2)", "select * from t", "insert into t values (1); selec; insert into t values (2)", "select * from t", "begin; insert into t values (5); commit; insert into t values (6); select 1/0", "select * from t order by a", "insert into t values (7); rollback; insert into t values (8)", "select * from t order by a", "insert into t values (9); begin; insert into t values (10)", "rollback", "select * from t order by a", "begin; select 1/0; commit; select 2", "commit; select 3", "select 4"],
    ["create table if not exists t (a int); create table if not exists t (a int); drop table if exists nope; select 1", "drop table if exists nope, nope2", "commit", "rollback", "begin; begin; select 1", "commit; commit"],
    ["select 1 as \"a b\", 'x'::varchar(5) as v, 'x'::char(5) as w, 'x '::bpchar, 'x'::char, 'y'::text, 1.5::numeric(5,2) as n, 1::int2, 2::int8, 1.5::float8, 0.1::real, 7::oid, 'n'::name, 'c'::\"char\", '7'::xid, true, null, now() is null, '2026-01-02'::timestamp(3), '2026-01-02 03:04+00'::timestamptz, 'a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11'::uuid", "select '\u00e9\u4e2d\U0001f600' as \"\u00e9\", nope", "select '\u00e9' || nope", "select from (values (1)) x(a)", "select"],
]


def script_of(r):
    out = []
    for s in sql_diff.random_script(r):
        # Now and then a few go in one message, which makes them one transaction.
        if out and r.random() < 0.25:
            out[-1] += "; " + s
        else:
            out.append(s)
    return out


class Side:
    def __init__(self, where):
        self.conn = psycopg.connect(where, autocommit=True)
        self.pg = self.conn.pgconn
        self.said = []
        self.conn.add_notice_handler(lambda d: self.said.append("\t".join(["notice", d.severity_nonlocalized, d.sqlstate, d.message_primary, d.message_detail or ""])))

    def reset(self):
        self.pg.exec_(b"rollback")
        for s in (b"drop schema public cascade", b"create schema public"):
            got = self.pg.exec_(s)
            assert got.status == ExecStatus.COMMAND_OK, got.error_message
        self.said.clear()

    def ask(self, text, binary=None):
        """All answers to one message. `binary` tells what the rows should come as, in a prepared query."""
        self.said.clear()
        if binary is None:
            self.pg.send_query(text.encode())
        else:
            self.pg.send_query_params(text.encode(), None, result_format=int(binary))
        out = []
        while (res := self.pg.get_result()) is not None:
            out.append(self.answer(res))
        return out + self.said + ["status %d" % self.pg.transaction_status]

    def answer(self, res):
        if res.status == ExecStatus.EMPTY_QUERY:
            return "empty"
        if res.status in (ExecStatus.TUPLES_OK, ExecStatus.COMMAND_OK):
            out = "ok\t" + res.command_status.decode() + ("\trows" if res.status == ExecStatus.TUPLES_OK else "")
            for c in range(res.nfields):
                out += "\t%s:%d:%d:%d:%d" % (esc(res.fname(c).decode()), res.ftype(c), res.fmod(c), res.fsize(c), res.fformat(c))
            for i in range(res.ntuples):
                out += "\t|" + "".join("\t" + ("\\N" if (v := res.get_value(i, c)) is None else esc(v.decode()) if res.fformat(c) == 0 or res.ftype(c) in (25, 1042, 1043) else v.hex()) for c in range(res.nfields))
            return out
        fields = [(res.error_field(f) or b"").decode() for f in FIELDS]
        return "\t".join(["err"] + [esc(x) for x in fields[1:]] + [(res.error_field(F.STATEMENT_POSITION) or b"0").decode(), fields[0]])


def main():
    seed, count = int(sys.argv[1]), int(sys.argv[2])
    stock, ours = Side(sys.argv[3]), Side(sys.argv[4])
    r = random.Random(seed)
    scripts = CHOSEN + sql_diff.CHOSEN + sql_diff.RETURNING + [script_of(r) for _ in range(count)]
    asked, wrong, reasons, kinds = 0, 0, Counter(), Counter()
    for script in scripts:
        stock.reset()
        ours.reset()
        said = ""
        for i, text in enumerate(script):
            asked += 1
            how = None if "; " in text or r.random() < 0.5 else r.random() < 0.5
            a, b = stock.ask(text, how), ours.ask(text, how)
            said += "\n".join(a) + "\n"
            sent = "\n".join(script[: i + 1])
            if a == b:
                kinds.update(x.split("\t")[0] for x in a)
                kinds["several in one message"] += len(a) > 2
                continue
            kinds["alike but not equal"] += 1
            statements = text.split("; ")
            why = Counter()
            if len(a) == len(b):
                for k, (x, y) in enumerate(zip(a, b)):
                    # A transaction has failed when one of its statements has.
                    if k and x.startswith("status ") and y.startswith("status ") and why and "" not in why:
                        continue
                    s = statements[min(k, len(statements) - 1)]
                    # In binary, 1.50 and 1.5 can't be told to be equal here, so which came first is left to the text runs.
                    if not alike(s, x, y) and not (how and rows_sorted(x) == rows_sorted(y)):
                        why[allowed(s, x, y, said, sent) or ""] += 1
            else:
                last, first = [z for z in b if z.startswith("err")], [z for z in a if z.startswith("err")]
                why[allowed(text, "", last[-1], said, sent) or "" if last else allowed(text, first[-1], b[0], said, sent) or "" if first else ""] += 1
            if not why:
                continue
            if "" not in why:
                reasons.update(why)
                break
            wrong += 1
            if wrong <= 20:
                print("\n".join(s[:500] for s in script[: i + 1][-4:]), "\n  stock:", "\n         ".join(x[:500] for x in a), "\n  ours: ", "\n         ".join(x[:500] for x in b), "\n")
            break
    print("%d messages in %d scripts, %d scripts differ" % (asked, len(scripts), wrong), dict(reasons), "equal:", dict(kinds))
    sys.exit(1 if wrong else 0)


main()
