# Test plan

| Item | Detail |
|---|---|
| Project | Data Validation Dashboard (portfolio project 04) |
| Owner | Chrie Papi (AI-assisted, see README) |
| Test items | `src/` (loader, validators, scoring, defect manager, SQLite layer), `sql/`, `app.py`, `scripts/` |
| Test data | `data/clean_customers.csv` (1,000), `data/defective_customers.csv` (1,003), `data/injected_defects.csv` (102 defects → 108 findings), plus small inputs built inside the tests |
| Environment | Python 3.10+, the packages in `requirements.txt`, Windows 11 / macOS / Linux; Chrome for the browser tests |
| Strategy | [test_strategy.md](test_strategy.md) |

## Scope
**In scope:** the 15 validation rules (16 rule IDs, including the Critical "missing identifier" variant), CSV loading and error handling, the quality score, defect log generation, SQL validation and its agreement with Python, every dashboard page, CSV upload, all four downloads, and edge cases.

**Out of scope:** load and performance testing, hosted deployment, accessibility and cross-browser testing beyond Chrome.

## Approach and schedule
| Step | Activity | Command / method |
|---|---|---|
| 1 | Generate the data and verify it's deterministic | `python scripts/generate_data.py`; `test_generator_is_deterministic` |
| 2 | Unit-test every rule (positive, negative, boundary) | `pytest tests/test_validators.py` |
| 3 | Validate both datasets against the manifest; score; defect log | `pytest tests/test_data_quality.py` |
| 4 | SQL validation and comparison with Python | `pytest tests/test_database.py`; `python scripts/run_validation.py` |
| 5 | Edge cases | `pytest tests/test_edge_cases.py` |
| 6 | Dashboard smoke tests | `pytest tests/test_app.py` |
| 7 | Live browser tests: upload, download, search, screenshots | `streamlit run app.py` + Playwright (MT-01 to MT-08 in [test_cases.md](test_cases.md)) |
| 8 | Full run with reports | `python scripts/run_tests.py` |

## Pass / fail criteria
- A test case passes when its assertion holds. One failure fails the run.
- The validation engine passes only if it finds **all** 108 expected findings and **nothing else** in the defective data, and **nothing** in the clean data.
- Any problem found in the project's own code is logged as an execution defect (EXE-nn in [defect_report.md](defect_report.md)), fixed, and re-tested.

## Deliverables
Test strategy, this plan, [test cases](test_cases.md), the [test execution report](../reports/tests/test_execution_report.md) with HTML/JUnit/console evidence, the [defect report](defect_report.md), the [validation rules](validation_rules.md), and screenshots.

## Risks
| Risk | Mitigation |
|---|---|
| Validators and manifest share a blind spot (both wrong the same way) | SQL re-implements 11 rules independently; boundary tests are written by hand, not derived from the generator |
| Random data changes between runs | Fixed seed; committed CSVs; determinism test |
| UI features that AppTest can't drive (upload, download) | Tested in a real browser and recorded |
| Score misread as an industry standard | The method and weights are shown in the app and in the docs, labelled as project-specific |
