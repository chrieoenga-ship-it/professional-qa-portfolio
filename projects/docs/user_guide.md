# User guide

## Start the dashboard
```bat
.venv\Scripts\activate
streamlit run app.py
```
Your browser opens at `http://localhost:8501`. To stop the app, press **Ctrl+C** in the terminal.

## Choose a dataset
Use **Dataset** in the sidebar:
- **Defective sample (1,003 records):** the sample with 102 injected defects.
- **Clean sample (1,000 records):** valid data; every rule passes.
- **Uploaded: <file>:** appears after you validate your own file (see below).

## Pages
| Page | What you see |
|---|---|
| **Overview** | KPI cards (records, valid, invalid, defects, quality score), the quality distribution, PASS/FAIL per rule, and how the score is calculated |
| **Data quality** | Counts for missing values, duplicates, invalid formats, data types, ranges, business and reference rules, and formatting; invalid records by column; the rule table; Python vs SQL comparison |
| **Defect analysis** | Defects by category and severity, and the defect log, filterable by severity, category and origin |
| **Data explorer** | Search across all fields, show only records with defects or with a specific rule, see the findings for one record, and compare a record in the clean and defective samples |
| **Validate a file** | Upload your own CSV and validate it |
| **Reports** | Download validation results (CSV), the defect log (CSV), the quality summary (JSON) and a full HTML report |

## Validating your own file
1. Open **Validate a file** and choose a `.csv` file.
2. The file needs the 12 columns listed on the page.
   - Column order doesn't matter, and headers like `Customer ID` are understood as `customer_id`.
   - Extra columns are kept but not validated.
3. If the file can't be validated, a red message explains why:
   - wrong file type;
   - empty file;
   - missing columns (each one is named);
   - a line with the wrong number of fields;
   - duplicate column names.
4. When it validates, you'll see the record counts and score. Click **Open this file in the dashboard** to explore it on the other pages.

Uploaded files stay in your browser session only; nothing is saved to disk.

## Understanding results
- A **finding** is one failed rule for one value (or one record, for duplicate records). Each finding has a rule, record, column, invalid value, description, severity and status.
- **Valid records** have no findings at all.
- **Severity:**
  - Critical: identity problems.
  - High: wrong or unusable values.
  - Medium: rule or range violations.
  - Low: cosmetic problems.
- **Origin** (sample data only) shows which injected defect caused a finding. "Not in injection manifest" would mean a problem nobody planted.

## The quality score
Score = 100 × (0.25 × completeness + 0.20 × uniqueness + 0.35 × validity + 0.20 × consistency). Each dimension is the share of records without that kind of problem. The weights are set in `config/validation_rules.json`. The score is a transparent, project-specific measure, not an industry standard. Always read it together with the valid-record rate, because a record with several problems lowers each affected dimension once.

## Command-line use (no dashboard)
```bat
python scripts\run_validation.py   :: writes reports\clean\ and reports\defective\ (CSV, JSON, HTML) and a SQLite database
python scripts\run_tests.py        :: runs all tests and writes reports\tests\
```

## SQL scripts
- **To run the SQL checks automatically,** use `python scripts\run_validation.py`. It loads the data into SQLite, runs every query in `sql/validation_queries.sql` and compares the results with Python.
- **To run them by hand:**
  1. Open `reports\customers_defective.db` in any SQLite tool, such as DB Browser for SQLite.
  2. Run the `setup` block from `sql/validation_queries.sql`.
  3. Run any query, replacing the `:parameters` with the values given in the file header.
