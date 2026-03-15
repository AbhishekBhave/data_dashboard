"""
Data issues (EDA-04): detect all-null, zero variance, high null rate.
Returns list of { "severity": "warning"|"error", "message": str, "column": str | null }.
"""

from typing import Any

import pandas as pd

# Severity: "error" for all-null; "warning" for zero variance and high null rate (>50%).


def detect_issues(
    df: pd.DataFrame,
    column_profiles: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """
    Detect data quality issues from DataFrame and column profiles.
    Returns list of { "severity": str, "message": str, "column": str | null }.
    """
    issues: list[dict[str, Any]] = []
    row_count = len(df) if df is not None else 0
    profile_by_name = {p.get("name"): p for p in (column_profiles or []) if p.get("name") is not None}

    for p in (column_profiles or []):
        name = p.get("name")
        if name is None:
            continue
        null_count = p.get("null_count")
        null_pct = p.get("null_pct")
        distinct_count = p.get("distinct_count")
        dtype = (p.get("type") or "").lower()

        # All-null: error
        if row_count and null_count is not None and null_count >= row_count:
            issues.append({
                "severity": "error",
                "message": "Column is entirely null.",
                "column": name,
            })
            continue
        if null_pct is not None and null_pct >= 100:
            issues.append({
                "severity": "error",
                "message": "Column is entirely null.",
                "column": name,
            })
            continue

        # Zero variance: numeric min==max, or categorical/text distinct_count==1
        if dtype == "numeric":
            min_val = p.get("min")
            max_val = p.get("max")
            if min_val is not None and max_val is not None and min_val == max_val and (null_count or 0) < (row_count or 1):
                issues.append({
                    "severity": "warning",
                    "message": "Numeric column has zero variance (constant value).",
                    "column": name,
                })
        elif distinct_count == 1 and row_count and (null_count or 0) < row_count:
            issues.append({
                "severity": "warning",
                "message": "Column has only one distinct value (zero variance).",
                "column": name,
            })

        # High null rate (>50%): warning
        if null_pct is not None and 50 < null_pct < 100:
            issues.append({
                "severity": "warning",
                "message": f"High null rate ({null_pct:.0f}%).",
                "column": name,
            })

    return issues
