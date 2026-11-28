"""Generate docs/validation_rules.md and docs/defect_report.md from the config and the latest run.

    python scripts/run_validation.py   # first, to refresh reports/
    python scripts/build_docs.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.data_loader import load_rules  # noqa: E402
from src.defect_manager import GUIDANCE  # noqa: E402
from src.validators import RULES  # noqa: E402

# Problems found in this project's own code while building and testing it (not injected sample defects).
EXECUTION_DEFECTS = [
    ("EXE-01", "Quality score overstated data quality", "Design", "High", "src/quality_score.py",
     "A score that drops in proportion to the share of records with problems",
     "Per-cell scoring gave the defective sample 99.5/100 although 102 of 1,003 records (10%) had a problem",
     "Changed every dimension to a per-record measure (now 97.0) and documented why", "Fixed"),
    ("EXE-02", "Malformed CSV files were accepted silently", "Functional", "High", "src/data_loader.py",
     "A clear error naming the line with the wrong number of fields",
     "An unterminated quote swallowed the rest of the file into one field; short rows were padded with empty values",
     "Added a strict structural check with the csv module before loading; 3 new tests", "Fixed"),
    ("EXE-03", "Test expected only compared SQL queries", "Test code", "Low", "tests/test_database.py",
     "Single-rule SQL tests ignore the informational summary query",
     "test_individual_sql_rules failed for income because summary_invalid_income also returned the row",
     "Filtered the assertion to the compared queries", "Fixed"),
    ("EXE-04", "Deprecated Streamlit parameter in use", "Maintainability", "Medium", "app.py",
     "No deprecated API calls", "Streamlit warned that use_container_width will be removed (seen in AppTest output)",
     "Replaced all 20 uses with width='stretch'", "Fixed"),
    ("EXE-05", "Chart labels clipped or hard to read", "UI", "Low", "app.py (Overview charts)",
     "All bar labels fully visible", "The 'FAIL · 16' label was cut off and distribution labels were rotated 45°",
     "Added axis headroom and switched the distribution chart to horizontal bars", "Fixed"),
    ("EXE-06", "Download file names were malformed", "UI", "Low", "app.py (Reports page)",
     "Readable names such as defective_sample_defect_log.csv",
     "Names were built from the label: defective_sample__1_003_records_defect_log.csv",
     "Use a fixed stem for samples and the uploaded file's own name for uploads", "Fixed"),
    ("EXE-07", "Clean-vs-defective comparison table cut off", "UI", "Low", "app.py (Data explorer)",
     "All 12 fields visible", "Only 10 of 12 fields were visible without scrolling the table",
     "Sized the table to its row count", "Fixed"),
    ("EXE-08", "Test report exposed a machine environment variable", "Privacy/hygiene", "Low", "tests/conftest.py",
     "Only Python, platform and package versions in the report", "pytest-html listed JAVA_HOME from the build machine",
     "Trim the metadata table in pytest_configure", "Fixed"),
    ("EXE-09", "Determinism test would fail after a Windows checkout", "Portability", "Medium",
     "tests/test_data_quality.py, .gitattributes",
     "The test passes on any platform when the data is unchanged",
     "The test compared bytes, so Git's CRLF conversion on Windows would make identical data look different "
     "(found by review; reproduced by converting the CSVs to CRLF)",
     "Compare content ignoring line endings; .gitattributes keeps CSVs in LF; re-ran with CRLF files: 158 passed", "Fixed"),
]


def md_table(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for row in df.itertuples(index=False):
        out.append("| " + " | ".join(str(v).replace("|", "\\|").replace("\n", " ") for v in row) + " |")
    return "\n".join(out)


def rules_doc(rules: dict) -> str:
    r = rules["ranges"]
    params = {
        "R01_missing_required_value": "Required: " + ", ".join(c for c in rules["required_fields"] if c != "customer_id"),
        "R01_missing_identifier": "customer_id",
        "R02_duplicate_record": "All 12 columns identical (raw values)",
        "R03_duplicate_identifier": "customer_id, trimmed",
        "R04_duplicate_email": "email, trimmed, case-insensitive",
        "R05_invalid_email": f"Pattern `{rules['formats']['email']}`",
        "R06_invalid_phone": f"After removing spaces/hyphens: `{rules['formats']['phone']}`",
        "R07_age_out_of_range": f"{r['age']['min']}–{r['age']['max']} (non-negative whole numbers only)",
        "R08_invalid_date": "YYYY-MM-DD and a real calendar date",
        "R09_invalid_category": "gender, country, account_status, case-insensitive",
        "R10_negative_value": "age, annual_income below 0",
        "R11_invalid_data_type": "age whole number; annual_income decimal; customer_id `CUST-NNNNN`",
        "R12_inconsistent_formatting": "Whitespace (all columns); capitalisation (names, city, categories); lower-case email",
        "R13_value_out_of_range": f"annual_income ≤ {r['annual_income']['max']:,}; registration_date ≥ {r['registration_date']['min']}",
        "R14_referential_integrity": "city must belong to country (config country_cities)",
        "R15_business_rule": f"registration_date ≤ {rules['as_of_date']} (extract date); Active accounts need a phone",
    }
    df = pd.DataFrame([{"Rule": k, "Category": v[0], "What it checks": v[1], "Parameters": params[k],
                        "Severity": rules["severity"][k], "Expected": GUIDANCE[k][0]} for k, v in RULES.items()])
    return f"""# Validation rules

All rules are implemented in `src/validators.py` and parameterised by `config/validation_rules.json`.
Eleven of them are also implemented in SQL (`sql/validation_queries.sql`) and compared with the Python results.

{md_table(df)}

## How rules avoid double counting
- Values are **trimmed** before format, range and category checks. Stray whitespace is reported once, as R12.
- Category checks **ignore letter case**. `active` is a formatting issue (R12), not an invalid status.
- **Empty** values are reported only by R01, and only for required fields. Optional fields (`gender`, `annual_income`, and `phone` for non-active accounts) may be empty.
- Range checks (R07, R10, R13) run only on values that parsed as numbers or dates. Anything else is R11 or R08.
- R14 runs only when the country is valid and the city is present.
- For duplicates (R02–R04), the **first occurrence is the original** and later ones are flagged.

## Changing the rules
Edit `config/validation_rules.json`: required fields, formats, ranges, allowed categories, country/city
reference data, business-rule switches, severities and score weights. Both the Python validators and
the SQL queries read the same values (SQL through named parameters and reference tables).
Tests in `tests/test_validators.py::test_rules_are_configurable` and `tests/test_database.py::test_sql_parameters_come_from_config` prove this.
"""


def defect_doc() -> str:
    log = pd.read_csv(ROOT / "reports" / "defective" / "defect_log.csv", dtype=str, keep_default_na=False)
    summary = json.loads((ROOT / "reports" / "defective" / "quality_summary.json").read_text(encoding="utf-8"))
    sev = log["severity"].value_counts().reindex(["Critical", "High", "Medium", "Low"], fill_value=0)
    cat = log["category"].value_counts()
    examples = pd.concat([log[log["severity"] == s].head(3) for s in ["Critical", "High", "Medium", "Low"]])
    ex = examples[["defect_id", "severity", "category", "affected_record", "affected_column", "description",
                   "expected_result", "actual_result", "recommended_correction", "status", "origin"]]
    exe = pd.DataFrame(EXECUTION_DEFECTS, columns=["ID", "Description", "Category", "Severity", "Affected component",
                                                   "Expected result", "Actual result", "Correction", "Status"])
    origin_counts = log["origin"].str.replace(r" \(INJ-\d+\)", "", regex=True).value_counts()
    return f"""# Defect report

This project has two different kinds of defect, and they're kept apart:

1. **Injected sample defects.** Data-quality problems deliberately planted in `data/defective_customers.csv`, each listed in `data/injected_defects.csv`. The validation engine's job is to find them.
2. **Defects discovered during execution.** Real problems found in this project's own code while building and testing it. They're listed in section 2.

## 1. Data defects found in the defective sample

Source: `reports/defective/defect_log.csv`, produced by `python scripts/run_validation.py`. The dashboard's Reports page produces the same file.

- **{len(log)} defects** in **{summary['quality']['invalid_records']} of {summary['quality']['records']} records** (data quality score {summary['quality']['score']}/100)
- **By severity:** {', '.join(f'{k} {v}' for k, v in sev.items())}
- **By category:** {', '.join(f'{k} {v}' for k, v in cat.items())}
- **Origin:** {', '.join(f'{k}: {v}' for k, v in origin_counts.items())}

Every one of the 102 injected defects was detected. They produced 108 findings, because each of the 3 exact duplicate records also repeats an ID and an email. The run found nothing that wasn't planted, and the clean sample produced 0 findings. `tests/test_data_quality.py` checks both on every run.

### Examples by severity (first 3 of each)

{md_table(ex)}

The full log, with expected and actual result, recommended correction, status and origin for all {len(log)} defects, is in `reports/defective/defect_log.csv` and `reports/defective/validation_report.html`.

## 2. Defects discovered during execution (this project's own code)

These were found by the test suite, by running the dashboard in a browser, or by reviewing its output. All are fixed and the fixes were re-tested.

{md_table(exe)}
"""


def main() -> None:
    rules = load_rules()
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / "validation_rules.md").write_text(rules_doc(rules), encoding="utf-8")
    (ROOT / "docs" / "defect_report.md").write_text(defect_doc(), encoding="utf-8")
    print("docs/validation_rules.md and docs/defect_report.md written")


if __name__ == "__main__":
    main()
