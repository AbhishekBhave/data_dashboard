# Architecture Research: Nonprofit Impact Dashboard System

**Domain:** Data pipeline + autonomous EDA agent + dashboard generation  
**Date:** 2026-03-14  
**Confidence:** High for standard patterns; medium for agent/mockup ordering and scaling specifics (few direct public references to “proposal image → feedback → code gen” pipelines).

---

## Standard Architecture

Systems that ingest heterogeneous data, run automated analysis, propose visualizations, capture feedback, and generate dashboards typically follow a **staged pipeline** with clear boundaries between ingestion, analysis, proposal, feedback, and rendering.

### System Overview (Conceptual)

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                        NONPROFIT IMPACT DASHBOARD SYSTEM                         │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                 │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────────┐                 │
│  │   Upload &   │───▶│  EDA Pipeline │───▶│ Proposal/Mockup   │                 │
│  │  Ingestion   │    │  (Agent)     │    │  Generation       │                 │
│  └──────────────┘    └──────────────┘    └────────┬───────────┘                 │
│         │                     │                    │                            │
│         ▼                     ▼                    ▼                            │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────────┐                 │
│  │  Raw/Staged  │    │  Schema &    │    │  Feedback        │                 │
│  │  Storage     │    │  Profiling   │    │  Capture         │                 │
│  └──────────────┘    └──────────────┘    └────────┬───────────┘                 │
│                                                      │                            │
│                                                      ▼                            │
│  ┌──────────────────────────────────────────────────────────────────────────┐   │
│  │              Dashboard Code Generation (templates + config)               │   │
│  └──────────────────────────────────────────────────────────────────────────┘   │
│                                      │                                            │
│                                      ▼                                            │
│  ┌──────────────────────────────────────────────────────────────────────────┐   │
│  │                    Rendering & Publication (v1: display)                  │   │
│  └──────────────────────────────────────────────────────────────────────────┘   │
│                                                                                 │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### Component Responsibilities

| Component | Responsibility | Typical tech / patterns |
|-----------|----------------|-------------------------|
| **Upload / Ingestion** | Accept Excel, CSV, SQL (or connection); validate; normalize to internal format; store raw + staged. | Multipart upload, job queue, blob/object store; optional SQL bridge for DB sources. |
| **EDA Pipeline / Agent** | Profile data (types, nulls, distributions); infer metrics and relationships; output schema + summary + suggested chart types. | Batch jobs, Python/pandas or DuckDB; optional LLM/agent for “impact metric” inference. |
| **Proposal / Mockup Generation** | Consume EDA output; produce static mockup (image or low-fidelity wireframe) of suggested dashboard. | Template + placeholder charts; image export (e.g. Matplotlib, Plotly static, or design tool API). |
| **Feedback Capture** | Persist user comments/edits on proposal (layout, metrics, chart choices). | REST/API + DB; structured feedback (e.g. JSON) for downstream code gen. |
| **Dashboard Code Generation** | Turn EDA + proposal + feedback into runnable dashboard spec or code (config + templates). | Template engine (Jinja, React/Vue templates) or declarative config (JSON/YAML) driving a renderer. |
| **Rendering** | Execute dashboard (server-rendered or static export) for review and publication. | Web app (React, Vue, Streamlit, or static HTML+JS); v1: clean display, minimal interactivity. |
| **Storage (cross-cutting)** | Raw files, staged/parsed data, EDA results, feedback, generated dashboard artifacts. | Blob store + DB (metadata, feedback, user/session); optional cache for EDA results. |

---

## Recommended Project Structure

A modular layout keeps ingestion, EDA, proposal, feedback, and rendering replaceable and testable.

```
gsd_project/
├── app/                          # Application entrypoints (API, web)
│   ├── api/                      # REST endpoints (upload, feedback, trigger EDA)
│   ├── web/                      # Frontend or server-rendered dashboard UI
│   └── workers/                  # Optional async job runners
├── core/                         # Domain and shared logic
│   ├── config/                   # Environment, feature flags
│   └── models/                   # Shared data models (upload, EDA result, feedback)
├── ingestion/                    # Upload and normalization
│   ├── parsers/                  # Excel, CSV, SQL adapters
│   ├── validation/
│   └── storage/                  # Raw + staged write path
├── eda/                          # EDA pipeline and agent
│   ├── pipeline/                 # Profiling, schema inference, metric detection
│   ├── agent/                    # Optional LLM/autonomous logic for “impact” inference
│   └── outputs/                  # Schema + suggested charts contract
├── proposal/                     # Mockup generation
│   ├── generator/                # EDA → mockup (image or wireframe)
│   └── templates/                # Layout/chart placeholders
├── feedback/                     # Feedback capture and persistence
│   ├── api/
│   └── store/
├── dashboard/                    # Code generation and rendering
│   ├── generator/                # EDA + feedback → dashboard spec/code
│   ├── templates/                # Dashboard UI templates
│   └── renderer/                 # Runtime that renders the dashboard (v1: display)
├── .planning/
│   └── research/
│       └── ARCHITECTURE.md
├── tests/
├── docs/
└── docker/ or deploy/            # Deployment and runbooks
```

**Rationale:** Clear boundaries by capability (ingestion vs EDA vs proposal vs feedback vs dashboard) allow parallel work and easier substitution (e.g. swap EDA implementation or renderer stack).

---

## Architectural Patterns

- **Staged pipeline:** Sequential stages (ingest → EDA → proposal → feedback → code gen → render) with well-defined contracts between stages. Enables testing each stage in isolation and replay from any stage (e.g. re-run code gen when feedback changes).
- **Human-in-the-loop:** Proposal and feedback steps sit between autonomous EDA and code generation so the user approves direction before generation. No “surprise” dashboards.
- **Contract-first interfaces:** EDA output schema, proposal format, and feedback schema should be defined early so mockup and code gen can depend on stable contracts.
- **Stateless agents, stateful storage:** EDA and code gen can be stateless services; all durable state (uploads, EDA results, feedback, generated artifacts) lives in storage/DB.
- **Optional queue:** For large files or many concurrent uploads, put ingestion and EDA behind a job queue (e.g. Celery, Bull, or cloud queues) so the API stays responsive.

---

## Data Flow

1. **Upload:** User uploads file(s) → API validates and stores raw → optional staging (parsed tables in a canonical format, e.g. Parquet or DB tables).
2. **Trigger EDA:** Request (sync or async) triggers EDA pipeline on staged data → pipeline writes schema, profiles, suggested metrics and chart types.
3. **Proposal:** Proposal service reads EDA output → generates mockup (image or wireframe) → returns to user.
4. **Feedback:** User submits feedback (layout, metrics, chart choices) → stored and linked to upload/session.
5. **Code generation:** Generator reads EDA output + feedback → produces dashboard config or code (e.g. JSON spec + HTML/React).
6. **Rendering:** Renderer loads config + data (or pre-aggregated) → serves dashboard for review and publication (v1: read-only, clean display).

Data flows **forward**; feedback flows **back** only into the code-generation step. EDA and proposal do not re-read feedback (unless you add an “iterate on proposal” loop).

---

## Scaling Considerations

- **Upload/ingestion:** Rate limits and file-size caps; stream large files; offload parsing to workers. For SQL sources, connection pooling and read replicas.
- **EDA:** Run in worker processes or serverless; cache EDA results by dataset fingerprint to avoid re-running when only feedback changes. Consider chunking or sampling for very large tables.
- **Proposal/Code gen:** Stateless; scale horizontally. If using LLMs for mockup or copy, use async + queues and timeouts.
- **Rendering:** v1 “clean display” can be static export or a simple server-rendered app; later, CDN + caching for published dashboards and optional read replicas for live data.
- **Storage:** Separate blob storage for raw/staged data and artifact storage for generated dashboards; DB for metadata, feedback, and job state.

---

## Anti-Patterns

- **Tight coupling of EDA and dashboard code:** Keep EDA output as a generic schema (columns, types, suggested charts); avoid baking dashboard-specific logic into the EDA stage.
- **Skipping the proposal step:** Going straight from EDA to generated dashboard increases mismatch with user intent; the proposal + feedback step is where alignment happens.
- **Storing raw data and EDA in the same process:** Prefer separate storage and workers so ingestion/EDA can be scaled and retried independently.
- **Feedback as free text only:** Prefer structured feedback (e.g. “use metric X”, “remove chart Y”, “reorder to A,B,C”) so code gen can reliably consume it; free text can supplement.
- **Monolithic “do everything” service:** One service that uploads, runs EDA, generates mockup, and renders makes deployment and scaling harder; keep stages behind clear interfaces.

---

## Integration Points

| From | To | Contract / integration |
|------|-----|------------------------|
| Client | Upload API | Multipart/form-data; file type and size validation. |
| Upload service | Storage | Blob write; optional message to trigger EDA job. |
| EDA pipeline | Proposal + Code gen | EDA result (schema, profiles, suggested charts, inferred metrics); JSON or shared DB view. |
| Proposal service | Client | Image or wireframe URL; optional structured “proposal spec” for code gen. |
| Client | Feedback API | Structured payload (session/id, proposal version, edits). |
| Feedback store | Code generator | Read feedback by session/proposal id. |
| Code generator | Renderer | Dashboard spec (config + template refs) or generated static assets. |
| Renderer | Stored data / API | Read staged or aggregated data for display; v1 may embed or link to precomputed views. |

External integrations to consider later: auth/SSO for nonprofits, optional warehouse/DB connectors for SQL ingestion, and export (PDF/image) for “publication-ready” output.

---

## Sources

- General data pipeline and ETL staging patterns (e.g. medallion or raw/staged/curated).
- Dashboard generation: template-based (Metabase, Superset, Looker) and code-from-spec approaches (internal tools, low-code platforms).
- Human-in-the-loop ML/AI design (proposal → feedback → generation) from UX and agentic workflow literature.
- Web search and common practice for “automated EDA,” “dashboard from data,” and “pipeline + agent” system design (synthesized; no single canonical public system matches the full flow).

---

*Research dimension: ARCHITECTURE. Output: .planning/research/ARCHITECTURE.md. Last updated: 2026-03-14.*
