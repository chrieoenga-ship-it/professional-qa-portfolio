"""SQL validation: the schema loads, every query runs, and SQL agrees with Python."""
from __future__ import annotations

import pytest

from conftest import make_df
from src import database
from src.validators import validate


def test_schema_and_reference_tables_load(clean, rules):
    conn = database.connect()
    database.load(conn, clean, rules)
    assert conn.execute("SELECT COUNT(*) FROM customers").fetchone()[0] == 1000
    assert conn.execute("SELECT COUNT(*) FROM ref_country_city").fetchone()[0] == 30
    assert conn.execute("SELECT typeof(age) FROM customers LIMIT 1").fetchone()[0] == "text"
    conn.close()


def test_query_file_has_all_comparable_rules():
    names = set(database.parse_queries(database.QUERIES.read_text(encoding="utf-8")))
    assert set(database.COMPARABLE) <= names and "setup" in names


def test_every_query_returns_the_standard_columns(defective, rules):
    res = database.validate_with_sql(defective, rules)
    assert list(res.columns) == ["query", "row_number", "customer_id", "column_name", "invalid_value"]


@pytest.mark.parametrize("dataset", ["clean", "defective"])
def test_sql_and_python_agree_on_every_comparable_rule(dataset, request, rules):
    df = request.getfixturevalue(dataset)
    cmp = database.compare(validate(df, rules), database.validate_with_sql(df, rules))
    assert cmp["match"].all(), cmp[~cmp["match"]].to_dict("records")


def test_sql_finds_expected_counts_in_defective_data(defective, rules):
    res = database.validate_with_sql(defective, rules)
    counts = res["query"].value_counts()
    assert counts["R02_duplicate_record"] == 3
    assert counts["R04_duplicate_email"] == 8
    assert counts["R09_invalid_category"] == 10


def test_sql_clean_data_returns_nothing(clean, rules):
    assert database.validate_with_sql(clean, rules).empty


@pytest.mark.parametrize("override,query", [
    ({"registration_date": "2021-02-30"}, "R08_invalid_date"),
    ({"registration_date": "2027-01-01"}, "R15_business_rule"),
    ({"age": "-5"}, "R10_negative_value"),
    ({"age": "101"}, "R07_age_out_of_range"),
    ({"annual_income": "1000000.01"}, "R13_value_out_of_range"),
    ({"account_status": "Deleted"}, "R09_invalid_category"),
    ({"country": "Japan", "city": "Lagos"}, "R14_referential_integrity"),
    ({"first_name": ""}, "R01_missing_required"),
])
def test_individual_sql_rules(rules, override, query):
    res = database.validate_with_sql(make_df(override), rules)
    compared = res[res["query"].isin(database.COMPARABLE)]  # the summary query is informational only
    assert list(compared["query"]) == [query]


def test_sql_parameters_come_from_config(rules):
    custom = {**rules, "ranges": {**rules["ranges"], "age": {"min": 21, "max": 65}}}
    res = database.validate_with_sql(make_df({"age": "19"}, rules=custom), custom)
    assert list(res[res["query"].isin(database.COMPARABLE)]["query"]) == ["R07_age_out_of_range"]


def test_database_can_be_saved_to_file(tmp_path, clean, rules):
    path = tmp_path / "customers.db"
    database.validate_with_sql(clean, rules, db_path=path)
    conn = database.connect(path)
    assert conn.execute("SELECT COUNT(*) FROM customers").fetchone()[0] == 1000
    conn.close()
