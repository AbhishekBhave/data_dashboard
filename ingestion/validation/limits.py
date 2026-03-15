"""Centralized validation: file size and row count limits; clear user-facing error messages."""

from core.config import get_limits


def validate_file_size(
    size_bytes: int,
    limits: dict[str, int] | None = None,
) -> str | None:
    """
    Return a clear error message if file exceeds max size, else None.
    """
    if limits is None:
        limits = get_limits()
    max_mb = limits["max_file_size_mb"]
    max_bytes = max_mb * 1024 * 1024
    if size_bytes > max_bytes:
        return (
            f"File exceeds the maximum size of {max_mb} MB. "
            "Please upload a smaller file."
        )
    return None


def validate_row_count(
    row_count: int,
    limits: dict[str, int] | None = None,
) -> str | None:
    """
    Return a clear error message if row count exceeds limit, else None.
    """
    if limits is None:
        limits = get_limits()
    max_rows = limits["max_rows"]
    if row_count > max_rows:
        return (
            f"Dataset has more than {max_rows:,} rows. "
            "Please reduce the number of rows."
        )
    return None


def format_parse_error(file_type: str, reason: str) -> str:
    """
    Return a clear user-facing message for parse failures.
    file_type: "csv" or "excel" (or "Excel .xlsx").
    """
    kind = file_type.strip().lower()
    if kind == "csv":
        return f"File could not be parsed as CSV: {reason}"
    if kind in ("excel", "xlsx", "excel .xlsx"):
        return f"File could not be parsed as Excel (.xlsx): {reason}"
    return f"File could not be parsed ({file_type}): {reason}"
