"""Runs a reference query for each question in each condition, through the same server the agent uses.

Shows whether every question can be answered in every condition, so a wrong answer is the agent's
and not a gap in what it was given. Needs data/agent_eval (see build_databases.py). No AI involved.
"""
import json
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from run_eval import grade  # noqa: E402

MONTH = "CAST(val_cargaenergiamwmed AS DOUBLE)"
HOUR = "TRY_CAST(val_cargaenergiahomwmed AS DOUBLE)"
RAW_YEAR = (f"SELECT year(din_instante) AS y, month(din_instante) AS m, trim(id_subsistema) AS s, {MONTH} AS v, "
            "day(din_instante) * 24 AS h FROM ons.carga_mensal")
RAW_HOURS = f"SELECT din_instante AS t, sum({HOUR}) AS v FROM ons.curva_carga GROUP BY 1 HAVING count({HOUR}) = 4"
NOVEMBER = "hour_start >= '2026-11-01' AND hour_start < '2026-12-01'"
SQL = {
    "A": {
        1: f"SELECT sum(v) FROM ({RAW_YEAR}) WHERE y = 2026 AND m = 9",
        2: f"SELECT max(v) FILTER (s = 'N'), max(v) FILTER (s = 'NE'), max(v) FILTER (s = 'S'), max(v) FILTER (s = 'SE'), sum(v) FROM ({RAW_YEAR}) WHERE y = 2026 AND m = 9",
        3: f"SELECT day(t), hour(t), v FROM ({RAW_HOURS}) WHERE t >= '2026-11-01' ORDER BY v DESC LIMIT 1",
        4: f"SELECT sum(v) / 12 FROM ({RAW_YEAR}) WHERE y = 2025",
        6: f"SELECT sum(v * h) / 1000 FROM ({RAW_YEAR}) WHERE y = 2025",
        7: f"SELECT 100 * (sum(v * h) FILTER (y = 2026) / sum(v * h) FILTER (y = 2025) - 1) FROM ({RAW_YEAR}) WHERE m <= 9",
        8: f"SELECT s FROM ({RAW_YEAR}) WHERE y IN (2024, 2025) GROUP BY s ORDER BY sum(v * h) FILTER (y = 2025) / sum(v * h) FILTER (y = 2024) DESC LIMIT 1",
        9: f"SELECT avg({HOUR}) FROM ons.curva_carga WHERE id_subsistema = 'SE' AND din_instante >= '2025-12-01' AND din_instante < '2026-02-01'",
        10: f"SELECT sum(v) / 12 FROM ({RAW_YEAR}) WHERE y = 2025 AND s IN ('N', 'NE')",
        11: f"SELECT hour(t), avg(v) FROM ({RAW_HOURS}) WHERE t >= '2026-11-01' AND isodow(t) < 6 GROUP BY 1 ORDER BY 2 DESC LIMIT 1",
        12: f"SELECT count(*) FROM ({RAW_HOURS}) WHERE t >= '2026-11-01' AND v > 100000",
    },
    "B": {
        1: "SELECT load_mwmed FROM gold.sin_monthly_load WHERE month_start = '2026-09-01'",
        2: "SELECT max(load_mwmed) FILTER (subsystem_id = 'N'), max(load_mwmed) FILTER (subsystem_id = 'NE'), max(load_mwmed) FILTER (subsystem_id = 'S'), "
           "max(load_mwmed) FILTER (subsystem_id = 'SE'), sum(load_mwmed) FROM gold.subsystem_monthly_load WHERE month_start = '2026-09-01'",
        3: f"SELECT day(hour_start), hour(hour_start), load_mw FROM gold.sin_hourly_load WHERE {NOVEMBER} ORDER BY load_mw DESC LIMIT 1",
        4: "SELECT load_mwmed FROM gold.sin_annual_load WHERE load_year = 2025",
        5: "SELECT projected_load_mwmed FROM gold.official_projection_annual WHERE projection_year = 2027",
        6: "SELECT energy_mwh / 1000 FROM gold.sin_annual_load WHERE load_year = 2025",
        7: "WITH y AS (SELECT year(month_start) AS y, sum(energy_mwh) / sum(hours) AS v FROM gold.sin_monthly_load WHERE month(month_start) <= 9 GROUP BY 1) "
           "SELECT 100 * (max(v) FILTER (y = 2026) / max(v) FILTER (y = 2025) - 1) FROM y",
        8: "SELECT subsystem_id FROM gold.subsystem_monthly_load GROUP BY 1 ORDER BY (sum(energy_mwh) FILTER (year(month_start) = 2025) / sum(hours) FILTER (year(month_start) = 2025)) "
           "/ (sum(energy_mwh) FILTER (year(month_start) = 2024) / sum(hours) FILTER (year(month_start) = 2024)) DESC LIMIT 1",
        9: "SELECT avg(load_mw) FROM gold.subsystem_hourly_load WHERE subsystem_id = 'SE' AND hour_start >= '2025-12-01' AND hour_start < '2026-02-01'",
        10: "SELECT sum(energy_mwh) / 8760 FROM gold.subsystem_monthly_load WHERE year(month_start) = 2025 AND subsystem_id IN ('N', 'NE')",
        11: f"SELECT hour(hour_start), avg(load_mw) FROM gold.sin_hourly_load WHERE {NOVEMBER} AND isodow(hour_start) < 6 GROUP BY 1 ORDER BY 2 DESC LIMIT 1",
        12: f"SELECT count(*) FROM gold.sin_hourly_load WHERE {NOVEMBER} AND load_mw > 100000",
    },
}
SUBSYSTEM = "{{ Dimension('load_month__subsystem_id') }}"
SEPTEMBER = {"start": "2026-09-01", "end": "2026-09-30"}
YEAR_2025 = {"start": "2025-01-01", "end": "2025-12-31"}
CURVE = {"start": "2026-11-01", "end": "2026-11-30"}
# A list of calls: the reference answer puts their results together, as the agent would.
METRICS = {
    1: [{"metrics": ["load_mwmed"], **SEPTEMBER}],
    2: [{"metrics": ["load_mwmed"], "group_by": ["load_month__subsystem_id"], "order_by": ["load_month__subsystem_id"], **SEPTEMBER},
        {"metrics": ["load_mwmed"], **SEPTEMBER}],
    3: [{"metrics": ["sin_peak_mw"], "group_by": ["sin_hour__hour_start__hour"], "order_by": ["-sin_peak_mw"], "limit": 1, **CURVE}],
    4: [{"metrics": ["load_mwmed"], **YEAR_2025}],
    5: [{"metrics": ["projected_load_mwmed"], "start": "2027-01-01", "end": "2027-12-31"}],
    6: [{"metrics": ["energy_mwh"], **YEAR_2025}],
    7: [{"metrics": ["load_mwmed"], "start": f"{year}-01-01", "end": f"{year}-09-30"} for year in (2025, 2026)],
    8: [{"metrics": ["load_growth"], "group_by": ["metric_time__year", "load_month__subsystem_id"], "order_by": ["-load_growth"], "limit": 1, **YEAR_2025}],
    9: [{"metrics": ["curve_load_mw"], "where": "{{ Dimension('curve_hour__subsystem_id') }} = 'SE'", "start": "2025-12-01", "end": "2026-01-31"}],
    10: [{"metrics": ["load_mwmed"], "where": f"{SUBSYSTEM} IN ('N', 'NE')", **YEAR_2025}],
    11: [{"metrics": ["curve_load_mw"], "group_by": ["curve_hour__hour_of_day"], "where": "NOT {{ Dimension('curve_hour__is_weekend') }}",
          "order_by": ["-curve_load_mw"], "limit": 1, **CURVE}],
    12: [{"metrics": ["sin_peak_mw"], "group_by": ["sin_hour__hour_start__hour"], "order_by": ["-sin_peak_mw"], "limit": 100, **CURVE}],
}


def ask_server(condition, data, calls):
    """calls: {question: [(tool, arguments), ...]}. Returns {question: [rows of each call]}."""
    flat = [(i, name, arguments) for i, steps in calls.items() for name, arguments in steps]
    requests = [{"jsonrpc": "2.0", "id": n, "method": "tools/call", "params": {"name": name, "arguments": arguments}}
                for n, (_, name, arguments) in enumerate(flat)]
    done = subprocess.run([sys.executable, str(HERE / "data_server.py"), condition, str(data)], encoding="utf-8",
                          input="\n".join(map(json.dumps, requests)), capture_output=True, check=True)
    texts = {r["id"]: r["result"]["content"][0]["text"] for r in map(json.loads, done.stdout.splitlines())}
    answers = {}
    for n, (i, _, _) in enumerate(flat):
        answers.setdefault(i, []).append([line.split(",") for line in texts[n].strip().splitlines()[1:]])
    return answers


def read(question, results, condition):
    """Turns the rows of the reference calls into the answer format of the question."""
    i, first = question["id"], results[0]
    if "expected_name" in question:
        return {"status": "answered", "numbers": [], "names": [first[0][-2] if condition == "C" else first[0][0]]}
    if condition != "C":
        numbers = [float(value) for value in first[0]]
    elif i == 2:
        by_name = {row[0]: float(row[1]) for row in first}
        numbers = [by_name[s] for s in ("N", "NE", "S", "SE")] + [float(results[1][0][0])]
    elif i == 3:
        stamp, value = first[0]
        numbers = [int(stamp[8:10]), int(stamp[11:13]), float(value)]
    elif i == 6:
        numbers = [float(first[0][0]) / 1000]
    elif i == 7:
        numbers = [100 * (float(results[1][0][0]) / float(first[0][0]) - 1)]
    elif i == 12:
        numbers = [sum(float(row[1]) > 100000 for row in first)]
    else:
        numbers = [float(value) for value in first[0]]
    return {"status": "answered", "numbers": numbers, "names": []}


if __name__ == "__main__":
    data = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else HERE.parent / "data" / "agent_eval")
    questions = {q["id"]: q for q in json.loads((HERE / "questions.json").read_text(encoding="utf-8"))}
    failed = 0
    for condition in "ABC":
        calls = ({i: [("query_metrics", arguments) for arguments in steps] for i, steps in METRICS.items()} if condition == "C"
                 else {i: [("run_sql", {"query": query})] for i, query in SQL[condition].items()})
        for i, results in ask_server(condition, data, calls).items():
            try:
                answer = read(questions[i], results, condition)
                result = grade(questions[i], answer, condition)
            except (ValueError, IndexError, KeyError):
                answer, result = {"numbers": results, "names": ""}, "error"
            failed += result != "right"
            print(condition, f"Q{i}", result, answer["numbers"] or answer["names"])
    sys.exit(bool(failed))
