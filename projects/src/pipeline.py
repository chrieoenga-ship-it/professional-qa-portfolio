"""One function that runs the whole validation for a file: load, validate, score, defect log, SQL check.
Used by the dashboard and by scripts/run_validation.py so both produce identical results."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path

import pandas as pd

from . import database, defect_manager, quality_score
from .data_loader import ROOT, LoadReport, load_csv, load_rules
from .validators import rule_summary, validate

MANIFEST = ROOT / "data" / "injected_defects.csv"


@dataclass
class Analysis:
    name: str
    data: pd.DataFrame
    load: LoadReport
    findings: pd.DataFrame
    rules_table: pd.DataFrame
    score: dict
    defect_log: pd.DataFrame
    sql_results: pd.DataFrame
    sql_comparison: pd.DataFrame

    def load_info(self) -> dict:
        return asdict(self.load)


def analyse(source, name: str, rules: dict | None = None, filename: str | None = None,
            manifest_path: str | Path | None = None) -> Analysis:
    rules = rules or load_rules()
    df, report = load_csv(source, rules, filename=filename)
    findings = validate(df, rules)
    manifest = defect_manager.load_manifest(manifest_path) if manifest_path else None
    log = defect_manager.build_defect_log(findings, manifest,
                                          default_origin="Found in uploaded file" if filename else "Found during validation")
    sql = database.validate_with_sql(df, rules)
    return Analysis(name=name, data=df, load=report, findings=findings,
                    rules_table=rule_summary(findings, rules, len(df)), score=quality_score.calculate(df, findings, rules),
                    defect_log=log, sql_results=sql, sql_comparison=database.compare(findings, sql))
