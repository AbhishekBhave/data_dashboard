"""Streamlit web app entrypoint. Run from project root: streamlit run app/web/app.py"""

import sys
from pathlib import Path

# Ensure project root is on path when running via streamlit run app/web/app.py
_project_root = Path(__file__).resolve().parent.parent.parent
if str(_project_root) not in sys.path:
    sys.path.insert(0, str(_project_root))

import streamlit as st

from core.config import load_env, get_limits
from ingestion.upload import run_upload_pipeline
from ingestion.storage import list_uploads

load_env()

st.set_page_config(page_title="Nonprofit Impact Dashboard", layout="centered")
st.title("Nonprofit Impact Dashboard")
st.caption("Upload your data to get started.")

# Upload limits (config)
limits = get_limits()
with st.expander("Upload limits (config)"):
    st.write(
        f"Max file size: **{limits['max_file_size_mb']} MB** · "
        f"Max rows: **{limits['max_rows']:,}**"
    )

# File upload
uploaded = st.file_uploader(
    "Choose a CSV or Excel (.xlsx) file",
    type=["csv", "xlsx"],
    accept_multiple_files=False,
)

if uploaded is not None:
    bytes_data = uploaded.read()
    filename = uploaded.name or "upload"

    result = run_upload_pipeline(bytes_data, filename)

    if isinstance(result, str):
        st.error(result)
    else:
        st.success(f"**{result['filename']}** uploaded successfully ({result['row_count']:,} rows).")
        st.subheader("Column types")
        # Table of column name and type (ING-04)
        st.dataframe(
            [{"Column": c["name"], "Type": c["type"]} for c in result["column_types"]],
            use_container_width=True,
            hide_index=True,
        )

# Previously uploaded datasets
uploads = list_uploads()
if uploads:
    st.subheader("Previously uploaded datasets")
    st.dataframe(
        [{"Filename": u["filename"], "Rows": u["row_count"], "Uploaded": u["created_at"]} for u in uploads],
        use_container_width=True,
        hide_index=True,
    )
