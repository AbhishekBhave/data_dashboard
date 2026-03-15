# Nonprofit Impact Dashboard System

Nonprofit staff upload their data, get an EDA-driven dashboard proposal, give feedback, and receive a fully functioning dashboard that cleanly displays their impact—without needing to be data or design experts.

## Setup

**Requirements:** Python 3.10+ (3.12 recommended)

1. **Create and activate a virtual environment** (from project root):

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate   # Windows: .venv\Scripts\activate
   ```

2. **Install dependencies:**

   ```bash
   pip install -r requirements.txt
   ```

3. **Optional:** Copy `.env.example` to `.env` and set any overrides (e.g. `MAX_FILE_SIZE_MB`, `MAX_ROWS`). If you don’t, defaults in `core/config/settings.py` are used.

## Run the web app

From the **project root**:

```bash
streamlit run app/web/app.py
```

Then open the URL shown in the terminal (usually http://localhost:8501).

## Run the API

From the **project root**:

```bash
uvicorn app.api.main:app --reload
```

- `GET /datasets` — list datasets (id, filename, row_count, created_at)
- `GET /datasets/{id}` — dataset detail including column_types
- `GET /datasets/{id}/eda` — full EDA result (narrative, suggested_charts, issues, suggested_metrics, summary_stats, column_profiles). 404 if EDA not run.
- `GET /datasets/{id}/metrics` — confirmed metrics for the dataset (id, label, source_columns, definition_hint, is_custom, created_at). Empty array if none.
- `POST /datasets/{id}/eda/run` — run EDA for the dataset (idempotent); returns full EDA result.
- Docs: http://localhost:8000/docs

## Project layout

- `app/web/` — Streamlit UI (Upload home, Explore/EDA page)
- `app/api/` — FastAPI (datasets, EDA, metrics)
- `core/config/` — Environment and upload limit constants
- `eda/` — EDA pipeline (profiling, narrative, charts, issues, metric inference), storage (EDA results + confirmed metrics)
- `ingestion/` — Upload, validation, parsers, storage (Phase 1)
- `tests/` — Tests
- `.planning/` — Roadmap, requirements, and phase plans

## Phase 1

Foundation & ingestion: CSV/Excel upload, validation, column-type detection, persistence. See `.planning/plans/01-phase1.md`.

## Phase 2 — EDA & metrics (02-01 through 02-07)

**Trigger on upload:** EDA runs automatically after each successful upload. If EDA fails (e.g. LLM timeout, profiling error), the upload still succeeds; you can re-run EDA from the EDA page (see 02-05).

**Re-run:** Re-running EDA for the same dataset overwrites the previous result. From the Streamlit app, open the Explore/EDA page and use **Run EDA** or **Re-run EDA** for the selected dataset.

Run EDA from code:

```python
from eda import run_eda, get_eda_result

# After a dataset is uploaded (you have its id from the upload response):
result = run_eda("dataset-uuid-here")  # loads data, runs ydata-profiling, saves to SQLite
# result has: dataset_id, run_at, summary_stats, column_profiles, narrative, suggested_charts, issues, suggested_metrics

stored = get_eda_result("dataset-uuid-here")  # read back from SQLite, or None if not run
```

EDA uses the same database as uploads (`uploads_meta.db`). Requires `ydata-profiling>=4.18` (Python 3.10–3.13).
