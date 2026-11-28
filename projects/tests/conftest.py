"""Shared fixtures: the rules, the bundled datasets, and a builder for small test DataFrames."""
from __future__ import annotations

import io
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.data_loader import load_csv, load_rules  # noqa: E402
from src.validators import validate  # noqa: E402

VALID_ROW = {"customer_id": "CUST-00001", "first_name": "Amina", "last_name": "Okafor",
             "email": "amina.okafor1@example.com", "phone": "+254 712345678", "age": "34", "gender": "Female",
             "country": "Kenya", "city": "Nairobi", "registration_date": "2023-05-14", "account_status": "Active",
             "annual_income": "54000.00"}


@pytest.fixture(scope="session")
def rules():
    return load_rules()


@pytest.fixture(scope="session")
def clean(rules):
    return load_csv(ROOT / "data" / "clean_customers.csv", rules)[0]


@pytest.fixture(scope="session")
def defective(rules):
    return load_csv(ROOT / "data" / "defective_customers.csv", rules)[0]


def make_df(*overrides: dict, rules=None) -> pd.DataFrame:
    """Build a text DataFrame through the real loader: one row per override dict, starting from VALID_ROW.
    Each row gets a unique ID and email unless the override sets them."""
    rows = []
    for i, o in enumerate(overrides or ({},), 1):
        r = dict(VALID_ROW, customer_id=f"CUST-{i:05d}", email=f"amina.okafor{i}@example.com")
        r.update(o)
        rows.append(r)
    buf = io.StringIO()
    pd.DataFrame(rows, columns=list(VALID_ROW)).to_csv(buf, index=False)
    return load_csv(buf.getvalue().encode("utf-8"), rules or load_rules())[0]


def findings_for(df, rules, rule=None):
    f = validate(df, rules)
    return f if rule is None else f[f["rule"] == rule]


def pytest_configure(config):
    """Keep the pytest-html environment table to Python, platform and packages (no machine variables)."""
    try:
        from pytest_metadata.plugin import metadata_key
    except ImportError:
        return
    meta = config.stash[metadata_key]
    for key in [k for k in meta if k not in ("Python", "Platform", "Packages", "Plugins")]:
        meta.pop(key)
    meta["Project"] = "Data Validation Dashboard (portfolio project 04)"


def pytest_html_report_title(report):
    report.title = "Data Validation Dashboard · test execution report"
