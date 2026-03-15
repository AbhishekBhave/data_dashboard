"""Explore / EDA page: select dataset, view narrative/charts/issues, run or re-run EDA."""

import sys
import uuid
from pathlib import Path

_project_root = Path(__file__).resolve().parent.parent.parent.parent
if str(_project_root) not in sys.path:
    sys.path.insert(0, str(_project_root))

import streamlit as st

from ingestion.storage import list_uploads
from eda import run_eda, get_eda_result
from eda.storage import get_confirmed_metrics, save_confirmed_metrics

st.set_page_config(page_title="Explore dataset | Nonprofit Impact Dashboard", layout="centered")
st.title("Explore dataset")
st.caption("View EDA results and re-run analysis for any uploaded dataset.")

uploads = list_uploads()
if not uploads:
    st.info("No datasets yet. Upload a file on the **Upload** page (home).")
    st.stop()

# Dataset selector: display filename + row_count + created_at; value = dataset id
def _label(u: dict) -> str:
    return f"{u['filename']} — {u['row_count']:,} rows — {u['created_at']}"

selected_idx = st.selectbox(
    "Select a dataset",
    options=range(len(uploads)),
    format_func=lambda i: _label(uploads[i]),
)
dataset_id = uploads[selected_idx]["id"]

# Load EDA result or prompt to run
result = get_eda_result(dataset_id)

if result is None:
    st.warning("EDA has not been run for this dataset. Click **Run EDA** to generate the report.")
    if st.button("Run EDA"):
        try:
            with st.spinner("Running EDA..."):
                run_eda(dataset_id)
            st.success("EDA completed. Refreshing…")
            st.rerun()
        except Exception as e:
            st.error(f"EDA failed: {e}")
    st.stop()

# --- EDA result exists: show sections in order ---

# Re-run EDA button (at top so user can refresh before scrolling)
if st.button("Re-run EDA"):
    try:
        with st.spinner("Running EDA..."):
            run_eda(dataset_id)
        st.success("EDA updated.")
        st.rerun()
    except Exception as e:
        st.error(f"EDA failed: {e}")

# 1. Narrative / Summary
st.subheader("Summary")
narrative = result.get("narrative")
if narrative:
    st.write(narrative)
else:
    st.write("No narrative yet.")

# 2. Suggested charts
st.subheader("Suggested charts")
charts = result.get("suggested_charts")
if charts and isinstance(charts, list):
    # Table: Column(s), Chart type, Reason
    rows = []
    for c in charts:
        cols = c.get("columns") or []
        rows.append({
            "Column(s)": ", ".join(cols) if isinstance(cols, list) else str(cols),
            "Chart type": c.get("chart_type", ""),
            "Reason": c.get("reason", ""),
        })
    st.dataframe(rows, use_container_width=True, hide_index=True)
else:
    st.write("No chart suggestions.")

# 3. Data issues
st.subheader("Data issues")
issues = result.get("issues")
if issues and isinstance(issues, list) and len(issues) > 0:
    for issue in issues:
        severity = issue.get("severity", "")
        msg = issue.get("message", "")
        col_name = issue.get("column")
        if severity == "error":
            st.error(f"**Error** — {msg}" + (f" (column: {col_name})" if col_name else ""))
        else:
            st.warning(f"**Warning** — {msg}" + (f" (column: {col_name})" if col_name else ""))
else:
    st.success("No issues detected.")

# 4. Optional: Dataset overview (expander)
summary = result.get("summary_stats")
if summary:
    with st.expander("Dataset overview"):
        st.write(f"**Rows:** {summary.get('row_count', '—')} · **Columns:** {summary.get('column_count', '—')}")
        names = summary.get("column_names") or []
        if names:
            st.write("**Column names:** " + ", ".join(names))

# --- 02-06: Metrics confirmation (suggested + confirmed + custom) ---
column_names = (result.get("summary_stats") or {}).get("column_names") or []
st.subheader("Suggested metrics")
suggested = result.get("suggested_metrics") or []
if not suggested:
    st.write("No suggested metrics for this dataset.")
else:
    # Per-dataset dropped suggestion ids (not persisted; dropped = not in confirmed)
    if "dropped_suggested" not in st.session_state:
        st.session_state.dropped_suggested = {}
    dropped_ids = set(st.session_state.dropped_suggested.get(dataset_id, []))
    confirmed_list = get_confirmed_metrics(dataset_id)

    def _already_confirmed(s: dict) -> bool:
        label, cols = s.get("label"), s.get("source_columns") or []
        for c in confirmed_list:
            if c.get("label") == label and (c.get("source_columns") or []) == (cols if isinstance(cols, list) else []):
                return True
        return False

    to_show = [s for s in suggested if s.get("id") not in dropped_ids and not _already_confirmed(s)]
    column_names = (summary or {}).get("column_names") or []

    if not to_show:
        st.write("All suggestions confirmed or dropped. Add custom metrics below or review **Confirmed metrics**.")
    else:
        for s in to_show:
            sid = s.get("id", "")
            label = s.get("label", "")
            cols = s.get("source_columns") or []
            hint = s.get("definition_hint") or ""
            inferred = s.get("inferred_by", "")
            with st.container():
                st.write(f"**{label}** — columns: {', '.join(cols) if isinstance(cols, list) else cols} — *{inferred}*")
                if hint:
                    st.caption(hint)
                col1, col2, col3, _ = st.columns([1, 1, 1, 3])
                with col1:
                    if st.button("Confirm", key=f"confirm_{sid}"):
                        new_confirmed = list(confirmed_list) + [{"id": sid, "label": label, "source_columns": cols, "definition_hint": hint or None, "is_custom": False}]
                        save_confirmed_metrics(dataset_id, new_confirmed)
                        st.success("Added to confirmed.")
                        st.rerun()
                with col2:
                    if st.button("Rename", key=f"rename_btn_{sid}"):
                        st.session_state["rename_suggestion_id"] = sid
                        st.session_state["rename_suggestion_label"] = label
                        st.session_state["rename_suggestion_cols"] = cols
                        st.session_state["rename_suggestion_hint"] = hint
                        st.rerun()
                with col3:
                    if st.button("Drop", key=f"drop_{sid}"):
                        st.session_state.dropped_suggested[dataset_id] = list(st.session_state.dropped_suggested.get(dataset_id, [])) + [sid]
                        st.rerun()

    # Rename flow: show input when a suggestion is selected for rename
    if st.session_state.get("rename_suggestion_id"):
        with st.form("rename_metric_form"):
            new_label = st.text_input("New label", value=st.session_state.get("rename_suggestion_label", ""))
            submitted = st.form_submit_button("Add with new name")
            if submitted and new_label.strip():
                rec = {"id": str(st.session_state["rename_suggestion_id"]), "label": new_label.strip(), "source_columns": st.session_state.get("rename_suggestion_cols"), "definition_hint": st.session_state.get("rename_suggestion_hint") or None, "is_custom": False}
                new_confirmed = list(confirmed_list) + [rec]
                save_confirmed_metrics(dataset_id, new_confirmed)
                for k in ["rename_suggestion_id", "rename_suggestion_label", "rename_suggestion_cols", "rename_suggestion_hint"]:
                    if k in st.session_state:
                        del st.session_state[k]
                st.rerun()
            if st.form_submit_button("Cancel"):
                for k in ["rename_suggestion_id", "rename_suggestion_label", "rename_suggestion_cols", "rename_suggestion_hint"]:
                    if k in st.session_state:
                        del st.session_state[k]
                st.rerun()

st.subheader("Confirmed metrics")
confirmed_list = get_confirmed_metrics(dataset_id)
if not confirmed_list:
    st.write("No confirmed metrics yet. Confirm suggestions above or add a custom metric.")
else:
    for i, c in enumerate(confirmed_list):
        label = c.get("label", "")
        cols = c.get("source_columns") or []
        hint = c.get("definition_hint") or ""
        custom = c.get("is_custom", False)
        with st.container():
            st.write(f"**{label}**" + (" *(custom)*" if custom else "") + f" — {', '.join(cols) if cols else '—'}")
            if hint:
                st.caption(hint)
            if st.button("Remove", key=f"remove_confirmed_{c.get('id', i)}"):
                new_list = [m for m in confirmed_list if m.get("id") != c.get("id")]
                save_confirmed_metrics(dataset_id, new_list)
                st.rerun()

st.subheader("Add custom metric")
with st.form("custom_metric_form"):
    custom_label = st.text_input("Label (required)", key="custom_label")
    custom_hint = st.text_input("Definition hint (optional)", key="custom_hint")
    custom_cols = st.multiselect("Source columns (optional)", options=column_names if column_names else [], key="custom_cols")
    if st.form_submit_button("Add metric"):
        if custom_label and custom_label.strip():
            new_confirmed = list(get_confirmed_metrics(dataset_id)) + [{"id": str(uuid.uuid4()), "label": custom_label.strip(), "source_columns": custom_cols or None, "definition_hint": custom_hint.strip() or None, "is_custom": True}]
            save_confirmed_metrics(dataset_id, new_confirmed)
            st.success("Custom metric added.")
            st.rerun()
        else:
            st.error("Label is required.")
