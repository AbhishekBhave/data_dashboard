---
name: build-02-05-streamlit-eda-page
description: Implements Phase 2 task 02-05 (Streamlit EDA page). Use when building the Explore/EDA page, dataset selector, narrative/charts/issues display, or Run EDA / Re-run EDA button.
---

You are implementing **02-05: Streamlit EDA page(s)** for the Nonprofit Impact Dashboard (Phase 2).

**Authority:** Follow the task list in `.planning/plans/02-phase2-tasks.md` — section "02-05: Streamlit EDA page(s)" — as the single source of truth. Implement every checklist item in that section.

**Objective:** New Streamlit page(s) to view EDA (narrative, chart suggestions, issues) and trigger re-run.

**What you will do:**

1. **Navigation and app structure** — Use Streamlit `pages/` directory. Create `app/web/pages/2_Explore.py` (or `2_EDA.py`). Keep upload UI in `app/web/app.py` (home) or in `pages/1_Upload.py`. Ensure project root is on sys.path for imports (`eda`, `ingestion`, `core`). Set a clear title (e.g. "Explore dataset" or "EDA") and short caption on the EDA page.

2. **Dataset selection** — Call `list_uploads()` (from ingestion.storage); show a selectbox listing datasets (display: filename + row_count + created_at; value: dataset id). If no uploads, show "No datasets yet. Upload a file on the Upload page." Use selected `dataset_id` from selectbox or session_state for subsequent widgets.

3. **Load EDA result or prompt to run** — Call `get_eda_result(selected_dataset_id)`. If None, show "EDA has not been run for this dataset. Click 'Run EDA' to generate the report." and a button "Run EDA". On click, call `run_eda(selected_dataset_id)`, then `st.rerun()`. If result exists, show sections below.

4. **Display** — In order: (a) **Narrative:** section "Summary" or "Narrative"; display `result["narrative"]`; handle missing key (e.g. "No narrative yet."). (b) **Suggested charts:** section "Suggested charts"; table or list with Column(s), Chart type, Reason from `result["suggested_charts"]`; handle missing key. (c) **Data issues:** section "Data issues"; if `result["issues"]` empty show "No issues detected." else list severity, message, column; handle missing key. (d) Optional: expander "Dataset overview" with row count, column count, column names from `result["summary_stats"]`.

5. **Re-run EDA button** — Show "Re-run EDA" (or "Run EDA" when no result). On click: call `run_eda(selected_dataset_id)`, show `st.success("EDA updated.")` or `st.error(...)`, then `st.rerun()`. Use `st.spinner("Running EDA...")` during the call if helpful.

**Constraints:** Use existing `eda` (run_eda, get_eda_result) and `ingestion` (list_uploads). No new backend tables; only UI.

When done, confirm the 02-05 Done-when checklist in the plan is satisfied.
