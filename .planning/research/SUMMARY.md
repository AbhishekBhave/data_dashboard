# Project Research Summary

**Project:** Nonprofit Impact Dashboard System  
**Domain:** Data upload/ingestion, agent-driven EDA, proposal → feedback → publication-ready dashboard generation  
**Researched date:** 2025-03-14  
**Confidence:** Medium–High (stack and features well validated; agent/mockup pipeline and nonprofit differentiators inferred from practice)

---

## Executive Summary

The product is a **Nonprofit Impact Dashboard System**: users upload data (CSV, Excel, optional SQL), the system runs automated EDA and infers impact-relevant metrics, proposes a dashboard mockup, captures one round of user feedback, then generates a clean, publication-ready dashboard. The recommended approach is a **staged pipeline** (ingest → EDA → proposal → feedback → code gen → render) with contract-first interfaces between stages, human-in-the-loop at proposal/feedback, and a Python stack: pandas &lt;3, ydata-profiling, LangChain for the agent, Streamlit + Plotly for the dashboard, SQLAlchemy for SQL sources.

**Key risks:** (1) Skipping the proposal step and generating the final dashboard without user approval—misalignment and reputational risk for impact claims. (2) Black-box metric definitions and over-automation of “impact” without user confirm/edit. (3) Tight coupling of EDA to dashboard code or a monolithic “do everything” service, hurting testability and scaling. (4) pandas 3.x / loose deps breaking ydata-profiling and Streamlit; openpyxl in production without defusedxml (XML safety).

---

## Key Findings

### Recommended Stack (from STACK.md)

| Layer | Choice | Notes |
|-------|--------|--------|
| Language | Python 3.10+ (3.12) | Required by Streamlit, LangChain. |
| Data | pandas ≥2.2,&lt;3, openpyxl 3.1.x, xlrd 2.0.x, SQLAlchemy 2.0.x | Stay &lt;3 for ydata-profiling/Streamlit; use defusedxml with openpyxl in production. |
| EDA | ydata-profiling 4.18.x | One-line EDA, JSON/HTML; feeds agent. |
| Agent | LangChain 1.2.x | Tool use, LLM integration for EDA interpretation and dashboard suggestion. |
| Dashboard | Streamlit 1.55.x, Plotly 6.6.x, kaleido 1.2.x | Fast data-app UX; publication-quality charts and static export. |
| Config | python-dotenv, openai ≥1.x | API keys and DB URLs via env only. |

### Expected Features (from FEATURES.md)

- **Table stakes:** CSV/Excel (and optional SQL) upload; auto type detection; basic EDA; chart-type suggestions; interactive dashboard with filters; clean display; export (PDF/image).
- **Differentiators:** Proposal → feedback → build (mockup before final dashboard); metric inference with user confirm/rename/drop; autonomous EDA; publication-ready styling; nonprofit/impact framing; optional NL refinement and multi-dataset merge.
- **MVP (v1):** Upload (CSV, Excel, optional one SQL); automated EDA + 1–2 sentence summary; metric inference with user fallback; one proposal; one feedback round; single dashboard with filters and export.

### Architecture Approach (from ARCHITECTURE.md)

- **Staged pipeline:** Upload/Ingestion → EDA (agent) → Proposal/Mockup → Feedback capture → Dashboard code generation → Rendering. Data flows forward; feedback flows back only into code gen.
- **Human-in-the-loop:** Proposal and feedback sit between EDA and code generation so the user approves direction before generation.
- **Contract-first:** Define EDA output schema, proposal format, and feedback schema early so mockup and code gen depend on stable contracts.
- **Modular layout:** `app/`, `core/`, `ingestion/`, `eda/`, `proposal/`, `feedback/`, `dashboard/` with clear boundaries; stateless agents, stateful storage; optional queue for ingestion/EDA.

### Critical Pitfalls (synthesized from ARCHITECTURE anti-patterns and FEATURES anti-features)

1. **Skipping the proposal step** — Going straight from EDA to generated dashboard increases intent mismatch; proposal + feedback is where alignment happens.
2. **Black-box metrics and over-automation of impact** — Inferred metrics with no explanation or edit path; labeling as “impact” without user confirmation creates reputational risk.
3. **Tight coupling of EDA and dashboard code** — Keep EDA output generic (columns, types, suggested charts); avoid baking dashboard-specific logic into EDA.
4. **Feedback as free text only** — Prefer structured feedback so code gen can reliably consume it; free text can supplement.
5. **Monolithic “do everything” service** — One service for upload, EDA, mockup, and render hurts deployment and scaling; keep stages behind clear interfaces.
6. **Production safety** — No pandas 3.x yet; use defusedxml with openpyxl; no API keys or DB URLs in code.

---

## Implications for Roadmap

### Suggested Phase Structure

| Phase | Name | Rationale | Delivers | Addresses / Uses |
|-------|------|-----------|----------|-------------------|
| **1** | Foundation & ingestion | Establish stack, contracts, and data path before agent or UI. | Repo layout, config, upload API (CSV/Excel), validation, raw/staged storage, EDA output schema (contract). | ARCHITECTURE modular structure; STACK pandas, openpyxl, defusedxml, SQLAlchemy. |
| **2** | EDA pipeline & metric inference | Automated profiling and metric suggestions so proposal has something to show. | EDA pipeline (ydata-profiling), schema + suggested charts, optional agent for impact-metric inference, user-facing “suggested metrics” with confirm/rename/drop. | FEATURES table stakes + differentiators; STACK ydata-profiling, LangChain. |
| **3** | Proposal & feedback | Human-in-the-loop before any dashboard code. | Proposal/mockup generation from EDA output, feedback API and store, structured feedback schema. | ARCHITECTURE proposal + feedback; FEATURES “proposal → feedback → build”. |
| **4** | Dashboard generation & rendering | Turn approved proposal + feedback into a real dashboard. | Code/spec generator from EDA + feedback, Streamlit (or equivalent) renderer, clean display, basic export (PDF/image). | STACK Streamlit, Plotly, Kaleido; FEATURES publication-ready. |
| **5** | Polish & optional SQL | Production hardening and optional SQL source. | SQL as data source (one DB), publication-ready styling, limits and error handling. | FEATURES SQL, publication-ready; STACK DB drivers. |

### Phase Ordering Rationale

Stages follow the pipeline: you need ingestion before EDA, EDA before a meaningful proposal, proposal and feedback before code gen, and code gen before rendering. Foundation first de-risks dependency and contract choices; proposal and feedback before dashboard generation enforces human-in-the-loop and avoids the “no feedback before publish” anti-feature.

### Research Flags

- **PITFALLS.md** was not present in the repo; critical pitfalls above are synthesized from ARCHITECTURE (anti-patterns) and FEATURES (anti-features).
- Agent/mockup “proposal image → feedback → code gen” has few direct public references; treat ordering and tooling as medium confidence.
- Nonprofit/impact framing and metric-inference UX are inferred; validate with users in early phases.

---

## Confidence Assessment

| Area | Level | Notes |
|------|--------|------|
| Stack (versions, compatibility) | High | PyPI and docs checked; pandas &lt;3 and defusedxml called out. |
| Features (table stakes, MVP) | Medium–High | Landscape documented; proposal/feedback and metric inference less standardized. |
| Architecture (staged pipeline, contracts) | High | Standard pipeline and HITL patterns; scaling details medium. |
| Pitfalls | Medium | Derived from architecture and features; no dedicated PITFALLS doc. |

### Gaps to Address

- Add a dedicated **PITFALLS.md** (or equivalent) capturing deployment, security, and nonprofit-specific risks.
- Validate **metric inference** and **proposal UX** with target users before locking v1 scope.
- Confirm **one SQL backend** for v1 (e.g. PostgreSQL vs MySQL) and document connection/security expectations.

---

## Sources

- STACK.md, FEATURES.md, ARCHITECTURE.md (`.planning/research/`).
- PyPI (pandas, openpyxl, SQLAlchemy, ydata-profiling, streamlit, plotly, kaleido, langchain, xlrd); openpyxl security (defusedxml); Streamlit/Plotly/docs; BI and agentic workflow practice.

---

*Research completed: 2025-03-14. Ready for roadmap: yes.*
