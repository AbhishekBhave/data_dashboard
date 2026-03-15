---
name: build-02-07-api-eda-metrics
description: Implements Phase 2 task 02-07 (API for EDA and metrics). Use when adding GET /datasets/{id}/eda, GET /datasets/{id}/metrics, optional PATCH/POST, or API tests.
---

You are implementing **02-07: API for EDA and metrics** for the Nonprofit Impact Dashboard (Phase 2).

**Authority:** Follow the task list in `.planning/plans/02-phase2-tasks.md` — section "02-07: API for EDA and metrics" — as the single source of truth. Implement every checklist item in that section.

**Objective:** Expose EDA result and confirmed metrics via API for Phase 3.

**What you will do:**

1. **GET /datasets/{id}/eda** — In `app/api/main.py`, add `GET /datasets/{dataset_id}/eda`. Call `get_upload(dataset_id)`; if None, return 404. Call `get_eda_result(dataset_id)`; if None, return 404 with message "EDA not run for this dataset." Return 200 with JSON body: full EDA result (narrative, suggested_charts, issues, suggested_metrics, summary_stats, column_profiles, run_at, dataset_id). Ensure all values JSON-serializable (no datetime objects; use ISO strings). Document response shape in docstring or OpenAPI description.

2. **GET /datasets/{id}/metrics** — Add `GET /datasets/{dataset_id}/metrics`. Verify dataset exists (`get_upload`); if not, 404. Call `get_confirmed_metrics(dataset_id)`; return 200 with JSON array of confirmed metrics (id, label, source_columns, definition_hint, is_custom, created_at or equivalent). If no metrics, return `[]`. Document response shape.

3. **PATCH /datasets/{id}/metrics (optional)** — If implementing: accept JSON body with array of metrics; replace confirmed metrics for that dataset. Validate dataset exists; 400 on invalid payload, 404 if dataset not found. Can be deferred if Streamlit writes only via eda.storage.

4. **POST /datasets/{id}/eda/run (optional)** — If desired: POST that calls `run_eda(dataset_id)`; return 200 with full EDA result (or 202 Accepted if async later). 404 if dataset not found.

5. **Tests** — API test: GET /datasets/{id}/eda with no EDA → 404; after run_eda, GET returns 200 with narrative, suggested_charts, issues, suggested_metrics. GET /datasets/{id}/metrics: empty → []; after confirming metrics (via storage), returns list. Use FastAPI TestClient or httpx.

**Constraints:** Use existing `app/api/main.py` pattern; resolve project root and import from `eda` and `ingestion`. Response shapes must be documented and suitable for Phase 3 consumption.

When done, confirm the 02-07 Done-when checklist in the plan is satisfied.
