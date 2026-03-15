"""Parse CSV and Excel (.xlsx) with validation and column-type detection."""

import io
from pathlib import Path
from typing import Any

import pandas as pd

from core.config import get_limits
from ingestion.parsers.column_types import detect_column_types
from ingestion.validation import (
    validate_file_size,
    validate_row_count,
    format_parse_error,
)


def parse_csv(
    content: bytes | Path | str,
    limits: dict[str, int] | None = None,
) -> dict[str, Any] | str:
    """
    Parse CSV from bytes or file path. Apply size and row-count validation.
    Returns {"df", "column_types", "row_count"} on success, or an error string.
    """
    if limits is None:
        limits = get_limits()

    # Resolve size
    if isinstance(content, bytes):
        size_bytes = len(content)
        raw: bytes = content
    else:
        path = Path(content)
        if not path.is_file():
            return format_parse_error("csv", f"File not found: {path}")
        size_bytes = path.stat().st_size
        raw = path.read_bytes()

    err = validate_file_size(size_bytes, limits=limits)
    if err:
        return err

    # Parse
    try:
        if isinstance(content, bytes):
            df = pd.read_csv(io.BytesIO(content), encoding="utf-8")
        else:
            df = pd.read_csv(path, encoding="utf-8")
    except UnicodeDecodeError:
        try:
            if isinstance(content, bytes):
                df = pd.read_csv(io.BytesIO(content), encoding="latin-1")
            else:
                df = pd.read_csv(path, encoding="latin-1")
        except Exception as e:
            return format_parse_error("csv", str(e))
    except Exception as e:
        return format_parse_error("csv", str(e))

    row_count = len(df)
    err = validate_row_count(row_count, limits=limits)
    if err:
        return err

    column_types = detect_column_types(df)
    return {"df": df, "column_types": column_types, "row_count": row_count}


def parse_excel(
    content: bytes | Path | str,
    limits: dict[str, int] | None = None,
) -> dict[str, Any] | str:
    """
    Parse first sheet of Excel (.xlsx) from bytes or file path. Apply size and row-count validation.
    Returns {"df", "column_types", "row_count"} on success, or an error string.
    """
    if limits is None:
        limits = get_limits()

    if isinstance(content, bytes):
        size_bytes = len(content)
    else:
        path = Path(content)
        if not path.is_file():
            return format_parse_error("Excel (.xlsx)", f"File not found: {path}")
        size_bytes = path.stat().st_size

    err = validate_file_size(size_bytes, limits=limits)
    if err:
        return err

    try:
        if isinstance(content, bytes):
            df = pd.read_excel(io.BytesIO(content), engine="openpyxl", sheet_name=0)
        else:
            df = pd.read_excel(Path(content), engine="openpyxl", sheet_name=0)
    except Exception as e:
        return format_parse_error("Excel (.xlsx)", str(e))

    if df is None or (isinstance(df, dict) and not df):
        return format_parse_error("Excel (.xlsx)", "No sheet or empty workbook")
    if isinstance(df, dict):
        df = next(iter(df.values()))

    row_count = len(df)
    err = validate_row_count(row_count, limits=limits)
    if err:
        return err

    column_types = detect_column_types(df)
    return {"df": df, "column_types": column_types, "row_count": row_count}
