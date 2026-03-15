"""FastAPI app: dataset list, detail, EDA, metrics, proposal, feedback. Run from project root: uvicorn app.api.main:app"""

import sys
from pathlib import Path
from typing import Any

_project_root = Path(__file__).resolve().parent.parent.parent
if str(_project_root) not in sys.path:
    sys.path.insert(0, str(_project_root))

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from ingestion.storage import list_uploads, get_upload
from eda import get_eda_result, run_eda
from eda.storage import get_confirmed_metrics
from proposal import get_feedback, get_proposal, generate_proposal, save_feedback, save_proposal, ProposalNotReadyError

app = FastAPI(title="Nonprofit Impact Dashboard API", version="0.1.0")

# --- 03-05: Feedback request body (Phase 4 can rely on this schema) ---
EDIT_TYPES = ("add_filter", "change_chart", "emphasize_metric", "remove_widget", "other")


class FeedbackEditItem(BaseModel):
    """One edit request. type must be one of add_filter, change_chart, emphasize_metric, remove_widget, other."""

    type: str = Field(..., description="Edit type: add_filter | change_chart | emphasize_metric | remove_widget | other")
    target_id: str | None = Field(None, description="Optional target widget or metric id")
    detail: str | None = Field(None, description="Optional free-form detail")


class FeedbackBody(BaseModel):
    """Structured feedback for the dashboard proposal. Consumed by Phase 4."""

    approved: bool = Field(..., description="True = approve as-is; False = request edits")
    edits: list[FeedbackEditItem] = Field(default_factory=list, description="Edit requests when approved=False")
    free_text: str = Field("", description="Optional additional comments")


@app.get("/datasets")
def datasets_list() -> list[dict]:
    """List all datasets: id, filename, row_count, created_at."""
    return list_uploads()


@app.get("/datasets/{dataset_id}")
def dataset_detail(dataset_id: str) -> dict:
    """Dataset detail including column_types (name, type)."""
    meta = get_upload(dataset_id)
    if meta is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    return meta


@app.get(
    "/datasets/{dataset_id}/eda",
    responses={
        200: {
            "description": "Full EDA result (narrative, suggested_charts, issues, suggested_metrics, summary_stats, column_profiles, run_at, dataset_id). All values JSON-serializable; run_at is ISO 8601 UTC.",
        },
        404: {"description": "Dataset not found or EDA not run for this dataset."},
    },
)
def get_dataset_eda(dataset_id: str) -> dict:
    """
    Return the full EDA result for the dataset.
    Response: dataset_id, run_at (ISO 8601), summary_stats, column_profiles,
    narrative, suggested_charts, issues, suggested_metrics.
    """
    if get_upload(dataset_id) is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    result = get_eda_result(dataset_id)
    if result is None:
        raise HTTPException(status_code=404, detail="EDA not run for this dataset.")
    return result


@app.get(
    "/datasets/{dataset_id}/metrics",
    responses={
        200: {
            "description": "Array of confirmed metrics: id, label, source_columns (list), definition_hint, is_custom, created_at. Empty array if none.",
        },
        404: {"description": "Dataset not found."},
    },
)
def get_dataset_metrics(dataset_id: str) -> list[dict]:
    """Return confirmed metrics for the dataset. Empty list if none confirmed."""
    if get_upload(dataset_id) is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    return get_confirmed_metrics(dataset_id)


@app.get(
    "/datasets/{dataset_id}/proposal",
    responses={
        200: {
            "description": "Proposal spec (wireframe): dataset_id, generated_at (ISO 8601), layout (sections with widgets). Phase 4 consumes this to generate the dashboard.",
        },
        404: {"description": "Dataset not found or proposal not generated yet."},
    },
)
def get_dataset_proposal(dataset_id: str) -> dict[str, Any]:
    """Return the stored dashboard proposal spec for the dataset. 404 if not generated."""
    if get_upload(dataset_id) is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    spec = get_proposal(dataset_id)
    if spec is None:
        raise HTTPException(status_code=404, detail="Proposal not generated for this dataset.")
    return spec


@app.post(
    "/datasets/{dataset_id}/proposal",
    responses={
        200: {"description": "Proposal generated and persisted; body is the proposal spec."},
        404: {"description": "Dataset not found."},
        422: {"description": "EDA not run or no confirmed metrics (proposal not ready)."},
    },
)
def post_dataset_proposal(dataset_id: str) -> dict[str, Any]:
    """Generate proposal from EDA + confirmed metrics, persist, and return the spec. Overwrites existing proposal."""
    if get_upload(dataset_id) is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    try:
        spec = generate_proposal(dataset_id)
        save_proposal(dataset_id, spec)
        return spec
    except ProposalNotReadyError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get(
    "/datasets/{dataset_id}/feedback",
    responses={
        200: {
            "description": "Stored feedback: approved (bool), edits (list of {type, target_id?, detail?}), free_text, submitted_at. Phase 4 consumes this.",
        },
        404: {"description": "Dataset not found or feedback not submitted yet."},
    },
)
def get_dataset_feedback(dataset_id: str) -> dict[str, Any]:
    """Return the stored feedback for the proposal. 404 if not submitted."""
    if get_upload(dataset_id) is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    feedback = get_feedback(dataset_id)
    if feedback is None:
        raise HTTPException(status_code=404, detail="Feedback not submitted for this dataset.")
    return feedback


@app.post(
    "/datasets/{dataset_id}/feedback",
    responses={
        200: {"description": "Feedback saved. Body: approved, edits, free_text, submitted_at."},
        404: {"description": "Dataset not found."},
        422: {"description": "Validation error (e.g. invalid edit type)."},
    },
)
def post_dataset_feedback(dataset_id: str, body: FeedbackBody) -> dict[str, Any]:
    """Submit or replace feedback for the proposal. One round per dataset; resubmit overwrites."""
    if get_upload(dataset_id) is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    for e in body.edits:
        if e.type not in EDIT_TYPES:
            raise HTTPException(status_code=422, detail=f"Invalid edit type: {e.type}. Must be one of {EDIT_TYPES}")
    payload = {
        "approved": body.approved,
        "edits": [{"type": e.type, "target_id": e.target_id, "detail": e.detail} for e in body.edits],
        "free_text": body.free_text or "",
    }
    save_feedback(dataset_id, payload)
    out = get_feedback(dataset_id)
    assert out is not None
    return out


@app.post(
    "/datasets/{dataset_id}/eda/run",
    responses={
        200: {"description": "EDA run completed; body is full EDA result."},
        404: {"description": "Dataset not found."},
    },
)
def run_dataset_eda(dataset_id: str) -> dict:
    """Run EDA for the dataset (idempotent; overwrites existing result). Returns full EDA result."""
    if get_upload(dataset_id) is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    try:
        return run_eda(dataset_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
