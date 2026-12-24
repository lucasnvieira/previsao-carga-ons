"""Loads the gold tables into the PostgreSQL that Grafana reads, and logs what changed since the last load.

    python src/download.py --first-hourly-year 2000
    cd dbt && dbt build --profiles-dir . --vars '{load_until: "2026-12-01", hourly_until: "2026-12-01"}'
    python grafana/load.py data/warehouse.duckdb

The --vars open the cut of the published report (requirements: duckdb, psycopg[binary]). Reads ONS_DB_PASSWORD
and GRAFANA_RO_PASSWORD, the same values of grafana/.env. Everything runs in one transaction: a load that fails
leaves the previous data on the screen.
"""
import argparse
import datetime as dt
import os
from pathlib import Path

import duckdb
import psycopg
from psycopg import sql

HERE = Path(__file__).resolve().parent
TABLES = {
    "sin_hourly": ("hour_start timestamp PRIMARY KEY, load_mw double precision NOT NULL",
                   "SELECT hour_start, load_mw FROM gold.sin_hourly_load WHERE hour_start >= '2024-01-01'"),
    "sin_monthly": ("month_start date PRIMARY KEY, is_published boolean NOT NULL, load_mwmed double precision",
                    "SELECT month_start, is_published, load_mwmed FROM gold.sin_monthly_load WHERE month_start >= '2024-01-01'"),
    "projection": ("month_start date PRIMARY KEY, projected_load_mwmed double precision NOT NULL",
                   "SELECT month_start, projected_load_mwmed FROM gold.official_projection_monthly"),
}


def load(warehouse: Path, files_at: dt.datetime) -> tuple:
    gold = duckdb.connect(str(warehouse), read_only=True)
    with psycopg.connect(host="127.0.0.1", port=5433, dbname="ons", user="ons", password=os.environ["ONS_DB_PASSWORD"]) as con:
        cur = con.cursor()
        cur.execute("CREATE SCHEMA IF NOT EXISTS monitor")
        cur.execute("CREATE TABLE IF NOT EXISTS monitor.loads (files_at timestamptz PRIMARY KEY, last_hour timestamp, new_hours int, revised_hours int)")
        for name, (columns, query) in TABLES.items():
            cur.execute(f"CREATE TABLE IF NOT EXISTS monitor.{name} ({columns})")
            cur.execute(f"CREATE TEMP TABLE new_{name} (LIKE monitor.{name}) ON COMMIT DROP")
            with cur.copy(f"COPY new_{name} FROM STDIN") as copy:
                for row in gold.execute(query).fetchall():
                    copy.write_row(row)
        # Revised: an hour that was already here and now has another value (0.5 MW or more).
        first = cur.execute("SELECT count(*) = 0 FROM monitor.sin_hourly").fetchone()[0]
        new, revised = cur.execute("""
            SELECT count(*) FILTER (WHERE o.hour_start IS NULL), count(*) FILTER (WHERE abs(n.load_mw - o.load_mw) >= 0.5)
            FROM new_sin_hourly n LEFT JOIN monitor.sin_hourly o USING (hour_start)""").fetchone()
        for name in TABLES:
            cur.execute(f"DELETE FROM monitor.{name}")
            cur.execute(f"INSERT INTO monitor.{name} SELECT * FROM new_{name}")
        cur.execute("""INSERT INTO monitor.loads SELECT %s, max(hour_start), %s, %s FROM monitor.sin_hourly
                       ON CONFLICT (files_at) DO NOTHING""", (files_at, None if first else new, None if first else revised))
        cur.execute((HERE / "views.sql").read_text(encoding="utf-8"))
        # Grafana sends to the database whatever SQL a panel holds, so its user can only read this schema.
        if not cur.execute("SELECT 1 FROM pg_roles WHERE rolname = 'grafana_ro'").fetchone():
            cur.execute("CREATE ROLE grafana_ro LOGIN")
        cur.execute(sql.SQL("ALTER ROLE grafana_ro PASSWORD {}").format(sql.Literal(os.environ["GRAFANA_RO_PASSWORD"])))
        cur.execute("ALTER ROLE grafana_ro SET default_transaction_read_only = on")
        cur.execute("ALTER ROLE grafana_ro SET statement_timeout = '10s'")
        cur.execute("GRANT USAGE ON SCHEMA monitor TO grafana_ro")
        cur.execute("GRANT SELECT ON ALL TABLES IN SCHEMA monitor TO grafana_ro")
        return cur.execute("SELECT last_hour, new_hours, revised_hours FROM monitor.loads WHERE files_at = %s", (files_at,)).fetchone()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("warehouse", type=Path)
    parser.add_argument("--files-at", type=dt.datetime.fromisoformat, help="when the ONS files were downloaded (default: now)")
    args = parser.parse_args()
    files_at = args.files_at or dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    last, new, revised = load(args.warehouse, files_at)
    print(f"last hour {last}, new hours {new}, revised hours {revised}")
