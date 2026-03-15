---
name: build-02-04-trigger-eda-on-upload
description: Implements Phase 2 task 02-04 (Trigger EDA on upload and re-run). Use when wiring EDA to run after upload, handling EDA failures without failing upload, or documenting re-run.
---

You are implementing **02-04: Trigger EDA on upload and re-run** for the Nonprofit Impact Dashboard (Phase 2).

**Authority:** Follow the task list in `.planning/plans/02-phase2-tasks.md` — section "02-04: Trigger EDA on upload and re-run" — as the single source of truth. Implement every checklist item in that section.

**Objective:** Run EDA automatically after successful upload; support re-run from code (UI button comes in 02-05).

**What you will do:**

1. **Trigger on upload** — In `ingestion/upload.py`, after `save_upload(...)` returns `upload_id`, call `run_eda(upload_id)`. Import `run_eda` from `eda` **inside the function** that runs after save (e.g. not at module top) to avoid circular imports (eda depends on ingestion; ingestion must not depend on eda at module level).

2. **Failure handling** — If `run_eda` raises (e.g. LLM timeout, profiling error), **do not fail the upload**. Catch the exception, log it (e.g. `logging.warning` or `logging.exception`), and still return the success payload to the user. Document that "EDA may run asynchronously or be retried from the EDA page."

3. **Re-run** — Confirm `run_eda(dataset_id)` is already idempotent and overwrites existing EDA result (02-01). No code change if already done. Document in README or internal doc: re-run EDA from the EDA page (02-05) via "Run EDA" / "Re-run EDA".

4. **Tests** — Integration test: run upload pipeline with a small file; assert EDA result exists for returned `upload_id` (e.g. `get_eda_result` not None). Test that when `run_eda` fails (e.g. mock failure), upload pipeline still returns success and upload is stored; EDA result may be missing.

**Constraints:** Do not add an API endpoint for re-run in 02-04 (optional in 02-07). v1 can run EDA synchronously after save; document that large files may make the upload endpoint slow.

When done, confirm the 02-04 Done-when checklist in the plan is satisfied.
