"""SQLite loading, SQL validation, and comparison with the Python validators."""
from __future__ import annotations

import re
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "sql" / "schema.sql"
QUERIES = ROOT / "sql" / "validation_queries.sql"

# SQL query name -> Python rules it should agree with
COMPARABLE = {
    "R01_missing_required": {"R01_missing_required_value", "R01_missing_identifier"},
    "R02_duplicate_record": {"R02_duplicate_record"},
    "R03_duplicate_identifier": {"R03_duplicate_identifier"},
    "R04_duplicate_email": {"R04_duplicate_email"},
    "R07_age_out_of_range": {"R07_age_out_of_range"},
    "R08_invalid_date": {"R08_invalid_date"},
    "R09_invalid_category": {"R09_invalid_category"},
    "R10_negative_value": {"R10_negative_value"},
    "R13_value_out_of_range": {"R13_value_out_of_range"},
    "R14_referential_integrity": {"R14_referential_integrity"},
    "R15_business_rule": {"R15_business_rule"},
}


def parse_queries(text: str) -> dict[str, str]:
    """Split the SQL file into {name: sql} on '-- name: <name>' markers."""
    parts = re.split(r"^-- name:\s*(\S+)\s*$", text, flags=re.MULTILINE)
    return {parts[i]: parts[i + 1].strip() for i in range(1, len(parts), 2)}


def connect(path: str | Path = ":memory:") -> sqlite3.Connection:
    return sqlite3.connect(str(path))


def load(conn: sqlite3.Connection, df: pd.DataFrame, rules: dict) -> None:
    """Create the schema and load the raw text data plus reference tables from the rules."""
    conn.executescript(SCHEMA.read_text(encoding="utf-8"))
    cols = rules["expected_columns"]
    conn.executemany(
        f"INSERT INTO customers (row_number, {', '.join(cols)}) VALUES ({', '.join('?' * (len(cols) + 1))})",
        [(int(i), *(df.at[i, c] for c in cols)) for i in df.index])
    conn.executemany("INSERT INTO ref_category VALUES (?, ?)",
                     [(col, v) for col, values in rules["categorical"].items() for v in values])
    conn.executemany("INSERT INTO ref_country_city VALUES (?, ?)",
                     [(c, city) for c, cities in rules["country_cities"].items() for city in cities])
    conn.executemany("INSERT INTO ref_required_field VALUES (?)", [(c,) for c in rules["required_fields"]])
    conn.commit()


def params(rules: dict) -> dict:
    r = rules["ranges"]
    return {"age_min": r["age"]["min"], "age_max": r["age"]["max"], "income_max": r["annual_income"]["max"],
            "min_date": r["registration_date"]["min"], "as_of_date": rules["as_of_date"]}


def run_queries(conn: sqlite3.Connection, rules: dict) -> pd.DataFrame:
    """Run every named query and return all rows with the query name."""
    queries = parse_queries(QUERIES.read_text(encoding="utf-8"))
    conn.executescript(queries.pop("setup"))
    p = params(rules)
    frames = []
    for name, sql in queries.items():
        needed = set(re.findall(r":(\w+)", sql))
        res = pd.read_sql_query(sql, conn, params={k: v for k, v in p.items() if k in needed})
        res.insert(0, "query", name)
        frames.append(res)
    out = pd.concat(frames, ignore_index=True)
    out["row_number"] = out["row_number"].astype(int)
    return out


def validate_with_sql(df: pd.DataFrame, rules: dict, db_path: str | Path = ":memory:") -> pd.DataFrame:
    conn = connect(db_path)
    try:
        load(conn, df, rules)
        return run_queries(conn, rules)
    finally:
        conn.close()


def compare(python_findings: pd.DataFrame, sql_results: pd.DataFrame) -> pd.DataFrame:
    """Compare Python and SQL results rule by rule on the set of (record, column) pairs."""
    rows = []
    for query, py_rules in COMPARABLE.items():
        py = {(int(r), c) for r, c in python_findings[python_findings["rule"].isin(py_rules)][["row_number", "column"]].itertuples(index=False)}
        sq = {(int(r), c) for r, c in sql_results[sql_results["query"] == query][["row_number", "column_name"]].itertuples(index=False)}
        rows.append({"rule": query, "python_findings": len(py), "sql_findings": len(sq), "match": py == sq,
                     "only_in_python": sorted(py - sq)[:5], "only_in_sql": sorted(sq - py)[:5]})
    return pd.DataFrame(rows)
