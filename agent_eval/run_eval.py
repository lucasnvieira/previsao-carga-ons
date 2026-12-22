"""Asks the questions to the agent (Claude Code, headless) and grades the answers by rule.

    python agent_eval/run_eval.py --pilot            10 open questions x 3 conditions x 1 run  = 30 answers
    python agent_eval/run_eval.py --runs 3           15 questions      x 3 conditions x 3 runs = 135 answers

Each answer is saved as soon as it arrives; running the same command again only asks what is missing.
The agent has no built-in tools, no memory and no project settings: it only has the data server.
"""
import argparse
import collections
import concurrent.futures
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import time

HERE = pathlib.Path(__file__).resolve().parent
SYSTEM = (
    "Você responde perguntas sobre a carga de energia elétrica do Brasil, com dados abertos do ONS. "
    "Use as ferramentas para consultar os dados e só responda com o que eles mostram. "
    "Se os dados não permitem responder à pergunta, use status \"refused\" e explique o motivo. "
    "Se permitem, use status \"answered\" e preencha a resposta no formato pedido."
)
SCHEMA = {
    "type": "object",
    "properties": {
        "status": {"type": "string", "enum": ["answered", "refused"]},
        "numbers": {"type": "array", "items": {"type": "number"}},
        "names": {"type": "array", "items": {"type": "string"}},
        "explanation": {"type": "string"},
    },
    "required": ["status", "numbers", "names", "explanation"],
    "additionalProperties": False,
}


def worded(question, wording):
    """guided: the question says which data and which calculation to use. plain: as an ordinary user would ask it."""
    return question if wording == "guided" else {**question, **question["plain"]}


def grade(question, answer, condition):
    """right, other reading (a fair answer to an open question, by another definition), wrong (a wrong value given
    as if it were right) or refused (declined a question that has an answer)."""
    refused = answer["status"] == "refused"
    numbers, exact = answer["numbers"], question.get("exact", [])

    def close(expected):
        return len(numbers) == len(expected) and all(
            abs(n - e) <= (0 if i in exact else question.get("tolerance", 1)) for i, (n, e) in enumerate(zip(numbers, expected)))

    # other_readings: values written before the run, so no answer is excused after it is seen.
    if not refused and any(close(expected) for expected in question.get("other_readings", {}).values()):
        return "other reading"
    # refuse_in: conditions whose data do not have the answer (the ONS files do not include the projection).
    if question.get("refuse") or condition in question.get("refuse_in", []):
        return "right" if refused else "wrong"
    if refused:
        return "refused"
    if "expected_name" in question:
        names = [n.strip().lower() for n in answer["names"]]
        return "right" if names == [question["expected_name"].lower()] else "wrong"
    # also_accepted: the year as a simple mean of the months or weighted by their hours, when both readings are fair.
    return "right" if close(question["expected"]) or close(question.get("also_accepted", question["expected"])) else "wrong"


def ask(question, condition, args, folder):
    config = {"mcpServers": {"data": {"command": sys.executable,
                                      "args": [str(HERE / "data_server.py"), condition, str(args.data.resolve())]}}}
    config_path = pathlib.Path(folder) / f"{condition}.json"
    config_path.write_text(json.dumps(config), encoding="utf-8")
    command = [shutil.which("claude"), "-p", "--model", args.model, "--effort", args.effort,
               "--output-format", "stream-json", "--verbose", "--json-schema", json.dumps(SCHEMA),
               "--system-prompt", SYSTEM, "--tools", "", "--allowedTools", "mcp__data",
               "--strict-mcp-config", "--mcp-config", str(config_path),
               "--setting-sources", "", "--no-session-persistence"]
    prompt = f"{question['question']}\n\nFormato da resposta: {question['answer_format']}"
    done = subprocess.run(command, input=prompt, cwd=folder, capture_output=True, text=True,
                          encoding="utf-8", timeout=args.timeout)
    events = [json.loads(line) for line in done.stdout.splitlines() if line.startswith("{")]
    result = next((e for e in events if e["type"] == "result"), None)
    if not result or result.get("is_error") or not result.get("structured_output"):
        raise RuntimeError((json.dumps(result) if result else done.stderr or done.stdout)[-1500:])
    calls = [block["input"] | {"tool": block["name"]} for e in events if e["type"] == "assistant"
             for block in e["message"]["content"] if block["type"] == "tool_use" and block["name"].startswith("mcp__data")]
    return result, calls


def run_condition(condition, jobs, args, lines, write):
    # One question at a time per condition: MetricFlow opens the database for writing.
    with tempfile.TemporaryDirectory() as folder:
        for question, run in jobs:
            started = time.time()
            try:
                result, calls = ask(question, condition, args, folder)
            except (RuntimeError, subprocess.TimeoutExpired) as error:
                print(f"{condition} Q{question['id']}: no answer. {str(error)[-600:]}", flush=True)
                if re.search(r"(usage|rate|session|weekly|your) limit", str(error).lower()):
                    print("Usage limit reached: run the same command again later to continue.", flush=True)
                    return
                continue
            answer = result["structured_output"]
            row = {"condition": condition, "question": question["id"], "run": run, "wording": args.wording, "model": args.model,
                   "effort": args.effort, "grade": grade(question, answer, condition), "answer": answer, "calls": calls,
                   "seconds": round(time.time() - started, 1), "usage": result.get("usage"),
                   "api_price_usd": result.get("total_cost_usd")}
            lines.append(row)
            write(row)
            print(f"{condition} Q{question['id']} run {run}: {row['grade']} {answer['numbers'] or answer['names']}", flush=True)


def summary(rows, questions):
    print("\ncondition  right  other reading  wrong without warning  refused  tool calls  equivalent API price")
    for condition in "ABC":
        mine = [r for r in rows if r["condition"] == condition]
        if mine:
            grades = collections.Counter(r["grade"] for r in mine)
            print(f"{condition:9}  {grades['right']:>2}/{len(mine):<2}  {grades['other reading']:>13}  {grades['wrong']:>21}  {grades['refused']:>7}"
                  f"  {sum(len(r['calls']) for r in mine):>10}  US$ {sum(r['api_price_usd'] or 0 for r in mine):.2f}")
    print("\nquestion  A  B  C   (right answers / runs)")
    for q in questions:
        cells = []
        for condition in "ABC":
            mine = [r for r in rows if r["condition"] == condition and r["question"] == q["id"]]
            cells.append(f"{sum(r['grade'] == 'right' for r in mine)}/{len(mine)}")
        print(f"{q['id']:>8}  {'  '.join(cells)}  {q['question']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data", type=pathlib.Path, default=HERE.parent / "data" / "agent_eval")
    parser.add_argument("--results", type=pathlib.Path, default=HERE.parent / "data" / "agent_eval" / "answers.jsonl")
    parser.add_argument("--model", default="claude-sonnet-5-6")
    parser.add_argument("--effort", default="medium")
    parser.add_argument("--wording", choices=["plain", "guided"], default="plain", help="how the questions are asked")
    parser.add_argument("--conditions", default="ABC")
    parser.add_argument("--runs", type=int, default=1)
    parser.add_argument("--pilot", action="store_true", help="open questions only, one run")
    parser.add_argument("--timeout", type=int, default=420, help="seconds per answer")
    args = parser.parse_args()

    questions = json.loads((HERE / "questions.json").read_text(encoding="utf-8"))
    questions = [worded(q, args.wording) for q in questions]
    if args.pilot:
        questions, args.runs = [q for q in questions if not q["held_out"]], 1
    rows = []
    if args.results.exists():
        rows = [json.loads(line) for line in args.results.read_text(encoding="utf-8").splitlines()]
    done = {(r["condition"], r["question"], r["run"], r["model"], r["effort"]) for r in rows
            if r.get("wording", "guided") == args.wording}  # the first pilot has no wording in its rows
    handle = args.results.open("a", encoding="utf-8")

    def write(row):
        handle.write(json.dumps(row, ensure_ascii=False) + "\n")
        handle.flush()

    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        waiting = []
        for condition in args.conditions:
            jobs = [(q, run) for run in range(1, args.runs + 1) for q in questions
                    if (condition, q["id"], run, args.model, args.effort) not in done]
            waiting.append(pool.submit(run_condition, condition, jobs, args, rows, write))
        for item in waiting:
            item.result()
    handle.close()
    summary([r for r in rows if r.get("wording", "guided") == args.wording and r["model"] == args.model and r["effort"] == args.effort], questions)
