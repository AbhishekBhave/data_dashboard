"""
EDA pipeline: load dataset by id, run ydata-profiling (minimal), persist structured result.

Uses ingestion.storage.get_upload and ingestion.parsers (Option A) for consistency.
Profile scope: minimal=True for 02-01 to keep run time and stored JSON size reasonable.
"""

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from ingestion.parsers import parse_csv, parse_excel
from ingestion.storage import get_upload

from eda.pipeline.chart_suggestions import suggest_charts
from eda.pipeline.issues import detect_issues
from eda.pipeline.metric_inference import infer_metrics_heuristic, infer_metrics_llm, merge_and_dedupe
from eda.pipeline.narrative import generate_narrative
from eda.storage import save_eda_result


class DatasetNotFoundError(Exception):
    """Raised when the dataset id is not found in upload storage."""

    def __init__(self, dataset_id: str) -> None:
        self.dataset_id = dataset_id
        super().__init__(f"Dataset not found: {dataset_id}")


class EDARunError(Exception):
    """Raised when EDA cannot be run (e.g. file unreadable, parse error)."""

    pass


def _load_dataframe(dataset_id: str, storage_root: Path | None) -> tuple[pd.DataFrame, list[dict[str, str]]]:
    """Load upload metadata and parse file to DataFrame and column_types. Raises on failure."""
    meta = get_upload(dataset_id, storage_root=storage_root)
    if meta is None:
        raise DatasetNotFoundError(dataset_id)

    file_path = Path(meta["file_path"])
    if not file_path.is_file():
        raise EDARunError(f"File not found: {file_path}")

    filename = (meta.get("filename") or "").lower().strip()
    if filename.endswith(".csv"):
        result = parse_csv(file_path)
    elif filename.endswith(".xlsx"):
        result = parse_excel(file_path)
    else:
        raise EDARunError(f"Unsupported format for {meta.get('filename', '')}. Use CSV or .xlsx.")

    if isinstance(result, str):
        raise EDARunError(f"Dataset unreadable: {result}")

    df = result["df"]
    column_types = result.get("column_types") or []
    return df, column_types


def _profile_to_contract(
    df: pd.DataFrame,
    profile_json: dict[str, Any],
    column_types_from_upload: list[dict[str, str]],
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """
    Build 02-01 summary_stats and column_profiles from ydata-profiling JSON.
    Uses profile when available; falls back to DataFrame and upload column_types.
    All values are JSON-serializable (no pandas types).
    """
    table = profile_json.get("table") or {}
    variables = profile_json.get("variables") or {}

    n = table.get("n")
    if n is None and len(df) is not None:
        n = len(df)
    n_var = table.get("n_var")
    if n_var is None and df is not None:
        n_var = len(df.columns) if not df.empty else 0

    row_count = int(n) if n is not None else 0
    column_count = int(n_var) if n_var is not None else 0
    column_names = list(df.columns.astype(str)) if df is not None and not df.empty else []

    summary_stats: dict[str, Any] = {
        "row_count": row_count,
        "column_count": column_count,
        "column_names": column_names,
    }

    type_by_name = {c["name"]: c["type"] for c in column_types_from_upload}

    column_profiles: list[dict[str, Any]] = []
    for col in column_names:
        var = variables.get(col) or {}
        dtype = type_by_name.get(col) or var.get("type") or "Unsupported"
        if isinstance(dtype, str):
            dtype = dtype.lower() or "text"
        else:
            dtype = str(dtype).lower() if dtype is not None else "text"

        count = var.get("count")
        n_missing = var.get("n_missing")
        if count is None and col in df.columns:
            count = int(df[col].notna().sum())
        if n_missing is None and col in df.columns:
            n_missing = int(df[col].isna().sum())
        total = row_count or (int(count) + int(n_missing) if count is not None and n_missing is not None else 0)
        null_count = int(n_missing) if n_missing is not None else 0
        null_pct = (100.0 * null_count / total) if total else 0.0
        distinct_count = var.get("n_distinct")
        if distinct_count is None and col in df.columns:
            distinct_count = int(df[col].nunique())
        distinct_count = int(distinct_count) if distinct_count is not None else 0

        rec: dict[str, Any] = {
            "name": str(col),
            "type": dtype,
            "null_count": null_count,
            "null_pct": round(null_pct, 4),
            "distinct_count": distinct_count,
        }
        # Numeric stats
        for key in ("min", "max", "mean", "std"):
            v = var.get(key)
            if v is not None and not (isinstance(v, float) and (v != v)):  # skip NaN
                try:
                    rec[key] = float(v)
                except (TypeError, ValueError):
                    pass
        column_profiles.append(rec)

    return summary_stats, column_profiles


def _run_profiling(df: pd.DataFrame) -> dict[str, Any]:
    """
    Run ydata-profiling with minimal=True and return the report as a JSON-serializable dict.
    """
    import json
    from ydata_profiling import ProfileReport

    report = ProfileReport(df, minimal=True)
    json_str = report.to_json()
    return json.loads(json_str)


def run_eda(
    dataset_id: str,
    storage_root: Path | None = None,
) -> dict[str, Any]:
    """
    Load dataset, run profiling, persist EDA result, and return the result dict.
    Idempotent: re-run overwrites the existing result for this dataset_id.
    Raises DatasetNotFoundError if dataset_id is unknown, EDARunError on parse/profile failure.
    """
    df, column_types = _load_dataframe(dataset_id, storage_root)
    profile_dict = _run_profiling(df)
    summary_stats, column_profiles = _profile_to_contract(df, profile_dict, column_types)

    run_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    result: dict[str, Any] = {
        "dataset_id": dataset_id,
        "run_at": run_at,
        "summary_stats": summary_stats,
        "column_profiles": column_profiles,
    }

    # 02-02: chart suggestions, issues, narrative (same SQLite row)
    result["suggested_charts"] = suggest_charts(column_profiles, summary_stats)
    result["issues"] = detect_issues(df, column_profiles)
    result["narrative"] = generate_narrative(result)

    # 02-03: suggested_metrics (heuristic + LLM, merge/dedupe), stored in same EDA result JSON
    sample_rows = df.head(5).to_dict("list") if df is not None and not df.empty else None
    heuristic_metrics = infer_metrics_heuristic(column_profiles, sample_rows)
    llm_metrics = infer_metrics_llm(column_profiles, sample_rows, heuristic_metrics)
    merged = merge_and_dedupe(heuristic_metrics, llm_metrics)
    result["suggested_metrics"] = merged

    save_eda_result(dataset_id, result, storage_root=storage_root)
    return result
