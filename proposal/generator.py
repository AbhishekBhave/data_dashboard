"""
Proposal generation (03-01): build dashboard wireframe from EDA result and confirmed metrics.

Rules + templates only; no LLM. Order: key metrics first, then charts from EDA suggested_charts.
"""

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from eda.storage import get_confirmed_metrics, get_eda_result

from proposal.contracts import WIDGET_TYPE_SINGLE_METRIC


class ProposalNotReadyError(Exception):
    """Raised when EDA or confirmed metrics are missing and a proposal cannot be generated."""

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


def generate_proposal(
    dataset_id: str,
    storage_root: Path | None = None,
) -> dict[str, Any]:
    """
    Build a dashboard proposal spec from EDA result and confirmed metrics.

    Fetches EDA and confirmed metrics from storage; maps them to a layout (key metrics
    section + charts section). Does NOT persist the proposal (03-02 will do that).

    Returns:
        Proposal spec dict: dataset_id, generated_at, layout (list of sections with widgets).
        JSON-serializable and stable for Phase 4 consumption.

    Raises:
        ProposalNotReadyError: If EDA has not been run for the dataset or there are
            no confirmed metrics.
    """
    eda = get_eda_result(dataset_id, storage_root=storage_root)
    if eda is None:
        raise ProposalNotReadyError("EDA has not been run for this dataset. Run EDA first.")

    confirmed = get_confirmed_metrics(dataset_id, storage_root=storage_root)
    if not confirmed:
        raise ProposalNotReadyError(
            "No confirmed metrics. Confirm at least one metric on the Explore page before generating a proposal."
        )

    suggested_charts = eda.get("suggested_charts") or []
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    layout: list[dict[str, Any]] = []

    # Section 1: Key metrics (one widget per confirmed metric)
    metric_widgets: list[dict[str, Any]] = []
    for i, m in enumerate(confirmed):
        metric_widgets.append({
            "type": WIDGET_TYPE_SINGLE_METRIC,
            "title": m.get("label") or "Metric",
            "metric_id": m.get("id"),
            "source_columns": m.get("source_columns") or [],
            "position": i,
        })
    if metric_widgets:
        layout.append({"section_title": "Key metrics", "widgets": metric_widgets})

    # Section 2: Charts (from EDA suggested_charts)
    chart_widgets: list[dict[str, Any]] = []
    for i, ch in enumerate(suggested_charts):
        columns = ch.get("columns") or []
        chart_type = (ch.get("chart_type") or "bar").lower()
        if chart_type not in ("bar", "line", "scatter", "histogram", "table"):
            chart_type = "bar"
        title = _chart_title(columns, chart_type)
        chart_widgets.append({
            "type": chart_type,
            "title": title,
            "source_columns": columns,
            "chart_suggestion_ref": ch.get("reason") or f"Chart suggestion {i}",
            "position": i,
        })
    if chart_widgets:
        layout.append({"section_title": "Charts", "widgets": chart_widgets})

    return {
        "dataset_id": dataset_id,
        "generated_at": generated_at,
        "layout": layout,
    }


def _chart_title(columns: list[str], chart_type: str) -> str:
    """Generate a short title for a chart widget from columns and type."""
    if not columns:
        return f"{chart_type.title()} chart"
    if len(columns) == 1:
        return f"{columns[0]} ({chart_type})"
    return " vs ".join(columns[:3])  # cap for long column lists
