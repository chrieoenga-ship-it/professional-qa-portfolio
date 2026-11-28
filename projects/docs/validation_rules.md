# Validation rules

All rules are implemented in `src/validators.py` and parameterised by `config/validation_rules.json`.
Eleven of them are also implemented in SQL (`sql/validation_queries.sql`) and compared with the Python results.

| Rule | Category | What it checks | Parameters | Severity | Expected |
|---|---|---|---|---|---|
| R01_missing_required_value | Completeness | Required field is empty | Required: first_name, last_name, email, age, country, city, registration_date, account_status | High | A non-empty value |
| R01_missing_identifier | Completeness | Customer ID is empty | customer_id | Critical | A unique customer ID (CUST-NNNNN) |
| R02_duplicate_record | Uniqueness | Entire record repeats an earlier record | All 12 columns identical (raw values) | Medium | Each record appears once |
| R03_duplicate_identifier | Uniqueness | Customer ID repeats an earlier record | customer_id, trimmed | Critical | Each customer ID is unique |
| R04_duplicate_email | Uniqueness | Email address repeats an earlier record | email, trimmed, case-insensitive | High | Each email belongs to one customer |
| R05_invalid_email | Validity | Email address format is invalid | Pattern `^[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}$` | High | A valid email such as name@domain.tld |
| R06_invalid_phone | Validity | Phone number format is invalid | After removing spaces/hyphens: `^\+\d{8,15}$` | High | An international number: + and 8–15 digits |
| R07_age_out_of_range | Range | Age is outside the allowed range | 18–100 (non-negative whole numbers only) | Medium | A whole number from 18 to 100 |
| R08_invalid_date | Validity | Date is not a real date in YYYY-MM-DD format | YYYY-MM-DD and a real calendar date | High | A real date in YYYY-MM-DD format |
| R09_invalid_category | Validity | Value is not one of the allowed categories | gender, country, account_status, case-insensitive | High | One of the allowed values |
| R10_negative_value | Range | Numeric value is negative | age, annual_income below 0 | High | A value of 0 or more |
| R11_invalid_data_type | Data type | Value has the wrong data type or identifier format | age whole number; annual_income decimal; customer_id `CUST-NNNNN` | High | A value of the correct type and format |
| R12_inconsistent_formatting | Consistency | Whitespace or letter case is inconsistent | Whitespace (all columns); capitalisation (names, city, categories); lower-case email | Low | Trimmed text in the standard letter case |
| R13_value_out_of_range | Range | Value is outside the allowed range | annual_income ≤ 1,000,000; registration_date ≥ 2015-01-01 | Medium | A value inside the allowed range |
| R14_referential_integrity | Referential integrity | City does not belong to the stated country | city must belong to country (config country_cities) | Medium | A city that belongs to the stated country |
| R15_business_rule | Business rule | Record breaks a business rule | registration_date ≤ 2026-11-28 (extract date); Active accounts need a phone | Medium | A record that meets the business rules |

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
