"""EDA result schema (02-01 + 02-02 + 02-03): summary_stats, column_profiles, narrative, suggested_charts, issues, suggested_metrics."""

from typing import Any

# 02-01: dataset_id, run_at, summary_stats, column_profiles (see below).
# 02-02: narrative, suggested_charts, issues.
# 02-03: suggested_metrics: list of {id, label, source_columns, definition_hint, inferred_by: "heuristic"|"llm"|"hybrid"}.
# Storage: one JSON blob per dataset in eda_results.result_json (option A); one GET returns full EDA + suggestions.

# summary_stats: row_count, column_count, column_names (list)
# column_profiles: list of dicts; each has name, type, null_count, null_pct, distinct_count;
#   for numeric columns add min, max, mean, std (or omit if not available).


def eda_result_shape() -> dict[str, Any]:
    """Return a minimal example of the full EDA result (02-01 + 02-02) for documentation."""
    return {
        "dataset_id": "uuid-string",
        "run_at": "2026-03-14T12:00:00Z",
        "summary_stats": {
            "row_count": 0,
            "column_count": 0,
            "column_names": [],
        },
        "column_profiles": [
            {
                "name": "col_a",
                "type": "numeric",
                "null_count": 0,
                "null_pct": 0.0,
                "distinct_count": 0,
                "min": 0.0,
                "max": 0.0,
                "mean": 0.0,
                "std": 0.0,
            }
        ],
        "narrative": "Dataset contains 0 rows and 0 columns.",
        "suggested_charts": [{"columns": ["col_a"], "chart_type": "bar", "reason": "Categorical column; use bar chart."}],
        "issues": [{"severity": "warning", "message": "High null rate (>50%).", "column": "col_a"}],
        "suggested_metrics": [
            {"id": "uuid", "label": "Total beneficiaries", "source_columns": ["beneficiaries_served"], "definition_hint": "Sum or count.", "inferred_by": "heuristic"}
        ],
    }
