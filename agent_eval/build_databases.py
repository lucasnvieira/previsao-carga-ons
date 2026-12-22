"""Builds one small database per condition, so the agent only sees what that condition allows.

    A  the ONS files as published: names, types and the descriptions of the ONS data dictionary
    B  gold tables, with the descriptions and the aggregation rule of each column
    C  the same gold as B, read through MetricFlow

All three stop at the same cut of the published run. Nothing in the catalogs was written for the test.
"""
import argparse
import json
import pathlib

import duckdb

# Copied from DicionarioDados_Carga_Energia_Mensal.json and DicionarioDados_CurvaCarga.json, in the ONS bucket.
DICTIONARY = {
    "id_subsistema": "Código do Subsistema",
    "nom_subsistema": "Nome do Subsistema",
    "din_instante": "Data de referência",
    "val_cargaenergiamwmed": "Valor da Carga de Energia, em MWmed",
    "val_cargaenergiahomwmed": "Valor da Carga de Energia, em MWmed",
}
GOLD = ["subsystem_monthly_load", "sin_monthly_load", "sin_annual_load", "subsystem_hourly_load", "sin_hourly_load",
        "official_projection_monthly", "official_projection_annual"]
SPINE = "metricflow_time_spine"  # MetricFlow needs it to group by date


def new_database(out, condition):
    # dbt names the database after the file, and MetricFlow looks for "warehouse".
    path = out / condition / "warehouse.duckdb"
    path.parent.mkdir(exist_ok=True)
    path.unlink(missing_ok=True)
    return duckdb.connect(str(path)), path


def columns_of(con, schema, table):
    return con.execute("SELECT column_name, data_type FROM information_schema.columns WHERE table_catalog = current_database() "
                       "AND table_schema = ? AND table_name = ? ORDER BY ordinal_position", [schema, table]).fetchall()


def build_raw(out, raw, cut):
    con, path = new_database(out, "A")
    con.execute("CREATE SCHEMA ons")
    con.execute(f"CREATE TABLE ons.carga_mensal AS SELECT * FROM read_parquet('{raw.as_posix()}/CARGA_MENSAL.parquet')")
    # Same cut as the gold: months published after it go back to the zero that ONS writes before publishing.
    con.execute("UPDATE ons.carga_mensal SET val_cargaenergiamwmed = '0' WHERE din_instante >= CAST(? AS DATE) + INTERVAL 1 MONTH",
                [cut["load_until"]])
    con.execute(f"CREATE TABLE ons.curva_carga AS SELECT * FROM read_parquet('{raw.as_posix()}/CURVA_CARGA_*.parquet', union_by_name = true) "
                "WHERE din_instante < CAST(? AS DATE) + INTERVAL 1 MONTH", [cut["hourly_until"]])
    catalog = [{"table": f"ons.{table}", "description": text,
                "columns": [{"name": n, "type": t, "description": DICTIONARY[n]} for n, t in columns_of(con, "ons", table)]}
               for table, text in (("carga_mensal", "Carga de Energia Mensal"), ("curva_carga", "Curva de Carga Horária"))]
    con.close()
    return catalog, path


def build_gold(out, condition, warehouse, manifest):
    con, path = new_database(out, condition)
    con.execute(f"ATTACH '{warehouse}' AS src (READ_ONLY)")
    con.execute("CREATE SCHEMA gold")
    models = {n["name"]: n for n in manifest["nodes"].values() if n["resource_type"] == "model"}
    catalog = []
    for table in GOLD + ([SPINE] if condition == "C" else []):
        con.execute(f"CREATE TABLE gold.{table} AS SELECT * FROM src.gold.{table}")
        docs = models[table]["columns"]
        columns = [{"name": n, "type": t, "description": docs[n]["description"], "aggregation": docs[n]["config"]["meta"]["aggregation"]}
                   for n, t in columns_of(con, "gold", table)] if table in GOLD else []
        catalog.append({"table": f"gold.{table}", "columns": columns, "description": models[table]["description"]})
    con.execute("DETACH src")
    con.close()
    return catalog, path


if __name__ == "__main__":
    root = pathlib.Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--raw", type=pathlib.Path, default=root / "data" / "raw")
    parser.add_argument("--warehouse", default=root / "data" / "warehouse.duckdb")
    parser.add_argument("--manifest", type=pathlib.Path, default=root / "dbt" / "target" / "manifest.json")
    parser.add_argument("--out", type=pathlib.Path, default=root / "data" / "agent_eval")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    # The cut is the one the gold was built with, read from the dbt project.
    project = (root / "dbt" / "dbt_project.yml").read_text(encoding="utf-8")
    cut = {name: project.split(f'{name}: "')[1].split('"')[0] for name in ("load_until", "hourly_until")}
    built = {"A": build_raw(args.out, args.raw, cut)}
    for condition in "BC":
        built[condition] = build_gold(args.out, condition, args.warehouse, manifest)
    for condition, (catalog, path) in built.items():
        (args.out / f"{condition}.json").write_text(json.dumps(catalog, ensure_ascii=False, indent=1), encoding="utf-8")
        print(condition, len(catalog), "tables,", path.stat().st_size // 2**20, "MB")
