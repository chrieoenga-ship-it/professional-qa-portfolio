"""Unit tests for each validation rule: valid values pass, invalid values fail with the right details."""
from __future__ import annotations

import pytest

from conftest import findings_for, make_df


def test_valid_record_has_no_findings(rules):
    assert findings_for(make_df({}), rules).empty


def test_finding_has_all_required_fields(rules):
    f = findings_for(make_df({"email": "not-an-email"}), rules)
    row = f.iloc[0].to_dict()
    assert set(row) >= {"rule", "record_id", "column", "invalid_value", "description", "severity", "status"}
    assert row == {**row, "rule": "R05_invalid_email", "record_id": "CUST-00001", "column": "email",
                   "invalid_value": "not-an-email", "severity": "High", "status": "FAIL", "row_number": 1}


# ------------------------------------------------------------------ missing values
@pytest.mark.parametrize("column", ["first_name", "last_name", "email", "age", "country", "city",
                                    "registration_date", "account_status"])
def test_missing_required_field(rules, column):
    f = findings_for(make_df({column: ""}), rules)
    assert list(f["rule"]) == ["R01_missing_required_value"] and f.iloc[0]["column"] == column


def test_whitespace_only_counts_as_missing(rules):
    f = findings_for(make_df({"last_name": "   "}), rules)
    assert list(f["rule"]) == ["R01_missing_required_value"]


def test_missing_identifier_is_critical(rules):
    f = findings_for(make_df({"customer_id": ""}), rules)
    assert list(f["rule"]) == ["R01_missing_identifier"] and f.iloc[0]["severity"] == "Critical"
    assert f.iloc[0]["record_id"] == "(missing)"


@pytest.mark.parametrize("column", ["gender", "annual_income"])
def test_optional_fields_may_be_empty(rules, column):
    assert findings_for(make_df({column: ""}), rules).empty


def test_phone_optional_for_inactive_account(rules):
    assert findings_for(make_df({"phone": "", "account_status": "Inactive"}), rules).empty


# ------------------------------------------------------------------ duplicates
def test_duplicate_identifier_flags_later_record_only(rules):
    f = findings_for(make_df({}, {"customer_id": "CUST-00001"}), rules, "R03_duplicate_identifier")
    assert list(f["row_number"]) == [2]


def test_duplicate_email_is_case_and_space_insensitive(rules):
    df = make_df({"email": "a.b@example.com"}, {"email": " A.B@Example.com"})
    f = findings_for(df, rules, "R04_duplicate_email")
    assert list(f["row_number"]) == [2]


def test_exact_duplicate_record(rules):
    row = {"customer_id": "CUST-00009", "email": "x@example.com"}
    f = findings_for(make_df(row, row), rules)
    assert sorted(f["rule"]) == ["R02_duplicate_record", "R03_duplicate_identifier", "R04_duplicate_email"]
    assert set(f["row_number"]) == {2}


def test_similar_but_not_identical_records_are_not_duplicates(rules):
    df = make_df({"first_name": "Amina"}, {"first_name": "Amina", "age": "35"})
    assert findings_for(df, rules, "R02_duplicate_record").empty


# ------------------------------------------------------------------ formats
@pytest.mark.parametrize("email", ["a@example.com", "first.last+tag@sub.example.com", "o'neil@example.com".replace("'", "")])
def test_valid_emails(rules, email):
    assert findings_for(make_df({"email": email}), rules).empty


@pytest.mark.parametrize("email", ["amina@", "no-at-sign.example.com", "a b@example.com", "@example.org",
                                   "a@example", "a@example,com", "a@@example.com", "a@.com"])
def test_invalid_emails(rules, email):
    assert list(findings_for(make_df({"email": email}), rules)["rule"]) == ["R05_invalid_email"]


@pytest.mark.parametrize("phone", ["+254 712345678", "+1-555-010-0199", "+447700900123", "+33 6 12 34 56 78"])
def test_valid_phones(rules, phone):
    assert findings_for(make_df({"phone": phone}), rules).empty


@pytest.mark.parametrize("phone", ["12345", "+254 7123", "phone", "+44-ABC-123456", "0712 345 678",
                                   "++33 612345678", "+1 555 0100 2233 9988 7766"])
def test_invalid_phones(rules, phone):
    assert list(findings_for(make_df({"phone": phone}), rules)["rule"]) == ["R06_invalid_phone"]


# ------------------------------------------------------------------ ages and numbers
@pytest.mark.parametrize("age", ["18", "100", "45"])
def test_valid_ages(rules, age):
    assert findings_for(make_df({"age": age}), rules).empty


@pytest.mark.parametrize("age,rule", [("17", "R07_age_out_of_range"), ("101", "R07_age_out_of_range"),
                                      ("150", "R07_age_out_of_range"), ("0", "R07_age_out_of_range"),
                                      ("-1", "R10_negative_value"), ("-40", "R10_negative_value"),
                                      ("thirty", "R11_invalid_data_type"), ("25.5", "R11_invalid_data_type"),
                                      ("N/A", "R11_invalid_data_type")])
def test_invalid_ages(rules, age, rule):
    assert list(findings_for(make_df({"age": age}), rules)["rule"]) == [rule]


@pytest.mark.parametrize("income", ["0", "0.00", "1000000", "54000.5", "1000000.00"])
def test_valid_incomes(rules, income):
    assert findings_for(make_df({"annual_income": income}), rules).empty


@pytest.mark.parametrize("income,rule", [("-0.01", "R10_negative_value"), ("-5000", "R10_negative_value"),
                                         ("1000000.01", "R13_value_out_of_range"),
                                         ("12,500.00", "R11_invalid_data_type"),
                                         ("fifty thousand", "R11_invalid_data_type"), ("1e6", "R11_invalid_data_type")])
def test_invalid_incomes(rules, income, rule):
    assert list(findings_for(make_df({"annual_income": income}), rules)["rule"]) == [rule]


def test_invalid_identifier_format(rules):
    assert list(findings_for(make_df({"customer_id": "C-1"}), rules)["rule"]) == ["R11_invalid_data_type"]


# ------------------------------------------------------------------ dates
@pytest.mark.parametrize("d", ["2015-01-01", "2024-02-29", "2026-11-28"])
def test_valid_dates(rules, d):
    assert findings_for(make_df({"registration_date": d}), rules).empty


@pytest.mark.parametrize("d", ["15/03/2021", "03-15-2021", "2021/03/15", "March 5, 2020", "2021-02-30",
                               "2021-13-01", "20210315", "2023-02-29", "2021-3-5"])
def test_invalid_dates(rules, d):
    assert list(findings_for(make_df({"registration_date": d}), rules)["rule"]) == ["R08_invalid_date"]


def test_date_before_minimum(rules):
    assert list(findings_for(make_df({"registration_date": "2014-12-31"}), rules)["rule"]) == ["R13_value_out_of_range"]


# ------------------------------------------------------------------ categories, formatting, references, business rules
@pytest.mark.parametrize("column,value", [("account_status", "Actve"), ("account_status", "Pending"),
                                          ("country", "Narnia"), ("gender", "M")])
def test_invalid_categories(rules, column, value):
    f = findings_for(make_df({column: value}), rules)
    assert list(f["rule"]) == ["R09_invalid_category"] and f.iloc[0]["column"] == column


@pytest.mark.parametrize("column,value", [("account_status", "active"), ("account_status", "ACTIVE"),
                                          ("country", "kenya"), ("first_name", "amina"), ("last_name", "OKAFOR"),
                                          ("email", "Amina.Okafor1@Example.com"), ("first_name", " Amina"),
                                          ("city", "Nairobi "), ("last_name", "Okafor\t")])
def test_inconsistent_formatting_is_low_severity_and_not_invalid(rules, column, value):
    f = findings_for(make_df({column: value}), rules)
    assert list(f["rule"]) == ["R12_inconsistent_formatting"] and f.iloc[0]["severity"] == "Low"


def test_city_must_belong_to_country(rules):
    f = findings_for(make_df({"country": "Kenya", "city": "Paris"}), rules)
    assert list(f["rule"]) == ["R14_referential_integrity"]


def test_referential_check_skipped_when_country_invalid(rules):
    assert list(findings_for(make_df({"country": "Narnia", "city": "Paris"}), rules)["rule"]) == ["R09_invalid_category"]


def test_future_registration_date(rules):
    f = findings_for(make_df({"registration_date": "2026-11-29"}), rules)
    assert list(f["rule"]) == ["R15_business_rule"]


def test_active_account_requires_phone(rules):
    f = findings_for(make_df({"phone": "", "account_status": "Active"}), rules)
    assert list(f["rule"]) == ["R15_business_rule"] and f.iloc[0]["column"] == "phone"


def test_rules_are_configurable(rules):
    custom = {**rules, "ranges": {**rules["ranges"], "age": {"min": 21, "max": 65}}}
    df = make_df({"age": "19"}, rules=custom)
    assert list(findings_for(df, custom)["rule"]) == ["R07_age_out_of_range"]
    assert findings_for(df, rules).empty
