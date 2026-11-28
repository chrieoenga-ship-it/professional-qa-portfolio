"""Dataset-level tests: the clean data is clean, every injected defect is found and nothing else,
the score behaves as documented, and the data generator is deterministic."""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pandas as pd

from src import defect_manager, quality_score
from src.validators import rule_summary, validate

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data" / "injected_defects.csv"


def expected_findings() -> set[tuple[int, str, str]]:
    return set(defect_manager.load_manifest(MANIFEST))


def test_clean_dataset_has_1000_valid_records(clean, rules):
    assert len(clean) == 1000
    assert validate(clean, rules).empty


def test_defective_dataset_findings_match_injected_manifest_exactly(defective, rules):
    f = validate(defective, rules)
    got = {(int(r), c, rule) for r, c, rule in f[["row_number", "column", "rule"]].itertuples(index=False)}
    assert got == expected_findings()  # 100% recall and 100% precision against the manifest


def test_every_defect_type_from_the_brief_is_present():
    types = set(pd.read_csv(MANIFEST)["defect_type"])
    for t in ["Missing value", "Duplicate customer ID", "Duplicate email address", "Invalid email format",
              "Invalid phone number", "Negative age", "Unrealistic age", "Incorrect date format",
              "Invalid country name", "Invalid account status", "Incorrect data type", "Inconsistent capitalization",
              "Leading/trailing whitespace", "Invalid annual income", "Duplicate record"]:
        assert t in types, t


def test_quality_score_clean_is_100(clean, rules):
    s = quality_score.calculate(clean, validate(clean, rules), rules)
    assert s["score"] == 100.0 and s["invalid_records"] == 0


def test_quality_score_defective_matches_documented_formula(defective, rules):
    f = validate(defective, rules)
    s = quality_score.calculate(defective, f, rules)
    w = rules["quality_score"]["weights"]
    recomputed = 100 * sum(w[k] * (1 - s["dimensions"][k]["failed"] / s["records"]) for k in w)
    assert abs(s["score"] - round(recomputed, 1)) < 1e-9
    assert s["invalid_records"] == f["row_number"].nunique()
    assert s["valid_records"] + s["invalid_records"] == len(defective)
    assert 0 < s["score"] < 100


def test_score_weights_sum_to_one(rules):
    assert abs(sum(rules["quality_score"]["weights"].values()) - 1) < 1e-9


def test_defect_log_has_required_fields_and_origins(defective, rules):
    log = defect_manager.build_defect_log(validate(defective, rules), defect_manager.load_manifest(MANIFEST))
    for col in ["defect_id", "description", "category", "severity", "affected_record", "affected_column",
                "expected_result", "actual_result", "recommended_correction", "status"]:
        assert log[col].astype(str).str.len().gt(0).all(), col
    assert log["defect_id"].is_unique
    assert set(log["severity"]) == {"Critical", "High", "Medium", "Low"}
    assert log["origin"].str.startswith("Injected sample defect").all()


def test_defect_log_marks_unplanned_findings(rules, defective):
    f = validate(defective, rules)
    log = defect_manager.build_defect_log(f, manifest={})  # empty manifest: nothing was planted
    assert log["origin"].str.startswith("Not in injection manifest").all()


def test_rule_summary_pass_fail(clean, defective, rules):
    assert (rule_summary(validate(clean, rules), rules, len(clean))["status"] == "PASS").all()
    s = rule_summary(validate(defective, rules), rules, len(defective)).set_index("rule")
    assert s.loc["R05_invalid_email", "status"] == "FAIL" and s.loc["R05_invalid_email", "failures"] == 8


def test_generator_is_deterministic(tmp_path):
    spec = importlib.util.spec_from_file_location("gen", ROOT / "scripts" / "generate_data.py")
    gen = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gen)
    gen.main(tmp_path)
    for name in ["clean_customers.csv", "defective_customers.csv", "injected_defects.csv"]:
        # compare content, ignoring line endings (Git on Windows may check files out with CRLF)
        fresh = (tmp_path / name).read_bytes().replace(b"\r\n", b"\n")
        committed = (ROOT / "data" / name).read_bytes().replace(b"\r\n", b"\n")
        assert fresh == committed, name
