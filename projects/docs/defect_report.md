# Defect report

This project has two different kinds of defect, and they're kept apart:

1. **Injected sample defects.** Data-quality problems deliberately planted in `data/defective_customers.csv`, each listed in `data/injected_defects.csv`. The validation engine's job is to find them.
2. **Defects discovered during execution.** Real problems found in this project's own code while building and testing it. They're listed in section 2.

## 1. Data defects found in the defective sample

Source: `reports/defective/defect_log.csv`, produced by `python scripts/run_validation.py`. The dashboard's Reports page produces the same file.

- **108 defects** in **102 of 1003 records** (data quality score 97.0/100)
- **By severity:** Critical 9, High 64, Medium 19, Low 16
- **By category:** Validity 34, Uniqueness 19, Consistency 16, Range 12, Completeness 11, Data type 6, Business rule 6, Referential integrity 4
- **Origin:** Injected sample defect: 108

Every one of the 102 injected defects was detected. They produced 108 findings, because each of the 3 exact duplicate records also repeats an ID and an email. The run found nothing that wasn't planted, and the clean sample produced 0 findings. `tests/test_data_quality.py` checks both on every run.

### Examples by severity (first 3 of each)

| defect_id | severity | category | affected_record | affected_column | description | expected_result | actual_result | recommended_correction | status | origin |
|---|---|---|---|---|---|---|---|---|---|---|
| DEF-0001 | Critical | Completeness | (missing) | customer_id | Required field 'customer_id' is empty | A unique customer ID (CUST-NNNNN) | '' | Assign the correct ID from the master customer list | Open | Injected sample defect (INJ-011) |
| DEF-0002 | Critical | Uniqueness | CUST-00191 | customer_id | Customer ID 'CUST-00191' already used by record 191 | Each customer ID is unique | CUST-00191 | Investigate both records; merge them or assign a new ID | Open | Injected sample defect (INJ-018) |
| DEF-0003 | Critical | Uniqueness | CUST-00019 | customer_id | Customer ID 'CUST-00019' already used by record 19 | Each customer ID is unique | CUST-00019 | Investigate both records; merge them or assign a new ID | Open | Injected sample defect (INJ-019) |
| DEF-0010 | High | Validity | CUST-00063 | registration_date | '2021/03/15' is not a real date in YYYY-MM-DD format | A real date in YYYY-MM-DD format | 2021/03/15 | Convert to ISO format or correct the impossible date | Open | Injected sample defect (INJ-051) |
| DEF-0011 | High | Validity | CUST-00065 | registration_date | '15/03/2021' is not a real date in YYYY-MM-DD format | A real date in YYYY-MM-DD format | 15/03/2021 | Convert to ISO format or correct the impossible date | Open | Injected sample defect (INJ-049) |
| DEF-0012 | High | Validity | CUST-00072 | phone | '0712 345 678' is not an international number (+ and 8–15 digits) | An international number: + and 8–15 digits | 0712 345 678 | Correct the number and store it in international format | Open | Injected sample defect (INJ-038) |
| DEF-0074 | Medium | Business rule | CUST-00061 | phone | Active accounts must have a phone number | A record that meets the business rules | '' | Correct the record or escalate to the data owner | Open | Injected sample defect (INJ-013) |
| DEF-0075 | Medium | Business rule | CUST-00150 | phone | Active accounts must have a phone number | A record that meets the business rules | '' | Correct the record or escalate to the data owner | Open | Injected sample defect (INJ-014) |
| DEF-0076 | Medium | Referential integrity | CUST-00165 | city | City 'Toronto' is not a recognised city of Japan | A city that belongs to the stated country | Toronto | Correct the city or the country | Open | Injected sample defect (INJ-098) |
| DEF-0093 | Low | Consistency | CUST-00036 | city | city: leading/trailing whitespace | Trimmed text in the standard letter case | 'Vancouver ' | Trim whitespace and apply the standard case | Open | Injected sample defect (INJ-087) |
| DEF-0094 | Low | Consistency | CUST-00094 | last_name | last_name: leading/trailing whitespace | Trimmed text in the standard letter case | 'Dubois ' | Trim whitespace and apply the standard case | Open | Injected sample defect (INJ-085) |
| DEF-0095 | Low | Consistency | CUST-00256 | last_name | last_name: inconsistent capitalisation | Trimmed text in the standard letter case | mensah | Trim whitespace and apply the standard case | Open | Injected sample defect (INJ-079) |

The full log, with expected and actual result, recommended correction, status and origin for all 108 defects, is in `reports/defective/defect_log.csv` and `reports/defective/validation_report.html`.

## 2. Defects discovered during execution (this project's own code)

These were found by the test suite, by running the dashboard in a browser, or by reviewing its output. All are fixed and the fixes were re-tested.

| ID | Description | Category | Severity | Affected component | Expected result | Actual result | Correction | Status |
|---|---|---|---|---|---|---|---|---|
| EXE-01 | Quality score overstated data quality | Design | High | src/quality_score.py | A score that drops in proportion to the share of records with problems | Per-cell scoring gave the defective sample 99.5/100 although 102 of 1,003 records (10%) had a problem | Changed every dimension to a per-record measure (now 97.0) and documented why | Fixed |
| EXE-02 | Malformed CSV files were accepted silently | Functional | High | src/data_loader.py | A clear error naming the line with the wrong number of fields | An unterminated quote swallowed the rest of the file into one field; short rows were padded with empty values | Added a strict structural check with the csv module before loading; 3 new tests | Fixed |
| EXE-03 | Test expected only compared SQL queries | Test code | Low | tests/test_database.py | Single-rule SQL tests ignore the informational summary query | test_individual_sql_rules failed for income because summary_invalid_income also returned the row | Filtered the assertion to the compared queries | Fixed |
| EXE-04 | Deprecated Streamlit parameter in use | Maintainability | Medium | app.py | No deprecated API calls | Streamlit warned that use_container_width will be removed (seen in AppTest output) | Replaced all 20 uses with width='stretch' | Fixed |
| EXE-05 | Chart labels clipped or hard to read | UI | Low | app.py (Overview charts) | All bar labels fully visible | The 'FAIL · 16' label was cut off and distribution labels were rotated 45° | Added axis headroom and switched the distribution chart to horizontal bars | Fixed |
| EXE-06 | Download file names were malformed | UI | Low | app.py (Reports page) | Readable names such as defective_sample_defect_log.csv | Names were built from the label: defective_sample__1_003_records_defect_log.csv | Use a fixed stem for samples and the uploaded file's own name for uploads | Fixed |
| EXE-07 | Clean-vs-defective comparison table cut off | UI | Low | app.py (Data explorer) | All 12 fields visible | Only 10 of 12 fields were visible without scrolling the table | Sized the table to its row count | Fixed |
| EXE-08 | Test report exposed a machine environment variable | Privacy/hygiene | Low | tests/conftest.py | Only Python, platform and package versions in the report | pytest-html listed JAVA_HOME from the build machine | Trim the metadata table in pytest_configure | Fixed |
| EXE-09 | Determinism test would fail after a Windows checkout | Portability | Medium | tests/test_data_quality.py, .gitattributes | The test passes on any platform when the data is unchanged | The test compared bytes, so Git's CRLF conversion on Windows would make identical data look different (found by review; reproduced by converting the CSVs to CRLF) | Compare content ignoring line endings; .gitattributes keeps CSVs in LF; re-ran with CRLF files: 158 passed | Fixed |
