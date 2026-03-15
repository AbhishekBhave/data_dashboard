"""FastAPI app: dataset list, detail, EDA result, confirmed metrics. Run from project root: uvicorn app.api.main:app"""

import sys
from pathlib import Path

_project_root = Path(__file__).resolve().parent.parent.parent
if str(_project_root) not in sys.path:
    sys.path.insert(0, str(_project_root))

from fastapi import FastAPI, HTTPException

from ingestion.storage import list_uploads, get_upload
from eda import get_eda_result, run_eda
from eda.storage import get_confirmed_metrics

app = FastAPI(title="Nonprofit Impact Dashboard API", version="0.1.0")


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
