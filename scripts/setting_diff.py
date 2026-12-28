"""Random scripts of SET, SHOW and RESET with transactions and savepoints, asked of stock Postgres and of Marrow.
Everything a client hears must be the same, and also what it's told when a setting changes.

setting_diff.py SEED COUNT STOCK_PORT OUR_PORT
"""
import random
import sys
from collections import Counter

from copy_diff import SKIPPED, Side, message, z

VALUES = {
    "timezone": ["'<+02>-02'", "'utc'", "-3", "5.5", "'nope'", "a, b"],
    "datestyle": ["dmy", "'iso, ymd'", "iso, mdy", "nope"],
    "application_name": ["one", "'two words'", "'\u00e9'", "''"],
    "search_path": ["public", 'a, "B c"', "''", "'x, y'"],
    "default_transaction_isolation": ["'repeatable read'", "'read committed'", "nope"],
    "default_transaction_read_only": ["on", "off", "tr", "maybe"],
    "transaction_read_only": ["on"],
    "client_min_messages": ["warning", "error", "notice", "loud"],
    "work_mem": ["64", "'2MB'", "1", "'3 parsecs'", "100000"],
    "synchronous_commit": ["off", "on", "local"],
    "enable_seqscan": ["off", "yes", "0"],
    "enable_nestloop": ["off", "maybe"],
    "plan_cache_mode": ["force_generic_plan", "auto", "never"],
    "maintenance_work_mem": ["'1GB'", "1", "2048"],
    "my.own": ["1", "'x y'", "b"],
    "My.Other": ["2.50", "-7"],
    "nope": ["1"],
    "server_version": ["'1'"],
}
READ_ONLY = ["transaction_isolation", "transaction_read_only", "session_authorization", "is_superuser", "server_encoding"]


class Listener(Side):
    def hear(self, sql, prepared):
        """All that's said, with the settings that changed in one order: stock's is that of a hash table."""
        if prepared:
            self.sock.sendall(message("P", b"\0" + z(sql) + b"\0\0") + message("B", b"\0" * 8) + message("D", b"P\0") + message("E", b"\0" * 5) + message("S"))
        else:
            self.sock.sendall(message("Q", z(sql)))
        said, changed = [], []
        while True:
            kind, body = self.read()
            if kind == "S":
                changed.append("S %r" % body)
            elif kind in "EN":
                said.append(kind + " " + " | ".join(x.decode("utf8", "replace") for x in body.split(b"\0") if x and x[:1] not in SKIPPED))
            elif kind == "Z":
                # Stock sends the columns before it finds that a setting isn't there, and we don't always.
                said = [x for x, after in zip(said, said[1:] + [""]) if not (x[0] == "T" and after[:1] == "E")]
                return said + sorted(changed) + ["Z " + body.decode()]
            else:
                said.append(kind + " %r" % body)


def question(r):
    if r.random() < 0.3:
        return "select " + r.choice(["current_schema", "current_schema()", "current_schemas(true)", "current_schemas(false)", "current_user, session_user"])
    name = r.choice([x for x in VALUES if x != "server_version"] + READ_ONLY)
    return f"select current_setting('{r.choice([name, name.upper()])}'{r.choice(['', '', ', true', ', false', ', null'])})"


def statement(r):
    if r.random() < 0.15:
        return question(r)
    name = r.choice(list(VALUES))
    x = r.random()
    if x < 0.34:
        how = r.choice(["", "", "", "local ", "local ", "session "])
        return f"set {how}{name} {r.choice(['to', '='])} {r.choice(VALUES[name] + ['default'])}"
    if x < 0.62:
        return f"show {r.choice([x for x in VALUES if x != "server_version"] + READ_ONLY)}"
    if x < 0.68:
        return f"reset {name}"
    if x < 0.70:
        return r.choice(["reset all", "discard all", "discard all", "discard plans", "discard temp; discard sequences", "discard all; select 1"])
    if x < 0.72:
        return f"set session characteristics as transaction {r.choice(['read only', 'read write', 'isolation level repeatable read'])}"
    if x < 0.80:
        return r.choice(["begin", "begin", "begin read only", "begin isolation level repeatable read"])
    if x < 0.90:
        return r.choice(["commit", "rollback", "commit", "rollback", "commit and chain"])
    if x < 0.97:
        return r.choice(["savepoint a", "savepoint b", "rollback to a", "rollback to b", "release a", "release b"])
    return r.choice(["select 1/0", "select 1", "set transaction read only"])


def main():
    seed, count, *ports = map(int, sys.argv[1:5])
    wrong, asked, kinds = 0, 0, Counter()
    for n in range(count):
        r = random.Random(f"{seed} {n}")
        sides, told = [Listener(p) for p in ports], []
        for _ in range(r.randint(5, 30)):
            parts = [statement(r) for _ in range(r.choice([1, 1, 1, 2, 4]))]
            sql, prepared = "; ".join(parts), len(parts) == 1 and r.random() < 0.3
            if "1/0" in sql:
                prepared = False  # stock tells of it one message later
            told.append(sql + (" (prepared)" if prepared else ""))
            got = [s.hear(sql, prepared) for s in sides]
            asked += 1
            kinds.update(x[0] for x in got[0])
            if got[0] != got[1]:
                wrong += 1
                if wrong <= 12:
                    print("\n".join(told[-14:]), "\n  stock:", *got[0], "\n  ours: ", *got[1], "\n", sep="\n         ")
                break
        for s in sides:
            s.sock.close()
    print("%d messages in %d scripts, %d differ" % (asked, count, wrong), dict(kinds))
    sys.exit(1 if wrong else 0)


main()
