# Stack Research

**Domain:** Nonprofit Impact Dashboard System (data upload/ingestion, agent-driven EDA, publication-ready dashboard generation)  
**Researched date:** 2025-03-14  
**Overall confidence:** MEDIUM (versions verified via PyPI; compatibility matrix validated; agent/dashboard patterns are established but “2025 standard” is inferred from current releases)

---

## Recommended Stack

### Core Technologies

| Layer | Technology | Version | Rationale | Confidence |
|-------|------------|---------|-----------|------------|
| Language | Python | 3.10+ (3.12 recommended) | Required by Streamlit, LangChain; 3.12 is stable and widely supported. | HIGH |
| Data ingestion (Excel/CSV/SQL) | pandas | >=2.2,<3 | Industry standard; native `read_csv`, `read_excel` (with engine); `read_sql` with SQLAlchemy. **Must stay &lt;3** for ydata-profiling and Streamlit compatibility. | HIGH |
| Excel .xlsx/.xlsm | openpyxl | 3.1.x | Default engine for pandas `read_excel`; production-stable, no extra server. | HIGH |
| Excel .xls (legacy) | xlrd | 2.0.x | Read-only .xls when nonprofits supply legacy files. | HIGH |
| SQL connectivity | SQLAlchemy | 2.0.x | Unified API for connection strings, `read_sql`, multiple backends (SQLite, PostgreSQL, MySQL, etc.); 2.0 is the supported major line. | HIGH |
| Automated EDA | ydata-profiling | 4.18.x | One-line EDA report (HTML/JSON); type inference, missingness, correlations, alerts; JSON output feeds agent. | HIGH |
| Agent / orchestration | LangChain | 1.2.x | Agent framework, tool use, LLM integration (OpenAI, etc.); drives EDA interpretation and dashboard suggestion flow. | MEDIUM |
| Dashboard UI | Streamlit | 1.55.x | Fast data-app UX, `st.file_uploader`, native Plotly/Altair; good for v1 “clean, effective display” with interactivity deferred. | HIGH |
| Charts in dashboard | Plotly | 6.6.x | Publication-quality figures; works in Streamlit; export to static images (PNG/PDF) via Kaleido. | HIGH |
| Static chart export | kaleido | 1.2.x | Plotly’s recommended way to export figures to PNG/PDF for reports and mockups. | HIGH |

### Supporting Libraries

| Purpose | Library | Version | Rationale | Confidence |
|---------|---------|---------|-----------|------------|
| Excel XML safety | defusedxml | latest | openpyxl docs recommend for production to guard against XML attacks. | HIGH |
| DB drivers (as needed) | psycopg2-binary / PyMySQL / etc. | latest stable | Install per target DB (PostgreSQL, MySQL) when users connect live SQL. | MEDIUM |
| LLM client | openai | >=1.x | Standard for OpenAI API when using GPT for agent; use with LangChain’s OpenAI integration. | HIGH |
| Env/config | python-dotenv | latest | Store API keys and DB URLs outside code. | HIGH |

### Development Tools

| Purpose | Tool | Version | Rationale | Confidence |
|---------|------|---------|-----------|------------|
| Package management | pip + venv (or uv) | — | Standard Python; uv optional for faster installs. | HIGH |
| Linting/formatting | ruff | latest | Fast, single tool for lint + format; widely adopted. | MEDIUM |
| Type checking | pyright (Pylance) | latest | Good type safety for pandas and LangChain. | MEDIUM |

---

## Installation

```bash
# Create and activate a virtual environment (Python 3.10+)
python3.12 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# Core: data + EDA + dashboard (pandas <3 for ydata-profiling & Streamlit)
pip install "pandas>=2.2,<3" openpyxl>=3.1.5 xlrd>=2.0.2
pip install "SQLAlchemy>=2.0"
pip install "ydata-profiling>=4.18"
pip install "streamlit>=1.55" "plotly>=6.6" "kaleido>=1.2"
pip install "langchain>=1.2" "langchain-openai"  # or langchain-anthropic, etc.
pip install defusedxml python-dotenv openai

# Optional: DB drivers for live SQL ingestion
# pip install psycopg2-binary   # PostgreSQL
# pip install PyMySQL          # MySQL
```

---

## Alternatives Considered

| Choice | Alternative | Why not chosen |
|--------|-------------|----------------|
| pandas | Polars, DuckDB | Polars/DuckDB are great for speed but ecosystem (ydata-profiling, Streamlit) and docs assume pandas; v1 focus is clarity and compatibility. |
| ydata-profiling | sweetviz, autoviz, manual EDA | ydata-profiling has structured JSON + HTML, type inference, and alerts; best fit for agent consumption and user-facing EDA. |
| Streamlit | Dash (Plotly), Panel, Gradio | Streamlit has simpler model and strong file-upload/data-display story; Dash is more flexible but heavier for v1 “clean display.” |
| LangChain | raw OpenAI API, LlamaIndex | LangChain gives agents, tools, and chains out of the box; sufficient for EDA → suggestion flow without committing to a larger framework. |
| Plotly | Altair, Matplotlib | Plotly + Kaleido gives publication-ready charts and static export; Altair is good but Plotly is more common for dashboards and reports. |
| SQL | raw DBAPI, pandas only | SQLAlchemy 2.0 gives one API for connection strings and `read_sql` across backends; avoids driver-specific code. |

---

## What NOT to Use

| Avoid | Reason |
|-------|--------|
| pandas 3.x (for now) | ydata-profiling and Streamlit currently require pandas &lt;3; stick to 2.2.x until they support 3.x. |
| openpyxl without defusedxml in production | openpyxl does not mitigate XML bomb / quadratic blowup by default; use defusedxml. |
| xlrd for .xlsx | xlrd 2.x only reads .xls; use openpyxl for .xlsx/.xlsm. |
| Legacy pandas-profiling package | Replaced by ydata-profiling (same repo, renamed); pip install ydata-profiling. |
| Kaleido 0.x with Plotly 6.x | Plotly 6.1+ expects Kaleido 1.x API; use kaleido>=1.2. |
| Unversioned or loose dependency ranges in production | Pin major/minor (e.g. pandas>=2.2,<3) to avoid breaks from ydata-profiling/Streamlit. |
| Storing API keys or DB URLs in code | Use environment variables and python-dotenv (or a secrets manager) only. |

---

## Sources

- **PyPI (version and dependency checks):**  
  [pandas](https://pypi.org/project/pandas/), [openpyxl](https://pypi.org/project/openpyxl/), [SQLAlchemy](https://pypi.org/project/SQLAlchemy/), [ydata-profiling](https://pypi.org/project/ydata-profiling/), [streamlit](https://pypi.org/project/streamlit/), [plotly](https://pypi.org/project/plotly/), [kaleido](https://pypi.org/project/kaleido/), [langchain](https://pypi.org/project/langchain/), [xlrd](https://pypi.org/project/xlrd/)  
- **openpyxl security:** openpyxl docs (defusedxml recommendation).  
- **ydata-profiling:** Official docs and integration guides (Streamlit, JSON/HTML export).  
- **Streamlit:** Docs (file uploader, Plotly, pandas compatibility).  
- **Plotly static export:** Plotly docs (Kaleido for PNG/PDF).

---

*Stack Research — Nonprofit Impact Dashboard System — 2025-03-14*
