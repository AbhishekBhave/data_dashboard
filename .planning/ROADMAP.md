# Roadmap: Nonprofit Impact Dashboard System

## Overview

From upload to publication: nonprofits upload CSV/Excel (and optionally SQL), the system runs autonomous EDA and infers impact metrics, proposes a dashboard mockup, captures one round of user feedback, then generates a clean, working dashboard. Users review and approve before anything is published. Five phases deliver foundation (ingestion, validation, contracts), EDA and metric inference, proposal and feedback, dashboard generation and rendering, then polish and optional SQL.

## Phases

**Phase Numbering:**
- Integer phases (1–5): Planned milestone work
- Decimal phases (e.g. 2.1, 2.2): Urgent insertions (marked INSERTED)

- [ ] **Phase 1: Foundation & ingestion** — Users can upload and validate CSV/Excel; data is ready for EDA
- [ ] **Phase 2: EDA & metric inference** — Automated EDA runs; users can confirm or define impact metrics
- [ ] **Phase 3: Proposal & feedback** — Users see a dashboard proposal and give structured feedback
- [ ] **Phase 4: Dashboard generation** — System generates a working dashboard; users review, tweak, and export before publishing
- [ ] **Phase 5: Polish & optional SQL** — Optional SQL source; production-ready limits and error handling

## Phase Details

### Phase 1: Foundation & ingestion
**Goal**: Users can upload CSV and Excel datasets; the system validates them, detects column types, and stores data in a form ready for EDA.
**Depends on**: Nothing (first phase)
**Requirements**: ING-01, ING-02, ING-03, ING-04
**Success Criteria** (what must be TRUE):
  1. User can upload a CSV file and see it accepted or get a clear validation error
  2. User can upload an Excel file (.xlsx or .xls) and see it accepted or get a clear validation error
  3. System validates file (size/row limits, parseable) and surfaces clear errors when invalid
  4. System auto-detects and exposes column types (numeric, date, text, categorical) so the user understands what was ingested
**Plans**: TBD

Plans:
- [ ] 01-01: TBD (plan-phase)

### Phase 2: EDA & metric inference
**Goal**: System runs autonomous EDA on uploaded data; users get a narrative summary, chart suggestions, and inferred impact metrics they can confirm, rename, drop, or define manually when data is ill-formatted.
**Depends on**: Phase 1
**Requirements**: EDA-01, EDA-02, EDA-03, EDA-04, MET-01, MET-02, MET-03
**Success Criteria** (what must be TRUE):
  1. System runs automated EDA without user steps (profiling, summary stats, nulls, distributions)
  2. System produces a short (1–2 sentence) narrative summary of the dataset
  3. System suggests chart types per column or column pair (e.g., bar for categorical, line for time)
  4. System surfaces obvious data issues (e.g., all-null column) to the user
  5. User can view suggested impact metrics and confirm, rename, or drop them
  6. When data is ill-formatted or inference is unclear, user can define or capture measures directly (fallback)
**Plans**: TBD

Plans:
- [ ] 02-01: TBD (plan-phase)

### Phase 3: Proposal & feedback
**Goal**: After EDA, users see a dashboard proposal (mockup image or wireframe) and can submit one round of structured feedback that the system uses to generate the final dashboard.
**Depends on**: Phase 2
**Requirements**: PRO-01, PRO-02, FDB-01, FDB-02
**Success Criteria** (what must be TRUE):
  1. After EDA, system generates a dashboard proposal (mockup image or wireframe) showing suggested layout and charts
  2. Proposal is based on EDA output and inferred/confirmed metrics
  3. User can submit one round of feedback on the proposal (e.g., approve or short edits)
  4. System captures feedback in a structured form so dashboard generation can consume it reliably
**Plans**: TBD

Plans:
- [ ] 03-01: TBD (plan-phase)

### Phase 4: Dashboard generation
**Goal**: System generates a fully functioning dashboard from the approved proposal and feedback; users can review, tweak, apply filters, and export as PDF/image; nothing is published until they explicitly approve.
**Depends on**: Phase 3
**Requirements**: DSH-01, DSH-02, DSH-03, DSH-04, DSH-05, CTL-01
**Success Criteria** (what must be TRUE):
  1. System generates a fully functioning dashboard from proposal and feedback
  2. Dashboard displays data cleanly and effectively (readable tables, clear axis labels, sensible defaults)
  3. Dashboard supports at least basic filters so users can explore data
  4. User can export the dashboard or key views as PDF or image
  5. User can review and tweak the generated dashboard before publishing (human-in-the-loop)
  6. Nothing is published or shared until the user explicitly approves after review
**Plans**: TBD

Plans:
- [ ] 04-01: TBD (plan-phase)

### Phase 5: Polish & optional SQL
**Goal**: User can connect one SQL source as a dataset (optional for v1); system has production-appropriate limits and error handling.
**Depends on**: Phase 4
**Requirements**: ING-05
**Success Criteria** (what must be TRUE):
  1. User can connect one SQL source (one supported DB) and select a table or query result as dataset
  2. System enforces sensible limits and error handling for production use
**Plans**: TBD

Plans:
- [ ] 05-01: TBD (plan-phase)

## Progress

**Execution Order:** 1 → 2 → 3 → 4 → 5

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Foundation & ingestion | 0/— | Not started | — |
| 2. EDA & metric inference | 0/— | Not started | — |
| 3. Proposal & feedback | 0/— | Not started | — |
| 4. Dashboard generation | 0/— | Not started | — |
| 5. Polish & optional SQL | 0/— | Not started | — |
