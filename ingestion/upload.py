"""Upload pipeline: parse (with validation) → persist. Returns success payload or error string."""

import logging
from pathlib import Path
from typing import Any

from ingestion.parsers import parse_csv, parse_excel
from ingestion.storage import save_upload

logger = logging.getLogger(__name__)


def run_upload_pipeline(
    file_bytes: bytes,
    filename: str,
    *,
    storage_root: Path | None = None,
) -> dict[str, Any] | str:
    """
    Parse file (CSV or .xlsx), validate, and persist. Called from UI or API.

    :param file_bytes: Raw file content.
    :param filename: Original filename (e.g. "data.csv" or "data.xlsx").
    :param storage_root: Optional base path for uploads and DB (for tests); default uses project root.
    :return: On success, dict with upload_id, filename, row_count, column_types.
             On failure, a single error string for the user.
    """
    name_lower = filename.lower().strip()
    if name_lower.endswith(".csv"):
        result = parse_csv(file_bytes)
    elif name_lower.endswith(".xlsx"):
        result = parse_excel(file_bytes)
    else:
        return (
            "Unsupported format. Please upload a CSV or Excel (.xlsx) file."
        )

    if isinstance(result, str):
        return result

    size = len(file_bytes)
    upload_id = save_upload(
        file_bytes,
        filename,
        size=size,
        row_count=result["row_count"],
        column_types=result["column_types"],
        storage_root=storage_root,
    )
    # Trigger EDA after successful upload. Import here to avoid circular imports (eda depends on ingestion).
    try:
        from eda import run_eda
        run_eda(upload_id, storage_root=storage_root)
    except Exception as e:
        logger.exception("EDA failed after upload (upload_id=%s). EDA may be retried from the EDA page.", upload_id)
        # Do not fail the upload; user still gets success and can re-run EDA later.
    return {
        "upload_id": upload_id,
        "filename": filename,
        "row_count": result["row_count"],
        "column_types": result["column_types"],
    }
