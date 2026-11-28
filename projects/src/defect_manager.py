"""Turns validation findings into a defect log.

Each finding becomes one defect with an ID, expected and actual result, a recommended
correction and a status. When the injected-defect manifest is supplied (the bundled sample
data), every defect is labelled with its origin: either the injected defect that caused it, or
"Not in injection manifest", meaning the validation run found something nobody planted.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

GUIDANCE: dict[str, tuple[str, str]] = {  # rule: (expected result, recommended correction)
    "R01_missing_required_value": ("A non-empty value", "Obtain the missing value from the source system or the customer"),
    "R01_missing_identifier": ("A unique customer ID (CUST-NNNNN)", "Assign the correct ID from the master customer list"),
    "R02_duplicate_record": ("Each record appears once", "Delete the duplicate record after confirming it is a copy"),
    "R03_duplicate_identifier": ("Each customer ID is unique", "Investigate both records; merge them or assign a new ID"),
    "R04_duplicate_email": ("Each email belongs to one customer", "Confirm the right owner and correct or merge the records"),
    "R05_invalid_email": ("A valid email such as name@domain.tld", "Correct the address with the customer"),
    "R06_invalid_phone": ("An international number: + and 8–15 digits", "Correct the number and store it in international format"),
    "R07_age_out_of_range": ("A whole number from 18 to 100", "Verify the date of birth and recalculate the age"),
    "R08_invalid_date": ("A real date in YYYY-MM-DD format", "Convert to ISO format or correct the impossible date"),
    "R09_invalid_category": ("One of the allowed values", "Map the value to an allowed category or correct it"),
    "R10_negative_value": ("A value of 0 or more", "Correct the sign or the value at source"),
    "R11_invalid_data_type": ("A value of the correct type and format", "Convert to the correct type (e.g. '35', '12500.00')"),
    "R12_inconsistent_formatting": ("Trimmed text in the standard letter case", "Trim whitespace and apply the standard case"),
    "R13_value_out_of_range": ("A value inside the allowed range", "Verify the value; correct data-entry or unit errors"),
    "R14_referential_integrity": ("A city that belongs to the stated country", "Correct the city or the country"),
    "R15_business_rule": ("A record that meets the business rules", "Correct the record or escalate to the data owner"),
}
LOG_COLUMNS = ["defect_id", "rule", "description", "category", "severity", "row_number", "affected_record",
               "affected_column", "expected_result", "actual_result", "recommended_correction", "status", "origin"]


def load_manifest(path: str | Path) -> dict[tuple[int, str, str], str]:
    """Map (row_number, column, rule) -> injection_id for every expected finding in the manifest."""
    m = pd.read_csv(path, dtype=str, keep_default_na=False)
    out = {}
    for r in m.itertuples():
        for item in r.expected_findings.split(";"):
            rule, col = item.split("@")
            out[(int(r.row_number), col, rule)] = r.injection_id
    return out


def build_defect_log(findings: pd.DataFrame, manifest: dict | None = None, default_origin: str = "Found in uploaded file") -> pd.DataFrame:
    rows = []
    order = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}
    f = findings.assign(_o=findings["severity"].map(order)).sort_values(["_o", "row_number", "rule"], kind="stable")
    for i, r in enumerate(f.itertuples(), 1):
        expected, fix = GUIDANCE[r.rule]
        if manifest is None:
            origin = default_origin
        else:
            inj = manifest.get((r.row_number, r.column, r.rule))
            origin = f"Injected sample defect ({inj})" if inj else "Not in injection manifest (found during validation)"
        rows.append({"defect_id": f"DEF-{i:04d}", "rule": r.rule, "description": r.description, "category": r.category,
                     "severity": r.severity, "row_number": r.row_number, "affected_record": r.record_id,
                     "affected_column": r.column, "expected_result": expected,
                     "actual_result": repr(r.invalid_value) if r.invalid_value.strip() != r.invalid_value or not r.invalid_value else r.invalid_value,
                     "recommended_correction": fix, "status": "Open", "origin": origin})
    return pd.DataFrame(rows, columns=LOG_COLUMNS)
