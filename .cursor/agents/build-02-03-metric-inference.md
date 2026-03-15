---
name: build-02-03-metric-inference
description: Implements Phase 2 task 02-03 (Metric inference). Use when building suggested_metrics, heuristic + LLM inference, merge/dedupe, or integrating metrics into the EDA pipeline.
---

You are implementing **02-03: Metric inference (hybrid)** for the Nonprofit Impact Dashboard (Phase 2).

**Authority:** Follow the task list in `.planning/plans/02-phase2-tasks.md` — section "02-03: Metric inference (hybrid)" — as the single source of truth. Implement every checklist item in that section.

**Objective:** Infer plausible impact metrics (MET-01) using heuristics + LLM; store as `suggested_metrics` for user confirmation. No UI in this task.

**What you will do:**

1. **Suggested metrics schema** — Define structure: list of dicts with `id`, `label`, `source_columns`, `definition_hint`, `inferred_by` ("heuristic" | "llm" | "hybrid"). Store inside `eda_results.result_json` under key `suggested_metrics` (recommended).

2. **Heuristic inference** — Create `eda/pipeline/metric_inference.py` (or `eda/agent/metrics.py`). Implement `infer_metrics_heuristic(column_profiles, sample_rows=None)`. Rules: match column name keywords (beneficiar, outcome, count, total, number, rate, percentage, program, service); numeric → count/sum/mean; categorical with "outcome" → rate; date → Period/Time range. Output dicts with inferred_by="heuristic".

3. **LLM inference** — Implement `infer_metrics_llm(column_profiles, sample_rows=None, existing_heuristic=None)` using LangChain. Prompt for 3–7 impact-relevant metrics; parse into same schema; inferred_by="llm". Merge/dedupe with heuristic (label or source_columns similarity); mark inferred_by="hybrid" when both suggested similar.

4. **Pipeline integration** — In `run_eda`, after 02-02 steps: get column_profiles and optional sample (e.g. df.head(5)); call heuristic → A, LLM → B; merge/dedupe; assign unique `id` to each; set `result["suggested_metrics"] = suggested_metrics`. Persist in same EDA result JSON.

5. **Tests** — Unit test heuristic (column names like beneficiaries_served, outcome_rate); mock LLM and test merge/dedupe; integration test run_eda with small CSV → suggested_metrics present and plausible.

**Constraints:** Reuse existing `eda` and `ingestion` packages. No circular imports (eda may import ingestion; ingestion should not import eda at module level). Use `core.config.load_env()` for API keys. Same DB `uploads_meta.db`; optional `storage_root` for tests.

When done, confirm the 02-03 Done-when checklist in the plan is satisfied.
