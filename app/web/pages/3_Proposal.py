"""Proposal page (03-03): view dashboard proposal and generate or regenerate from EDA + metrics."""

import sys
from pathlib import Path

_project_root = Path(__file__).resolve().parent.parent.parent.parent
if str(_project_root) not in sys.path:
    sys.path.insert(0, str(_project_root))

import streamlit as st

from ingestion.storage import list_uploads
from eda import get_eda_result
from eda.storage import get_confirmed_metrics
from proposal import generate_proposal, get_feedback, get_proposal, save_feedback, save_proposal, ProposalNotReadyError

st.set_page_config(page_title="Proposal | Nonprofit Impact Dashboard", layout="centered")
st.title("Dashboard proposal")
st.caption("Generate and view a dashboard wireframe from your EDA and confirmed metrics.")

uploads = list_uploads()
if not uploads:
    st.info("No datasets yet. Upload a file on the **Upload** page (home), then run EDA and confirm metrics on **Explore**.")
    st.stop()


def _label(u: dict) -> str:
    return f"{u['filename']} — {u['row_count']:,} rows — {u['created_at']}"


selected_idx = st.selectbox(
    "Select a dataset",
    options=range(len(uploads)),
    format_func=lambda i: _label(uploads[i]),
)
dataset_id = uploads[selected_idx]["id"]

# Require EDA and at least one confirmed metric
eda = get_eda_result(dataset_id)
confirmed = get_confirmed_metrics(dataset_id)

if eda is None:
    st.warning("EDA has not been run for this dataset. Go to the **Explore** page and run EDA first.")
    st.stop()

if not confirmed:
    st.warning("Confirm at least one metric on the **Explore** page before generating a proposal.")
    st.stop()

# Load existing proposal or offer Generate
proposal = get_proposal(dataset_id)


def _generate_and_save() -> None:
    try:
        with st.spinner("Generating proposal..."):
            spec = generate_proposal(dataset_id)
            save_proposal(dataset_id, spec)
        st.success("Proposal generated.")
        st.rerun()
    except ProposalNotReadyError as e:
        st.error(str(e))
    except Exception as e:
        st.error(f"Failed to generate proposal: {e}")


if proposal is None:
    st.info("No proposal yet for this dataset. Click **Generate proposal** to create one from your EDA and confirmed metrics.")
    if st.button("Generate proposal"):
        _generate_and_save()
    st.stop()

# --- Proposal exists: show Regenerate, then display layout ---
if st.button("Regenerate proposal"):
    _generate_and_save()

st.subheader("Proposal layout")
st.caption(f"Generated at **{proposal.get('generated_at', '—')}**. This wireframe is used to build the final dashboard (Phase 4).")

layout = proposal.get("layout") or []
for section in layout:
    section_title = section.get("section_title") or "Section"
    widgets = section.get("widgets") or []
    st.markdown(f"**{section_title}**")
    if not widgets:
        st.caption("(No widgets)")
        continue
    rows = []
    for w in widgets:
        wtype = w.get("type") or "—"
        title = w.get("title") or "—"
        if wtype == "single_metric":
            source = w.get("metric_id") or "—"
            rows.append({"Type": "Metric", "Title": title, "Source": source})
        else:
            cols = w.get("source_columns") or []
            source = ", ".join(cols) if cols else "—"
            rows.append({"Type": wtype, "Title": title, "Source": source})
    st.dataframe(rows, use_container_width=True, hide_index=True)
    st.divider()

# Optional simple preview (wireframe-style placeholders)
with st.expander("Preview (wireframe)"):
    for section in layout:
        st.markdown(f"*{section.get('section_title', 'Section')}*")
        for w in section.get("widgets") or []:
            if w.get("type") == "single_metric":
                st.markdown(f"  · [Metric] **{w.get('title', '—')}**")
            else:
                st.markdown(f"  · [Chart: {w.get('type', '—')}] **{w.get('title', '—')}**")
        st.markdown("")

# --- 03-04: Feedback form and display ---
st.divider()
st.subheader("Feedback")
st.caption("Submit one round of feedback for dashboard generation (Phase 4). You can update your feedback anytime.")

EDIT_TYPES = ["add_filter", "change_chart", "emphasize_metric", "remove_widget", "other"]
existing_feedback = get_feedback(dataset_id)

if existing_feedback:
    st.markdown(f"**Submitted at:** {existing_feedback.get('submitted_at', '—')}")
    if existing_feedback.get("approved"):
        st.success("Approved as-is.")
    else:
        st.info("Requested edits.")
    edits = existing_feedback.get("edits") or []
    if edits:
        for i, e in enumerate(edits):
            t = e.get("type", "—")
            target = e.get("target_id") or ""
            detail = e.get("detail") or ""
            st.markdown(f"  {i+1}. **{t}**" + (f" — target: {target}" if target else "") + (f" — {detail}" if detail else ""))
    if existing_feedback.get("free_text"):
        st.text_area("Additional comments", value=existing_feedback["free_text"], disabled=True, key="feedback_existing_free")
    st.caption("You can replace your feedback below.")

with st.form("feedback_form"):
    approved = st.radio(
        "Approve this proposal as-is?",
        ["Yes", "No (request edits)"],
        index=0 if not existing_feedback else (0 if existing_feedback.get("approved") else 1),
    )
    approved_bool = approved == "Yes"
    num_edits = st.number_input(
        "Number of edit requests (if not approving as-is)",
        min_value=0,
        max_value=10,
        value=len(existing_feedback.get("edits", [])) if existing_feedback else 0,
    )
    edits_list = existing_feedback.get("edits", []) if existing_feedback else []
    form_edits = []
    for i in range(int(num_edits)):
        st.markdown(f"**Edit {i+1}**")
        col1, col2 = st.columns(2)
        with col1:
            default_type = edits_list[i].get("type") if i < len(edits_list) else None
        type_index = EDIT_TYPES.index(default_type) if default_type in EDIT_TYPES else 0
        edit_type = st.selectbox("Type", EDIT_TYPES, index=type_index, key=f"edit_type_{i}")
            target_id = st.text_input("Target (optional)", value=edits_list[i].get("target_id", "") if i < len(edits_list) else "", key=f"edit_target_{i}")
        with col2:
            detail = st.text_input("Detail (optional)", value=edits_list[i].get("detail", "") if i < len(edits_list) else "", key=f"edit_detail_{i}")
        form_edits.append({"type": edit_type, "target_id": target_id.strip() or None, "detail": detail.strip() or None})
    free_text = st.text_area(
        "Additional comments (optional)",
        value=existing_feedback.get("free_text", "") if existing_feedback else "",
        key="feedback_free_text",
    )
    submitted = st.form_submit_button("Submit feedback")
    if submitted:
        save_feedback(dataset_id, {"approved": approved_bool, "edits": form_edits, "free_text": free_text.strip() or ""})
        st.success("Feedback saved.")
        st.rerun()
