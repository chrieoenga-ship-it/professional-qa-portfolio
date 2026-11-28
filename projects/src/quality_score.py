"""Transparent data quality score.

The score is a weighted average of four dimension scores. Each dimension is the share of records
that have no problem of that kind:

  completeness = records with every required field filled / records              (R01)
  uniqueness   = records not flagged as a duplicate / records                    (R02, R03, R04)
  validity     = records with no format, type, range, category, referential
                 or business-rule failure / records                              (R05-R11, R13-R15)
  consistency  = records with no whitespace or letter-case problem / records     (R12)

  overall = 100 x (w_completeness x completeness + w_uniqueness x uniqueness
                   + w_validity x validity + w_consistency x consistency)

Weights live in config/validation_rules.json (quality_score.weights). The weighting is a
project-specific choice made for this portfolio; it is not an industry standard. Every input
to the calculation is returned so it can be shown next to the score.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

UNIQUENESS_RULES = {"R02_duplicate_record", "R03_duplicate_identifier", "R04_duplicate_email"}
COMPLETENESS_RULES = {"R01_missing_required_value", "R01_missing_identifier"}
CONSISTENCY_RULES = {"R12_inconsistent_formatting"}


def calculate(df: pd.DataFrame, findings: pd.DataFrame, rules: dict) -> dict:
    n = len(df)
    weights = rules["quality_score"]["weights"]
    if n == 0:
        return {"records": 0, "valid_records": 0, "invalid_records": 0, "total_findings": 0, "score": None,
                "dimensions": {}, "weights": weights, "note": "No records, so no score can be calculated."}
    f = findings
    groups = {"completeness": COMPLETENESS_RULES, "uniqueness": UNIQUENESS_RULES, "consistency": CONSISTENCY_RULES}
    groups["validity"] = set(f["rule"]) - COMPLETENESS_RULES - UNIQUENESS_RULES - CONSISTENCY_RULES
    dims = {}
    for name in ["completeness", "uniqueness", "validity", "consistency"]:
        failed = int(f[f["rule"].isin(groups[name])]["row_number"].nunique())
        dims[name] = {"value": 1 - failed / n, "failed": failed, "checked": n, "unit": "records"}
    keys = list(dims)
    score = 100 * float(np.average([dims[k]["value"] for k in keys], weights=[weights[k] for k in keys]))
    invalid_records = int(f["row_number"].nunique())
    for d in dims.values():
        d["value"] = round(d["value"], 4)
    return {
        "records": n, "valid_records": n - invalid_records, "invalid_records": invalid_records,
        "valid_record_rate": round((n - invalid_records) / n, 4), "total_findings": int(len(f)),
        "score": round(score, 1), "dimensions": dims, "weights": weights,
        "formula": "100 × Σ(weight × dimension score)",
        "note": rules["quality_score"]["note"],
    }
