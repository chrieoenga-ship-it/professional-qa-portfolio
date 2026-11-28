"""Reusable data validation rules.

Each check takes the text DataFrame from ``data_loader.load_csv`` and the rules from
``config/validation_rules.json``, and returns a list of ``Finding`` objects. A finding is one
failed rule for one cell (or one row, for whole-record rules).

Design choices that keep findings precise and non-overlapping:
* Values are trimmed before format, range and category checks, so stray whitespace is reported
  once, as a formatting issue, instead of also making the value look invalid.
* Category checks ignore letter case; a value with the wrong case is a formatting issue.
* Empty values are only reported by the missing-value rule (when the field is required).
* Range checks run only on values that parsed as numbers or dates; others are type/format errors.
* For duplicates, the first occurrence is treated as the original and later ones are flagged.
"""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from datetime import date, datetime

import pandas as pd

RULES: dict[str, tuple[str, str]] = {  # rule id: (category, what it checks)
    "R01_missing_required_value": ("Completeness", "Required field is empty"),
    "R01_missing_identifier": ("Completeness", "Customer ID is empty"),
    "R02_duplicate_record": ("Uniqueness", "Entire record repeats an earlier record"),
    "R03_duplicate_identifier": ("Uniqueness", "Customer ID repeats an earlier record"),
    "R04_duplicate_email": ("Uniqueness", "Email address repeats an earlier record"),
    "R05_invalid_email": ("Validity", "Email address format is invalid"),
    "R06_invalid_phone": ("Validity", "Phone number format is invalid"),
    "R07_age_out_of_range": ("Range", "Age is outside the allowed range"),
    "R08_invalid_date": ("Validity", "Date is not a real date in YYYY-MM-DD format"),
    "R09_invalid_category": ("Validity", "Value is not one of the allowed categories"),
    "R10_negative_value": ("Range", "Numeric value is negative"),
    "R11_invalid_data_type": ("Data type", "Value has the wrong data type or identifier format"),
    "R12_inconsistent_formatting": ("Consistency", "Whitespace or letter case is inconsistent"),
    "R13_value_out_of_range": ("Range", "Value is outside the allowed range"),
    "R14_referential_integrity": ("Referential integrity", "City does not belong to the stated country"),
    "R15_business_rule": ("Business rule", "Record breaks a business rule"),
}
INT_RE = re.compile(r"^-?\d+$")
DEC_RE = re.compile(r"^-?\d+(\.\d+)?$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


@dataclass
class Finding:
    rule: str
    record_id: str
    row_number: int
    column: str
    invalid_value: str
    description: str
    severity: str
    category: str
    status: str = "FAIL"

    def as_dict(self) -> dict:
        return asdict(self)


def _finding(rules, rule, df, row, column, value, description) -> Finding:
    cid = df.at[row, rules["id_column"]].strip() or "(missing)"
    return Finding(rule=rule, record_id=cid, row_number=int(row), column=column, invalid_value=value,
                   description=description, severity=rules["severity"][rule], category=RULES[rule][0])


def _values(df: pd.DataFrame, column: str):
    """Yield (row, raw, trimmed) for non-empty cells of a column."""
    for row, raw in df[column].items():
        v = raw.strip()
        if v:
            yield row, raw, v


def parse_date(value: str, fmt: str) -> date | None:
    if not DATE_RE.match(value):
        return None
    try:
        return datetime.strptime(value, fmt).date()
    except ValueError:
        return None


# ----------------------------------------------------------------------------- checks
def check_missing(df, rules):
    out = []
    for col in rules["required_fields"]:
        for row, raw in df[col].items():
            if not raw.strip():
                rule = "R01_missing_identifier" if col == rules["id_column"] else "R01_missing_required_value"
                out.append(_finding(rules, rule, df, row, col, raw, f"Required field '{col}' is empty"))
    return out


def check_duplicate_records(df, rules):
    cols = rules["expected_columns"]
    dup = df.duplicated(subset=cols, keep="first")
    out = []
    for row in df.index[dup]:
        first = df.index[(df[cols] == df.loc[row, cols]).all(axis=1)][0]
        out.append(_finding(rules, "R02_duplicate_record", df, row, "*", "(entire record)",
                            f"Record is an exact copy of record {first}"))
    return out


def _duplicates(df, rules, column, key, rule, label):
    seen: dict[str, int] = {}
    out = []
    for row, raw, v in _values(df, column):
        k = key(v)
        if k in seen:
            out.append(_finding(rules, rule, df, row, column, raw, f"{label} '{v}' already used by record {seen[k]}"))
        else:
            seen[k] = row
    return out


def check_duplicate_ids(df, rules):
    return _duplicates(df, rules, rules["id_column"], lambda v: v, "R03_duplicate_identifier", "Customer ID")


def check_duplicate_emails(df, rules):
    return _duplicates(df, rules, "email", str.lower, "R04_duplicate_email", "Email")


def check_email_format(df, rules):
    pat = re.compile(rules["formats"]["email"])
    return [_finding(rules, "R05_invalid_email", df, row, "email", raw, f"'{v}' is not a valid email address")
            for row, raw, v in _values(df, "email") if not pat.match(v)]


def check_phone_format(df, rules):
    pat, strip = re.compile(rules["formats"]["phone"]), rules["formats"]["phone_strip_chars"]
    out = []
    for row, raw, v in _values(df, "phone"):
        compact = v.translate(str.maketrans("", "", strip))
        if not pat.match(compact):
            out.append(_finding(rules, "R06_invalid_phone", df, row, "phone", raw,
                                f"'{v}' is not an international number (+ and 8–15 digits)"))
    return out


def check_data_types(df, rules):
    out = []
    for col, kind in rules["numeric_columns"].items():
        pat = INT_RE if kind == "integer" else DEC_RE
        for row, raw, v in _values(df, col):
            if not pat.match(v):
                out.append(_finding(rules, "R11_invalid_data_type", df, row, col, raw,
                                    f"'{v}' is not a valid {'whole number' if kind == 'integer' else 'number'}"))
    idpat = re.compile(rules["formats"]["customer_id"])
    for row, raw, v in _values(df, rules["id_column"]):
        if not idpat.match(v):
            out.append(_finding(rules, "R11_invalid_data_type", df, row, rules["id_column"], raw,
                                f"'{v}' does not match the identifier format CUST-NNNNN"))
    return out


def _numbers(df, rules, col):
    pat = INT_RE if rules["numeric_columns"][col] == "integer" else DEC_RE
    for row, raw, v in _values(df, col):
        if pat.match(v):
            yield row, raw, float(v)


def check_negative_values(df, rules):
    return [_finding(rules, "R10_negative_value", df, row, col, raw, f"{col} cannot be negative ({n:g})")
            for col in rules["numeric_columns"] for row, raw, n in _numbers(df, rules, col) if n < 0]


def check_age_range(df, rules):
    lo, hi = rules["ranges"]["age"]["min"], rules["ranges"]["age"]["max"]
    return [_finding(rules, "R07_age_out_of_range", df, row, "age", raw, f"Age {n:g} is outside {lo}–{hi}")
            for row, raw, n in _numbers(df, rules, "age") if n >= 0 and not lo <= n <= hi]


def check_value_ranges(df, rules):
    out = []
    r = rules["ranges"]["annual_income"]
    for row, raw, n in _numbers(df, rules, "annual_income"):
        if n >= 0 and n > r["max"]:
            out.append(_finding(rules, "R13_value_out_of_range", df, row, "annual_income", raw,
                                f"Annual income {n:,.2f} exceeds the maximum {r['max']:,}"))
    earliest = date.fromisoformat(rules["ranges"]["registration_date"]["min"])
    for col in rules["date_columns"]:
        for row, raw, v in _values(df, col):
            d = parse_date(v, rules["formats"]["date_format"])
            if d and d < earliest:
                out.append(_finding(rules, "R13_value_out_of_range", df, row, col, raw, f"Date {v} is before {earliest}"))
    return out


def check_dates(df, rules):
    fmt = rules["formats"]["date_format"]
    return [_finding(rules, "R08_invalid_date", df, row, col, raw, f"'{v}' is not a real date in YYYY-MM-DD format")
            for col in rules["date_columns"] for row, raw, v in _values(df, col) if parse_date(v, fmt) is None]


def check_categories(df, rules):
    out = []
    for col, allowed in rules["categorical"].items():
        lower = {a.lower() for a in allowed}
        for row, raw, v in _values(df, col):
            if v.lower() not in lower:
                out.append(_finding(rules, "R09_invalid_category", df, row, col, raw,
                                    f"'{v}' is not an allowed {col.replace('_', ' ')}"))
    return out


def check_formatting(df, rules):
    canon = {col: {a.lower(): a for a in allowed} for col, allowed in rules["categorical"].items()}
    out = []
    for col in [c for c in rules["expected_columns"] if c in df.columns]:
        for row, raw, v in _values(df, col):
            problems = []
            if raw != v:
                problems.append("leading/trailing whitespace")
            if col in rules["name_columns"] and len(v) > 1 and (v.islower() or v.isupper() or v[0].islower()):
                problems.append("inconsistent capitalisation")
            if col in canon and v.lower() in canon[col] and v != canon[col][v.lower()]:
                problems.append(f"should be written '{canon[col][v.lower()]}'")
            if col in rules["lowercase_columns"] and v != v.lower():
                problems.append("should be lower case")
            if problems:
                out.append(_finding(rules, "R12_inconsistent_formatting", df, row, col, raw,
                                    f"{col}: " + "; ".join(problems)))
    return out


def check_referential_integrity(df, rules):
    ref = {c.lower(): {city.casefold() for city in cities} for c, cities in rules["country_cities"].items()}
    out = []
    for row in df.index:
        country, city = df.at[row, "country"].strip(), df.at[row, "city"].strip()
        if country.lower() in ref and city and city.casefold() not in ref[country.lower()]:
            out.append(_finding(rules, "R14_referential_integrity", df, row, "city", df.at[row, "city"],
                                f"City '{city}' is not a recognised city of {country}"))
    return out


def check_business_rules(df, rules):
    out = []
    br, fmt = rules["business_rules"], rules["formats"]["date_format"]
    as_of = date.fromisoformat(rules["as_of_date"])
    if br.get("registration_not_in_future"):
        for row, raw, v in _values(df, "registration_date"):
            d = parse_date(v, fmt)
            if d and d > as_of:
                out.append(_finding(rules, "R15_business_rule", df, row, "registration_date", raw,
                                    f"Registration date {v} is after the data extract date {as_of}"))
    if br.get("active_account_requires_phone"):
        for row in df.index:
            if df.at[row, "account_status"].strip().lower() == "active" and not df.at[row, "phone"].strip():
                out.append(_finding(rules, "R15_business_rule", df, row, "phone", df.at[row, "phone"],
                                    "Active accounts must have a phone number"))
    return out


CHECKS = [check_missing, check_duplicate_records, check_duplicate_ids, check_duplicate_emails, check_email_format,
          check_phone_format, check_data_types, check_negative_values, check_age_range, check_value_ranges,
          check_dates, check_categories, check_formatting, check_referential_integrity, check_business_rules]
FINDING_COLUMNS = list(Finding.__dataclass_fields__)


def validate(df: pd.DataFrame, rules: dict) -> pd.DataFrame:
    """Run every check and return all findings as a DataFrame, sorted by record and rule."""
    findings = [f.as_dict() for check in CHECKS for f in check(df, rules)]
    out = pd.DataFrame(findings, columns=FINDING_COLUMNS)
    return out.sort_values(["row_number", "rule", "column"], kind="stable").reset_index(drop=True)


def rule_summary(findings: pd.DataFrame, rules: dict, total_records: int) -> pd.DataFrame:
    """One line per rule: how many records were checked, how many failed, PASS/FAIL."""
    rows = []
    for rule, (category, what) in RULES.items():
        f = findings[findings["rule"] == rule]
        rows.append({"rule": rule, "category": category, "checks": what, "severity": rules["severity"][rule],
                     "records_checked": total_records, "failures": len(f),
                     "records_affected": f["row_number"].nunique(), "status": "FAIL" if len(f) else "PASS"})
    return pd.DataFrame(rows)
