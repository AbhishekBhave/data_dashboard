# Phase 2: Comprehensive Task List (02-01 through 02-07)

This document breaks down each Phase 2 plan into concrete, actionable tasks with file paths, contracts, tests, and acceptance criteria. Use it as an implementation checklist.

**Reference:** Plan summary in `.planning/plans/02-phase2.md`. Existing code: `ingestion/storage/store.py`, `ingestion/upload.py`, `ingestion/parsers/csv_excel.py`, `app/web/app.py`, `app/api/main.py`, `core/config`.

---

## 02-01: EDA module and run pipeline (core)

**Objective:** Run profiling on a stored dataset and persist a structured EDA result in SQLite. No narrative, chart suggestions, or metrics yet.

---

### 1. Package and module layout

- [ ] **1.1** Create `eda/` package at project root (sibling to `ingestion/`, `app/`, `core/`).
- [ ] **1.2** Add `eda/__init__.py` with exports for public API (e.g. `run_eda`, `get_eda_result` once storage exists).
- [ ] **1.3** Create `eda/pipeline/` subpackage: `eda/pipeline/__init__.py`, `eda/pipeline/run.py` (or `runner.py`) for the main pipeline function.
- [ ] **1.4** Create `eda/storage/` subpackage: `eda/storage/__init__.py`, `eda/storage/store.py` for EDA SQLite read/write.
- [ ] **1.5** Optionally add `eda/contracts.py` or `core/models/eda.py` for shared EDA result schema (dict structure / TypedDict) so pipeline and storage agree on shape.

---

### 2. Data loading from existing ingestion

- [ ] **2.1** In pipeline, depend on `ingestion.storage.get_upload(dataset_id)` to obtain metadata and absolute `file_path`. Handle `None` (dataset not found) by returning a clear error or raising a dedicated exception (e.g. `DatasetNotFound`).
- [ ] **2.2** Determine file type from `filename` (e.g. `.csv` vs `.xlsx`) and load DataFrame:
  - **Option A:** Reuse `ingestion.parsers.parse_csv` / `parse_excel` with `Path(file_path)` and use the returned `df` (and optionally `column_types`, `row_count`) so validation and limits are consistent.  
  - **Option B:** Read file directly with pandas (`pd.read_csv` / `pd.read_excel`) using the stored path, and rely on data already being validated at upload.  
  - **Recommendation:** Use Option A for consistency; pass file path and use parsers’ path-based overloads. If parser returns an error string, treat as "dataset unreadable" and fail EDA with a clear message.
- [ ] **2.3** Ensure pipeline receives a pandas DataFrame and (optionally) existing `column_types` from upload metadata for use in profiling or later steps. Document that EDA runs on the same data as stored (no re-validation of size/row limits if reading from disk).

---

### 3. Profiling with ydata-profiling

- [ ] **3.1** Add `ydata-profiling>=4.18` (and keep `pandas>=2.2,<3`) to `requirements.txt`. Confirm compatibility with project Python version (3.10+).
- [ ] **3.2** In `eda/pipeline/run.py`, implement a function that accepts a pandas DataFrame and returns a **structured profile** (not only HTML). Use ydata-profiling’s API to get a profile object; extract from it:
  - **Summary stats:** row count, column count; per-column: count, null count, null %, distinct count, type (or reuse upload `column_types`).
  - **Numerics:** min, max, mean, std (or similar) where applicable.
  - **Distributions / histograms:** if available in the profile’s JSON/dict representation, include a compact form (e.g. value counts or bins); otherwise document "distribution data available in full profile" and store minimal stats only for v1.
- [ ] **3.3** Decide profile scope: minimal (faster) vs full. For 02-01, minimal is enough: e.g. `ProfileReport(df, minimal=True)` or equivalent to keep run time and stored JSON size reasonable. Document the choice.
- [ ] **3.4** Convert the profile to a **plain Python dict** (JSON-serializable): no pandas types or non-JSON types. Use standard types: str, int, float, list, dict, bool, None. This dict is the "EDA result contract" for 02-01.

---

### 4. EDA result contract (02-01 scope)

- [ ] **4.1** Define the 02-01 EDA result structure (e.g. in `eda/contracts.py` or docstring in `eda/storage/store.py`). Example:
  - `dataset_id`: str  
  - `run_at`: str (ISO 8601 UTC)  
  - `summary_stats`: dict with keys such as `row_count`, `column_count`, `column_names` (list)  
  - `column_profiles`: list of dicts; each has at least `name`, `type` (or `dtype`), `null_count`, `null_pct`, `distinct_count`; for numeric columns add `min`, `max`, `mean`, `std` (or omit if not available)  
  - No `narrative`, `suggested_charts`, `issues`, or `suggested_metrics` in 02-01.
- [ ] **4.2** Ensure the pipeline builds this structure from the ydata-profiling output (and from upload metadata if needed) and returns it as a dict.

---

### 5. SQLite persistence for EDA results

- [ ] **5.1** Use the **same database file** as uploads: `uploads_meta.db` (via same root as `ingestion.storage`, e.g. project root). Reuse the pattern: resolve project root from `eda/storage/store.py` and build DB path (e.g. `_PROJECT_ROOT / "uploads_meta.db"`), or accept an optional `storage_root` for tests.
- [ ] **5.2** Create table `eda_results`:
  - `id` TEXT PRIMARY KEY (e.g. UUID per run, or use `dataset_id` as PK if one-result-per-dataset).
  - `dataset_id` TEXT NOT NULL (references uploads.id; no FK constraint if SQLite version/style prefers minimal constraints).
  - `run_at` TEXT NOT NULL (ISO 8601).
  - `result_json` TEXT NOT NULL (JSON string of the EDA result dict).
  - Optional: `created_at` for auditing.
- [ ] **5.3** **One result per dataset (overwrite on re-run):** On `save_eda_result(dataset_id, result_dict)`, either REPLACE into `eda_results` keyed by `dataset_id`, or DELETE WHERE dataset_id = ? then INSERT. Document that re-run overwrites.
- [ ] **5.4** Implement `save_eda_result(dataset_id, result_dict, storage_root=None)` in `eda/storage/store.py`. Serialize `result_dict` to JSON (no non-JSON types). Create table if not exists on first write (same pattern as `ingestion.storage._init_db`).
- [ ] **5.5** Implement `get_eda_result(dataset_id, storage_root=None) -> dict | None`. Return the parsed `result_json` as a dict, or None if no row. Return the latest if you ever support multiple runs (for 02-01, single row per dataset).

---

### 6. Pipeline orchestration: run_eda(dataset_id)

- [ ] **6.1** Implement `run_eda(dataset_id: str, storage_root=None) -> dict` (or raises on error). Steps:
  1. Load upload metadata and file path via `ingestion.storage.get_upload(dataset_id)`; if None, raise or return error.
  2. Parse file with appropriate parser (CSV or Excel) to get DataFrame (and optionally column_types). Handle parse errors.
  3. Run ydata-profiling on the DataFrame and extract the 02-01 contract (summary_stats, column_profiles, run_at).
  4. Build full result dict with `dataset_id` and `run_at` (e.g. `datetime.now(timezone.utc).isoformat()`).
  5. Call `eda.storage.save_eda_result(dataset_id, result_dict, storage_root)`.
  6. Return the result dict.
- [ ] **6.2** Expose `run_eda` from `eda/__init__.py` (and optionally `get_eda_result` from storage) so callers can `from eda import run_eda, get_eda_result`.
- [ ] **6.3** Ensure `run_eda` is idempotent for the same `dataset_id`: second call overwrites the first (no duplicate rows per dataset).

---

### 7. Tests for 02-01

- [ ] **7.1** **Unit: storage.** Test `save_eda_result` and `get_eda_result` with an in-memory or temp DB (use `storage_root` pointing to a temp directory). Assert table created, row written, get returns same dict (round-trip JSON).
- [ ] **7.2** **Unit: pipeline.** Test `run_eda` with a fixture: a real small CSV/Excel stored via `ingestion.storage.save_upload` in a temp dir. Assert return value has `dataset_id`, `run_at`, `summary_stats`, `column_profiles`; assert `get_eda_result` returns the same after run.
- [ ] **7.3** **Edge:** `run_eda(nonexistent_id)` — assert clear failure (exception or error return), no row in `eda_results`.
- [ ] **7.4** **Edge:** Re-run `run_eda(dataset_id)` twice; assert only one row per dataset and second result overwrites first (e.g. different `run_at`).

---

### 8. Documentation and dependencies

- [ ] **8.1** Update README or dev docs: how to run EDA from code (e.g. `from eda import run_eda; run_eda("some-uuid")`). Mention that 02-01 does not include narrative/charts/metrics.
- [ ] **8.2** Add `ydata-profiling>=4.18` to `requirements.txt` and ensure no conflict with `pandas>=2.2,<3`.

---

### 02-01 Done-when checklist

- [ ] Given a dataset id, `run_eda(dataset_id)` loads data, runs profiling, writes EDA result to SQLite.
- [ ] Result can be read back by dataset id via `get_eda_result(dataset_id)`.
- [ ] EDA result contains at least `dataset_id`, `run_at`, `summary_stats`, `column_profiles` (JSON-serializable).
- [ ] Re-run overwrites existing result for that dataset.
- [ ] Tests cover storage round-trip and pipeline run with a real fixture file.

---

## 02-02: Narrative summary, chart suggestions, and data issues

**Objective:** Extend the EDA pipeline with EDA-02, EDA-03, EDA-04; persist narrative, suggested_charts, and issues in the same EDA result (same SQLite row).

---

### 1. Extend EDA result contract

- [ ] **1.1** Add to the EDA result dict (and document in contracts):
  - `narrative`: str (1–2 sentences).
  - `suggested_charts`: list of dicts, e.g. `[{ "columns": ["col_a"] or ["col_a","col_b"], "chart_type": "bar"|"line"|"scatter"|"histogram"|..., "reason": str }]`.
  - `issues`: list of dicts, e.g. `[{ "severity": "warning"|"error", "message": str, "column": str | null }]`.
- [ ] **1.2** Ensure 02-01 fields remain: `dataset_id`, `run_at`, `summary_stats`, `column_profiles`. Storage remains one JSON blob per dataset; no schema change beyond the JSON shape.

---

### 2. Narrative summary (LangChain)

- [ ] **2.1** Add dependencies: `langchain>=1.2`, `langchain-openai` (or `langchain-anthropic`), and `openai` if using OpenAI. Add to `requirements.txt`. Document that an API key (e.g. `OPENAI_API_KEY`) is required for narrative generation; handle missing key gracefully (e.g. fallback sentence or skip narrative and log).
- [ ] **2.2** Create a module for narrative generation, e.g. `eda/agent/narrative.py` or `eda/pipeline/narrative.py`. Implement `generate_narrative(eda_result_so_far: dict) -> str`:
  - Input: the current EDA result (summary_stats, column_profiles) so the LLM has column names, types, null counts, basic stats.
  - Build a short prompt (e.g. "Summarize this dataset in 1–2 sentences for a nonprofit impact report. Columns: ... Types: ... Row count: ... Nulls: ...").
  - Use LangChain to call the LLM (e.g. ChatOpenAI), get response, strip and truncate to 1–2 sentences if needed.
  - Return the string; on failure (no key, API error), return a fallback (e.g. "Dataset contains [N] rows and [M] columns.") and log.
- [ ] **2.3** Integrate into pipeline: after building the 02-01 profile, call `generate_narrative(...)` and set `result["narrative"] = generate_narrative(result)` before saving.

---

### 3. Chart suggestions (EDA-03)

- [ ] **3.1** Implement chart suggestion logic in code (no LLM required for 02-02): e.g. `eda/pipeline/chart_suggestions.py` with `suggest_charts(column_profiles: list, summary_stats: dict) -> list[dict]`.
- [ ] **3.2** Rules (implement and document):
  - Single column: categorical/low cardinality → bar; numeric → histogram or bar (for few bins); date/datetime → line (time series).
  - Two columns: categorical + numeric → bar (grouped or stacked); numeric + numeric → scatter; date + numeric → line; categorical + categorical → bar (grouped) or table.
  - Output list of `{ "columns": [str], "chart_type": str, "reason": str }` (e.g. "Categorical column; use bar chart.").
- [ ] **3.3** Use existing `column_profiles` (and types from upload metadata if available) to determine types. Handle edge cases: no columns, all null column (treat as skip or "unknown").
- [ ] **3.4** Call `suggest_charts(...)` in the pipeline after building column_profiles; set `result["suggested_charts"] = suggest_charts(...)`.

---

### 4. Data issues (EDA-04)

- [ ] **4.1** Implement issue detection: e.g. `eda/pipeline/issues.py` with `detect_issues(df: pd.DataFrame, column_profiles: list) -> list[dict]`.
- [ ] **4.2** Detect at least: all-null column (null_pct == 100 or null_count == row_count); zero variance (numeric with min == max, or categorical with distinct_count == 1); optionally: high null rate (e.g. > 50%) as warning. Severity: "error" for all-null, "warning" for others (or per your convention).
- [ ] **4.3** Optionally: encoding/parsing issues are already handled at upload; if EDA re-parses, same errors can surface as "issue" (e.g. "Failed to parse column X"). For 02-02, focus on all-null and zero variance if that’s enough for EDA-04.
- [ ] **4.4** Return list of `{ "severity": str, "message": str, "column": str | null }`. Integrate into pipeline: set `result["issues"] = detect_issues(df, result["column_profiles"])` (pass DataFrame and profiles; ensure detect_issues has what it needs).

---

### 5. Pipeline order and storage

- [ ] **5.1** In `run_eda`, after building 02-01 result (summary_stats, column_profiles):
  1. Compute `suggested_charts` from column_profiles/summary_stats.
  2. Compute `issues` from DataFrame and column_profiles.
  3. Generate `narrative` from current result (including summary_stats, column_profiles).
  4. Add narrative, suggested_charts, issues to result.
  5. Save full result (same `save_eda_result` as 02-01).
- [ ] **5.2** Ensure narrative generation does not mutate the shared result dict in a way that breaks JSON serialization (e.g. no non-serializable types).

---

### 6. Tests for 02-02

- [ ] **6.1** **Narrative:** Mock LLM or use a deterministic test prompt; assert narrative is a non-empty string and length is reasonable (e.g. &lt; 500 chars). Test fallback when API key missing or LLM fails.
- [ ] **6.2** **Chart suggestions:** Unit test `suggest_charts` with fixed column_profiles (one categorical, one numeric, one date); assert suggested_charts contains expected chart types and reasons.
- [ ] **6.3** **Issues:** Unit test with DataFrame that has an all-null column and a constant column; assert issues list contains corresponding entries with correct severity.
- [ ] **6.4** **Integration:** Run full `run_eda` on a small dataset; assert stored result has `narrative`, `suggested_charts`, `issues`; spot-check content.

---

### 02-02 Done-when checklist

- [ ] `run_eda(dataset_id)` produces and stores narrative (1–2 sentences), suggested_charts, and issues.
- [ ] Narrative is generated via LangChain (LLM) with a safe fallback when LLM unavailable.
- [ ] Chart suggestions follow documented rules (categorical→bar, etc.).
- [ ] Issues include at least all-null and zero-variance detection.
- [ ] Tests verify presence and sensible content for all three.

---

## 02-03: Metric inference (hybrid)

**Objective:** Infer plausible impact metrics (MET-01) using heuristics + LLM; store as "suggested_metrics" for user confirmation. No UI yet.

---

### 1. Suggested metrics schema

- [ ] **1.1** Define **suggested_metrics** structure. Example: list of
  - `id`: str (e.g. UUID or slug for deduplication/editing later)
  - `label`: str (e.g. "Total beneficiaries")
  - `source_columns`: list[str] (column names used to infer)
  - `definition_hint`: str (optional; short explanation or formula hint)
  - `inferred_by`: "heuristic" | "llm" | "hybrid"
- [ ] **1.2** Decide where to store: (A) inside `eda_results.result_json` under key `suggested_metrics`, or (B) separate table `suggested_metrics(dataset_id, ...)`. Plan says "inside EDA result or separate table"; recommend (A) for simplicity so one GET returns full EDA + suggestions. If (B), add table and link by dataset_id; ensure GET EDA can join or return both. Document choice.

---

### 2. Heuristic inference

- [ ] **2.1** Create `eda/pipeline/metric_inference.py` (or `eda/agent/metrics.py`). Implement `infer_metrics_heuristic(column_profiles: list, sample_rows: dict | None) -> list[dict]`.
- [ ] **2.2** Heuristic rules (implement and document):
  - Column names: match keywords (e.g. "beneficiar", "outcome", "count", "total", "number", "rate", "percentage", "program", "service") to propose labels (e.g. "Total beneficiaries", "Outcome count", "Program participation rate"). Use normalized names (lowercase, strip).
  - Types: numeric → count/sum/mean; categorical with "outcome" in name → rate or distribution; date → "Period" or "Time range".
  - Output list of dicts with id, label, source_columns, definition_hint, inferred_by="heuristic".
- [ ] **2.3** Optionally use sample values: first N rows (e.g. 5) per column to refine (e.g. "binary 0/1 → rate"). Pass sample as dict of column -> list of values or small DataFrame; keep logic simple for v1.

---

### 3. LLM inference

- [ ] **3.1** Implement `infer_metrics_llm(column_profiles: list, sample_rows: dict | None, existing_heuristic: list[dict]) -> list[dict]` using LangChain. Prompt: column names, types, optional sample; ask for 3–7 impact-relevant metrics with short label and optional definition; return structured output (e.g. list of {label, source_columns, definition_hint}).
- [ ] **3.2** Parse LLM response into same schema as heuristic (add inferred_by="llm"). Handle parse failures (return empty list or merge only valid items).
- [ ] **3.3** **Merge/dedupe:** Combine heuristic + LLM lists: by label similarity (normalize and compare) or by source_columns; prefer one canonical suggestion per "concept"; mark inferred_by="hybrid" when both heuristic and LLM suggested similar. Document deduplication rule.

---

### 4. Pipeline integration

- [ ] **4.1** In `run_eda`, after 02-02 steps (narrative, charts, issues):
  - Get column_profiles and optionally sample (e.g. df.head(5).to_dict("list") or column-wise).
  - Call heuristic → list A.
  - Call LLM → list B.
  - Merge/dedupe A and B → suggested_metrics.
  - Assign unique `id` to each (e.g. uuid or "metric_0", "metric_1").
  - Set `result["suggested_metrics"] = suggested_metrics`.
- [ ] **4.2** Persist in same EDA result JSON (or write to suggested_metrics table if you chose that). Ensure suggested_metrics are JSON-serializable.

---

### 5. Tests for 02-03

- [ ] **5.1** **Heuristic:** Unit test with column names like "beneficiaries_served", "outcome_rate"; assert suggested_metrics contain expected labels and source_columns.
- [ ] **5.2** **LLM:** Mock LangChain/LLM response; assert parsing produces list of dicts with label, source_columns; test merge with heuristic (no duplicates when same concept).
- [ ] **5.3** **Integration:** Full run_eda on a small CSV with impact-like columns; assert suggested_metrics present and plausible.

---

### 02-03 Done-when checklist

- [ ] Pipeline produces suggested_metrics (list of {id, label, source_columns, definition_hint, inferred_by}).
- [ ] Heuristics and LLM both contribute; merge/dedupe is implemented.
- [ ] Suggested metrics are persisted (in EDA result or separate table).
- [ ] Tests with sample data show plausible suggestions.

---

## 02-04: Trigger EDA on upload and re-run

**Objective:** Run EDA automatically after successful upload; support re-run from code (UI button in 02-05).

---

### 1. Trigger on upload

- [ ] **1.1** In `ingestion/upload.py`, after `save_upload(...)` returns `upload_id`, call `run_eda(upload_id)`. Import `run_eda` from `eda` (e.g. `from eda import run_eda`). Ensure `eda` package is importable from project root (no circular imports: ingestion must not depend on eda at module level if eda depends on ingestion—prefer importing run_eda only inside the function that runs after save, or keep eda depending on ingestion only).
- [ ] **1.2** **Failure handling:** If `run_eda` raises or fails (e.g. LLM timeout, profiling error), do not fail the upload. Catch exception, log it (e.g. logging.warning or logging.exception), and still return the success payload to the user. Document that "EDA may run asynchronously or be retried from the EDA page."
- [ ] **1.3** Optional: run EDA in a background thread or task queue so upload response is fast. For v1, running synchronously after save is acceptable; document that large files may make the upload endpoint slow. If you add async, ensure run_eda is still callable from Streamlit "Re-run" synchronously.

---

### 2. Re-run

- [ ] **2.1** Ensure `run_eda(dataset_id)` is idempotent and overwrites existing EDA result (already in 02-01). No code change if already done.
- [ ] **2.2** Document in README or internal doc: "Re-run EDA from the EDA page (02-05) by clicking 'Run EDA' / 'Re-run EDA'." No API endpoint required for 02-04 (optional: add POST /datasets/{id}/eda/run in 02-07 if you want API-triggered re-run).

---

### 3. Tests for 02-04

- [ ] **3.1** Integration test: run upload pipeline with a small file; assert EDA result exists for the returned upload_id (get_eda_result not None). Optionally assert narrative/suggested_charts/issues/suggested_metrics present.
- [ ] **3.2** Test that when run_eda fails (e.g. mock failure), upload pipeline still returns success and upload is stored; EDA result may be missing, and re-run can be used later.

---

### 02-04 Done-when checklist

- [ ] Uploading a file triggers EDA automatically; upload success is not blocked by EDA failure.
- [ ] Re-running EDA for a dataset updates the stored result (already guaranteed by 02-01).
- [ ] Documented: EDA runs on upload and can be re-run from the EDA page.

---

## 02-05: Streamlit EDA page(s)

**Objective:** New Streamlit page(s) to view EDA (narrative, chart suggestions, issues) and trigger re-run.

---

### 1. Navigation and app structure

- [ ] **1.1** Decide multi-page structure: (A) single `app.py` with `st.sidebar` page selector (e.g. "Upload", "Explore / EDA"); or (B) `pages/` directory (e.g. `app/web/pages/1_Upload.py`, `app/web/pages/2_Explore.py`). Recommendation: use Streamlit `pages/` so "Explore" or "EDA" is a separate page and URL.
- [ ] **1.2** If using `pages/`: create `app/web/pages/2_Explore.py` (or `2_EDA.py`). Move or keep upload UI in `app/web/app.py` (home) or in `pages/1_Upload.py`. Ensure project root is on sys.path for imports (`eda`, `ingestion`, `core`).
- [ ] **1.3** On the EDA page, set a clear title (e.g. "Explore dataset" or "EDA") and short caption.

---

### 2. Dataset selection

- [ ] **2.1** Call `list_uploads()` and show a selector: dropdown or selectbox listing datasets (e.g. display: filename + row_count + created_at; value: dataset id). If no uploads, show message "No datasets yet. Upload a file on the Upload page."
- [ ] **2.2** Store selected `dataset_id` in `st.session_state` or use it from the selectbox value so subsequent widgets use the same dataset.

---

### 3. Load EDA result or prompt to run

- [ ] **3.1** Call `get_eda_result(selected_dataset_id)`. If None, show: "EDA has not been run for this dataset. Click 'Run EDA' to generate the report." and a button "Run EDA". On click, call `run_eda(selected_dataset_id)`, then `st.rerun()` so the page refreshes and shows the new result.
- [ ] **3.2** If EDA result exists, show the following sections (order as below).

---

### 4. Display: narrative summary

- [ ] **4.1** Show a section "Summary" or "Narrative"; display `result["narrative"]` as text (e.g. `st.write` or `st.markdown`). Handle missing key (02-01-only result) by showing "No narrative yet." or by not rendering the section.

---

### 5. Display: chart suggestions

- [ ] **5.1** Section "Suggested charts". Display `result["suggested_charts"]` as a table or list: columns "Column(s)", "Chart type", "Reason". Use `st.dataframe` or `st.table`, or iterate with `st.markdown`/`st.write`. Handle missing key.

---

### 6. Display: data issues

- [ ] **6.1** Section "Data issues". If `result["issues"]` is empty, show "No issues detected." Otherwise list each issue: severity (with optional icon or color), message, column if present. Use expander or simple list. Handle missing key.

---

### 7. Display: optional summary stats

- [ ] **7.1** Optional: show a short summary (row count, column count, column names) from `result["summary_stats"]` in an expander "Dataset overview" or similar.

---

### 8. Re-run EDA button

- [ ] **8.1** Show button "Re-run EDA" (or "Run EDA" when no result yet). On click: call `run_eda(selected_dataset_id)`, show a short success or error message (e.g. `st.success("EDA updated.")` or `st.error(...)`), then `st.rerun()`. If run_eda is slow, consider `st.spinner("Running EDA...")` during the call.

---

### 9. Tests and manual QA

- [ ] **9.1** Manual: open EDA page, select a dataset with existing EDA, verify narrative, chart suggestions, and issues render. Select dataset without EDA, click Run EDA, verify result appears. Click Re-run, verify result updates (e.g. run_at changes if displayed).
- [ ] **9.2** Optional: minimal UI test with streamlit testing (e.g. run app headless and assert selectbox and key text present) if you have the tooling.

---

### 02-05 Done-when checklist

- [ ] User can open the EDA page and select a dataset from the list.
- [ ] If no EDA result, user can click "Run EDA" and see the result after run.
- [ ] User sees narrative summary, chart suggestions, and data issues (when present).
- [ ] "Re-run EDA" updates and redisplays the result.

---

## 02-06: Metrics confirmation UI (MET-02, MET-03)

**Objective:** User can view suggested metrics and confirm, rename, or drop; add custom metrics when inference is unclear.

---

### 1. Storage for confirmed metrics

- [ ] **1.1** Create table `confirmed_metrics` in the same DB (`uploads_meta.db`):
  - `id` TEXT PRIMARY KEY (e.g. UUID per confirmed metric).
  - `dataset_id` TEXT NOT NULL.
  - `label` TEXT NOT NULL.
  - `source_columns` TEXT (JSON array of column names), or comma-separated; nullable for custom metrics.
  - `definition_hint` TEXT nullable.
  - `is_custom` INTEGER (0/1) or BOOLEAN.
  - `created_at` TEXT (ISO 8601).
- [ ] **1.2** Implement in `eda/storage/store.py` (or a dedicated `eda/storage/metrics.py`): `save_confirmed_metrics(dataset_id, list[dict])` (replace all confirmed metrics for that dataset: DELETE WHERE dataset_id, then INSERT each). And `get_confirmed_metrics(dataset_id) -> list[dict]`.
- [ ] **1.3** Contract for each confirmed metric: `id`, `label`, `source_columns` (list), `definition_hint` (str | None), `is_custom` (bool). Stored as rows; returned as list of dicts.

---

### 2. UI: show suggested metrics

- [ ] **2.1** On the EDA page (or a dedicated "Metrics" sub-page/section), load `result["suggested_metrics"]` for the selected dataset. If no EDA result, show "Run EDA first to see suggested metrics."
- [ ] **2.2** Display suggested metrics in a list or table: label, source columns, definition hint, inferred_by. Each row has actions: **Confirm**, **Rename**, **Drop**.

---

### 3. Confirm

- [ ] **3.1** "Confirm" adds the suggested metric to the confirmed list (with optional rename if you combine with rename flow). On confirm: append to session list or immediately call save_confirmed_metrics with current confirmed list + this metric (label, source_columns, definition_hint, is_custom=False). Persist and refresh or update UI state.

---

### 4. Rename

- [ ] **4.1** "Rename" allows editing the label (e.g. in an input or dialog). On submit: update the metric’s label and then confirm (add to confirmed with new label) or update existing confirmed row if already confirmed. Persist and refresh.

---

### 5. Drop

- [ ] **5.1** "Drop" removes the suggestion from consideration (do not add to confirmed). Optionally record "dropped" in a separate table or simply omit from confirmed; Phase 3 only needs confirmed list. UI: remove from displayed list or mark as "Dropped" and exclude from confirmed. Persist only confirmed list; dropped = not in confirmed.

---

### 6. Add custom metric (MET-03)

- [ ] **6.1** Button "Add custom metric". Form: label (required), optional description/definition hint, optional source column(s) (dropdown or multiselect from dataset columns). Submit: append to confirmed list with is_custom=True, source_columns optional. Call save_confirmed_metrics and refresh.

---

### 7. Persistence and loading

- [ ] **7.1** On page load for selected dataset, load confirmed metrics via `get_confirmed_metrics(dataset_id)`. Display them in a separate section "Confirmed metrics" (or "Your metrics") so user sees what will be used for the proposal. Allow removing a confirmed metric (delete from list and save).

---

### 8. Tests

- [ ] **8.1** Unit test save_confirmed_metrics and get_confirmed_metrics (round-trip, multiple metrics, is_custom true/false).
- [ ] **8.2** Manual QA: confirm, rename, drop suggested; add custom metric; reload page and verify list persists.

---

### 02-06 Done-when checklist

- [ ] User can view suggested metrics and confirm, rename, or drop them.
- [ ] User can add a custom metric (label + optional hint/columns).
- [ ] Confirmed list is persisted in SQLite and visible on next visit.
- [ ] Dropped suggestions are not in the confirmed list.

---

## 02-07: API for EDA and metrics

**Objective:** Expose EDA result and confirmed metrics via API for Phase 3.

---

### 1. GET /datasets/{id}/eda

- [ ] **1.1** In `app/api/main.py`, add endpoint `GET /datasets/{dataset_id}/eda`. Use existing pattern (resolve project root, import from eda and ingestion).
- [ ] **1.2** Call `get_upload(dataset_id)`; if None, return 404. Call `get_eda_result(dataset_id)`; if None, return 404 with message "EDA not run for this dataset."
- [ ] **1.3** Return 200 with JSON body: full EDA result (narrative, suggested_charts, issues, suggested_metrics, summary_stats, column_profiles, run_at, dataset_id). Ensure all values are JSON-serializable (no datetime objects; use ISO strings).
- [ ] **1.4** Document response shape (e.g. in docstring or OpenAPI description) so Phase 3 can rely on it.

---

### 2. GET /datasets/{id}/metrics

- [ ] **2.1** Add endpoint `GET /datasets/{dataset_id}/metrics`. Verify dataset exists (get_upload); if not, 404. Call `get_confirmed_metrics(dataset_id)` and return 200 with JSON array of confirmed metrics (id, label, source_columns, definition_hint, is_custom, created_at or equivalent). If no metrics, return [].
- [ ] **2.2** Document response shape.

---

### 3. PATCH /datasets/{id}/metrics (optional)

- [ ] **3.1** If implementing: accept JSON body with array of metrics (e.g. [{ "label", "source_columns", "is_custom" }]). Replace confirmed metrics for that dataset with the payload. Validate dataset exists; return 400 on invalid payload, 404 if dataset not found. Used by Streamlit or future UI to sync state; if Streamlit-only writes via eda.storage, this can be deferred.

---

### 4. Optional: POST /datasets/{id}/eda/run

- [ ] **4.1** If you want API-triggered re-run: add POST /datasets/{dataset_id}/eda/run that calls run_eda(dataset_id) and returns 200 with full EDA result or 202 Accepted if you later make it async. 404 if dataset not found.

---

### 5. Tests

- [ ] **5.1** API test: GET /datasets/{id}/eda with no EDA → 404; after run_eda, GET returns 200 and body has narrative, suggested_charts, issues, suggested_metrics.
- [ ] **5.2** GET /datasets/{id}/metrics: empty → []; after confirming metrics, returns list. Use test client (FastAPI TestClient or httpx).

---

### 02-07 Done-when checklist

- [ ] GET /datasets/{id}/eda returns full EDA result or 404.
- [ ] GET /datasets/{id}/metrics returns confirmed metrics list or 404 for unknown dataset.
- [ ] Response shapes documented and suitable for Phase 3 consumption.

---

## Cross-cutting reminders

- **Imports:** Ensure `eda` and `ingestion` can be imported from `app/web` and `app/api` (project root on path). No circular imports: eda may import ingestion; ingestion should only import eda where needed (e.g. inside upload pipeline function).
- **Config:** Use `core.config.get_limits` where validation is needed; use `load_env()` for API keys (e.g. OPENAI_API_KEY) in narrative and metric LLM steps.
- **Errors:** Prefer clear error messages and logging; avoid silent failures in EDA so re-run and support are easier.
- **SQLite:** Same DB path as uploads (`uploads_meta.db` at project root); use optional `storage_root` in tests so tests don’t touch production DB.

---

*Task list created: 2026-03-14. Aligned to .planning/plans/02-phase2.md.*
