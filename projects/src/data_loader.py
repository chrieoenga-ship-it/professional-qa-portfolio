"""Loading CSV data and checking its structure before validation.

Every value is read as text, exactly as it appears in the file. This is deliberate: converting
"thirty-five" or " Alice" to a number or a trimmed string at load time would hide the very
problems the validators are meant to find.
"""
from __future__ import annotations

import csv
import io
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import IO, Union

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "config" / "validation_rules.json"
Source = Union[str, Path, IO[bytes], IO[str], bytes]


class DataLoadError(ValueError):
    """Raised when a file can't be validated (wrong type, empty, unreadable, missing columns)."""


@dataclass
class LoadReport:
    rows: int
    columns: list[str]
    renamed_columns: dict[str, str] = field(default_factory=dict)
    unexpected_columns: list[str] = field(default_factory=list)
    encoding: str = "utf-8"


def load_rules(path: str | Path = CONFIG_PATH) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def normalise_header(name: str) -> str:
    """'Customer ID ' -> 'customer_id', so common header variants still match the rules."""
    return re.sub(r"[^a-z0-9]+", "_", str(name).strip().lower()).strip("_")


def _read_bytes(source: Source) -> bytes:
    if isinstance(source, bytes):
        return source
    if isinstance(source, (str, Path)):
        return Path(source).read_bytes()
    data = source.read()
    return data.encode("utf-8") if isinstance(data, str) else data


def _check_structure(text: str) -> None:
    """Reject files whose rows don't have the same number of fields as the header.

    Found during testing: pandas silently accepts a file with an unterminated quote (it swallows the
    rest of the file into one field) and pads short rows with empty values. A strict pass with the
    csv module catches both and names the offending line.
    """
    reader = csv.reader(io.StringIO(text), strict=True)
    try:
        header = next(reader)
        for row in reader:
            if row and len(row) != len(header):
                raise DataLoadError(f"Line {reader.line_num} has {len(row)} fields, but the header has {len(header)}. "
                                    "Check for missing or extra commas or quotes.")
    except csv.Error as exc:
        raise DataLoadError(f"The file could not be read as CSV (line {reader.line_num}): {exc}") from exc
    except StopIteration:
        raise DataLoadError("The file has no header row.") from None


def load_csv(source: Source, rules: dict | None = None, filename: str | None = None) -> tuple[pd.DataFrame, LoadReport]:
    """Read a CSV file as text and check that it has the columns the rules need.

    Returns a DataFrame indexed by 1-based record number (the first data row is record 1),
    plus a LoadReport. Raises DataLoadError with a user-friendly message on any problem.
    """
    rules = rules or load_rules()
    name = filename or (str(source) if isinstance(source, (str, Path)) else "")
    if name and not name.lower().endswith(".csv"):
        raise DataLoadError(f"Unsupported file type '{Path(name).suffix or name}'. Please upload a .csv file.")
    raw = _read_bytes(source)
    if not raw.strip():
        raise DataLoadError("The file is empty.")
    for encoding in ("utf-8-sig", "latin-1"):
        try:
            text = raw.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    _check_structure(text)
    try:
        df = pd.read_csv(io.StringIO(text), dtype=str, keep_default_na=False, na_filter=False)
    except pd.errors.ParserError as exc:
        raise DataLoadError(f"The file could not be read as CSV: {exc}") from exc
    except pd.errors.EmptyDataError as exc:
        raise DataLoadError("The file has no header row.") from exc

    original = list(df.columns)
    normalised = [normalise_header(c) for c in original]
    if len(set(normalised)) != len(normalised):
        dupes = sorted({c for c in normalised if normalised.count(c) > 1})
        raise DataLoadError(f"Duplicate column names after normalisation: {', '.join(dupes)}")
    df.columns = normalised
    expected = rules["expected_columns"]
    missing = [c for c in expected if c not in df.columns]
    if missing:
        raise DataLoadError("Missing required columns: " + ", ".join(missing)
                            + ". Expected columns: " + ", ".join(expected) + ".")
    unexpected = [c for c in df.columns if c not in expected]
    df = df[expected + unexpected]
    df.index = pd.RangeIndex(1, len(df) + 1, name="row_number")
    report = LoadReport(rows=len(df), columns=list(df.columns),
                        renamed_columns={o: n for o, n in zip(original, normalised) if o != n},
                        unexpected_columns=unexpected, encoding=encoding)
    return df, report
