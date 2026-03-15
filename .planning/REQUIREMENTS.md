# Requirements: Nonprofit Impact Dashboard System

**Defined:** 2026-03-14  
**Core Value:** Nonprofit staff upload their data, get an EDA-driven dashboard proposal, give feedback, and receive a fully functioning dashboard that cleanly and effectively displays their impact—without needing to be data or design experts.

## v1 Requirements

### Ingestion

- [ ] **ING-01**: User can upload a dataset as CSV
- [ ] **ING-02**: User can upload a dataset as Excel (.xlsx or .xls)
- [ ] **ING-03**: System validates uploaded file (size/row limits, parseable) and surfaces clear errors when invalid
- [ ] **ING-04**: System auto-detects column types (numeric, date, text, categorical) from the data
- [ ] **ING-05**: User can connect one SQL source (one supported DB) and select a table or query result as dataset (v1: optional; can be same phase as or after file upload)

### EDA

- [ ] **EDA-01**: System runs automated EDA on the uploaded dataset without user steps (profiling, summary stats, nulls, distributions)
- [ ] **EDA-02**: System produces a short (1–2 sentence) narrative summary of the dataset
- [ ] **EDA-03**: System suggests chart types per column or column pair (e.g., bar for categorical, line for time, scatter for two numerics)
- [ ] **EDA-04**: System surfaces obvious data issues (e.g., all-null column, encoding problems) to the user

### Metrics

- [ ] **MET-01**: System infers plausible impact metrics from column names and sample values
- [ ] **MET-02**: User can view suggested metrics and confirm, rename, or drop them before the proposal
- [ ] **MET-03**: When data is ill-formatted or inference is unclear, user can define or capture measures directly (fallback)

### Proposal

- [ ] **PRO-01**: After EDA, system generates a dashboard proposal (mockup image or wireframe) showing suggested layout and charts
- [ ] **PRO-02**: Proposal is based on EDA output and inferred/confirmed metrics

### Feedback

- [ ] **FDB-01**: User can submit one round of feedback on the proposal (e.g., approve, or short edits like “add program filter”, “emphasize beneficiaries”)
- [ ] **FDB-02**: System captures feedback in a structured form so dashboard generation can consume it reliably

### Dashboard

- [ ] **DSH-01**: System generates a fully functioning dashboard from the approved proposal and feedback
- [ ] **DSH-02**: Dashboard displays data cleanly and effectively (readable tables, clear axis labels, sensible defaults)
- [ ] **DSH-03**: Dashboard supports at least basic filters (e.g., by dimension) so users can explore data
- [ ] **DSH-04**: User can export the dashboard or key views as PDF or image for reports
- [ ] **DSH-05**: User can review and tweak the generated dashboard before publishing (human-in-the-loop)

### Control

- [ ] **CTL-01**: Nothing is published or shared until the user explicitly approves after review

## v2 Requirements

Deferred to future release.

### Ingestion

- **ING-06**: Additional upload formats (e.g., JSON, Google Sheets)
- **ING-07**: Multi-dataset upload with suggested merge/join

### EDA

- **EDA-05**: Deeper EDA (outlier detection, suggested transforms, longer narrative)
- **EDA-06**: Anomaly/outlier flags in the report

### Metrics & Proposal

- **MET-04**: Pre-built nonprofit impact frameworks (e.g., logic model alignment)
- **PRO-03**: Multiple feedback rounds or natural-language refinement

### Dashboard

- **DSH-06**: Branding (logo, colors) and report templates
- **DSH-07**: Rich interactivity (drill-down, toggles, “engage with” UX on website)
- **DSH-08**: Embedded dashboards and public links with access control
- **DSH-09**: More SQL backends and scheduled refresh

### Operations

- **OPS-01**: Collaboration (comments, versioning, roles)
- **OPS-02**: Natural language Q&A on the same dataset

## Out of Scope

| Feature | Reason |
|---------|--------|
| Black-box metric definitions (no explain/edit) | Erodes trust; MET-02 and MET-03 required for v1 |
| Generating final dashboard without proposal step | Aligns with PRO-01/FDB-01; no “publish without preview” |
| System labeling metrics as “impact” without user confirmation | Reputational risk; user must confirm/define (MET-02, MET-03) |
| Exposing star schemas, DAX, or SQL to non-technical staff | Out of scope per research anti-features |
| Heavy real-time / live refresh by default for v1 | Upload-and-analyze first; live connections later |
| Unbounded chart variety (exotic chart types) | v1: clean, effective display; focus on sensible defaults |

## Traceability

Each v1 requirement maps to exactly one phase. Filled during roadmap creation.

| Requirement | Phase | Status |
|-------------|-------|--------|
| ING-01 | Phase 1 | Pending |
| ING-02 | Phase 1 | Pending |
| ING-03 | Phase 1 | Pending |
| ING-04 | Phase 1 | Pending |
| EDA-01 | Phase 2 | Pending |
| EDA-02 | Phase 2 | Pending |
| EDA-03 | Phase 2 | Pending |
| EDA-04 | Phase 2 | Pending |
| MET-01 | Phase 2 | Pending |
| MET-02 | Phase 2 | Pending |
| MET-03 | Phase 2 | Pending |
| PRO-01 | Phase 3 | Pending |
| PRO-02 | Phase 3 | Pending |
| FDB-01 | Phase 3 | Pending |
| FDB-02 | Phase 3 | Pending |
| DSH-01 | Phase 4 | Pending |
| DSH-02 | Phase 4 | Pending |
| DSH-03 | Phase 4 | Pending |
| DSH-04 | Phase 4 | Pending |
| DSH-05 | Phase 4 | Pending |
| CTL-01 | Phase 4 | Pending |
| ING-05 | Phase 5 | Pending |

**Coverage:**
- v1 requirements: 22 total
- Mapped to phases: 22
- Unmapped: 0 ✓

---
*Requirements defined: 2026-03-14*  
*Last updated: 2026-03-14 after roadmap creation*
