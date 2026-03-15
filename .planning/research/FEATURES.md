# Features Research: Data Upload + EDA + Dashboard Generation

## Domain / Date / Confidence

| Field | Value |
|-------|--------|
| **Domain** | Data upload, automated EDA, dashboard generation (BI / impact analytics) |
| **Research date** | March 2025 |
| **Overall confidence** | **Medium–High** — Landscape and table stakes are well documented; proposal/feedback loops and metric inference are less standardized; nonprofit-specific differentiators are inferred. |

---

## Feature Landscape

### Table Stakes

*Features users expect in any serious “upload data → get dashboard” product.*

| Feature area | What users expect | Confidence |
|--------------|-------------------|------------|
| **Upload formats** | CSV, Excel (.xlsx/.xls); optional: text/TSV. File-based upload with clear size/row limits. | High |
| **Data type detection** | Auto-detect column types (numeric, date, text, categorical); basic encoding handling. | High |
| **Basic EDA** | Summary stats (count, mean, min/max, nulls); distribution/view of columns; simple correlation or univariate summaries. | High |
| **Visualization suggestions** | Chart type suggestions from column types (e.g., bar for categorical, line for time, scatter for two numerics). | High |
| **Dashboard output** | Interactive dashboard (filters, drill-down or tooltips); export or share (PDF/image or link). | High |
| **Clean data display** | Readable tables, clear axis labels, sensible defaults (no chart junk, legible fonts). | High |
| **SQL / DB as source** | Connection to at least one SQL-compatible source (e.g., PostgreSQL, MySQL, or SQL Server) for “disparate datasets” promise. | Medium–High |

### Differentiators

*Features that set products apart; not universally expected but valuable.*

| Feature area | What’s differentiating | Confidence |
|--------------|-------------------------|------------|
| **Proposal → feedback → build** | System proposes a dashboard mockup (wireframe or image); user gives feedback (approve/edit); then system generates the final dashboard. Rare in mainstream BI. | Medium |
| **Metric inference / definition** | Automatically infer impact-relevant metrics (e.g., “beneficiaries served”, “outcome rate”) from column names and sample values; suggest definitions with user fallback when ill-formatted. | Medium |
| **Autonomous EDA** | Full run of EDA without user steps: profiling, anomaly/outlier flags, suggested transforms; narrative or bullet summary. | Medium–High |
| **Publication-ready output** | One-click “report-ready” styling: branding placeholders, consistent colors/fonts, title blocks, optional logo. | Medium |
| **Nonprofit / impact framing** | Pre-built notions of “impact metrics”, “beneficiaries”, “programs”, “outcomes” to map inferred metrics into. | Medium |
| **Natural language refinement** | “Add a filter by region” or “emphasize year-over-year change” to refine the dashboard without rebuilding from scratch. | Medium |
| **Multi-dataset merge** | Combine Excel + CSV + SQL in one flow; suggest joins/keys and handle schema alignment. | Medium |

### Anti-Features

*Behaviors or “features” that hurt trust or usability for nonprofit staff; avoid or treat carefully.*

| Anti-feature | Why it’s problematic | Confidence |
|--------------|----------------------|------------|
| **Black-box metric definitions** | Inferred metrics with no explanation or edit path; users can’t correct or approve. | High |
| **No feedback before publish** | Generating the final dashboard without a proposal or preview step; no chance to correct intent. | High |
| **Over-automation of impact claims** | System labeling metrics as “impact” or “outcomes” without user confirmation; reputational risk for nonprofits. | High |
| **Complex data modeling UI** | Exposing star schemas, DAX, or SQL to non-technical staff. | High |
| **Heavy real-time / live refresh by default** | Prioritizing live connections over “upload and analyze” for v1; adds complexity and often not needed for impact reporting. | Medium |
| **Unbounded chart variety** | Suggesting many exotic chart types; increases cognitive load and risk of misuse. | Medium |
| **No fallback for bad data** | Failing silently or with generic errors when data is messy; no “fix or skip” guidance. | High |

---

## Feature Dependencies

```
Upload (formats + validation)
    │
    ├──► Schema/type detection ──► EDA automation (profiling, summaries)
    │                                      │
    │                                      ├──► Chart/viz suggestions
    │                                      │
    │                                      └──► Metric inference (column → impact metrics)
    │                                                    │
    ▼                                                    ▼
Proposal/mockup generation ◄─────────────────────────────┘
    │
    └──► User feedback loop (approve / edit)
                │
                ▼
         Final dashboard generation ──► Publication-ready output (styling, export)
```

- **Metric inference** can be optional for v1 but improves proposal quality when present; it depends on schema/type detection and optionally on EDA (e.g., to suggest “rate” vs “count”).
- **Proposal/feedback** depends on having at least chart suggestions (and preferably metric inference) so the mockup is meaningful.
- **Publication-ready output** depends on having a generated dashboard; styling can be layered on last.

---

## MVP Definition

### Launch with (v1)

- **Upload:** CSV, Excel; optional SQL connection (one supported DB).
- **EDA:** Automated run: column types, nulls, basic stats, 1–2 sentence summary; surface obvious issues (e.g., all-null column).
- **Metric inference:** Infer plausible impact metrics from column names/sample data; present as “suggested metrics” with user ability to confirm, rename, or drop (fallback when ill-formatted).
- **Proposal:** System suggests a dashboard mockup (image or wireframe) based on EDA + inferred metrics.
- **Feedback:** User can approve or give short feedback (e.g., “add program filter”, “emphasize beneficiaries”); one round sufficient for v1.
- **Dashboard output:** Single, fully functioning dashboard with filters and clean charts; clear, effective data display.
- **Publication-ready:** Basic polish (titles, readable fonts, simple export e.g. PDF or image).

### Add after v1

- Additional upload formats (e.g., JSON, Google Sheets).
- Deeper EDA (outlier detection, suggested transforms, short narrative).
- Multi-dataset upload and suggested merge/join.
- Multiple feedback rounds or natural-language refinement.
- Branding (logo, colors) and templates.
- More SQL backends and scheduled refresh.

### Future

- Natural language Q&A on the same dataset.
- Pre-built nonprofit impact frameworks (e.g., logic model alignment).
- Collaboration (comments, versioning, roles).
- Embedded dashboards and public links with access control.

---

## Feature Prioritization Matrix

| Feature | Impact (for v1 goal) | Effort | Priority |
|---------|----------------------|--------|----------|
| CSV + Excel upload | Critical | Low | P0 |
| Automated EDA (basic) | Critical | Medium | P0 |
| Dashboard mockup proposal | Critical | Medium–High | P0 |
| User feedback loop (one round) | Critical | Medium | P0 |
| Generate final dashboard from approved proposal | Critical | High | P0 |
| Metric inference with user fallback | High | Medium | P0 |
| Clean, effective data display | Critical | Medium | P0 |
| SQL as data source | High | Medium | P1 |
| Publication-ready styling / export | High | Low–Medium | P1 |
| Deeper EDA / anomaly hints | Medium | Medium | P2 |
| Multi-dataset merge | Medium | High | P2 |
| Natural language refinement | Medium | High | Later |
| Branding / templates | Low for v1 | Medium | Later |

---

## Sources

- Power BI & Tableau: data sources, file formats (CSV, Excel, SQL), connector behavior (Microsoft Learn, Tableau Help).
- Product descriptions: Datapad, Dash2Board, Exploratory, Scoop Analytics — automated EDA, chart suggestions, AI analysis, workflow recipes.
- AGENTUI.AI, Dash2Board: autonomous agents from Excel/DB to dashboards; session-based and real-time use cases.
- General BI practice: type detection, visualization-by-data-type, interactive dashboards, export/share as table stakes.

---

*Research produced for Nonprofit Impact Dashboard System. Focus: FEATURES (upload, EDA, proposal/feedback, dashboard output, metric inference). Confidence noted per section.*
