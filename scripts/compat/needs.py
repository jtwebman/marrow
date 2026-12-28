"""What the queries in compat/*/schema-queries.sql need from us: tables with their columns, functions, casts, operators
and other SQL, and which libraries ask for each.

needs.py COLUMNS FILE..   COLUMNS has a line `schema.table column` for each column of stock's system tables:
    select table_schema || '.' || table_name, column_name from information_schema.columns where table_schema in ('pg_catalog', 'information_schema')
Needs pglast, which is Postgres's own parser.
"""
import collections
import pathlib
import re
import sys

import pglast
from pglast import ast, enums

system = collections.defaultdict(set)
for line in open(sys.argv[1], encoding="utf-8"):
    table, column = line.split()
    system[table].add(column)

tables = collections.defaultdict(lambda: collections.defaultdict(set))
kinds = {k: collections.defaultdict(set) for k in ("Functions", "Aggregates", "Casts to", "Operators", "Other SQL")}
AGGREGATES = {"count", "array_agg", "string_agg", "max", "min", "sum", "bool_or", "bool_and", "json_agg", "jsonb_agg", "json_object_agg", "every", "avg"}


class Look:
    def __init__(self, who):
        self.who = who

    def add(self, kind, what):
        kinds[kind][what].add(self.who)

    def column(self, name, scopes, table=None):
        for scope in scopes:
            hit = [t for alias, t in scope if (alias == table if table else t and name in system[t])]
            if hit:
                for t in hit:
                    if t:
                        tables[t][name].add(self.who)
                return

    def sources(self, node, scope, withs):
        if isinstance(node, ast.RangeVar):
            name = node.relname.lower()
            schema = node.schemaname
            found = None
            if not (schema is None and name in withs):
                found = next((f"{s}.{name}" for s in ([schema.lower()] if schema else ["pg_catalog"]) if f"{s}.{name}" in system), None)
                if found:
                    tables[found]
            scope.append((node.alias.aliasname if node.alias else name, found))
        elif isinstance(node, ast.JoinExpr):
            for side in (node.larg, node.rarg):
                self.sources(side, scope, withs)
            self.add("Other SQL", node.jointype.name.replace("JOIN_", "").lower() + " join")
            if node.usingClause:
                self.add("Other SQL", "join .. using")
                for one in node.usingClause:
                    self.column(one.sval, [scope])
        elif isinstance(node, ast.RangeSubselect):
            scope.append((node.alias.aliasname if node.alias else None, None))
            self.add("Other SQL", ("lateral " if node.lateral else "") + ("values" if node.subquery.valuesLists else "subquery") + " in from")
        elif isinstance(node, ast.RangeFunction):
            scope.append((node.alias.aliasname if node.alias else None, None))
            self.add("Other SQL", "function in from" + (" with ordinality" if node.ordinality else ""))

    def walk(self, node, scopes=(), withs=frozenset()):
        if isinstance(node, (tuple, list)):
            for one in node:
                self.walk(one, scopes, withs)
            return
        if not isinstance(node, ast.Node):
            return
        if isinstance(node, ast.SelectStmt):
            if node.withClause:
                self.add("Other SQL", "with recursive" if node.withClause.recursive else "with")
                withs = withs | {c.ctename for c in node.withClause.ctes}
            scope = []
            for one in node.fromClause or ():
                self.sources(one, scope, withs)
            if len(node.fromClause or ()) > 1:
                self.add("Other SQL", "several tables in from")
            scopes = (scope, *scopes)
            for has, what in (
                (node.groupClause, "group by"),
                (node.havingClause, "having"),
                (node.distinctClause, "distinct"),
                (node.sortClause, "order by"),
                (node.limitCount or node.limitOffset, "limit"),
            ):
                if has:
                    self.add("Other SQL", what)
            if node.op and node.op != enums.SetOperation.SETOP_NONE:
                self.add("Other SQL", node.op.name.replace("SETOP_", "").lower() + (" all" if node.all else ""))
        elif isinstance(node, ast.ColumnRef):
            names = ["*" if isinstance(f, ast.A_Star) else f.sval for f in node.fields]
            if len(names) == 1:
                if names[0] == "*":
                    for alias, t in scopes[0] if scopes else ():
                        if t:
                            tables[t]["*"].add(self.who)
                else:
                    self.column(names[0], scopes)
            else:
                self.column(names[-1], scopes, names[-2])
        elif isinstance(node, ast.FuncCall):
            name = ".".join(f.sval for f in node.funcname).lower().removeprefix("pg_catalog.")
            self.add("Aggregates" if name in AGGREGATES else "Functions", name + (" (.. order by ..)" if node.agg_order else "") + (" filter" if node.agg_filter else "") + (" (distinct ..)" if node.agg_distinct else "") + (" over" if node.over else ""))
        elif isinstance(node, ast.TypeCast):
            name = ".".join(n.sval for n in node.typeName.names).lower().removeprefix("pg_catalog.") + ("[]" if node.typeName.arrayBounds else "")
            self.add("Casts to", name)
        elif isinstance(node, ast.SQLValueFunction):
            self.add("Functions", node.op.name.replace("SVFOP_", "").lower())
        elif isinstance(node, ast.A_Expr):
            kind = node.kind.name.replace("AEXPR_", "")
            name = ".".join(n.sval for n in node.name)
            if kind == "OP" and name not in ("=", "<>", "<", ">", "<=", ">=", "+", "-", "*"):
                self.add("Operators", name)
            elif kind in ("OP_ANY", "OP_ALL"):
                self.add("Operators", f"{name} {kind[3:].lower()} (array)")
            elif kind != "OP":
                self.add("Operators", kind.lower().replace("_", " "))
        elif isinstance(node, ast.SubLink):
            kind = node.subLinkType.name.replace("_SUBLINK", "").lower()
            self.add("Other SQL", {"expr": "subquery as a value", "exists": "exists (subquery)", "any": "in (subquery)", "array": "array(subquery)"}.get(kind, kind + " (subquery)"))
        elif isinstance(node, (ast.CaseExpr, ast.CoalesceExpr, ast.CollateClause, ast.A_Indirection, ast.RowExpr, ast.MinMaxExpr, ast.A_ArrayExpr, ast.NullTest, ast.BooleanTest, ast.ExplainStmt, ast.ExecuteStmt, ast.VariableShowStmt, ast.DoStmt)):
            what = {"CaseExpr": "case", "CoalesceExpr": "coalesce", "CollateClause": "collate", "A_Indirection": "subscript or field of a value", "RowExpr": "row", "MinMaxExpr": "greatest/least", "A_ArrayExpr": "array[..]", "NullTest": "is null", "BooleanTest": "is true/false", "ExplainStmt": "explain", "ExecuteStmt": "execute", "VariableShowStmt": "show", "DoStmt": "do (PL/pgSQL)"}[type(node).__name__]
            self.add("Other SQL", what)
        for name in node:
            self.walk(getattr(node, name), scopes, withs)


for name in sys.argv[2:]:
    path = pathlib.Path(name)
    who = path.parent.name
    for number, sql in re.findall(r"^-- ---- query (\d+), \w+\n(.*?);$(?=\n--|\n\n--|\Z)", path.read_text(encoding="utf-8"), re.S | re.M):
        try:
            Look(who).walk([s.stmt for s in pglast.parse_sql(sql)])
        except pglast.Error as e:
            print(f"{path} query {number}: {e}", file=sys.stderr)

by = lambda who: ", ".join(sorted(who))
print("# What all the libraries ask the system tables\n")
print("Made by `scripts/compat/needs.py` from the queries in `compat/*/schema-queries.sql`, which stock Postgres 19 answered. `schema-needs.md` says what that means for the tools in Node and PHP.\n")
print("## Tables and their columns\n")
print("| Table | Asked by | Columns |\n|---|---|---|")
for table, columns in sorted(tables.items(), key=lambda x: (-len({w for c in x[1].values() for w in c}), x[0])):
    everyone = {w for c in columns.values() for w in c}
    print(f"| `{table}` | {by(everyone)} | {', '.join(f'`{c}`' for c in sorted(columns))} |")
for kind, found in kinds.items():
    print(f"\n## {kind}\n\n| What | Asked by |\n|---|---|")
    for what, who in sorted(found.items(), key=lambda x: (-len(x[1]), x[0])):
        shown = what.replace("|", "\\|")
        print(f"| `{shown}` | {by(who)} |")
