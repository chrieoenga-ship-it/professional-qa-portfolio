"""Smoke tests for the Streamlit dashboard, using Streamlit's built-in AppTest runner.

Each page is rendered with both sample datasets and must produce no exceptions. The CSV upload and
the download buttons can't be driven by AppTest, so they were tested in a real browser
(see docs/test_execution_report.md).
"""
from __future__ import annotations

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "app.py")
PAGES = ["Overview", "Data quality", "Defect analysis", "Data explorer", "Validate a file", "Reports"]
DATASETS = ["Defective sample (1,003 records)", "Clean sample (1,000 records)"]


def render(page: str, dataset: str) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["page"] = page
    at.session_state["choice"] = dataset
    return at.run()


@pytest.mark.parametrize("dataset", DATASETS)
@pytest.mark.parametrize("page", PAGES)
def test_every_page_renders_without_errors(page, dataset):
    at = render(page, dataset)
    assert not at.exception, [e.value for e in at.exception]
    assert at.title[0].value in {"Overview", "Data quality analysis", "Defect analysis", "Data explorer",
                                 "Validate a file", "Reports"}


def test_overview_kpis_match_the_validation_engine():
    at = render("Overview", DATASETS[0])
    html = " ".join(m.value for m in at.markdown)
    for expected in ["1,003", "901", "102", "108", "97.0"]:
        assert expected in html, expected


def test_clean_dataset_shows_no_defects():
    at = render("Defect analysis", DATASETS[1])
    assert any("No defects found" in s.value for s in at.success)


def test_explorer_search_filters_records():
    at = render("Data explorer", DATASETS[0])
    at.text_input[0].input("Nairobi").run()
    assert any("32 of 1,003 records" in c.value for c in at.caption)
