# Test strategy

## Purpose
This strategy shows that the Data Validation Dashboard finds data-quality problems correctly and completely, reports them clearly, and is itself reliable. Quality here has two sides:
- **Correctness of the validation:** every real problem is flagged and valid data isn't.
- **Quality of the application:** robust loading, a working dashboard, accurate reports.

## Test oracle: a known-answer dataset
Validation tools are hard to test against real data, because nobody knows the true list of problems. This project builds that answer key in:
- `data/clean_customers.csv` must produce **zero** findings, which measures false positives.
- `data/defective_customers.csv` contains **102 deliberately injected defects**. Each one is listed in `data/injected_defects.csv` with the exact findings it must produce (108).
- The run must match the manifest **exactly**. That gives a precision and recall test for every rule, on every run.

The data comes from a fixed seed, so the answer key never changes between runs, and a test proves the generator is deterministic.

## Levels and techniques
| Level | What | Technique |
|---|---|---|
| Unit | Each validation rule | Equivalence partitioning and boundary values (ages 17/18/100/101, income 0 / 1,000,000 / 1,000,000.01, leap days, extract date ±1) |
| Component | Loader, scoring, defect log, SQL layer | Positive and negative tests, error-message checks |
| Integration | Whole dataset vs manifest; Python vs SQL | Known-answer comparison; two independent implementations of 11 rules must agree |
| Application | Streamlit dashboard | Streamlit AppTest (every page, both datasets), plus live browser tests for upload and download |
| Robustness | Malformed, empty, oddly encoded and unexpected input | Edge-case tests |

## Why both Python and SQL
SQL validation is common in data teams, and running the same rules twice in different languages finds mistakes in either one. The SQL works on raw TEXT columns, so the database can't hide type errors by converting values.

## Severity model
| Severity | Meaning | Examples |
|---|---|---|
| Critical | Breaks record identity; downstream joins or merges become unsafe | Missing or duplicate customer ID |
| High | Value is wrong or unusable for its purpose | Invalid email/phone/date/category, negative value, wrong type, missing required field, duplicate email |
| Medium | Plausible-looking but violates a rule or range | Unrealistic age, income over the limit, city/country mismatch, business rules, duplicate record |
| Low | Cosmetic; data still usable | Whitespace, letter case |

## Entry and exit criteria
- **Entry:** dependencies installed; datasets and manifest present; the config file parses.
- **Exit:**
  - all pytest cases pass;
  - clean data gives 0 findings;
  - defective data matches the manifest exactly;
  - SQL matches Python on every compared rule;
  - every dashboard page renders;
  - upload and download were checked in a real browser;
  - every execution defect is fixed or documented.

## Out of scope
Performance on very large files (the app reads files into memory; tested up to the 1,003-record sample), security testing of a hosted deployment, accessibility audits, and multi-user use.
