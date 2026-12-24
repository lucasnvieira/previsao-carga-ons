"""The recorded conversation of the report: what the page shows is what the agent answered."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT / "agent_eval"))  # last: src also has a prepare.py
import export_conversation as export  # noqa: E402

PAGE = (ROOT / "app" / "index.html").read_text(encoding="utf-8")
PAGE_EN = (ROOT / "app" / "en" / "index.html").read_text(encoding="utf-8")
SCRIPT = (ROOT / "app" / "conversa.js").read_text(encoding="utf-8")
DATA = json.loads(export.OUT.read_text(encoding="utf-8").split("window.CONVERSA = ")[1].strip().rstrip(";"))
TRANSLATION_FILE = (ROOT / "app" / "en" / "conversa-traducao.js").read_text(encoding="utf-8")
TRANSLATION = json.loads(TRANSLATION_FILE.split("window.CONVERSA_EN = ")[1].strip().rstrip(";"))
squash = lambda sql: re.sub(r"\s+", "", sql)


def test_answers_and_queries_are_the_recorded_ones():
    recorded = export.answers()
    asked = {q["id"]: q["plain"]["question"] for q in json.loads((ROOT / "agent_eval" / "questions.json").read_text(encoding="utf-8"))}
    assert [q["id"] for q in DATA["questions"]] == export.QUESTIONS
    for q in DATA["questions"]:
        assert q["text"] == asked[q["id"]]
        for base, shown in q["answers"].items():
            source = recorded[q["id"], base]
            assert shown["text"] == source["answer"]["explanation"]
            assert (shown["numbers"], shown["status"], shown["grade"]) == (source["answer"]["numbers"], source["answer"]["status"], source["grade"])
            sql = [c["query"] for c in source["calls"] if "query" in c]
            assert [squash(x["sql"]) for x in shown["queries"] if "sql" in x] == [squash(s) for s in sql]


def test_layout_only_adds_space():
    calls = [c["query"] for r in export.answers().values() for c in r["calls"] if "query" in c]
    assert calls and all(squash(export.layout(q)) == squash(q) for q in calls)
    sample = "with t as (select a, sum(b*c) filter (where d=1) s from x where a>='1' group by 1) select a, s from t left join u using(a) where a='(,' order by 1"
    assert export.layout(sample) == """with t as (
  select a, sum(b * c) filter (where d = 1) s
  from x
  where a >= '1'
  group by 1
)

select a, s
from t
left join u using(a)
where a = '(,'
order by 1"""


def test_layout_opens_long_expressions():
    sample = ("select max(a), count(*) filter (where day_of_the_month >= '2026-11-01' and day_of_the_month < '2026-12-01') n, "
              "sum(try_cast(value_of_the_subsystem as double))/count(try_cast(value_of_the_subsystem as double)) m from x union all select 1")
    assert export.layout(sample) == """select
  max(a),
  count(*) filter (
    where day_of_the_month >= '2026-11-01'
      and day_of_the_month < '2026-12-01'
  ) n,
  sum(try_cast(value_of_the_subsystem as double))
    / count(try_cast(value_of_the_subsystem as double)) m
from x

union all

select 1"""


def test_the_incomplete_query_is_marked():
    shown = [x for q in DATA["questions"] for a in q["answers"].values() for x in a["queries"] if "sql" in x]
    assert [x["sql"].split()[-1].lower() == "select" for x in shown] == [x.get("incomplete", False) for x in shown]
    assert sum(x.get("incomplete", False) for x in shown) == 1


def test_translation_keeps_every_number():
    def values(text, group, decimal):
        found = re.findall(r"\d+(?:[.,]\d+)*", text)
        return sorted(float(x.replace(group, "").replace(decimal, ".")) for x in found if len(x) > 3)

    assert {int(k) for k in TRANSLATION} == {q["id"] for q in DATA["questions"]}
    for q in DATA["questions"]:
        for base, answer in q["answers"].items():
            assert values(answer["text"], ".", ",") == values(TRANSLATION[str(q["id"])][base], ",", "."), (q["id"], base)


def test_both_pages_have_the_same_sections():
    sections = lambda page: re.findall(r'<section class="container passo" id="([\w-]+)">\s*<p class="mono numero">(\d+)</p>', page)
    assert sections(PAGE) == sections(PAGE_EN) and len(sections(PAGE)) == 10


def test_charts_agree_with_the_answers():
    f, by_id = DATA["figures"], {q["id"]: q["answers"]["B"] for q in DATA["questions"]}
    assert abs(sum(f["parts"].values()) - by_id[1]["numbers"][0]) < 2
    assert f["growth"]["pct"] == [by_id[7]["numbers"][0], 1.40]
    assert (f["day"]["peak"].index(max(f["day"]["peak"])), max(f["day"]["peak"])) == (11, round(by_id[3]["numbers"][2]))
    assert f["day"]["mean"].index(max(f["day"]["mean"])) == 19  # "a hora de maior carga é 19h"
    assert f["months"]["monthly"][8] is not None and f["months"]["monthly"][9:] == [None, None]


def test_forecast_range_is_the_one_of_the_report():
    for value in re.search(r"p10: (\d+), p90: (\d+)", SCRIPT).groups():
        assert f"{int(value):,}".replace(",", ".") in PAGE and f"{int(value):,}" in PAGE_EN


def test_nothing_private_in_the_published_files():
    for text in (export.RECORDED.read_text(encoding="utf-8"), export.OUT.read_text(encoding="utf-8"), SCRIPT, TRANSLATION_FILE):
        assert not re.search(r"[A-Z]:\\\\|/home/|/Users/|@\w+\.com|sk-ant", text)
