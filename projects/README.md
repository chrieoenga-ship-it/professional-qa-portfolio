# Data Validation Dashboard

![Python](https://img.shields.io/badge/python-3.10%2B-blue) ![Tests](https://img.shields.io/badge/tests-158%20passed-brightgreen) ![Streamlit](https://img.shields.io/badge/dashboard-Streamlit-red) ![SQLite](https://img.shields.io/badge/SQL-SQLite-lightgrey) ![License](https://img.shields.io/badge/license-MIT-green)

A working data-quality tool for customer records. It has three parts:
- **a validation engine** in Python and SQL;
- **a quality score** whose calculation you can see;
- **an interactive Streamlit dashboard**, where you can explore problems, validate your own CSV files and download reports.

It's tested against a known-answer dataset: 102 deliberately injected defects that the engine must find exactly, with no misses and no false alarms.

Portfolio project 04 of **Chrie Papi** · Data quality assurance and testing · [Case study](https://chrieoenga-ship-it.github.io/professional-qa-portfolio/projects/data-validation-dashboard.html)

![Dashboard overview](screenshots/01_dashboard_overview.png)

## Problem
Customer data arrives with missing fields, duplicates, bad emails and phone numbers, impossible ages and dates, unknown categories, wrong types and messy formatting. Each problem breaks something downstream: a mailing, a join, a report or a compliance check. Teams need to find these problems systematically, see how bad things are, and get a list they can act on.

## Objectives
- Validate records against clear, configurable rules, each returning the rule, record, column, value, description, severity and status.
- Run the key rules in **SQL** as well, and prove that both implementations agree.
- Turn findings into a **defect log** with expected and actual results and recommended corrections.
- Give a **transparent quality score**: the formula and every input are on screen.
- Prove it works with automated tests and a real browser session.

## Results (actual run)
| | Clean sample | Defective sample |
|---|---|---|
| Records | 1,000 | 1,003 |
| Valid records | 1,000 | 901 (89.8%) |
| Findings (defects) | 0 | 108 |
| Data quality score | 100.0 | 97.0 |
| SQL agrees with Python (11 rules) | yes | yes |

- **All 102 injected defects were found.** They produce 108 findings, because each of the 3 exact duplicate rows also repeats an ID and an email.
- **Nothing else was flagged**, and the clean data produced 0 findings.
- **Defects by severity:** 9 Critical, 64 High, 19 Medium, 16 Low.
- **Automated tests:** 158 passed, 0 failed. See [test execution report](reports/tests/test_execution_report.md).
- **9 real defects in the project's own code** were found during testing and review, and fixed. One was the loader silently accepting malformed CSV files; another was a misleading score design. See [defect report §2](docs/defect_report.md#2-defects-discovered-during-execution-this-projects-own-code).

## Features
- **15 validation rules** (16 rule IDs): missing values, duplicate records, IDs and emails, email and phone formats, age ranges, dates, categories, negative values, data types, formatting, value ranges, city-country referential integrity, and business rules. Details in [validation rules](docs/validation_rules.md).
- **Configurable** through `config/validation_rules.json`: required fields, formats, ranges, allowed values, reference data, severities and score weights.
- **SQLite + SQL:** `sql/schema.sql` and `sql/validation_queries.sql`; Python and SQL results are compared rule by rule.
- **Dashboard pages:**
  - Overview: KPIs, score breakdown, results by rule.
  - Data quality.
  - Defect analysis: charts and a filterable log.
  - Data explorer: search, filters, record detail, clean-vs-defective comparison.
  - Validate a file: CSV upload with clear errors.
  - Reports: CSV, JSON and HTML downloads.
- **Robust loading:** every value is read as text, so nothing is silently converted. Header names are normalised, and wrong file types, empty files, missing columns and malformed rows are rejected with a clear message.

## Technologies
Python 3 · pandas · NumPy · SQLite / SQL · Streamlit · Plotly · pytest (+ pytest-html) · Git

## Architecture
```
CSV ──► data_loader (text-only load, structure checks)
          │
          ├─► validators (15 rules, config-driven) ──► findings ──► quality_score
          │                                                 └──► defect_manager (defect log, origin vs manifest)
          └─► database (SQLite, raw TEXT) ──► sql/validation_queries.sql ──► compare with Python
                       │
      pipeline.analyse() ◄── used by both app.py (Streamlit) and scripts/run_validation.py (CLI)
                       └──► report (CSV / JSON / HTML)
```

## Folder structure
```
data-validation-dashboard/
├── app.py                      Streamlit dashboard
├── requirements.txt · pytest.ini · .gitignore · .gitattributes · LICENSE · .streamlit/config.toml (theme)
├── config/validation_rules.json
├── data/                       clean_customers.csv · defective_customers.csv · injected_defects.csv · data_dictionary.md
├── src/                        data_loader · validators · quality_score · defect_manager · database · pipeline · report
├── sql/                        schema.sql · validation_queries.sql
├── tests/                      test_validators · test_data_quality · test_database · test_edge_cases · test_app (+ conftest)
├── scripts/                    generate_data · run_validation · run_tests · build_docs
├── reports/                    clean/ · defective/ (validation outputs) · tests/ (test execution evidence)
├── screenshots/                10 screenshots from the running application
└── docs/                       test_strategy · test_plan · test_cases · defect_report · validation_rules · user_guide
```
Two files were added to the suggested structure, for technical reasons:
- `src/pipeline.py` makes the dashboard and the CLI share one code path.
- `src/report.py` builds the downloadable reports.

## Installation (Windows 11)
You need **Python 3.10 or later**. Check with `py --version`. If Python is missing, install it from python.org and tick "Add python.exe to PATH".

```bat
cd %USERPROFILE%\Documents\GitHub\data-validation-dashboard
py -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
```
If PowerShell blocks `activate`, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, or use Command Prompt instead.

**macOS / Linux:** use `python3 -m venv .venv` and `source .venv/bin/activate`.

## Run the dashboard
```bat
streamlit run app.py
```
It opens at http://localhost:8501. The [user guide](docs/user_guide.md) explains every page.

## Run the automated tests
```bat
python -m pytest                    :: all 158 tests
python scripts\run_tests.py         :: same, plus the HTML / JUnit / markdown report in reports\tests\
```

## Use the SQL scripts
- **Run all queries and compare them with Python:** `python scripts\run_validation.py`. This also writes `reports\customers_defective.db`, which Git ignores.
- **Run the queries by hand:**
  1. Open the `.db` file in any SQLite tool.
  2. Run the `setup` block from `sql/validation_queries.sql`.
  3. Run a query, replacing the `:parameters` with the values listed at the top of the file.

## Regenerate the data (optional)
```bat
python scripts\generate_data.py
```
The seed is fixed, so the files come out byte-for-byte identical; a test checks this.

## Sample validation results
From `reports/defective/defect_log.csv`:

| Defect | Severity | Record | Column | Actual | Expected |
|---|---|---|---|---|---|
| DEF-0001 | Critical | (missing) | customer_id | `''` | A unique customer ID (CUST-NNNNN) |
| DEF-0002 | Critical | CUST-00191 | customer_id | CUST-00191 (already used by record 191) | Each customer ID is unique |
| DEF-0010 | High | CUST-00063 | registration_date | 2021/03/15 | A real date in YYYY-MM-DD format |
| DEF-0076 | Medium | CUST-00165 | city | Toronto (country Japan) | A city that belongs to the stated country |
| DEF-0093 | Low | CUST-00036 | city | `'Vancouver '` (trailing space) | Trimmed text in the standard letter case |

## Data quality score
The score is 100 × (0.25 × completeness + 0.20 × uniqueness + 0.35 × validity + 0.20 × consistency). Each dimension is the share of records with no problem of that kind. The weights are a **project-specific choice, not an industry standard**, and the dashboard shows every input to the calculation. A per-cell version was tried first: it scored the defective data at 99.5 despite 10% of records having problems, so it was replaced (EXE-01).

## Known limitations
- **Synthetic data only.** It covers 10 countries and 30 cities, and the reference lists live in the config file.
- **The capitalisation rule is simple.** It flags all-lower, all-upper, or a lower-case first letter, so names like "de Silva" or "McDonald" may need exceptions.
- **SQL edge cases differ from Python.** SQLite's `upper()`/`lower()` only change ASCII letters, so case-insensitive matching of accented city names can differ from Python. This doesn't affect the bundled data.
- **Files are loaded into memory.** That's fine for tens of thousands of rows, but the app isn't designed for very large files.
- **The score is relative.** It's useful for comparing datasets or tracking change, not as an absolute measure of fitness.

## Future improvements
- Rule editor in the dashboard, and per-dataset rule profiles
- Date-of-birth based age checks; fuzzy duplicate detection (similar names and emails)
- Scheduled validation runs with trend charts
- Export of corrected data with fixes applied

## How this project was produced
**AI-assisted:**
- **Chrie Papi** defined the project, its requirements and integrity rules, and owns the repository.
- **Claude (an AI agent by Anthropic)** wrote the code, data generator, tests and documentation, and ran the tests and the browser checks, under Chrie's direction.

Every result in this repository comes from actually running the included code. The screenshots come from the running application.

## License
[MIT](LICENSE)
