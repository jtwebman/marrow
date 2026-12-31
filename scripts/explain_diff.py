"""Checks that EXPLAIN tells the truth. Run it through scripts/explain-diff.sh.

explain_diff.py SEED COUNT KIND PROGRAM

Stock's plans are others than ours, so there's nothing to compare the text with. What a plan says is turned back into a
query instead, and that must give the same rows. The statements are those of the random scripts of sql_diff.py. Of each it
also looks at whether EXPLAIN fails if and only if the statement can't be planned, whether the JSON can be read and says
the same as the text, and whether it has as many outputs as the statement has columns.
"""
import itertools
import json
import math
import os
import random
import re
import sys
from collections import Counter

import sql_diff
from answering import answers, is_lost

KINDS = "joins groups aggregates subqueries semis with rows records selects regex enums domains networks composite whole views through windows boxes keys policies changes merge conflicts foreign".split()
EXPLAINED = re.compile(r"\s*\(*\s*(select|with|values|table|insert|update|delete|merge)\b", re.I)
READS = re.compile(r"\s*\(*\s*(select|values|table)\b", re.I)
# These depend on the order in which rows come, or on what time it is.
BY_ORDER = re.compile(r"\b(array_agg|string_agg|json_agg|jsonb_agg|json_object_agg|jsonb_object_agg|xmlagg|row_number|first_value|last_value|nth_value|lag|lead|ntile|random|nextval|currval|clock_timestamp|now|setval)\b|jsonb?_\w*agg|distinct on|\b(limit|offset|fetch)\b|array\(select.*order by|\bfloat|\breal\b|double", re.I)
# Only running it can say that it goes wrong there.
WHILE_RUNNING = re.compile(r"ok|err\t(2[123]|40|44|5[345]|2B|0A000|428C9|25006)|err\t(42804\t(array is not|cannot compare)|42704\t(type|role)|3F000|42P01|42883|42501\tnew row).*\t0$")


class Skip(Exception):
    pass


def reads(text, alias):
    return re.search(r'(?<![\w"$.])"?' + re.escape(alias) + r'"?\.', text) is not None


def children(node):
    return [p for p in node.get("Plans", []) if p["Parent Relationship"] not in ("InitPlan", "SubPlan")]


# Which order the columns of each query in a FROM have, as one number. A plan doesn't say: they may be read in another one.
ORDER = [0]
MOST_ORDERS = 40


def named(node, columns):
    """The names of the columns that a query gets in a FROM."""
    before = tuple(q + "." for q in (node["Alias"], '"%s"' % node["Alias"]))
    out = [c.partition(".")[2] for c in columns if c.startswith(before)]
    if len(out) < len(columns) or len(set(out)) < len(out) or "" in out or "*" in out:
        raise Skip("columns that nobody can tell")
    ways = math.factorial(len(out))
    out = next(itertools.islice(itertools.permutations(out), ORDER[-1] % ways, None))
    ORDER[-1] //= ways
    return '"%s" (%s)' % (node["Alias"], ", ".join(out))


def aliases(node):
    out = [node["Alias"]] if "Alias" in node else []
    for p in node.get("Plans", []):
        out += aliases(p)
    return out


def both(conditions):
    return " and ".join(conditions) if conditions else "true"


def sources(node):
    """What it reads as a FROM, what must hold for its rows, and what must hold for those beside it."""
    kind, plans = node["Node Type"], children(node)
    if kind in ("Seq Scan", "Index Scan"):
        name, inside, beside = node["Alias"], [], []
        if "Index Cond" in node:
            (inside if not any(reads(node["Index Cond"], a) for a in OTHERS[-1] if a != name) else beside).append(node["Index Cond"])
        if "Filter" in node:
            inside.append(node["Filter"])
        table = '"%s"."%s" as "%s"' % (node["Schema"], node["Relation Name"], name)
        return ('(select * from %s where %s) as "%s"' % (table, both(inside), name) if inside else table), [], beside
    if kind in ("Nested Loop", "Hash Join"):
        (left, where, more), (right, inner, beside) = sources(plans[0]), sources(plans[1])
        on = beside + [node[k] for k in ("Hash Cond", "Join Filter") if k in node]
        after = [node["Filter"]] if "Filter" in node else []
        how = node["Join Type"]
        if how in ("Semi", "Anti"):
            test = "exists (select from %s where %s)" % (right, both(["(%s) is not false" % both(on) if "Null Aware" in node else both(on)] + inner))
            return left, where + [test if how == "Semi" else "not " + test] + after, more
        if inner and how != "Inner" or where and how == "Full":
            raise Skip("a semi join below an outer one")
        return "(%s %s join %s on %s)" % (left, how.lower(), right, both(on)), where + inner + after, more
    if kind == "Subquery Scan":
        columns = node.get("Output", [])
        if len(columns) != len(plans[0].get("Output", [])) or not columns:
            raise Skip("a query of which not all is read")
        return "lateral (%s) as %s" % (query(plans[0]), named(node, columns)), [node["Filter"]] if "Filter" in node else [], []
    if kind == "Function Scan" and len(node["Function Call"]) == 1 and "ORDINALITY" not in node["Function Call"][0] and re.match(r"(generate_series|unnest)\(", node["Function Call"][0]) and len(node.get("Output", [])) == 1:
        return "lateral %s as %s" % (node["Function Call"][0], named(node, node["Output"])), [node["Filter"]] if "Filter" in node else [], []
    raise Skip(kind)


def query(node, outputs=None, is_distinct=False):
    """A query that gives the node's rows."""
    kind, plans = node["Node Type"], children(node)
    outputs = outputs or node.get("Output", [])
    if kind in ("Sort", "LockRows", "WindowAgg"):
        if kind == "WindowAgg" and "Filter" in node:
            raise Skip("a rank's filter")
        return query(plans[0], outputs, is_distinct)
    if kind == "ProjectSet" and plans:
        if "Function Call" in node or any(x not in outputs for x in node.get("Output", []) if re.search(r"(generate_series|unnest|_to_table|_each|_elements|_keys)\w*\(", x)):
            raise Skip("rows of a function that nobody reads")
        return query(plans[0], outputs, is_distinct)
    if kind == "Limit":
        raise Skip("LIMIT")
    if kind == "Unique":
        if "Unique Key" in node:
            if any(x not in node["Unique Key"] for x in outputs):
                raise Skip("it goes by the order or the time")
            return query(plans[0], outputs, "distinct on (%s) " % ", ".join(node["Unique Key"]))
        return query(plans[0], outputs, "distinct ")
    if kind in ("Append", "SetOp"):
        if outputs != node.get("Output") or any(len(p.get("Output", [])) != len(outputs) for p in plans):
            raise Skip("work on a union's rows")
        if not outputs:
            raise Skip("a union without columns")
        sides = [query(p) for p in plans]
        return "(%s)" % (") %s (" % (node.get("Command", "Union All").lower())).join(sides)
    first = "select %s%s" % (is_distinct or "", ", ".join(outputs))
    if kind == "Result":
        if plans:
            raise Skip("a Result of rows")
        if node.get("One-Time Filter") == "false":
            raise Skip("nothing is read")
        return first + (" where " + node["One-Time Filter"] if "One-Time Filter" in node else "")
    if kind == "Aggregate":
        if node.get("Filter") and "Group Key" not in node and "Grouping Sets" not in node and is_distinct:
            raise Skip("distinct totals")
        if plans[0].get("One-Time Filter") == "false":
            raise Skip("nothing is read")
        below, where, _ = sources(plans[0]) if plans[0]["Node Type"] != "Result" else ("", [plans[0].get("One-Time Filter", "true")], [])
        keys = node.get("Group Key", [])
        if any(re.search(r"(^|[(,] ?)(['\d]|null|true|false|-)", k, re.I) for k in keys + node.get("Grouping Sets", [])):
            raise Skip("a constant for a key")
        text = first + (" from " + below if below else "") + " where " + both(where)
        if "Grouping Sets" in node:
            text += " group by grouping sets (%s)" % ", ".join(node["Grouping Sets"])
        elif keys:
            text += " group by " + ", ".join(keys)
        return text + (" having " + node["Filter"] if "Filter" in node else "" if keys or "Grouping Sets" in node else " having true")
    below, where, _ = sources(node)
    return first + " from " + below + " where " + both(where)


OTHERS = [[]]


def turned_back(plan, width, order=0):
    ORDER[-1] = order
    OTHERS[-1] = aliases(plan)
    if len(set(OTHERS[-1])) < len(OTHERS[-1]):
        raise Skip("two tables of one name")
    text = query(plan, plan.get("Output", [])[:width])
    if "(a value of about" in text or ".." in text:
        raise Skip("a long value")
    if " error('" in text:
        raise Skip("a domain's checks")
    asked = {n["Subplan Name"]: n for n in nodes(plan) if n.get("Subplan Name", "CTE").startswith(("InitPlan", "SubPlan"))}
    while m := re.search(r"\((?:Init|Sub)Plan \d+\)", text):
        if text[m.end():].startswith(".col"):
            raise Skip("one of a query's columns")
        n = asked[m.group(0)[1:-1]]
        # An EXISTS and a count of rows need no columns.
        text = text[:m.start()] + "(" + query(n, n.get("Output", [])[:1] or ["1"]) + ")" + text[m.end():]
        if len(text) > 50000:
            raise Skip("a long query")
    if "::unknown" in text:
        raise Skip("a value of no type")
    if "::record" in text or re.search(r"ROW\(.*(\)| END)\)\.\w", text) or "ROW(" in text and re.search(r"json|::own", text):
        raise Skip("names of a row's columns")
    if ORDER[-1]:
        raise Skip("that many orders there aren't")
    return text


def orders_of(plan, width):
    """The query again, with the columns of the queries in it in other orders."""
    out = []
    for order in range(1, MOST_ORDERS):
        try:
            out.append(turned_back(plan, width, order))
        except Skip:
            break
    return out


# A cast that changes nothing isn't in the plan.
ALIKE = {"character varying": "text", "name": "text", "bpchar": "text", "character": "text"}


def rows(answer):
    """The types of the columns, and the rows in any order."""
    head, *rest = answer.split("\t|")
    # A notice comes after the last one.
    types = [c.rpartition(":")[2].partition("(")[0] for c in head.split("\t")[2:]]
    return [ALIKE.get(t, t) for t in types], Counter(rest)


def nodes(node):
    yield node
    for p in node.get("Plans", []):
        yield from nodes(p)


def is_same(got, own):
    """`own` says no more of a type than that the script made it. An expression over one can be of the type below."""
    (left, a), (right, b) = rows(got), rows(own)
    return a == b and len(left) == len(right) and all(x == y or y == "own" for x, y in zip(left, right))


def text_of(answer):
    return "\n".join(sql_diff.unesc(x.lstrip("\t")) for x in answer.split("\t|")[1:])


def main():
    seed, count, kind, program = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3], sys.argv[4:]
    r = random.Random(seed)
    modules = [sql_diff.KINDS[k][0] for k in ([kind] if kind else KINDS)]
    scripts = [s for m in modules for s in getattr(m, "CHOSEN", [])] + [r.choice(modules).script(r) for _ in range(count)]
    scripts = [s for s in scripts if not any(x.startswith("@") for x in s)]
    # For each statement: itself, or the three ways to explain it first.
    first = [[y for x in s for y in (["explain (verbose, format json) " + x, "explain (verbose) " + x, "explain " + x, x] if EXPLAINED.match(x) else [x])] for s in scripts]
    said, _ = answers(program, [[sql_diff.esc(x) for x in s] for s in first])
    wrong, counts, skipped = [], Counter(), Counter()
    second, wanted, said_of, others = [], [], {}, {}
    for script, asked, got in zip(scripts, first, said):
        again, place = [], 0
        for x in script:
            if not EXPLAINED.match(x):
                again.append(x)
                place += 1
                continue
            as_json, long, short, own = got[place:place + 4]
            place += 4
            counts["explained"] += 1
            lost = [a for a in (as_json, long, short, own) if is_lost(a) or a == "busy"]
            if lost:
                if lost[0] != "busy":
                    wrong.append((script, x, lost[0]))
                again.append(x)
                continue
            is_planned = as_json.startswith("ok")
            if is_planned != long.startswith("ok") or is_planned != short.startswith("ok"):
                wrong.append((script, x, "the three ways differ: %s / %s / %s" % (as_json[:200], long[:200], short[:200])))
            elif not is_planned:
                code = as_json.split("\t")[1]
                counts["refused"] += 1
                if "25P02" in own:
                    # EXPLAIN's own mistake ended the transaction.
                    counts["after a refusal"] += 1
                elif own.split("\t")[1] != code:
                    wrong.append((script, x, "EXPLAIN says %s, but it is %s" % (as_json[:200], own[:200])))
            elif not WHILE_RUNNING.match(own):
                wrong.append((script, x, "EXPLAIN has a plan, but it is " + own[:200]))
            else:
                try:
                    plan = json.loads(text_of(as_json))[0]["Plan"]
                except ValueError as e:
                    wrong.append((script, x, "no JSON: %s: %s" % (e, as_json[:500])))
                    again.append(x)
                    continue
                shown = text_of(long)
                for n in nodes(plan):
                    for k, v in n.items():
                        for t in v if isinstance(v, list) and k != "Plans" else [v] if isinstance(v, str) else []:
                            if re.search(r"(?<![\w?|&@~<>=-])\?(?![?|&\w@~<>=-])", re.sub(r"'(?:[^']|'')*'", "", t)):
                                wrong.append((script, x, "something has no name: %s: %s" % (k, t[:300])))
                            if k not in ("Node Type", "Parent Relationship", "Join Type", "Strategy", "Scan Direction", "Function Name", "Command", "Operation") and "\n" not in t and t not in shown and t.replace('"', "") not in shown.replace('"', ""):
                                wrong.append((script, x, "the text leaves out %s: %s" % (k, t[:300])))
                if own.startswith("ok\t") and READS.match(x):
                    types, _ = rows(own)
                    # What it only sorts by comes after the others.
                    if len(types) != len(plan.get("Output", [])) and (plan["Node Type"] != "Sort" or len(types) > len(plan["Output"])):
                        wrong.append((script, x, "%d columns, but the plan has %s" % (len(types), plan.get("Output"))))
                    elif BY_ORDER.search(x + shown):
                        skipped["it goes by the order or the time"] += 1
                    else:
                        try:
                            back = turned_back(plan, len(types))
                            if " collate " in x and " COLLATE " not in back:
                                raise Skip("a pattern's collation")
                            again.append(back)
                            wanted.append((script, x, back, len(second), len(again) - 1, own))
                            others[len(second), len(again) - 1] = (plan, len(types))
                            said_of[len(second), len(again) - 1] = shown
                        except Skip as e:
                            skipped[str(e)] += 1
            again.append(x)
        second.append(again)
    said, _ = answers(program, [[sql_diff.esc(x) for x in s] for s in second])
    for script, x, back, i, at, own in wanted:
        counts["turned back"] += 1
        got = said[i][at]
        if "must appear in the GROUP BY clause" in got:
            # A key stands for its whole row only where it's written.
            counts["turned back"] -= 1
            skipped["columns that a key settles"] += 1
        elif " is ambiguous" in got and "Index Cond" in said_of[i, at]:
            # An expression that an index has is told as the index has it, without the table's name.
            counts["turned back"] -= 1
            skipped["an index's expression"] += 1
        elif not is_same(got, own):
            more = orders_of(*others[i, at])
            if more:
                got_more, _ = answers(program, [[sql_diff.esc(y) for y in second[i][:at] + more]])
                if any(g.startswith("ok") and is_same(g, own) for g in got_more[0][at:]):
                    counts["with columns in another order"] += 1
                    continue
            wrong.append((script, x, "turned back it's\n  %s\nwhich gives\n  %s\nand not\n  %s" % (back[:1500], got[:500], own[:500])))
    for script, x, what in wrong[:int(os.environ.get("SHOW", 25))]:
        print("\n".join(s[:300] for s in script[:4]), "\n  ..\n", x[:1200], "\n ->", what, "\n")
    print("%d wrong in %d scripts" % (len(wrong), len(scripts)), dict(counts), "not turned back:", dict(skipped))
    sys.exit(1 if wrong else 0)


if __name__ == "__main__":
    main()
