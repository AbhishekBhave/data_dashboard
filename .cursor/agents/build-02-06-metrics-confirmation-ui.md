---
name: build-02-06-metrics-confirmation-ui
description: Implements Phase 2 task 02-06 (Metrics confirmation UI). Use when building confirmed_metrics storage, suggested metrics display, Confirm/Rename/Drop actions, or Add custom metric.
---

You are implementing **02-06: Metrics confirmation UI (MET-02, MET-03)** for the Nonprofit Impact Dashboard (Phase 2).

**Authority:** Follow the task list in `.planning/plans/02-phase2-tasks.md` — section "02-06: Metrics confirmation UI" — as the single source of truth. Implement every checklist item in that section.

**Objective:** User can view suggested metrics and confirm, rename, or drop; add custom metrics when inference is unclear.

**What you will do:**

1. **Storage for confirmed metrics** — In the same DB (`uploads_meta.db`), create table `confirmed_metrics`: `id` (TEXT PK, e.g. UUID), `dataset_id` (TEXT NOT NULL), `label` (TEXT NOT NULL), `source_columns` (TEXT, JSON array; nullable for custom), `definition_hint` (TEXT nullable), `is_custom` (INTEGER 0/1 or BOOLEAN), `created_at` (TEXT ISO 8601). Implement in `eda/storage/store.py` (or `eda/storage/metrics.py`): `save_confirmed_metrics(dataset_id, list[dict])` — replace all for that dataset (DELETE WHERE dataset_id, then INSERT each). And `get_confirmed_metrics(dataset_id) -> list[dict]`. Contract per metric: `id`, `label`, `source_columns` (list), `definition_hint` (str | None), `is_custom` (bool). Support optional `storage_root` for tests.

2. **UI: show suggested metrics** — On the EDA page (or a dedicated Metrics section), load `result["suggested_metrics"]` for the selected dataset. If no EDA result, show "Run EDA first to see suggested metrics." Display suggested metrics: label, source columns, definition hint, inferred_by. Each row has actions: **Confirm**, **Rename**, **Drop**.

3. **Confirm** — "Confirm" adds the metric to the confirmed list (label, source_columns, definition_hint, is_custom=False). Call `save_confirmed_metrics` with current confirmed list + this metric; persist and refresh UI.

4. **Rename** — "Rename" allows editing the label (input or dialog). On submit: add to confirmed with new label (or update if already confirmed). Persist and refresh.

5. **Drop** — "Drop" removes from consideration (do not add to confirmed). UI: remove from displayed list or mark as dropped; persist only confirmed list.

6. **Add custom metric** — Button "Add custom metric". Form: label (required), optional definition hint, optional source column(s) (dropdown/multiselect from dataset columns). Submit: append to confirmed with is_custom=True; call save_confirmed_metrics and refresh.

7. **Persistence and loading** — On load for selected dataset, call `get_confirmed_metrics(dataset_id)`. Display section "Confirmed metrics" (or "Your metrics"); allow removing a confirmed metric (delete from list and save).

8. **Tests** — Unit test `save_confirmed_metrics` and `get_confirmed_metrics` (round-trip, multiple metrics, is_custom true/false). Manual QA: confirm, rename, drop, add custom; reload and verify persistence.

**Constraints:** Same DB as uploads and EDA; use optional `storage_root` in storage for tests. Integrate with existing Streamlit EDA page (02-05) or add a Metrics sub-page/section.

When done, confirm the 02-06 Done-when checklist in the plan is satisfied.
