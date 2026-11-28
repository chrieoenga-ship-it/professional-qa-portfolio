# Screenshots

All screenshots are browser captures of the running application (`streamlit run app.py`) or of the generated pytest report, taken with Playwright in Chrome on 29 November 2026. They aren't mock-ups.

| File | Shows |
|---|---|
| `01_dashboard_overview.png` | Overview: KPI cards, data quality distribution, validation results by rule, score breakdown (defective sample) |
| `02_quality_score_breakdown.png` | How the quality score is calculated: dimensions, weights, contributions |
| `03_data_quality_metrics.png` | Data quality analysis: counts by problem type, invalid records by column, missing values, rule table |
| `04_defect_analysis.png` | Defects by category and severity, filterable defect log |
| `05_data_explorer.png` | Data explorer filtered to records with defects, with record detail |
| `06_compare_clean_vs_defective.png` | Clean vs defective comparison for record 77 (invalid email injected) |
| `07_upload_error_missing_columns.png` | Upload of a CSV with missing columns: the error names each one |
| `08_validation_results_upload.png` | Successful upload: 60 records validated, headers normalised, extra column reported |
| `09_downloadable_reports.png` | Reports page with the four downloads |
| `10_automated_test_execution.png` | pytest-html report: 158 passed, 0 failed |
