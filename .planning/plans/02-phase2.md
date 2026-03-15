# Phase 2 Plan: EDA & metric inference

**Phase:** 2 of 5  
**Goal:** System runs autonomous EDA on uploaded data; users get a narrative summary, chart suggestions, and inferred impact metrics they can confirm, rename, drop, or define manually when data is ill-formatted.  
**Requirements:** EDA-01, EDA-02, EDA-03, EDA-04, MET-01, MET-02, MET-03  
**Tech (recorded):** EDA runs both automatically on upload and via "Run EDA" re-run; narrative via LangChain (LLM); metric inference hybrid (heuristics + LLM); EDA results and confirmed metrics persisted in SQLite; new Streamlit page(s) for EDA view and metrics confirmation.

**Detailed task list:** See [02-phase2-tasks.md](02-phase2-tasks.md) for a comprehensive, section-by-section task breakdown (02-01 through 02-07) with file paths, contracts, tests, and acceptance criteria.

---

## Design decisions (Phase 2)

| # | Decision | Choice |
|---|----------|--------|
| 1 | When EDA runs | **Both** — run automatically after upload and allow "Run EDA" (re-run) from UI |
| 2 | Narrative summary (1–2 sentences) | **LangChain** — LLM generates short narrative from EDA output |
| 3 | Metric inference | **Hybrid** — heuristics (column names, types, sample values) + LLM for naming/explanation |
| 4 | Where EDA results live | **SQLite** — persist EDA results and confirmed metrics in SQLite (same DB or linked) |
| 5 | UI for EDA and metrics | **New Streamlit page(s)** — dedicated page(s) for viewing EDA and confirming/editing metrics |

---

## Plan order and dependencies

```
02-01 → 02-02 → 02-03 → 02-04 → 02-05 → 02-06 → 02-07
```

---

## 02-01: EDA module and run pipeline (core)

**Scope:** Run profiling on a stored dataset and persist structured EDA result in SQLite.

- Add `eda/` package: pipeline that loads a dataset by id via existing `ingestion.storage.get_upload`, reads file (CSV/Excel) using existing ingestion parsers or pandas, runs **ydata-profiling** (or equivalent) to produce profile (stats, nulls, distributions, column types).
- Define **EDA result contract**: e.g. `dataset_id`, `summary_stats`, `column_profiles`, `run_at`; store as JSON in SQLite.
- **SQLite:** New table(s) in same DB as uploads (e.g. `eda_results`: `id`, `dataset_id` FK, `run_at`, `result_json`). Re-run overwrites or new row per run (decide: one EDA result per dataset = overwrite; or keep history = append).
- Implement **run_eda(dataset_id)** that returns EDA result and persists it; idempotent for "re-run" (overwrite latest).
- No narrative, chart suggestions, or metrics yet—this plan is profiling + persistence only.

**Done when:** Given a dataset id, `run_eda(dataset_id)` loads data, runs profiling, writes EDA result to SQLite; result can be read back by dataset id.

---

## 02-02: Narrative summary, chart suggestions, and data issues

**Scope:** Extend EDA pipeline with EDA-02, EDA-03, EDA-04; persist in same EDA result.

- **Narrative (EDA-02):** Use **LangChain** (LLM) to generate a short (1–2 sentence) narrative summary from the EDA output (column list, types, basic stats, nulls). Add to EDA result contract and store in `result_json`.
- **Chart suggestions (EDA-03):** From column types and EDA profile, suggest chart types per column or column pair (e.g. bar for categorical, line for date/time, scatter for two numerics). Add `suggested_charts` to contract (e.g. list of `{column(s), chart_type, reason}`).
- **Data issues (EDA-04):** Detect obvious issues: all-null column, zero variance, encoding problems, etc. Add `issues` list to EDA result (e.g. `{severity, message, column?}`).
- Pipeline step runs after 02-01 profiling; extended result (narrative, suggested_charts, issues) stored in same SQLite row.

**Done when:** `run_eda(dataset_id)` produces and stores narrative, suggested_charts, and issues; tests verify presence and sensible content.

---

## 02-03: Metric inference (hybrid)

**Scope:** Infer plausible impact metrics (MET-01); store as "suggested metrics" for user confirmation.

- **Hybrid inference:**  
  - **Heuristics:** From column names (e.g. "beneficiaries", "outcome", "count") and types/sample values, propose candidate metrics (e.g. "Total beneficiaries", "Outcome rate").  
  - **LLM (LangChain):** Pass column names, types, and sample to LLM to suggest impact-relevant metrics with short labels and optional explanation; merge/dedupe with heuristic candidates.
- Add to EDA result (or separate table): **suggested_metrics** — e.g. list of `{id, label, source_columns, definition_hint, inferred_by}`. Store in SQLite (either inside `eda_results.result_json` or separate `suggested_metrics` table keyed by `dataset_id`).
- No UI yet—this plan is inference + persistence only.

**Done when:** Pipeline produces `suggested_metrics` for a dataset and persists them; tests with sample data show plausible suggestions.

---

## 02-04: Trigger EDA on upload and re-run

**Scope:** Run EDA automatically after successful upload; support re-run from code (UI will call this).

- **On upload:** After successful `save_upload` in the upload pipeline (e.g. in Streamlit app or API), call `run_eda(upload_id)` so new datasets get EDA without user action. Handle failures gracefully (e.g. log; don’t block upload success; EDA can be retried via re-run).
- **Re-run:** Expose `run_eda(dataset_id)` so it can be invoked by a "Run EDA" control (e.g. button on EDA page). Overwrite existing EDA result for that dataset.
- Document that EDA runs on upload and can be re-run from the EDA page.

**Done when:** Uploading a file triggers EDA automatically; re-running EDA for a dataset updates stored result; no UI button required in this plan (wire in 02-05).

---

## 02-05: Streamlit EDA page(s)

**Scope:** New Streamlit page(s) to view EDA and trigger re-run (EDA-01, EDA-02, EDA-03, EDA-04).

- Add **new Streamlit page(s)** (e.g. "Explore" or "EDA" in nav): user selects a dataset (from list of uploads); system loads EDA result from SQLite for that dataset.
- If no EDA result exists, run EDA (or show "Run EDA" button). If exists, show:
  - **Narrative summary** (1–2 sentences)
  - **Chart suggestions** (table or list: column(s), suggested chart type)
  - **Data issues** (if any): list with severity/message
  - Optional: short summary stats or profile summary
- **"Run EDA" / "Re-run EDA"** button to refresh EDA for the selected dataset; after run, refresh display.
- Use existing `list_uploads` and `get_upload`; read EDA from new storage layer (e.g. `eda.storage.get_eda_result(dataset_id)`).

**Done when:** User can open EDA page, select a dataset, see narrative + chart suggestions + issues (or run EDA first); re-run updates and redisplays.

---

## 02-06: Metrics confirmation UI (MET-02, MET-03)

**Scope:** User can view suggested metrics and confirm, rename, or drop; define custom measures when inference is unclear.

- On the same EDA page or a dedicated **"Metrics"** sub-page/section: list **suggested metrics** (from 02-03).
- **Confirm:** User marks a suggestion as accepted (stored as "confirmed").
- **Rename:** User can edit the label of a suggested metric before confirming.
- **Drop:** User can remove a suggestion (not used in proposal).
- **Define (MET-03):** When data is ill-formatted or inference unclear, user can **add a custom metric** (e.g. label + optional description/source column). No complex formula UI for v1—simple name/capture is enough.
- **Persistence:** Store **confirmed metrics** in SQLite (e.g. table `confirmed_metrics`: `id`, `dataset_id`, `label`, `source_columns` or definition hint, `is_custom`, `created_at`). Suggested-but-dropped can be recorded as "rejected" or simply not copied to confirmed.
- **Done when:** User can confirm, rename, drop suggested metrics and add custom ones; confirmed list is persisted and visible on next visit.

---

## 02-07: API for EDA and metrics

**Scope:** Expose EDA result and confirmed metrics via API so Phase 3 (proposal) can consume them.

- **Endpoints (e.g. FastAPI, same app as Phase 1):**
  - `GET /datasets/{id}/eda` — return EDA result (narrative, suggested_charts, issues, suggested_metrics, summary stats). 404 if EDA not run yet.
  - `GET /datasets/{id}/metrics` — return confirmed metrics for dataset (list of {label, source_columns, is_custom, ...}).
  - `PATCH /datasets/{id}/metrics` (optional) — update confirmed metrics (e.g. from Streamlit or future UI). If not needed for Phase 3, can be UI-only in v1.
- Reuse same `core/` and storage; read from SQLite. Return JSON.

**Done when:** GET EDA and GET metrics return correct JSON for a dataset; Phase 3 can rely on these contracts.

---

## Phase 2 completion checklist

Before marking Phase 2 complete, confirm:

- [x] System runs automated EDA without user steps (profiling, summary stats, nulls, distributions) — and runs on upload plus re-runnable (EDA-01).
- [x] System produces a short (1–2 sentence) narrative summary of the dataset (EDA-02).
- [x] System suggests chart types per column or column pair (EDA-03).
- [x] System surfaces obvious data issues (e.g. all-null column) to the user (EDA-04).
- [x] User can view suggested impact metrics and confirm, rename, or drop them (MET-02).
- [x] When data is ill-formatted or inference is unclear, user can define or capture measures directly (MET-03).
- [x] EDA results and confirmed metrics are persisted in SQLite for Phase 3.

---

## Implementation verification (vs plan scope)

| Section | Plan scope | Implementation match |
|---------|------------|----------------------|
| **02-01** | EDA module, profiling, SQLite, run_eda, contract (dataset_id, summary_stats, column_profiles, run_at) | `eda/` package; pipeline loads via ingestion parsers; ydata-profiling minimal; `eda_results` table; run_eda idempotent (overwrite). |
| **02-02** | Narrative (LangChain), chart suggestions, data issues; same EDA result row | `eda/pipeline/narrative.py` (LangChain + fallback); `suggest_charts`; `detect_issues` (all-null, zero variance, high null); all in result_json. |
| **02-03** | Heuristic + LLM metric inference; suggested_metrics in EDA result | `eda/pipeline/metric_inference.py` (heuristic + infer_metrics_llm + merge/dedupe); stored in eda_results.result_json. |
| **02-04** | Trigger EDA on upload; re-run from code; document | `ingestion/upload.py` calls run_eda after save_upload; exception caught, upload still succeeds; README documents upload + re-run. |
| **02-05** | Streamlit EDA page: select dataset, narrative/charts/issues, Run/Re-run | `app/web/pages/2_Explore.py`; list_uploads selectbox; get_eda_result; narrative, suggested_charts, issues, dataset overview; Run EDA / Re-run EDA with spinner. |
| **02-06** | Confirm, rename, drop suggested metrics; add custom; persist confirmed | Suggested metrics section with Confirm/Rename/Drop; confirmed_metrics table; Add custom metric form; save_confirmed_metrics / get_confirmed_metrics. |
| **02-07** | GET /datasets/{id}/eda, GET /datasets/{id}/metrics; optional PATCH | Both GETs implemented (404 when missing); POST /eda/run added; PATCH deferred (UI-only); OpenAPI/docs. |

*Plan created: 2026-03-14 — Phase 2 (EDA & metric inference). Decisions: run on upload + re-run; narrative = LangChain; metric inference = hybrid; persistence = SQLite; new Streamlit page(s).*
