"""
Dashboard proposal wireframe schema (03-01).

The proposal is a structured spec (JSON-serializable) consumed by Phase 4 to generate
the final dashboard. Generated from EDA result and confirmed metrics via rules + templates.

Schema:
  - dataset_id: str
  - generated_at: str (ISO 8601)
  - layout: list of sections; each section has section_title and widgets
  - Widget: type, title, and optionally metric_id (single_metric), source_columns,
    chart_suggestion_ref (from EDA suggested_charts), position
"""

from typing import Any


def proposal_spec_shape() -> dict[str, Any]:
    """
    Return a minimal example of the dashboard proposal spec for documentation.
    Phase 4 MUST consume this contract to generate the dashboard.
    """
    return {
        "dataset_id": "uuid-string",
        "generated_at": "2026-03-14T12:00:00Z",
        "layout": [
            {
                "section_title": "Key metrics",
                "widgets": [
                    {
                        "type": "single_metric",
                        "title": "Total beneficiaries",
                        "metric_id": "metric-uuid-1",
                        "source_columns": ["beneficiaries_served"],
                        "position": 0,
                    }
                ],
            },
            {
                "section_title": "Charts",
                "widgets": [
                    {
                        "type": "bar",
                        "title": "By category",
                        "source_columns": ["category", "count"],
                        "chart_suggestion_ref": "Categorical and numeric; grouped or stacked bar chart.",
                        "position": 0,
                    }
                ],
            },
        ],
    }


# Widget type literals used in generation (must match Phase 4)
WIDGET_TYPES_CHART = ("bar", "line", "scatter", "histogram", "table")
WIDGET_TYPE_SINGLE_METRIC = "single_metric"
