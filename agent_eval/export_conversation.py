"""Writes app/conversa-dados.js, the recorded conversation shown in the report.

The answers and the queries are copied from recorded/ without edits: only line breaks, indentation and
spaces are added to the SQL, so it can be read. The numbers of the charts come from the gold tables that
prepare.py builds, and never from the answers.

    python agent_eval/export_conversation.py
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RECORDED = ROOT / "agent_eval" / "recorded" / "sem_dica_2026-12-22.jsonl"
WAREHOUSE = ROOT / "data" / "agent_eval" / "B" / "warehouse.duckdb"
OUT = ROOT / "app" / "conversa-dados.js"

# Order in the page. The ids are the ones of questions.json.
QUESTIONS = [7, 1, 13, 3, 5, 14]
TOKENS = re.compile(r"'[^']*'|\w+(?:\.\w+)*|::|>=|<=|<>|\|\||[^\s\w]")
CLAUSES = {"select", "from", "where", "group", "order", "having", "limit", "union", "join", "left", "with"}
COMPARE = {"=", "<", ">", ">=", "<=", "<>"}
SHORT = 60  # a list or a filter up to this size stays on one line


def layout(sql):
    """Line breaks and indentation, and nothing else: the tokens stay as the agent wrote them."""
    tokens = TOKENS.findall(sql)
    low = [t.lower() for t in tokens]
    close, stack = {}, []
    for i, t in enumerate(tokens):
        if t == "(":
            stack.append(i)
        elif t == ")":
            close[stack.pop()] = i

    def join(part):
        """One line of SQL, with the usual spaces."""
        out = ""
        for i, t in enumerate(part):
            before = part[i - 1] if i else ""
            after_value = lambda k: k > 0 and (part[k - 1] == ")" or bool(re.match(r"[\w']", part[k - 1]))) and part[k - 1].lower() != "select"
            binary = lambda k: part[k] in COMPARE or (part[k] in {"+", "-", "*", "/", "||"} and after_value(k))
            words = bool(re.match(r"[\w']", t)) and bool(re.match(r"[\w')]", before[-1:]))
            opens = t == "(" and before.lower() in {"in", "over", "filter", "as", "and", "or", "when", "where"}
            star = t == "*" and before.lower() == "select"
            out += (" " if i and (words or opens or star or before == "," or binary(i) or binary(i - 1)) else "") + t
        return out

    def block(start, end, pad):
        """The lines of one query, from start to end; its subqueries are indented."""
        lines, i, clause, cte = [], start, "", False
        while i < end:
            head = i
            if low[i] in CLAUSES:
                clause = low[i]
                i += {"group": 2, "order": 2, "union": 2, "left": 2}.get(clause, 1)
                cte = clause == "with"
            items, item, depth = [], [], 0
            separator = {"where": "and", "select": ",", "with": ","}.get(clause)
            begin = i
            while i < end and not (depth == 0 and i > head and low[i] in CLAUSES):
                depth += {"(": 1, ")": -1}.get(tokens[i], 0)
                if depth == 0 and low[i] == separator:
                    items.append((begin, i))
                    begin = i if separator == "and" else i + 1
                i += 1
            items.append((begin, i))
            name = join(tokens[head:items[0][0]])
            nested = [any(tokens[k] == "(" and low[k + 1] in {"select", "with"} for k in range(*x)) for x in items]
            whole = join(tokens[head:i])
            if not any(nested) and (len(whole) <= SHORT or separator is None):
                lines.append(pad + whole)
                continue
            inner = pad if cte else pad + "  "
            if not cte and clause != "where":
                lines.append(pad + name)
            for n, (x, y) in enumerate(items):
                comma = "," if separator == "," and n < len(items) - 1 else ""
                lead = f"{name} " if n == 0 and (cte or clause == "where") else ""
                here = pad if lead else inner
                opens = next((k for k in range(x, y) if tokens[k] == "(" and low[k + 1] in {"select", "with"}), None)
                if opens is None:
                    lines.append(here + lead + join(tokens[x:y]) + comma)
                else:
                    lines.append(here + lead + join(tokens[x:opens] + ["("]))
                    lines.extend(block(opens + 1, close[opens], here + "  "))
                    lines.append(here + join(tokens[close[opens]:y]) + comma)
                if cte:
                    lines.append("")  # a blank line after each WITH table
        return lines

    return "\n".join(block(0, len(tokens), ""))


def query(call):
    if "query" in call:
        return {"sql": layout(call["query"])}
    if "metrics" in call:
        return {"metrics": {k: v for k, v in call.items() if k != "tool"}}
    return None


def answers():
    rows = [json.loads(line) for line in RECORDED.read_text(encoding="utf-8").splitlines()]
    return {(r["question"], r["condition"]): r for r in rows}


def figures(con):
    one = lambda sql: con.sql(sql).fetchall()
    mean = lambda table, value, month: dict(one(
        f"select year({month}), {value} from gold.{table} "
        f"where year({month}) in (2025, 2026) and month({month}) <= 9 group by 1 order by 1"))
    rounded = lambda rows: [None if v is None else round(v) for (v,) in rows]
    monthly = mean("sin_monthly_load", "sum(energy_mwh) / sum(hours)", "month_start")
    hourly = mean("sin_hourly_load", "avg(load_mw)", "hour_start")
    return {
        "growth": {"monthly": [round(monthly[y]) for y in (2025, 2026)], "hourly": [round(hourly[y]) for y in (2025, 2026)],
                   "pct": [round(100 * (s[2026] / s[2025] - 1), 2) for s in (monthly, hourly)]},
        "parts": {s: round(v) for s, v in one(
            "select subsystem_id, load_mwmed from gold.subsystem_monthly_load where month_start = '2026-09-01' order by 2 desc")},
        "months": {
            "monthly": rounded(one("select load_mwmed from gold.sin_monthly_load where month_start between '2026-01-01' and '2026-11-01' order by month_start")),
            "hourly": rounded(one("select avg(load_mw) from gold.sin_hourly_load where year(hour_start) = 2026 group by month(hour_start) order by month(hour_start)")),
            "projection": round(one("select projected_load_mwmed from gold.official_projection_monthly where month_start = '2026-10-01'")[0][0])},
        "day": {
            "peak": rounded(one("select load_mw from gold.sin_hourly_load where hour_start::date = '2026-11-25' order by hour_start")),
            "mean": rounded(one("select avg(load_mw) from gold.sin_hourly_load where date_trunc('month', hour_start) = '2026-11-01' group by hour(hour_start) order by hour(hour_start)"))},
    }


def main():
    import duckdb  # only here: the tests read the functions above without the warehouse

    questions = {q["id"]: q["plain"]["question"] for q in json.loads((ROOT / "agent_eval" / "questions.json").read_text(encoding="utf-8"))}
    recorded = answers()
    data = {"questions": [], "figures": figures(duckdb.connect(str(WAREHOUSE), read_only=True))}
    for q in QUESTIONS:
        item = {"id": q, "text": questions[q], "answers": {}}
        for base in "ABC":
            r = recorded[q, base]
            item["answers"][base] = {
                "status": r["answer"]["status"], "grade": r["grade"], "seconds": r["seconds"],
                "numbers": r["answer"]["numbers"], "text": r["answer"]["explanation"],
                "queries": [x for x in map(query, r["calls"]) if x],
            }
        data["questions"].append(item)
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    OUT.write_text("// Generated by agent_eval/export_conversation.py. Recorded answers, not edited.\n"
                   f"window.CONVERSA = {text};\n", encoding="utf-8")
    print(f"{OUT.relative_to(ROOT)}: {len(data['questions'])} questions, {OUT.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
