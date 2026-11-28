"""Edge cases: empty and malformed files, unexpected columns, encodings and boundaries."""
from __future__ import annotations

import pytest

from conftest import VALID_ROW, findings_for, make_df
from src import defect_manager, quality_score
from src.data_loader import DataLoadError, load_csv
from src.validators import validate

HEADER = ",".join(VALID_ROW)
ROW = ",".join(VALID_ROW.values())


def test_headers_only_file_is_an_empty_dataset(rules):
    df, report = load_csv(HEADER.encode(), rules)
    assert report.rows == 0 and len(df) == 0
    f = validate(df, rules)
    assert f.empty
    s = quality_score.calculate(df, f, rules)
    assert s["score"] is None and s["records"] == 0
    assert defect_manager.build_defect_log(f).empty


@pytest.mark.parametrize("content", [b"", b"   \n  \n"])
def test_empty_file_is_rejected(rules, content):
    with pytest.raises(DataLoadError, match="empty"):
        load_csv(content, rules)


@pytest.mark.parametrize("name", ["customers.xlsx", "customers.txt", "customers.json", "customers"])
def test_unsupported_file_type_is_rejected(rules, name):
    with pytest.raises(DataLoadError, match="Unsupported file type"):
        load_csv(f"{HEADER}\n{ROW}".encode(), rules, filename=name)


def test_missing_columns_are_named_in_the_error(rules):
    with pytest.raises(DataLoadError) as exc:
        load_csv(b"customer_id,first_name\nCUST-00001,Amina", rules)
    msg = str(exc.value)
    assert "Missing required columns" in msg and "email" in msg and "annual_income" in msg


def test_unexpected_columns_are_kept_reported_and_ignored(rules):
    df, report = load_csv(f"{HEADER},loyalty_tier\n{ROW},Gold".encode(), rules)
    assert report.unexpected_columns == ["loyalty_tier"]
    assert validate(df, rules).empty


def test_header_variants_are_normalised(rules):
    header = "Customer ID,First Name,Last Name,Email,Phone,Age,Gender,Country,City,Registration Date,Account Status,Annual Income"
    df, report = load_csv(f"{header}\n{ROW}".encode(), rules)
    assert report.renamed_columns["Customer ID"] == "customer_id"
    assert validate(df, rules).empty


def test_duplicate_headers_are_rejected(rules):
    with pytest.raises(DataLoadError, match="Duplicate column names"):
        load_csv(f"{HEADER},Email\n{ROW},x@example.com".encode(), rules)


def test_column_order_does_not_matter(rules):
    cols = list(VALID_ROW)[::-1]
    df, _ = load_csv((",".join(cols) + "\n" + ",".join(VALID_ROW[c] for c in cols)).encode(), rules)
    assert validate(df, rules).empty


def test_utf8_bom_and_latin1_files(rules):
    row = dict(VALID_ROW, last_name="Müller")
    text = HEADER + "\n" + ",".join(row.values())
    for raw in [b"\xef\xbb\xbf" + text.encode("utf-8"), text.encode("latin-1")]:
        df, _ = load_csv(raw, rules)
        assert df.at[1, "last_name"] == "Müller" and validate(df, rules).empty


def test_malformed_csv_is_rejected(rules):
    with pytest.raises(DataLoadError, match="could not be read"):
        load_csv(f'{HEADER}\n"unterminated,{ROW}\n'.encode() + b'a,"b\n', rules)


@pytest.mark.parametrize("extra", [",unexpected-extra-field", ""])
def test_rows_with_wrong_field_count_are_rejected(rules, extra):
    bad_row = ROW + extra if extra else ",".join(list(VALID_ROW.values())[:-2])
    with pytest.raises(DataLoadError, match="fields, but the header has 12"):
        load_csv(f"{HEADER}\n{ROW}\n{bad_row}".encode(), rules)


def test_values_are_not_coerced_on_load(rules):
    df, _ = load_csv(f"{HEADER}\n{ROW.replace('34', '034')}".encode(), rules)
    assert df.at[1, "age"] == "034"  # kept as text, exactly as in the file


def test_record_with_many_problems_reports_each_once(rules):
    df = make_df({"email": "bad", "phone": "123", "age": "-3", "country": "Narnia", "account_status": "Gone",
                  "registration_date": "31/12/2020", "annual_income": "abc"})
    f = findings_for(df, rules)
    assert len(f) == 7 and f["column"].is_unique


def test_single_record_dataset_score(rules):
    df = make_df({"email": "bad"})
    s = quality_score.calculate(df, validate(df, rules), rules)
    assert s["invalid_records"] == 1 and s["dimensions"]["validity"]["value"] == 0.0


def test_large_values_and_unicode_text(rules):
    df = make_df({"first_name": "Chloé", "city": "Nairobi", "annual_income": "999999.99"})
    assert validate(df, rules).empty
