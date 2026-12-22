"""Prepares everything the test needs, from the public data to the three databases, and checks the answer key.

    python agent_eval/prepare.py

Run it from the root of the repository, with requirements-dbt.txt installed. No AI involved.
"""
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent


def run(*command, cwd=ROOT):
    print(">", *command, flush=True)
    subprocess.run(command, cwd=cwd, check=True, env={**os.environ, "PYTHONUTF8": "1"})


if __name__ == "__main__":
    run(sys.executable, "src/download.py", "--first-hourly-year", "2000")
    run("dbt", "build", "--profiles-dir", ".", cwd=ROOT / "dbt")
    run(sys.executable, "agent_eval/build_databases.py")
    run(sys.executable, "agent_eval/check_answer_key.py")
