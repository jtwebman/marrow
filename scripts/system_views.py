"""Prints pkg/catalog/stock_views.blood: the columns of those of stock Postgres 19's system views that we have. See
scripts/system-tables.sh."""

import sys

import psycopg

from system_tables import NOTICE, quoted

WANTED = {
    "pg_catalog": """pg_available_extensions pg_group pg_indexes pg_matviews pg_policies pg_prepared_xacts pg_publication_tables pg_roles pg_rules
        pg_sequences pg_shadow pg_stat_all_indexes pg_stat_all_tables pg_stat_user_indexes pg_stat_user_tables pg_tables pg_user
        pg_user_mappings pg_views""",
    "information_schema": """applicable_roles attributes check_constraints collations column_column_usage column_domain_usage column_privileges
        columns constraint_column_usage constraint_table_usage domain_constraints domains element_types enabled_roles foreign_data_wrappers
        foreign_servers foreign_tables information_schema_catalog_name key_column_usage parameters referential_constraints role_column_grants
        role_routine_grants role_table_grants routine_privileges routines schemata sequences table_constraints table_privileges tables
        triggered_update_columns triggers user_defined_types view_column_usage view_table_usage views""",
}


def main():
    sys.stdout.reconfigure(newline="\n")
    with psycopg.connect("host=127.0.0.1 user=postgres dbname=postgres") as conn:
        # The types behind information_schema's domains: that's what clients get to see, too.
        ask = """with recursive t (of, typmod, base) as (select oid, -1, oid from pg_type union all
                select t.of, case when x.typtypmod >= 0 then x.typtypmod else t.typmod end, x.typbasetype from t join pg_type x on x.oid = t.base where x.typtype = 'd')
            select a.attname::text, format_type(t.base, case when a.atttypmod >= 0 then a.atttypmod else t.typmod end), case when a.attcollation = 950 and t.base <> 19 then ' "C"' else '' end
            from pg_attribute a join t on t.of = a.atttypid join pg_type b on b.oid = t.base and b.typtype <> 'd' where a.attrelid = %s::regclass and a.attnum > 0 order by a.attnum"""
        out = [NOTICE + "namespace catalog", "",
               "/// A view of Postgres's own: a column in each line, with its type, and `\"C\"` behind those that sort by their bytes.",
               "priv struct StockView { schema: str, name: str, columns: str }", ""]
        views = [(schema, name) for schema, names in WANTED.items() for name in names.split()]
        out.append(f"priv const STOCK_VIEWS: [StockView; {len(views)}] = [")
        for schema, name in views:
            columns = conn.execute(ask, [f"{schema}.{name}"]).fetchall()
            assert columns, name
            shown = "\\n".join(f"{c} {t}{by}" for c, t, by in columns).replace('"', '\\"')
            out.append(f'    StockView {{ schema: "{schema}", name: "{name}", columns: "{shown}" }}')
        out.append("]")
        print("\n".join(out))


if __name__ == "__main__":
    main()
