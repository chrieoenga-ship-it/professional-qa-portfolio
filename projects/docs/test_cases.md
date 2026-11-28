# Test cases

These 68 test designs are implemented as **158 automated pytest cases**. Parametrised designs run once per input. The latest results are in [`reports/tests/test_execution_report.md`](../reports/tests/test_execution_report.md).

**Type:** P = positive (valid input must pass), N = negative (invalid input must be caught), E = edge case.

## Validation rules (`tests/test_validators.py`, 96 cases)

| ID | Type | Scenario | Input | Expected result | Test | Cases |
|---|---|---|---|---|---|---|
| TC-001 | P | Fully valid record | All 12 fields valid | No findings | `test_valid_record_has_no_findings` | 1 |
| TC-002 | N | Finding contents | Invalid email | Rule, record ID, row, column, value, description, severity High, status FAIL | `test_finding_has_all_required_fields` | 1 |
| TC-003 | N | Missing required field | Each required field empty | R01 on that column | `test_missing_required_field` | 8 |
| TC-004 | N | Whitespace-only value | `"   "` in last_name | Treated as missing (R01) | `test_whitespace_only_counts_as_missing` | 1 |
| TC-005 | N | Missing customer ID | Empty customer_id | R01_missing_identifier, Critical, record shown as "(missing)" | `test_missing_identifier_is_critical` | 1 |
| TC-006 | P | Optional fields empty | Empty gender / annual_income | No findings | `test_optional_fields_may_be_empty` | 2 |
| TC-007 | P | Phone optional when not active | Inactive, no phone | No findings | `test_phone_optional_for_inactive_account` | 1 |
| TC-008 | N | Duplicate ID | Same ID in records 1 and 2 | Only record 2 flagged (R03) | `test_duplicate_identifier_flags_later_record_only` | 1 |
| TC-009 | N | Duplicate email, different case and spaces | `a.b@example.com` / ` A.B@Example.com` | Record 2 flagged (R04) | `test_duplicate_email_is_case_and_space_insensitive` | 1 |
| TC-010 | N | Exact duplicate record | Two identical rows | Record 2: R02, R03, R04 | `test_exact_duplicate_record` | 1 |
| TC-011 | P | Near-duplicate | Same person, different age | Not a duplicate record | `test_similar_but_not_identical_records_are_not_duplicates` | 1 |
| TC-012 | P | Valid emails | Plain, plus-tag, subdomain | No findings | `test_valid_emails` | 3 |
| TC-013 | N | Invalid emails | Missing domain/TLD, space, double @, comma, leading @ | R05 | `test_invalid_emails` | 8 |
| TC-014 | P | Valid phones | With spaces, hyphens, none | No findings | `test_valid_phones` | 4 |
| TC-015 | N | Invalid phones | Too short/long, letters, no +, double + | R06 | `test_invalid_phones` | 7 |
| TC-016 | P | Age boundaries | 18, 45, 100 | No findings | `test_valid_ages` | 3 |
| TC-017 | N | Invalid ages | 17, 101, 150, 0 → R07; −1, −40 → R10; "thirty", 25.5, N/A → R11 | Exactly one finding with the right rule | `test_invalid_ages` | 9 |
| TC-018 | P | Income boundaries | 0, 0.00, 54000.5, 1000000, 1000000.00 | No findings | `test_valid_incomes` | 5 |
| TC-019 | N | Invalid incomes | −0.01, −5000 → R10; 1000000.01 → R13; "12,500.00", text, 1e6 → R11 | One finding with the right rule | `test_invalid_incomes` | 6 |
| TC-020 | N | Bad identifier format | `C-1` | R11 | `test_invalid_identifier_format` | 1 |
| TC-021 | P | Date boundaries | 2015-01-01, leap day 2024-02-29, extract date 2026-11-28 | No findings | `test_valid_dates` | 3 |
| TC-022 | N | Invalid dates | Wrong order or separators, text, 30 Feb, month 13, no separators, 29 Feb 2023, single digits | R08 | `test_invalid_dates` | 9 |
| TC-023 | N | Date too early | 2014-12-31 | R13 | `test_date_before_minimum` | 1 |
| TC-024 | N | Invalid categories | Actve, Pending, Narnia, M | R09 on the right column | `test_invalid_categories` | 4 |
| TC-025 | N | Formatting only | `active`, `ACTIVE`, `kenya`, `amina`, `OKAFOR`, upper-case email, leading/trailing spaces and tabs | One R12 finding, Low, not reported as invalid | `test_inconsistent_formatting_is_low_severity_and_not_invalid` | 9 |
| TC-026 | N | City not in country | Kenya / Paris | R14 | `test_city_must_belong_to_country` | 1 |
| TC-027 | E | Invalid country plus city | Narnia / Paris | Only R09 (no R14 cascade) | `test_referential_check_skipped_when_country_invalid` | 1 |
| TC-028 | N | Future registration | 2026-11-29 | R15 | `test_future_registration_date` | 1 |
| TC-029 | N | Active without phone | Active, phone empty | R15 on phone | `test_active_account_requires_phone` | 1 |
| TC-030 | P/N | Configurable rules | Age range changed to 21–65; age 19 | Fails with the custom rules, passes with the defaults | `test_rules_are_configurable` | 1 |

## Datasets, score and defect log (`tests/test_data_quality.py`, 10 cases)

| ID | Type | Scenario | Expected result | Test |
|---|---|---|---|---|
| TC-031 | P | Clean dataset | 1,000 records, 0 findings | `test_clean_dataset_has_1000_valid_records` |
| TC-032 | N | Defective dataset vs manifest | Findings equal the 108 expected findings exactly (no misses, no extras) | `test_defective_dataset_findings_match_injected_manifest_exactly` |
| TC-033 | N | Coverage of the brief | All 15 defect types required by the brief are injected | `test_every_defect_type_from_the_brief_is_present` |
| TC-034 | P | Score of clean data | 100.0, 0 invalid records | `test_quality_score_clean_is_100` |
| TC-035 | N | Score of defective data | Equals the documented formula recomputed independently; 0 < score < 100 | `test_quality_score_defective_matches_documented_formula` |
| TC-036 | P | Score weights | Sum to 1 | `test_score_weights_sum_to_one` |
| TC-037 | N | Defect log | All required fields filled, unique IDs, all four severities, origin "Injected sample defect" | `test_defect_log_has_required_fields_and_origins` |
| TC-038 | N | Unplanned findings | With an empty manifest, origin reads "Not in injection manifest" | `test_defect_log_marks_unplanned_findings` |
| TC-039 | P/N | Rule summary | All PASS for clean data; R05 FAIL with 8 for defective data | `test_rule_summary_pass_fail` |
| TC-040 | P | Reproducible data | Regenerating gives byte-identical CSV files | `test_generator_is_deterministic` |

## SQL validation (`tests/test_database.py`, 17 cases)

| ID | Type | Scenario | Expected result | Test |
|---|---|---|---|---|
| TC-041 | P | Schema and reference data | 1,000 rows loaded as TEXT; 30 country/city pairs | `test_schema_and_reference_tables_load` |
| TC-042 | P | Query file | Contains setup plus all 11 compared rules | `test_query_file_has_all_comparable_rules` |
| TC-043 | P | Result shape | Every query returns row_number, customer_id, column_name, invalid_value | `test_every_query_returns_the_standard_columns` |
| TC-044 | P/N | **SQL vs Python** | Same records flagged for all 11 rules, on clean and defective data | `test_sql_and_python_agree_on_every_comparable_rule` (2) |
| TC-045 | N | Known counts | 3 duplicate records, 8 duplicate emails, 10 invalid categories | `test_sql_finds_expected_counts_in_defective_data` |
| TC-046 | P | Clean data in SQL | No rows returned | `test_sql_clean_data_returns_nothing` |
| TC-047 | N | Single-rule SQL checks | 30 Feb, future date, −5, 101, 1000000.01, Deleted, Japan/Lagos, empty first name | Exactly the matching query fires | `test_individual_sql_rules` (8) |
| TC-048 | P/N | Config-driven SQL | Custom age range reaches SQL through parameters | `test_sql_parameters_come_from_config` |
| TC-049 | P | File database | Database saved to disk can be reopened | `test_database_can_be_saved_to_file` |

## Edge cases (`tests/test_edge_cases.py`, 20 cases)

| ID | Type | Scenario | Expected result |
|---|---|---|---|
| TC-050 | E | Headers only, no rows | Loads; 0 findings; score "n/a"; empty defect log |
| TC-051 | E | Empty or blank file | Rejected: "The file is empty" (2 cases) |
| TC-052 | E | .xlsx, .txt, .json or no extension | Rejected: "Unsupported file type" (4 cases) |
| TC-053 | E | Missing columns | Rejected; message names every missing column |
| TC-054 | E | Extra column | Kept, reported as not validated, no findings |
| TC-055 | E | Header variants ("Customer ID") | Normalised to customer_id |
| TC-056 | E | Duplicate headers | Rejected |
| TC-057 | E | Columns in reverse order | Validates normally |
| TC-058 | E | UTF-8 with BOM, Latin-1 | Both read correctly ("Müller") |
| TC-059 | E | Unterminated quote | Rejected: "could not be read" (found a real bug, EXE-02) |
| TC-060 | E | Row with too many or too few fields | Rejected, naming the line (2 cases) |
| TC-061 | E | Leading zero `034` | Kept as text, not converted |
| TC-062 | E | One record, seven problems | Seven findings, one per column |
| TC-063 | E | Single invalid record | Validity dimension = 0 |
| TC-064 | E | Accented names, maximum income | No findings |

Test functions: `test_headers_only_file_is_an_empty_dataset`, `test_empty_file_is_rejected`, `test_unsupported_file_type_is_rejected`, `test_missing_columns_are_named_in_the_error`, `test_unexpected_columns_are_kept_reported_and_ignored`, `test_header_variants_are_normalised`, `test_duplicate_headers_are_rejected`, `test_column_order_does_not_matter`, `test_utf8_bom_and_latin1_files`, `test_malformed_csv_is_rejected`, `test_rows_with_wrong_field_count_are_rejected`, `test_values_are_not_coerced_on_load`, `test_record_with_many_problems_reports_each_once`, `test_single_record_dataset_score`, `test_large_values_and_unicode_text`.

## Dashboard (`tests/test_app.py`, 15 cases)

| ID | Type | Scenario | Expected result |
|---|---|---|---|
| TC-065 | P | Every page × both sample datasets | Renders with no exception (12 cases) |
| TC-066 | P | Overview KPIs | Show 1,003 / 901 / 102 / 108 / 97.0 for the defective sample |
| TC-067 | P | Clean sample, defect page | "No defects found" |
| TC-068 | P | Explorer search "Nairobi" | "32 of 1,003 records" |

## Manual browser tests (live app, recorded in the test execution report)

AppTest can't drive file uploads or downloads, so these were run in Chrome against `streamlit run app.py` using Playwright:

| ID | Scenario | Result |
|---|---|---|
| MT-01 | Upload `customers.xlsx` | Error: "Unsupported file type '.xlsx'. Please upload a .csv file." |
| MT-02 | Upload a CSV with only 3 columns | Error listing the 9 missing columns |
| MT-03 | Upload an empty CSV | Error: "The file is empty." |
| MT-04 | Upload 60 records with renamed headers and an extra column | Validated: 60 records, 56 valid, 4 findings; headers normalised; extra column reported |
| MT-05 | Open the uploaded file in the dashboard | Overview shows 60 records |
| MT-06 | Download all four reports | CSV (108 rows, identical to the CLI output), defect log (108), JSON (score 97.0), HTML report |
| MT-07 | Explorer search and filter | "Nairobi" → 32 records; "Only records with defects" → 102 records (both equal independently computed counts) |
| MT-08 | Browser console | No errors |
