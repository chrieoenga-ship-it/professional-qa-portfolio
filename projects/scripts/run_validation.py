"""Validate the bundled datasets from the command line and write the outputs to reports/.

    python scripts/run_validation.py

For each dataset (clean, defective) it writes:
  reports/<dataset>/validation_results.csv   every finding
  reports/<dataset>/defect_log.csv           the defect log
  reports/<dataset>/quality_summary.json     score, dimensions, rule summary, SQL comparison
  reports/<dataset>/validation_report.html   consolidated report
  reports/<dataset>/sql_results.csv          raw SQL query results
and reports/customers_defective.db, a SQLite database you can open in any SQLite tool
(it is excluded from Git by .gitignore).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src import database, report  # noqa: E402
from src.data_loader import load_rules  # noqa: E402
from src.pipeline import MANIFEST, analyse  # noqa: E402


def main() -> int:
    rules = load_rules()
    ok = True
    for key, label, manifest in [("clean", "Clean sample", None), ("defective", "Defective sample", MANIFEST)]:
        a = analyse(ROOT / "data" / f"{key}_customers.csv", label, rules, manifest_path=manifest)
        out = ROOT / "reports" / key
        out.mkdir(parents=True, exist_ok=True)
        a.findings.to_csv(out / "validation_results.csv", index=False)
        a.defect_log.to_csv(out / "defect_log.csv", index=False)
        a.sql_results.to_csv(out / "sql_results.csv", index=False)
        (out / "quality_summary.json").write_text(
            report.summary_json(label, a.score, a.rules_table, a.sql_comparison, a.load_info()), encoding="utf-8")
        (out / "validation_report.html").write_text(
            report.html_report(label, a.score, a.rules_table, a.defect_log, a.sql_comparison), encoding="utf-8")
        match = bool(a.sql_comparison["match"].all())
        ok &= match
        print(f"{label}: {a.score['records']} records, {a.score['valid_records']} valid, {len(a.findings)} findings, "
              f"score {a.score['score']}, SQL matches Python on all rules: {match}")
    db = ROOT / "reports" / "customers_defective.db"
    db.unlink(missing_ok=True)
    from src.data_loader import load_csv
    database.validate_with_sql(load_csv(ROOT / "data" / "defective_customers.csv", rules)[0], rules, db_path=db)
    print(f"SQLite database written to {db.relative_to(ROOT)}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
