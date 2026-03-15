# Nonprofit Impact Dashboard System

## What This Is

A system where any nonprofit can upload disparate datasets (Excel, CSV, SQL), and an autonomous agent performs automated Exploratory Data Analysis (EDA) to generate publication-ready impact dashboards. Primary users are nonprofit admin/employees who directly work with data to create these dashboards. Dashboards are suitable for annual impact reports and for hosting on the nonprofit’s website so stakeholders can view them.

## Core Value

Nonprofit staff upload their data, get an EDA-driven dashboard proposal, give feedback, and receive a fully functioning dashboard that cleanly and effectively displays their impact—without needing to be data or design experts.

## Requirements

### Validated

(None yet — ship to validate)

### Active

- [ ] Nonprofits can upload disparate datasets (Excel, CSV, SQL)
- [ ] Autonomous agent performs automated EDA on uploaded data
- [ ] System infers impact metrics from the data when possible
- [ ] Fallback for users to define/capture measures when data is ill-formatted
- [ ] After EDA, system suggests an image/mockup of the dashboard
- [ ] User can provide feedback on the proposal
- [ ] System generates a fully functioning dashboard from feedback
- [ ] User reviews and tweaks before publishing (human-in-the-loop)
- [ ] Dashboards display data cleanly and effectively (v1 focus)

### Out of Scope

- **Rich interactivity (v1)** — Filters, click-through, toggles, “engage with” UX on the website are deferred; focus first on clean, effective display.
- **UI/UX polish of dashboard itself** — Prioritize correct, clear display of data; refine look-and-feel and engagement later.

## Context

- **Users:** Nonprofit staff who work with data and create impact dashboards (internal, not funders or platform operators).
- **Workflow:** Upload → autonomous EDA → proposed dashboard image → user feedback → system generates working dashboard.
- **Output:** Publication-ready for annual reports and website; v1 = clean, effective display only.
- **Control:** Autonomous EDA and generation, but user always reviews and tweaks before publishing.

## Constraints

- **Scope:** v1 centers on clean, effective data display; no commitment yet to stack or timeline.
- **Human-in-the-loop:** Generated dashboards require user review and approval before publishing.

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Infer impact metrics from data, with user-defined fallback | Datasets often describe their own statistics; fallback handles ill-formatted or ambiguous data | — Pending |
| Propose dashboard as image, then generate from feedback | Reduces surprise and aligns output with user intent before build | — Pending |
| Defer interactivity and UI/UX polish to later | Ship core value first: effective display; iterate on engagement after | — Pending |

---
*Last updated: 2026-03-14 after initialization*
