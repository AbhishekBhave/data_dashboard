"""Rule-based column type detection: numeric, date, text, categorical."""

import pandas as pd

# Categorical if proportion of unique values is below this (e.g. < 20% unique -> categorical)
CATEGORICAL_UNIQUE_RATIO_THRESHOLD = 0.2


def detect_column_types(df: pd.DataFrame) -> list[dict[str, str]]:
    """
    Classify each column as numeric, date, text, or categorical.
    Returns list of {"name": str, "type": str}.
    """
    if df.empty or len(df.columns) == 0:
        return []

    result: list[dict[str, str]] = []
    n_rows = len(df)

    for col in df.columns:
        series = df[col]
        # Drop nulls for type inference; all-null -> text
        non_null = series.dropna()
        if len(non_null) == 0:
            result.append({"name": str(col), "type": "text"})
            continue

        dtype = _infer_single_column(series, n_rows)
        result.append({"name": str(col), "type": dtype})

    return result


def _infer_single_column(series: pd.Series, n_rows: int) -> str:
    # Try numeric first (most non-null values must convert)
    try:
        numeric = pd.to_numeric(series, errors="coerce")
        non_null = series.notna().sum()
        if non_null > 0 and numeric.notna().sum() >= 0.9 * non_null:
            return "numeric"
    except (TypeError, ValueError):
        pass

    # Try datetime (most non-null values must convert)
    try:
        dt = pd.to_datetime(series, errors="coerce")
        non_null = series.notna().sum()
        if non_null > 0 and dt.notna().sum() >= 0.9 * non_null:
            return "date"
    except (TypeError, ValueError):
        pass

    # Default to text; check categorical (low cardinality)
    n_unique = series.nunique()
    if n_rows > 0 and n_unique / n_rows <= CATEGORICAL_UNIQUE_RATIO_THRESHOLD:
        return "categorical"
    return "text"
