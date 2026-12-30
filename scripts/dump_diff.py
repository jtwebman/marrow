"""Makes random databases with Marrow, dumps them, and loads each dump into a new Marrow database and into stock Postgres.
Then all three must have the same tables, rules and rows. Run it through scripts/dump-diff.sh.

dump_diff.py SEED COUNT MARROW
"""
import collections
import json
import os
import random
import re
import subprocess
import sys

import psycopg

NAMES = ["a", "b", "Id", "select", "a b", 'q"q', "ünï", "x'y", "back\\slash", "value", "1st", "user"]
TEXTS = ["", "x", "it's", "back\\slash", "tab\there", "line\nbreak", "\\.", "\\N", "é漢😀", "a\r", '"q"', "-- no", "$$", "\x01", ", "]
ZONES = ["UTC", "America/New_York", "Asia/Kolkata", "-03", "Europe/Paris", "+05:45"]
COLLATIONS = ["C", "POSIX", "unicode", "pg_c_utf8", "de-x-icu", "sv-SE-x-icu", "default"]
ORDERS = ["ISO, MDY", "ISO, DMY", "ISO, YMD"]
CHECKS = {
    "int": ["%s > -100", "%s is null or %s <> 7", "%s between -1000 and 1000", "%s in (1, 2, null) or true"],
    "text": ["%s <> 'it''s'", "length(%s) < 50", "%s like '%%' -- all\n", "%s is distinct from E'\\\\'"],
    "timestamptz": ["%s > '02/01/1999 01:30'", "%s is null or %s < 'infinity'"],
    "date": ["%s >= '03/02/1950'"],
    "int[]": ["%s in ('{1,null,-3}', '{}') or true", "%s not in ('{77}', array[78, 79], '{{1},{2}}')", "%s in ('{1}', null) or %s is not null"], "text[]": ["%s not in ('{\"it''s, one\",\"a\\\\\\\\b\"}', array['-- no', null]) or true"],
    "varchar(3)[]": ["%s in ('{ab,\"c d\"}', '{x}')"], "timestamptz[]": ["%s not in ('{02/01/1999 01:30}', array['03/02/2026'::timestamptz])"],
}

# Types that a column may well get instead of its own.
ALIKE = {"int": ["int8", "numeric", "int2", "text", "float8"], "int[]": ["int8[]", "text[]"], "varchar(3)[]": ["text[]"], "int8": ["int", "numeric", "text"], "int2": ["int", "int8"], "text": ["varchar(9)", "text"], "varchar(9)": ["text"], "numeric(6,2)": ["numeric", "float8", "int"],
         "numeric": ["numeric(6,2)", "text", "float8"], "timestamp": ["timestamptz", "date", "timestamp(1)"], "timestamp(1)": ["timestamp"], "timestamptz": ["timestamp", "date", "text"], "date": ["timestamp", "timestamptz", "text"]}


def literal(s):
    return ("E'" if "\\" in s else "'") + s.replace("\\", "\\\\").replace("'", "''") + "'"


def quoted(name):
    return '"' + name.replace('"', '""') + '"'


def document(r):
    text = lambda: r.choice(TEXTS).replace("\x01", "")
    value = r.choice([None, True, 1, 1.5, text(), [text(), 1, None], {}, [], {text(): text(), "b": [1, {"c": text()}], "a": 2}])
    s = json.dumps(value, ensure_ascii=r.random() < 0.5, indent=r.choice([None, None, 2]))
    return literal(r.choice([s, s, "1.500", '{"b" : 1.0,  "a":[ ]}']))


def moment(r):
    return "%04d-%02d-%02d %02d:%02d:%02d.%06d" % (r.randint(1950, 2090), r.randint(1, 12), r.randint(1, 28), r.randint(0, 23), r.randint(0, 59), r.randint(0, 59), r.choice([0, 500000, 123456]))


def number(r):
    return r.choice(["0", "1", "-1", "7", "0.5", "-12.34", "1e3", str(r.randint(-999, 999))])


VALUES = {
    "int": lambda r: str(r.randint(-900, 900)), "int8": lambda r: str(r.randint(-2**63 + 1, 2**63 - 1)), "int2": lambda r: str(r.randint(-32000, 32000)),
    "text": lambda r: literal(r.choice(TEXTS)), "varchar(9)": lambda r: literal(r.choice(TEXTS)[:9]), "char(4)": lambda r: literal(r.choice(["", "ab", "é", "a\\"])),
    "numeric": lambda r: r.choice([number(r), "'nan'", "'infinity'", "1.10", "123456789012345678901234567890.5"]), "numeric(6,2)": number,
    "float8": lambda r: r.choice([number(r), "'nan'", "'-infinity'", "1e-300", "0.1"]), "float4": lambda r: r.choice([number(r), "3.4e38", "0.1"]), "bool": lambda r: r.choice(["true", "false"]),
    "timestamptz": lambda r: r.choice(["'%s'" % moment(r), "'%s+03'" % moment(r), "'infinity'"]), "timestamp": lambda r: "'%s'" % moment(r), "timestamp(1)": lambda r: "'%s'" % moment(r),
    "date": lambda r: r.choice(["'%s'" % moment(r)[:10], "'0044-03-15 BC'"]), "time": lambda r: "'%s'" % moment(r)[11:], "interval": lambda r: "'%d mons %d days %d.5 s'" % (r.randint(-30, 30), r.randint(-40, 40), r.randint(-99999, 99999)),
    "interval day to second(2)": lambda r: "'%d days 1.236 s'" % r.randint(-9, 9), "uuid": lambda r: "'%032x'" % r.getrandbits(128), "bytea": lambda r: "'\\x%s'" % bytes(r.getrandbits(8) for _ in range(r.randint(0, 6))).hex(),
    "int[]": lambda r: r.choice(["'{}'", "'{1,null,-3}'", "'{{1,2},{3,4}}'", "'[0:1]={5,6}'"]), "int8[]": lambda r: "'{9000000000,null}'", "text[]": lambda r: "array[%s]" % ", ".join(literal(r.choice(TEXTS)) for _ in range(r.randint(1, 3))),
    "varchar(3)[]": lambda r: "'{ab,\"c d\"}'", "timestamptz[]": lambda r: "array['%s'::timestamptz]" % moment(r), '"char"': lambda r: "'x'", "name": lambda r: "'some name'",
    "json": document, "jsonb": document, "jsonb[]": lambda r: "array[%s::jsonb, null]" % document(r),
}
DEFAULTS = {
    "timestamptz": ["now()", "current_timestamp", "'02/01/2026 12:00'", "'03/02/2026'::date", "now() + interval '1 day'", "clock_timestamp()", "statement_timestamp()", "'2026-07-01 12:00+02'"], "timestamp": ["localtimestamp", "'02/01/2026 12:00'"],
    "date": ["current_date", "'02/01/2026'", "'2026-02-01'"], "text": ["'a' || 'b'", "upper('x')", "'-- x'", "null", "current_user"], "int": ["1 + 2", "(3)", "random(1, 9)", "random(min => 1, max => 9)", "'7'", "-5", "case when true then 4 end -- four\n"],
    "timestamptz[]": ["array['02/01/2026 12:00'::timestamptz]"], "uuid": ["gen_random_uuid()", "uuidv7()", "uuidv7('1 day')", "uuidv7(shift => '-1 day')", "'01890a5d-ac96-774b-bcce-b302099a8057'"], "float8": ["random()", "random_normal()", "random_normal(5, stddev => 2)"],
}


# Expressions for indexes.
FORMS = {
    "int": ["(%s + 1)", "abs(%s)", "((%s))"], "text": ["lower(%s)", "(%s || E'\\\\''')", "length(%s)"], "timestamptz": ["(%s > '02/01/1999 01:30')"], "date": ["(%s - '03/02/1950'::date)"], "int[]": ["(%s in ('{}', '{1,null,-3}'))"],
    "json": ["(%s->>'a')", "(%s #>> '{a,b}')"], "jsonb": ["(%s->>'a')", "((%s->'b')::text)", "(%s ? 'it''s')"],
}


def index(r, table, columns):
    keys = []
    for c, of in r.sample(columns, min(len(columns), r.choice([1, 1, 2, 3]))):
        c, is_text = quoted(c), of.startswith(("text", "varchar", "char(")) and not of.endswith("]")
        key = r.choice(["%s", "%s", "(%s is null)"] + FORMS.get(of, [])).replace("%s", c)
        if is_text and not key.startswith("length") and not key.endswith("is null)"):
            key += r.choice(["", "", " collate " + quoted(r.choice(COLLATIONS))]) + (r.choice(["", "", " text_pattern_ops", " text_ops"]) if of == "text" else "")
        keys.append(key + r.choice(["", "", " desc", " nulls first", " desc nulls last", " asc nulls last"]))
    c, of = r.choice(columns)
    out = "create %sindex %son %s (%s)" % (r.choice(["", "", "", "unique "]), r.choice(["", "", quoted(r.choice(NAMES) + "?") + " "]), table, ", ".join(keys))
    out += r.choice(["", "", "", " include (%s)" % quoted(c)]) + r.choice(["", "", "", " nulls not distinct"]) + r.choice(["", "", "", " with (fillfactor=80)"])
    return out + r.choice(["", "", " where " + r.choice(CHECKS.get(of, ["%s is not null"])).replace("%%", "%").replace("%s", quoted(c))])


ENUM_LABELS = ["", "x", "it's", "back\\slash", "NULL", "é漢😀", '"q"', "-- no", ", ", "{}"]
WHOLE = ["int", "int8", "int2"]
WORKED_OUT = {"int": ["%s + 1", "coalesce(%s, 0) %% 7"], "text": ["upper(%s)", "%s || '-- x'"], "int8": ["%s / 2"], "date": ["%s + 1"], "bool": ["not %s", "array[%s] in ('{true}', '{null}')"], "numeric": ["%s"]}


def own_types(r, schemas):
    """Statements that make a few enums. Tables can have them from then on, and arrays of them."""
    for kinds in (VALUES, DEFAULTS, CHECKS, FORMS, WORKED_OUT):
        for of in [x for x in kinds if '"Mood ' in x]:
            del kinds[of]
    out = []
    for i in range(r.choice([0, 0, 1, 2])):
        name = quoted(r.choice(schemas)) + "." + quoted("Mood %d" % i)
        labels = r.sample(ENUM_LABELS, r.randint(2, len(ENUM_LABELS)))
        out.append("create type %s as enum (%s)" % (name, ", ".join(map(literal, labels))))
        if r.random() < 0.3:
            out.append("comment on type %s is %s" % (name, literal(r.choice(TEXTS[1:]))))
        value = lambda r, labels=labels: literal(r.choice(labels))
        one, two = literal(labels[0]), literal(labels[1])
        many = lambda r, labels=labels, name=name: r.choice(["array[%s, null]::%s[]" % (literal(r.choice(labels)), name), "array[]::%s[]" % name])
        VALUES.update({name: value, name + "[]": many})
        DEFAULTS.update({name: ["%s::%s" % (one, name), "(enum_range(null::%s))[2]" % name, "enum_last(null::%s)" % name], name + "[]": ["enum_range(null::%s)" % name, "array[%s::%s]" % (two, name)]})
        CHECKS.update({name: ["%s <> " + one + " or true", "%s in (" + one + ", " + two + ") or %s::" + name.replace("%", "%%") + " > " + two + " or true", "%s::text <> 'x'"], name + "[]": ["%s <> array[" + one + "]::" + name + "[]", "%s not in (array[" + one + "]::" + name + "[], array[" + two + ", null]::" + name + "[]) or true"]})
        FORMS[name] = ["(%s = " + one + "::" + name + ")", "(%s > " + two + ")"]
        WORKED_OUT[name] = ["coalesce(%s, " + two + ")", "case when %s = " + one + " then " + two + "::" + name + " end"]
    return out


RULES = {
    "int": ["VALUE <> 77", "VALUE > -1000 or VALUE is null", "VALUE::text <> 'x''y'"], "text": ["VALUE <> 'no'", "length(VALUE) < 5000", "VALUE is distinct from E'a\\nb'"], "date": ["VALUE > '02/01/1066'", "VALUE <> '2026-05-06'::date"],
    "timestamptz": ["VALUE <> '02/01/1999 01:30'", "VALUE > '1066-02-01 12:00+02'"], "numeric": ["VALUE <> 0.5"], "int[]": ["cardinality(VALUE) < 9", "VALUE[1] is distinct from 78"],
}


def domains(r, schemas, made):
    """Statements that make a few domains, which can be over each other, or over one of the enums that were `made`."""
    for kinds in (VALUES, DEFAULTS, CHECKS, FORMS, WORKED_OUT):
        for of in [x for x in kinds if '"Dom ' in x]:
            del kinds[of]
    out = []
    for i in range(r.choice([0, 0, 1, 2, 4])):
        name = quoted(r.choice(schemas)) + "." + quoted("Dom %d" % i)
        under = r.choice([x for x in list(RULES) + [m for m in VALUES if '"Mood ' in m and "[]" not in m] * 2])
        said = "create domain %s as %s" % (name, under)
        if under == "text" and r.random() < 0.5:
            said += " collate " + quoted(r.choice(COLLATIONS))
        if r.random() < 0.4:
            said += " default " + r.choice(DEFAULTS.get(under, []) + [VALUES[under](r)])
        rules = RULES.get(under) or ["VALUE is null or VALUE = VALUE::text::" + under]
        for j in range(r.choice([0, 1, 1, 2])):
            said += r.choice([" ", " constraint %s " % quoted("rule %d of it" % j)]) + "check (%s)" % r.choice(rules)
        out.append(said + r.choice(["", "", "", " not null", " constraint \"it's there\" not null"]))
        if r.random() < 0.3:
            out.append("comment on domain %s is %s" % (name, literal(r.choice(TEXTS[1:]))))
        value = VALUES[under]
        many = lambda r, value=value, name=name: r.choice(["array[%s]::%s[]" % (value(r), name), "array[]::%s[]" % name])
        RULES[name] = rules
        VALUES.update({name: value, name + "[]": many})
        DEFAULTS.update({name: ["%s::%s" % (value(r), name), "null"], name + "[]": ["array[%s::%s]" % (value(r), name)]})
        CHECKS.update({name: ["%s is distinct from " + name.replace("%", "%%") + "'x' or true" if under == "text" else "(%s)::text <> 'x'"], name + "[]": ["cardinality(%s) < 90", "%s in (null, array[]::" + name.replace("%", "%%") + "[]) or true"]})
        FORMS[name] = ["(%s is null)"]
        WORKED_OUT[name] = ["%s"]
    for of in [x for x in RULES if '"Dom ' in x]:
        del RULES[of]
    return out


def altered_domains(r, schemas, made, sequences):
    """Rules, defaults and other names, in between the changes to the tables that have the domains."""
    out = []
    for statement in made:
        got = re.match(r"create domain (.*?\"Dom \d\") as (int|text|date|timestamptz|numeric|int\[\])\b", statement, re.S)
        if not got:
            continue
        name, of = got[1], got[2]
        for i in range(r.choice([0, 0, 1, 3])):
            kind = r.random()
            rule = "check (%s)" % r.choice(RULES[of])
            if kind < 0.35:
                out.append("alter domain %s add constraint %s %s%s" % (name, quoted("later %d" % i), rule, r.choice(["", " not valid", " not valid"])))
                if r.random() < 0.3:
                    out.append("comment on constraint %s on domain %s is 'it''s a rule'" % (quoted("later %d" % i), name))
            elif kind < 0.5:
                out.append("alter domain %s validate constraint %s" % (name, quoted("later %d" % (i - 1))))
            elif kind < 0.7:
                number = ["nextval(%s)" % literal(r.choice(sequences)[0])] * 2 if of == "int" and sequences else []
                out.append("alter domain %s set default %s" % (name, r.choice(DEFAULTS.get(of, []) + number + [VALUES[of](r)])))
            elif kind < 0.8:
                out.append("alter domain %s %s" % (name, r.choice(["set not null", "drop not null", "drop default"])))
            elif kind < 0.9:
                out.append("alter domain %s rename to %s" % (name, quoted("Dom %s %d" % (len(out), i))))
                name = name.rsplit(".", 1)[0] + "." + quoted("Dom %s %d" % (len(out) - 1, i))
            else:
                to = r.choice(schemas)
                out.append("alter domain %s set schema %s" % (name, quoted(to)))
                name = quoted(to) + "." + name.split('.', 1)[1]
    return out


def altered_types(r, schemas, made):
    """More labels, and other names for labels and types, in between the changes to the tables that have them."""
    out = []
    for statement in made:
        got = re.fullmatch(r"create type (.*) as enum \((.*)\)", statement, re.S)
        if not got:
            continue
        full, labels = got[1], [x for x in ENUM_LABELS if literal(x) in statement]
        for i in range(r.choice([0, 0, 1, 3])):
            kind = r.random()
            if kind < 0.45:
                old = labels.pop(r.randrange(len(labels))) if len(labels) > 1 and r.random() < 0.7 else labels[0]
                labels = [x for x in labels if x != old] + ["was %s %d" % (old, i)]
                out.append("alter type %s rename value %s to %s" % (full, literal(old), literal(labels[-1])))
            elif kind < 0.75:
                near = r.choice(labels)
                labels.append(r.choice(["new %d", "it's %d", "n\\%d"]) % i)
                out.append("alter type %s add value %s%s" % (full, literal(labels[-1]), r.choice(["", " before " + literal(near), " after " + literal(near)])))
            elif kind < 0.9:
                out.append("alter type %s rename to %s" % (full, quoted("Mood %s %d" % (len(out), i))))
                full = full.rsplit(".", 1)[0] + "." + quoted("Mood %s %d" % (len(out) - 1, i))
            else:
                to = r.choice(schemas)
                out.append("alter type %s set schema %s" % (full, quoted(to)))
                full = quoted(to) + "." + full.split('.', 1)[1]
    return out


def sequence_options(r):
    start = r.randint(1, 9)
    return " ".join(x for x in ["increment %d" % r.choice([1, 2, 7, -1, -3]) if r.random() < 0.4 else "", "minvalue -50" if r.random() < 0.3 else "minvalue 1", "maxvalue 90" if r.random() < 0.3 else "",
                                "start %d" % start if r.random() < 0.6 else "start 1", "cache %d" % r.randint(2, 9) if r.random() < 0.2 else "", "cycle" if r.random() < 0.3 else ""] if x)


def sequences(r, schemas):
    out = []
    for schema, name in sorted({(r.choice(schemas), r.choice(NAMES) + " seq") for _ in range(r.choice([0, 0, 1, 2]))}):
        full = quoted(schema) + "." + quoted(name)
        out.append((full, "create sequence %s%s %s" % (full, r.choice(["", " as int", " as smallint"]), sequence_options(r))))
    return out


def use(r, full):
    """What moves a sequence on, or leaves it as it is."""
    text = literal(full)
    return r.choice([[], ["select nextval(%s)" % text] * r.randint(1, 4), ["select setval(%s, %d)" % (text, r.randint(1, 60))], ["select setval(%s, %d, false)" % (text, r.randint(1, 60))],
                     ["alter sequence %s restart with %d" % (full, r.randint(1, 60))], ["alter sequence %s increment 4" % full, "select nextval(%s)" % text]])


ACTIONS = ["", "", " on delete cascade", " on update set null", " on delete set default on update cascade", " on delete restrict", " on delete no action on update restrict"]


def alterations(r, tables, keyed):
    """Changes to tables that are there, some in a session that reads times in another way. `tables` has the columns of each, `keyed` those with a primary key."""
    out = []
    for i in range(r.choice([0, 0, 2, 4, 8])):
        full, columns = r.choice(tables)
        if r.random() < 0.3:
            out += ["set timezone = '%s'" % r.choice(ZONES), "set datestyle = '%s'" % r.choice(ORDERS)]
        if not columns:
            continue
        c, of = r.choice(columns)
        name, kind = quoted(c), r.random()
        doubt = r.choice(["", " not valid"])
        if r.random() < 0.25:
            to = r.choice(ALIKE.get(of, ["text"]) if r.random() < 0.6 else list(VALUES))
            how = r.choice(["", "", " using %s::%s" % (name, to), " using %s::text::%s" % (name, to), " using %s" % VALUES[to](r), " using null"])
            sort = " collate %s" % quoted(r.choice(COLLATIONS)) if to in ("text", "varchar(9)") and r.random() < 0.4 else ""
            out.append("alter table %s %salter %s type %s%s%s" % (full, r.choice(["", "", "alter %s drop default, " % name]), name, to, sort, how))
            columns[columns.index((c, of))] = (c, to)
        elif r.random() < 0.1 and of in ("int", "text", "date", "timestamptz", "timestamp"):
            # What a constant means depends on the session, and the column isn't one.
            made = quoted("worked %d" % i)
            ways = {"int": ["%s + 1", "nullif(%s, 7)"], "text": ["%s || '02/01/2026'", "upper(%s)"]}.get(of, ["coalesce(%s, '02/01/2026')", "greatest(%s, '03/02/1950')", "%s"])
            out.append("alter table %s add column %s %s generated always as (%s) stored%s" % (full, made, of, r.choice(ways).replace("%s", name), r.choice(["", "", " not null"])))
            out += r.choice([[], ["set timezone = '%s'" % r.choice(ZONES), "set datestyle = '%s'" % r.choice(ORDERS)]])
            out.append("alter table %s alter %s set expression as (%s)" % (full, made, r.choice(ways).replace("%s", name)))
        elif kind < 0.35:
            other, theirs = r.choice(tables)
            fit = [x for x, t in theirs if t == of]
            if fit and of != "json":
                to = r.choice(fit)
                out.append("create unique index on %s (%s)" % (other, quoted(to)))
                more = r.choice(ACTIONS) + r.choice(["", "", " match full"]) + r.choice(["", "", " deferrable", " deferrable initially deferred"])
                out.append("alter table %s add %sforeign key (%s) references %s (%s)%s%s" % (full, r.choice(["", "constraint %s " % quoted("f %d" % i)]), name, other, quoted(to), more, doubt))
        elif kind < 0.5:
            out.append("alter table %s alter %s set default %s" % (full, name, r.choice(DEFAULTS.get(of, []) + [VALUES[of](r)])))
        elif kind < 0.65 and of in CHECKS:
            out.append("alter table %s add constraint %s check (%s)%s" % (full, quoted("c %d" % i), r.choice(CHECKS[of]).replace("%%", "%").replace("%s", name), doubt))
        elif kind < 0.75:
            out.append("alter table %s %s" % (full, r.choice(["alter %s set not null" % name, "add constraint %s not null %s not valid" % (quoted("n %d" % i), name)])))
        elif kind < 0.79:
            # Its name goes by the table's, or it's `k`.
            own = quoted(full.rsplit(".", 1)[1].strip('"').replace('""', '"') + "_pkey")
            gone = ", ".join("drop constraint if exists %s" % x for x in [own, "k"])
            also = ", add %sprimary key (%s)" % (r.choice(["", "constraint k "]), name) if r.random() < 0.7 else ""
            keyed.add(full)
            out.append("alter table %s %s%s" % (full, gone, also))
        elif kind < 0.83:
            out.append("alter table %s drop column %s" % (full, name))
        elif kind < 0.87:
            new = r.choice([t for t in DEFAULTS if t in VALUES])
            # Stock and Marrow each fill it themselves, so it has to be the same whenever that is.
            fixed = [x for x in DEFAULTS[new] if not re.search(r"now|random|uuid|timestamp", x)] + [VALUES[new](r)]
            how = r.choice(["default %s", "default (case when random() < 2 then %s end)", "generated always as (%s) stored"]) % r.choice(fixed)
            out.append("alter table %s add column %s %s %s" % (full, quoted("filled %d" % i), new, how))
            # Rows get their numbers by key, but in stock by their place on disk.
            if full not in keyed:
                out.append("alter table %s add column %s %s" % (full, quoted("number %d" % i), r.choice(["serial", "int generated always as identity", "bigint generated by default as identity (start 10 increment 5)"])))
        elif kind < 0.92:
            out.append("alter table %s add column %s %s" % (full, quoted("new %d" % i), r.choice(["int", "text collate \"C\"", "timestamptz check (%s > '02/01/1999 01:30')" % quoted("new %d" % i), "int unique"])))
        else:
            text = literal(r.choice(TEXTS + ["a note"]))
            out.append("comment on %s is %s" % (r.choice(["table " + full, "column %s.%s" % (full, name)]), text))
    return out


def views(r, schemas, tables, types):
    """Views of the tables, and of each other. What they read changes afterwards."""
    out, known = [], [(t, [c for c, _ in columns]) for t, columns in tables if columns]
    for i in range(r.choice([0, 1, 2, 4]) if known else 0):
        full, columns = r.choice(known[-3:] + known)
        some = r.sample(columns, r.randint(1, len(columns)))
        alias = r.choice(["", " x", " as \"X y\""])
        named = alias.replace(" as ", "").strip() or full.split(".", 1)[1]
        k = r.random()
        if k < 0.25:
            text, names = "select * from %s%s" % (full, alias), columns
        elif k < 0.45:
            text, names = "select %s from %s%s where %s.%s is not null -- not all\n" % (", ".join("%s.%s" % (named, quoted(c)) for c in some), full, alias, named, quoted(columns[0])), some
        elif k < 0.6:
            text, names = "select %s from %s" % (", ".join("%s.%s" % (full, quoted(c)) for c in some), full), some
        elif k < 0.7:
            new = ["c%d" % j for j in range(r.randint(1, len(columns)))]
            text, names = "select * from %s as x (%s)" % (full, ", ".join(new)), new + columns[len(new):]
        elif k < 0.85:
            other, theirs = r.choice(known)
            both = [c for c in columns if c in theirs]
            text = "select %s from %s a natural join %s b" % (", ".join(map(quoted, both)), full, other) if both and r.random() < 0.5 else "select x.*, (select count(*) from %s) as \"how Many\" from %s x" % (other, full)
            names = both if "natural" in text else columns + ["how Many"]
        else:
            values = ["'01/02/2026'::date", "'2026-03-04 05:06'::timestamptz", "timestamp '05/06/2026'", "'{1 day,02:00}'::interval[]"]
            text, names = "select %s as d, * from %s" % (r.choice(values), full), ["d"] + columns
        if len(set(names)) != len(names):
            names = ["n%d" % j for j in range(len(names))]
            head = " (%s)" % ", ".join(names)
        else:
            head = ""
            if r.random() < 0.2:
                names = [r.choice("pqrs") + str(j) for j in range(len(names))]
                head = " (%s)" % ", ".join(names)
        name = quoted(r.choice(schemas)) + "." + quoted("view %d" % i if r.random() < 0.3 else "view%d" % i)
        out.append("create view %s%s%s as %s" % (name, head, r.choice(["", "", " with (security_barrier)"]), text))
        known.append((name, names))
        if r.random() < 0.3:
            out.append("comment on view %s is %s" % (name, literal(r.choice(NAMES))))
    later = []
    for full, columns in known:
        if full not in [t for t, _ in tables] and r.random() < 0.3:
            later.append("alter view %s rename column %s to %s" % (full, quoted(r.choice(columns)), quoted("new " + str(r.randint(1, 9)))))
    return out, later


def database(r):
    out = ["set timezone = '%s'" % r.choice(ZONES), "set datestyle = '%s'" % r.choice(ORDERS)]
    schemas = ["public"] + r.sample(["s", "Other one", "ünï"], r.choice([0, 0, 1, 2]))
    types = own_types(r, schemas)
    types += domains(r, schemas, types)
    out += ["create schema " + quoted(s) for s in schemas[1:]] + types
    made = sequences(r, schemas)
    out += [s for _, s in made]
    tables = {(r.choice(schemas), r.choice(NAMES + ["t"])) for _ in range(r.choice([1, 2, 3]))}
    known, keyed = [], set()
    for schema, name in sorted(tables):
        full = quoted(schema) + "." + quoted(name)
        columns = [(c, r.choice(sorted(VALUES))) for c in r.sample(NAMES, r.choice([0, 1, 2, 3, 5, 8]))]
        items, given = [], []
        plain = set()
        for c, of in columns:
            item = quoted(c) + " " + of
            special = r.random()
            if of in WHOLE and special < 0.4:
                kind = r.choice(["serial", "identity", "always", "nextval"])
                if kind == "serial":
                    item = quoted(c) + " " + {"int": "serial", "int8": "bigserial", "int2": "smallserial"}[of]
                elif kind == "nextval":
                    item += " default nextval(%s)" % literal(r.choice(made)[0]) if made else ""
                else:
                    item += " generated %s as identity (%s)" % ("always" if kind == "always" else "by default", sequence_options(r))
                items.append(item)
                given.append("own")
                continue
            sources = [x for x, t in columns if t == of and x in plain]
            if of in WORKED_OUT and special < 0.5 and sources:
                items.append("%s generated always as (%s) stored" % (item, r.choice(WORKED_OUT[of]).replace("%%", "%").replace("%s", quoted(r.choice(sources)))))
                given.append("own")
                continue
            plain.add(c)
            given.append(of)
            if of.startswith(("text", "varchar", "char(")) and r.random() < 0.3:
                item += " collate " + quoted(r.choice(COLLATIONS))
            if r.random() < 0.3:
                item += " default " + r.choice(DEFAULTS.get(of, []) + [VALUES[of](r)])
            if r.random() < 0.2 and of != "json":
                item += r.choice([" not null", " constraint %s not null" % quoted(r.choice(NAMES)), " unique"])
            if of in CHECKS and r.random() < 0.4:
                item += r.choice(["", " constraint " + quoted(r.choice(NAMES) + "!")]) + " check (" + r.choice(CHECKS[of]).replace("%%", "%").replace("%s", quoted(c)) + ")"
            items.append(item)
        fit = [c for c, of in columns if of != "json"]
        if fit and r.random() < 0.5:
            key = r.sample(fit, r.randint(1, min(3, len(fit))))
            keyed.add(full)
            items.append(r.choice(["", "constraint k "]) + "primary key (%s)" % ", ".join(map(quoted, key)) + r.choice(["", " with (fillfactor=80)"]))
        if fit and r.random() < 0.3:
            items.append("unique %s(%s)" % (r.choice(["", "nulls not distinct "]), ", ".join(map(quoted, r.sample(fit, 1)))))
        out.append("create table %s (%s)%s" % (full, ", ".join(items), r.choice(["", "", " with (fillfactor=60)"])))
        for _ in range(r.choice([0, 0, 1, 2, 3]) if columns else 0):
            out.append(index(r, full, columns))
        for _ in range(r.choice([0, 1, 5, 20]) if columns else 0):
            out.append("insert into %s values (%s)" % (full, ", ".join("default" if of == "own" else "null" if r.random() < 0.15 else VALUES[of](r) for of in given)))
        for (c, _), of in zip(columns, given):
            if of == "own" and r.random() < 0.3:
                out.append("select setval(pg_get_serial_sequence(%s, %s), %d)" % (literal(full), literal(c), r.randint(1, 60)))
        known.append((full, columns))
    out += altered_domains(r, schemas, types, made)
    made_views, later = views(r, schemas, known, types)
    out += made_views
    out += alterations(r, known, keyed) if known else []
    out += later
    out += altered_types(r, schemas, types)
    for full, _ in made:
        out += use(r, full)
        if tables and r.random() < 0.3:
            schema, name = r.choice(sorted(tables))
            out.append("alter sequence %s owned by %s.%s.%s" % (full, quoted(schema), quoted(name), quoted(r.choice(NAMES))))
    return out


LOOKS = [
    "select nspname from pg_namespace where nspname !~ '^pg_' and nspname <> 'information_schema' order by 1",
    """select n.nspname, c.relname, coalesce(c.reloptions::text, ''), a.attname, format_type(a.atttypid, a.atttypmod) || coalesce(' ' || a.attcollation::regcollation::text, '') || a.attidentity::text || a.attgenerated::text, a.attnotnull, pg_get_expr(d.adbin, d.adrelid)
       from pg_class c join pg_namespace n on n.oid = c.relnamespace left join pg_attribute a on a.attrelid = c.oid and a.attnum > 0 and not a.attisdropped left join pg_attrdef d on d.adrelid = c.oid and d.adnum = a.attnum
       where c.relkind = 'r' and n.nspname !~ '^pg_' and n.nspname <> 'information_schema' order by 1, 2, a.attnum""",
    """select n.nspname, t.relname, c.conname, pg_get_constraintdef(c.oid), c.convalidated, coalesce((select reloptions::text from pg_class x where x.oid = c.conindid and c.contype in ('p', 'u')), '')
       from pg_constraint c join pg_class t on t.oid = c.conrelid join pg_namespace n on n.oid = t.relnamespace where n.nspname !~ '^pg_' and n.nspname <> 'information_schema' order by 1, 2, 3""",
    "select schemaname, tablename, indexname, indexdef from pg_indexes where schemaname !~ '^pg_' and schemaname <> 'information_schema' order by 1, 2, 3",
    """select n.nspname, c.relname, format_type(s.seqtypid, null), s.seqstart, s.seqincrement, s.seqmin, s.seqmax, s.seqcache, s.seqcycle,
         (select n.nspname || '.' || t.relname || '.' || a.attname || d.deptype::text from pg_depend d join pg_class t on t.oid = d.refobjid join pg_namespace n on n.oid = t.relnamespace join pg_attribute a on a.attrelid = t.oid and a.attnum = d.refobjsubid
           where d.classid = 'pg_class'::regclass and d.objid = c.oid and d.refclassid = 'pg_class'::regclass and d.deptype in ('a', 'i'))
       from pg_sequence s join pg_class c on c.oid = s.seqrelid join pg_namespace n on n.oid = c.relnamespace order by 1, 2""",
    """select n.nspname, c.relname, a.attname, d.description from pg_description d join pg_class c on c.oid = d.objoid join pg_namespace n on n.oid = c.relnamespace left join pg_attribute a on a.attrelid = c.oid and a.attnum = d.objsubid
       where d.classoid = 'pg_class'::regclass and n.nspname !~ '^pg_' and n.nspname <> 'information_schema' order by 1, 2, 3""",
    """select n.nspname, t.typname, (select array_agg(e.enumlabel order by e.enumsortorder) from pg_enum e where e.enumtypid = t.oid), obj_description(t.oid, 'pg_type')
       from pg_type t join pg_namespace n on n.oid = t.typnamespace where t.typtype = 'e' order by 1, 2""",
    """select n.nspname, t.typname, format_type(t.typbasetype, t.typtypmod), t.typnotnull, t.typcollation::regcollation::text, obj_description(t.oid, 'pg_type'), pg_get_expr(t.typdefaultbin, 0)
       from pg_type t join pg_namespace n on n.oid = t.typnamespace where t.typtype = 'd' and n.nspname <> 'information_schema' order by 1, 2""",
    """select n.nspname, t.typname, c.conname, c.convalidated, pg_get_constraintdef(c.oid), obj_description(c.oid, 'pg_constraint')
       from pg_constraint c join pg_type t on t.oid = c.contypid join pg_namespace n on n.oid = t.typnamespace where n.nspname <> 'information_schema' order by 1, 2, 3""",
]


VIEWS = """select n.nspname, c.relname, coalesce(c.reloptions::text, ''), array_agg(a.attname || ' ' || format_type(a.atttypid, a.atttypmod) order by a.attnum), obj_description(c.oid, 'pg_class') from pg_class c join pg_namespace n on n.oid = c.relnamespace
  join pg_attribute a on a.attrelid = c.oid and a.attnum > 0 where c.relkind = 'v' and n.nspname !~ '^pg_' and n.nspname <> 'information_schema' group by 1, 2, 3, c.oid order by 1, 2"""


def clear(cur):
    cur.execute("reset timezone; reset datestyle")
    for (s,) in cur.execute(LOOKS[0]).fetchall():
        cur.execute("drop schema %s cascade" % quoted(s))
    cur.execute("create schema public")


def same(cur, x, y):
    """A default that's the same value, written in another way, is as good."""
    if x == y:
        return True
    # A condition that's always true leaves no row out, so it isn't kept.
    if len(x) == 4 and x[:3] == y[:3] and re.sub(r" WHERE \(.* OR true\)$", "", x[3]) == y[3]:
        return True
    if len(x) != 7 or x[:6] != y[:6] or None in (x[6], y[6]) or "nextval" in x[6]:
        return False
    try:
        return cur.execute("select (%s)::text is not distinct from (%s)::text" % (x[6], y[6])).fetchone()[0]
    except psycopg.Error:
        return False


def rows(cur, table):
    with cur.copy("copy %s to stdout" % table) as c:
        return sorted(b"".join(bytes(x) for x in c).split(b"\n"))


def state(cur, name):
    """The next two numbers, or that there's none."""
    out = []
    for _ in range(2):
        try:
            out.append(cur.execute("select nextval(%s)", [name]).fetchone()[0])
        except psycopg.errors.SequenceGeneratorLimitExceeded:
            out.append("none")
    return out


def run(*args):
    p = subprocess.run(args, capture_output=True)
    return p.returncode, p.stdout, p.stderr.decode("utf-8", "replace")


DEFINED = [
    """select 'alter table ' || c.conrelid::regclass || ' drop constraint ' || quote_ident(c.conname), 'alter table ' || c.conrelid::regclass || ' add constraint ' || quote_ident(c.conname) || ' ' || pg_get_constraintdef(c.oid)
       from pg_constraint c where c.contype = 'c' and c.conrelid <> 0""",
    """select 'alter domain ' || c.contypid::regtype || ' drop constraint ' || quote_ident(c.conname), 'alter domain ' || c.contypid::regtype || ' add constraint ' || quote_ident(c.conname) || ' ' || pg_get_constraintdef(c.oid) || case when c.convalidated then ' not valid' else '' end
       from pg_constraint c where c.contype = 'c' and c.contypid <> 0""",
    """select 'drop index ' || i.indexrelid::regclass, pg_get_indexdef(i.indexrelid) from pg_index i join pg_class t on t.oid = i.indrelid join pg_namespace n on n.oid = t.relnamespace
       where n.nspname !~ '^pg_' and n.nspname <> 'information_schema' and not exists (select from pg_constraint c where c.conindid = i.indexrelid)""",
    """select 'select', 'alter table ' || d.adrelid::regclass || case when a.attgenerated = '' then ' alter ' || quote_ident(a.attname) || ' set default ' || pg_get_expr(d.adbin, d.adrelid)
         else ' add column "read back" ' || format_type(a.atttypid, a.atttypmod) || ' generated always as (' || pg_get_expr(d.adbin, d.adrelid) || ') stored' end
       from pg_attrdef d join pg_attribute a on a.attrelid = d.adrelid and a.attnum = d.adnum""",
]


def read_back(marrow, path):
    """What our own definitions are refused with when they're run again, and how many were."""
    out, tried = [], 0
    name = os.path.basename(path)[:-3]
    server = subprocess.Popen(["timeout", "60", marrow, "serve", path, "--port", "5499"], stderr=subprocess.PIPE, text=True)
    try:
        while line := server.stderr.readline():
            if "marrow: serving" in line:
                break
        else:
            return ["the server didn't start"], 0
        with psycopg.connect(host="127.0.0.1", port=5499, user="me", dbname=name) as conn:
            cur = conn.cursor()
            for q in DEFINED:
                for gone, back in cur.execute(q).fetchall():
                    cur.execute("savepoint s")
                    try:
                        cur.execute(gone)
                    except psycopg.errors.DependentObjectsStillExist:
                        cur.execute("rollback to s")
                        continue
                    tried += 1
                    try:
                        cur.execute(back)
                    except psycopg.Error as e:
                        out.append("read back: %s: %s" % (back, str(e).strip()))
                    cur.execute("rollback to s")
            conn.rollback()
    finally:
        server.terminate()
        server.communicate()
    return out, tried


def main():
    seed, count, marrow = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    first = psycopg.connect("host=127.0.0.1 user=postgres dbname=first options='-c timezone=UTC -c client_min_messages=error'", autocommit=True).cursor()
    second = psycopg.connect("host=127.0.0.1 user=postgres dbname=second options='-c timezone=UTC -c client_min_messages=error'", autocommit=True).cursor()
    defined = shown = wrong = tables = indexes = lines = counts = refused = unsupported = 0
    missing = collections.Counter()
    folder = "/tmp/dumps"
    os.makedirs(folder, exist_ok=True)
    for i in range(count):
        r = random.Random("%d %d" % (seed, i))
        clear(first), clear(second)
        kept = []
        for s in database(r):
            try:
                first.execute(s)
                kept.append(s)
            except psycopg.Error:
                pass
        # What was refused has used up numbers, so once more without it.
        clear(first)
        for s in kept:
            first.execute(s)
        first.execute("set timezone = 'UTC'; set datestyle = 'ISO, MDY'")
        old, new, script, again = ("%s/%d-%s" % (folder, i, x) for x in ["old.db", "new.db", "a.sql", "b.sql"])
        with open(script + ".in", "w", encoding="utf-8", newline="") as f:
            f.write(";\n".join(kept) + ";\n")
        faults = []
        status, _, err = run(marrow, "--collation", r.choice(["unicode", "C", "sv", "und-u-kn"]), "load", old, script + ".in")
        if status != 0 and "not supported yet" in err:
            unsupported += 1
            missing[err.strip().split("\n")[0][-150:]] += 1
            continue
        if status != 0:
            refused += 1
            print("--- %d: Marrow refused what stock took: %s" % (i, err.strip()))
            continue
        for what in [("dump", old, script), ("load", new, script), ("dump", new, again)]:
            status, _, err = run(marrow, *what)
            if status != 0 or err:
                faults.append("%s: %s" % (what[0], err.strip()))
        if not faults:
            faults, tried = read_back(marrow, new)
            defined += tried
        # Constraints that were added later come in another order.
        lines_of = lambda path: sorted(x.rstrip(b",") for x in open(path, "rb").read().split(b"\n"))
        if not faults and lines_of(script) != lines_of(again):
            faults.append("dumped again, it's different")
        if not faults:
            status, _, err = run("psql", "-qX", "-h", "127.0.0.1", "-U", "postgres", "-v", "ON_ERROR_STOP=1", "-f", script, "second")
            if status != 0 or err:
                faults.append("psql: " + err.strip())
        if not faults:
            for q in LOOKS:
                a, b = first.execute(q).fetchall(), second.execute(q).fetchall()
                faults += ["stock has %r\n  the dump %r" % (x, y) for x, y in zip(a, b) if not same(first, x, y)] + (["%d and %d rows" % (len(a), len(b))] if len(a) != len(b) else [])
            for s, t in sorted({(x[0], x[1]) for x in first.execute(LOOKS[1]).fetchall()}):
                name = quoted(s) + "." + quoted(t)
                a, b = rows(first, name), rows(second, name)
                tables, lines = tables + 1, lines + len(a) - 1
                if a != b:
                    faults.append("rows of %s: %r" % (name, [x for x in zip(a, b) if x[0] != x[1]][:3]))
            seen, there = (cur.execute(VIEWS).fetchall() for cur in (first, second))
            faults += ["the view here %r, there %r" % (x, y) for x, y in zip(seen, there) if x != y] + (["%d and %d views" % (len(seen), len(there))] if len(seen) != len(there) else [])
            for x in seen if seen == there else []:
                name = quoted(x[0]) + "." + quoted(x[1])
                shown, a, b = shown + 1, rows(first, "(select * from %s)" % name), rows(second, "(select * from %s)" % name)
                if a != b:
                    faults.append("rows of the view %s: %r" % (name, [y for y in zip(a, b) if y[0] != y[1]][:3]))
            indexes += sum(s.startswith("create") and " index " in s[:20] for s in kept)
            # Changing a sequence with CACHE makes stock leave out what its session had set aside.
            for s, t in [(x[0], x[1]) for x in first.execute(LOOKS[4]).fetchall() if x[7] == 1]:
                a, b = (state(cur, quoted(s) + "." + quoted(t)) for cur in (first, second))
                counts += 1
                if a != b:
                    faults.append("the next number of %s.%s: stock %r, the dump %r" % (s, t, a, b))
        if faults:
            wrong += 1
            print("--- %d\n%s" % (i, "\n".join(faults)))
    print("%d databases with %d tables, %d views, %d indexes, %d definitions read back, %d rows and %d sequences: %d differ, %d refused, %d use what we don't support yet %s" % (count, tables, shown, indexes, defined, lines, counts, wrong, refused, unsupported, dict(missing.most_common(5)) or ""))
    sys.exit(1 if wrong or refused or lines < count or indexes < count or defined < count or counts < count // 4 or unsupported * 10 > count else 0)


main()
