"""
Chart suggestions (EDA-03): rule-based suggestions from column_profiles and summary_stats.
No LLM. Output: list of { "columns": [str], "chart_type": str, "reason": str }.
"""

from typing import Any

# Rules (documented):
# Single column:
#   - categorical / low cardinality → bar
#   - numeric → histogram or bar (for few bins)
#   - date / datetime → line (time series)
# Two columns:
#   - categorical + numeric → bar (grouped or stacked)
#   - numeric + numeric → scatter
#   - date + numeric → line
#   - categorical + categorical → bar (grouped) or table
# Edge: no columns → []; all-null / unknown type → skip or "unknown"


def suggest_charts(
    column_profiles: list[dict[str, Any]],
    summary_stats: dict[str, Any],
) -> list[dict[str, Any]]:
    """
    Return suggested charts from column profiles and summary stats.
    Each item: { "columns": [str], "chart_type": str, "reason": str }.
    """
    suggestions: list[dict[str, Any]] = []
    if not column_profiles:
        return suggestions

    row_count = summary_stats.get("row_count") or 0
    valid_profiles = [p for p in column_profiles if _is_suggestible(p, row_count)]

    # Single-column suggestions
    for p in valid_profiles:
        name = p.get("name") or ""
        dtype = (p.get("type") or "text").lower()
        distinct = p.get("distinct_count") or 0

        if dtype in ("date", "datetime"):
            suggestions.append({
                "columns": [name],
                "chart_type": "line",
                "reason": "Date/datetime column; use line chart for time series.",
            })
        elif dtype == "numeric":
            if distinct <= 20 and row_count and distinct <= row_count:
                suggestions.append({
                    "columns": [name],
                    "chart_type": "bar",
                    "reason": "Numeric column with few distinct values; bar chart shows distribution.",
                })
            else:
                suggestions.append({
                    "columns": [name],
                    "chart_type": "histogram",
                    "reason": "Numeric column; histogram shows distribution.",
                })
        elif dtype == "categorical" or (dtype == "text" and distinct <= 30):
            suggestions.append({
                "columns": [name],
                "chart_type": "bar",
                "reason": "Categorical or low-cardinality column; use bar chart.",
            })
        else:
            suggestions.append({
                "columns": [name],
                "chart_type": "bar",
                "reason": "Text column; bar chart of top values or table.",
            })

    # Two-column pairs (first two suggestible columns, or categorical + numeric)
    cat_cols = [p["name"] for p in valid_profiles if (p.get("type") or "").lower() in ("categorical", "text") and (p.get("distinct_count") or 0) <= 50]
    num_cols = [p["name"] for p in valid_profiles if (p.get("type") or "").lower() == "numeric"]
    date_cols = [p["name"] for p in valid_profiles if (p.get("type") or "").lower() in ("date", "datetime")]

    if cat_cols and num_cols:
        suggestions.append({
            "columns": [cat_cols[0], num_cols[0]],
            "chart_type": "bar",
            "reason": "Categorical and numeric; grouped or stacked bar chart.",
        })
    if len(num_cols) >= 2:
        suggestions.append({
            "columns": [num_cols[0], num_cols[1]],
            "chart_type": "scatter",
            "reason": "Two numeric columns; scatter plot shows relationship.",
        })
    if date_cols and num_cols:
        suggestions.append({
            "columns": [date_cols[0], num_cols[0]],
            "chart_type": "line",
            "reason": "Date and numeric; line chart for time series.",
        })
    if len(cat_cols) >= 2:
        suggestions.append({
            "columns": [cat_cols[0], cat_cols[1]],
            "chart_type": "bar",
            "reason": "Two categorical columns; grouped bar or table.",
        })

    return suggestions


def _is_suggestible(profile: dict[str, Any], row_count: int) -> bool:
    """Skip all-null or unknown type."""
    if row_count and (profile.get("null_count") or 0) >= row_count:
        return False
    t = (profile.get("type") or "").lower()
    if t in ("unsupported", "unknown", ""):
        return False
    return True
