# Phase 1 Plan: Foundation & ingestion

**Phase:** 1 of 5  
**Goal:** Users can upload CSV and Excel (.xlsx) via a web upload form; system validates, detects column types (rule-based), persists data, and exposes types in UI and API.  
**Requirements:** ING-01, ING-02, ING-03, ING-04  
**Tech (recorded):** Web app (Streamlit per STACK.md); persist; rule-based types; .xlsx only; generous limits with clear error when exceeded; expose types in UI + API.

---

## Plan order and dependencies

```
01-01 → 01-02 → 01-03 → 01-04 → 01-05 → 01-06
```

---

## 01-01: Project scaffold and config

**Scope:** Runnable app skeleton and shared config.

- Create project layout per ARCHITECTURE.md: `app/`, `core/`, `ingestion/`, `tests/` (minimal).
- Add `requirements.txt` with Phase 1 deps: `pandas>=2.2,<3`, `openpyxl>=3.1`, `streamlit>=1.55`, `python-dotenv` (and `defusedxml` if using openpyxl in strict mode).
- Add `core/config`: load env via python-dotenv; define constants for **max file size** and **max rows** (generous, e.g. 50 MB and 500k rows, or per PROJECT “limits not too small”).
- Add minimal Streamlit entrypoint (e.g. `app/web/app.py` or `streamlit run app/web/app.py`) that runs a single page (e.g. “Upload” placeholder or title only).
- Document in README how to create venv, install deps, and run the app.

**Done when:** `streamlit run …` starts and shows a basic page; config exposes limit constants.

---

## 01-02: Persistence layer (uploads + metadata)

**Scope:** Store uploaded files and metadata so Phase 2 can read them.

- Choose storage: e.g. `uploads/` directory for raw files + SQLite (or JSON index) for metadata.
- Implement:
  - **save_upload(file_path_or_bytes, filename, metadata):** write file to disk, record metadata (id, filename, size, row_count, column_types, created_at), return id.
  - **get_upload(id):** return metadata + path or way to read file.
  - **list_uploads():** return list of dataset ids and summary metadata (e.g. filename, row_count, created_at).
- Metadata must include `column_types` as a list of `{name, type}` (numeric, date, text, categorical) for ING-04 and API/UI.
- No upload UI yet—this plan is backend only.

**Done when:** Unit or integration test can save an upload and retrieve it by id; list returns saved items.

---

## 01-03: Validation and limits

**Scope:** Centralized validation and user-facing error messages.

- Validate **file size** and **row count** against config limits; if exceeded, return a clear error message (e.g. “File exceeds the maximum size of X MB. Please upload a smaller file.” / “Dataset has more than X rows. Please reduce the number of rows.”).
- Validate **parseability:** CSV (encoding, well-formed rows) and Excel .xlsx (readable, at least one sheet). On parse failure, return a clear error (e.g. “File could not be parsed as CSV: …”).
- Validation is used by parsers (01-04) and returns either success + data or a single error string for the UI/API.

**Done when:** Validation module exists; tests for over-size, over-row, and invalid CSV/Excel produce the expected error messages.

---

## 01-04: CSV and Excel parsers with rule-based column-type detection

**Scope:** Parse CSV and .xlsx; detect column types; return standardized result or validation error.

- **CSV:** Use pandas `read_csv` with sensible defaults (encoding detection or UTF-8 first); apply validation (01-03) after load (size, row count).
- **Excel (.xlsx):** Use pandas `read_excel` with openpyxl engine; read first sheet (or configurable); apply same validation.
- **Rule-based column-type detection:** For each column, classify as one of: **numeric**, **date**, **text**, **categorical** (e.g. text with low cardinality). Rules: try numeric parse, then date parse; else text; if text and unique count below a threshold (e.g. &lt; 20% of row count), treat as categorical. Output list of `{name, type}`.
- Parser returns either: (a) parsed DataFrame + column_types + row_count, or (b) error string. No persistence in this plan.

**Done when:** Functions `parse_csv` and `parse_excel` exist; tests with sample CSV and .xlsx produce correct column types and respect validation errors.

---

## 01-05: Upload pipeline and Streamlit upload form (UI)

**Scope:** Wire parse → validate → persist; expose upload form and column-type display in the web UI.

- **Upload pipeline:** On file submit: detect type (CSV vs .xlsx), call parser (01-04), run validation (01-03); on success call persistence (01-02); on failure return error string.
- **Streamlit UI:** File upload widget (e.g. `st.file_uploader`) accepting CSV and Excel; on upload, run pipeline; on success show message and a **table of column names and types**; on error show the **clear error message** (ING-03). Optionally show list of previously uploaded datasets (from 01-02).
- Column types are **exposed in the web UI** (ING-04) via this table.

**Done when:** User can upload CSV and .xlsx in the browser, see acceptance and column-type table or a clear validation error; data is persisted.

---

## 01-06: API for dataset metadata (list + detail with column types)

**Scope:** Expose dataset list and dataset detail as JSON so “column types” are available via API as well as UI.

- Add a small API surface: either a separate FastAPI app (e.g. `app/api/`) or Streamlit’s experimental API capabilities. Recommendation: minimal FastAPI app that uses the same `core/` and `ingestion/` (storage) code.
- **Endpoints:**
  - `GET /datasets` — list datasets (id, filename, row_count, created_at).
  - `GET /datasets/{id}` — dataset detail including **column_types** (list of {name, type}) and other metadata (filename, row_count, etc.).
- Return JSON; no file download required for this plan (only metadata).

**Done when:** GET /datasets and GET /datasets/{id} return correct JSON; column types are present in detail response. UI (01-05) and API (01-06) both expose types.

---

## Phase 1 completion checklist

Before marking Phase 1 complete, confirm:

- [ ] User can upload a CSV file and see it accepted or get a clear validation error (ING-01, ING-03).
- [ ] User can upload an Excel file (.xlsx) and see it accepted or get a clear validation error (ING-02, ING-03).
- [ ] System validates file (size/row limits, parseable) and surfaces clear errors when invalid; limits are generous (ING-03).
- [ ] System auto-detects and exposes column types (numeric, date, text, categorical) in the web UI and via API (ING-04).
- [ ] Uploaded data and metadata are persisted for Phase 2.

---

*Plan created: 2026-03-14 — Phase 1 (Foundation & ingestion)*
