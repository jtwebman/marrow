"""What pgAdmin asks when it connects and as its tree is opened, from the templates that it comes with."""
import glob
import os
import re

import jinja2
import pgadmin4
import psycopg

HOME = list(pgadmin4.__path__)[0] + "/pgadmin"
DATABASES = HOME + "/browser/server_groups/servers/databases"
VERSION = 19


def quoted(value, conn=None, force_quote=False):
    return str(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else "'" + str(value).replace("'", "''") + "'"


def named(*parts, **_):
    return ".".join('"' + str(p).replace('"', '""') + '"' for p in parts if p is not None)


env = jinja2.Environment(loader=jinja2.FileSystemLoader(glob.glob(HOME + "/**/templates", recursive=True)), extensions=["jinja2.ext.do"])
env.filters.update(qtLiteral=quoted, qtIdent=named, qtTypeIdent=named)
env.globals.update(_=lambda x: x, gettext=lambda x: x, conn=None)


def template(folder, name):
    """The one for the newest version up to ours, as pgAdmin picks them."""
    found = []
    for path in glob.glob(f"{DATABASES}/{folder}/**/{name}", recursive=True):
        kind = re.search(r"/(\d+)_plus/|/(default)/", path)
        since = int(kind[1] or 0) if kind else 0
        if "ppas" not in path and "gpdb" not in path and since <= VERSION:
            found.append((since, path))
    path = max(found)[1]
    return env.get_template(path.split("/templates/", 1)[1] if path.count("/templates/") == 1 else path[path.rindex("/templates/") + 11:])


def first_questions():
    """The statements in the driver's code."""
    source = open(HOME + "/utils/driver/psycopg3/connection.py", encoding="utf8").read()
    start = source[source.index("def _initialize"):source.index("def __cursor")]
    out = re.findall(r'_execute\(\s*cur,\s*"""(.*?)"""', start, re.S)
    lines = re.search(r'_execute\(\s*cur,\s*((?:"[^"]*"\s*)+)\.format', start)
    joined = "".join(re.findall(r'"([^"]*)"', lines[1])).replace("{0}", "UTF8")
    return [joined, "SELECT version()"] + out


def main():
    db = psycopg.connect("", autocommit=True, row_factory=psycopg.rows.dict_row)

    def told(step, sql, shown=lambda rows: len(rows)):
        try:
            cur = db.execute(sql)
            rows = []
            while True:
                rows = cur.fetchall() if cur.description else rows
                if not cur.nextset():
                    break
            print(f"pgAdmin | {step} | {shown(rows)}", flush=True)
            return rows
        except psycopg.Error as e:
            print(f"pgAdmin | {step} | fails: {e.sqlstate} {' '.join(str(e).split())[:300]}", flush=True)
            return []

    db.execute("create table notes_pgadmin (id serial primary key, body varchar(80) unique default 'x', other int references notes_pgadmin, check (id > 0))")
    db.execute("create view notes_seen as select id, body from notes_pgadmin")
    for i, sql in enumerate(first_questions()):
        told(f"connect, question {i + 1}", sql, lambda rows: "ok" if i == 1 or any("encrypted" in r for r in rows) else [[v for k, v in r.items() if k not in ("did", "id")] for r in rows])
    ids = db.execute("select (select oid from pg_database where datname = current_database()) as did, 'public'::regnamespace::oid::int as scid, 'notes_pgadmin'::regclass::oid::int as tid, 'notes_seen'::regclass::oid::int as vid").fetchone()

    def names(rows):
        return [r.get("name") for r in rows]
    tree = {
        "databases": ("templates", "nodes.sql", dict(last_system_oid=0, show_system_objects=True)),
        "schemas": ("schemas/templates/schemas", "nodes.sql", dict(show_sysobj=False)),
        "catalogs": ("schemas/templates/catalog", "nodes.sql", dict(show_sysobj=False)),
        "tables": ("schemas/tables/templates/tables", "nodes.sql", {}),
        "a table": ("schemas/tables/templates/tables", "properties.sql", dict(datlastsysoid=16383)),
        "columns": ("schemas/tables/templates/columns", "nodes.sql", {}),
        "a column": ("schemas/tables/templates/columns", "properties.sql", {}),
        "indexes": ("schemas/tables/templates/indexes", "nodes.sql", {}),
        "foreign keys": ("schemas/tables/templates/foreign_key", "nodes.sql", {}),
        "check constraints": ("schemas/tables/templates/check_constraint", "nodes.sql", {}),
        "primary keys": ("schemas/tables/templates/index_constraint", "nodes.sql", dict(constraint_type="p")),
        "triggers": ("schemas/tables/templates/triggers", "nodes.sql", {}),
        "policies": ("schemas/tables/templates/row_security_policies", "nodes.sql", {}),
        "rules": ("schemas/tables/templates/rules", "nodes.sql", {}),
        "sequences": ("schemas/sequences", "nodes.sql", {}),
        "views": ("schemas/views/templates/views", "nodes.sql", {}),
        "materialized views": ("schemas/views/templates/mviews", "nodes.sql", {}),
        "types": ("schemas/types", "nodes.sql", {}),
        "domains": ("schemas/domains", "node.sql", {}),
        "functions": ("schemas/functions/templates/functions", "node.sql", {}),
        "extensions": ("extensions", "properties.sql", {}),
        "languages": ("languages", "properties.sql", {}),
        "event triggers": ("event_triggers", "nodes.sql", {}),
        "publications": ("publications", "nodes.sql", {}),
        "subscriptions": ("subscriptions", "nodes.sql", {}),
        "foreign data wrappers": ("foreign_data_wrappers/templates", "properties.sql", {}),
        "casts": ("casts", "nodes.sql", {}),
    }
    for step, (folder, name, given) in tree.items():
        try:
            sql = template(folder, name).render(scid=ids["scid"], tid=ids["tid"], did=ids["did"], **given)
        except Exception as e:
            print(f"pgAdmin | {step} | no question: {type(e).__name__} {e}")
            continue
        # Marrow has only those of its own types.
        told(step, sql, (lambda rows: [x for x in names(rows) if x.split("->")[0] in ("date", "json", "jsonb", "uuid")]) if step == "casts" else names)


main()
