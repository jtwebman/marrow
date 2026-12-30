"""Prints pkg/settings/about.blood: what stock Postgres 19 says of the settings of pkg/settings/known.blood. Run it through scripts/system-tables.sh."""
import re
import sys

import psycopg

from system_tables import NOTICE, quoted


def main():
    sys.stdout.reconfigure(newline="\n")
    source = open("pkg/settings/known.blood", encoding="utf8").read()
    names = re.findall(r'^        "[a-z_]+" => (?:told\()?\w+\("(\w+)"', source, re.M) + ["transaction_isolation", "transaction_read_only", "transaction_deferrable"]
    with psycopg.connect("host=127.0.0.1 user=postgres dbname=postgres") as conn:
        rows = conn.execute("select name, category, short_desc, coalesce(extra_desc, '') from pg_settings where name = any (%s)", [names]).fetchall()
    rows.sort(key=lambda r: r[0].lower())
    print(NOTICE.replace("What Postgres's system tables are like, and what's in them in every database: read from those tables.", "What Postgres says of its settings: read from pg_settings.") + "namespace settings")
    print("""
/// What a setting is for. Those that Postgres doesn't list aren't here.
pub struct About { pub name: str, pub category: str, pub short: str, pub long: str }

/// In the order that Postgres shows them in.""")
    print(f"pub const ABOUT: [About; {len(rows)}] = [")
    for name, category, short, long in rows:
        print(f"    About {{ name: {quoted(name)}, category: {quoted(category)}, short: {quoted(short)}, long: {quoted(long)} }}")
    print("]")


if __name__ == "__main__":
    main()
