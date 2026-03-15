"""
Metric inference (02-03): heuristic + LLM suggestions for impact metrics.
Suggested metrics schema: id, label, source_columns, definition_hint, inferred_by ("heuristic"|"llm"|"hybrid").
Stored inside eda_results.result_json under key suggested_metrics (one GET returns full EDA + suggestions).
"""

import json
import logging
import os
import re
import uuid
from typing import Any

from core.config import load_env

logger = logging.getLogger(__name__)

# Heuristic keywords (normalized: lowercase) -> proposed label
_KEYWORD_LABELS: list[tuple[list[str], str]] = [
    (["beneficiar"], "Total beneficiaries"),
    (["outcome"], "Outcome count"),
    (["count", "number", "total"], "Total count"),
    (["rate", "percentage"], "Rate or percentage"),
    (["program"], "Program participation"),
    (["service"], "Services delivered"),
]


def infer_metrics_heuristic(
    column_profiles: list[dict[str, Any]],
    sample_rows: dict[str, list[Any]] | None = None,
) -> list[dict[str, Any]]:
    """
    Propose impact metrics from column names and types (no LLM).
    Rules: match keywords (beneficiar, outcome, count, total, number, rate, percentage, program, service);
    numeric -> count/sum/mean; categorical with "outcome" -> rate; date -> Period/Time range.
    Returns list of {id, label, source_columns, definition_hint, inferred_by="heuristic"}.
    """
    out: list[dict[str, Any]] = []
    seen_cols: set[str] = set()

    for p in column_profiles or []:
        name = (p.get("name") or "").strip()
        if not name or name in seen_cols:
            continue
        dtype = (p.get("type") or "text").lower()
        norm_name = name.lower().replace("_", " ").strip()

        label: str | None = None
        hint: str = ""

        # Keyword-based label
        for keywords, proposed_label in _KEYWORD_LABELS:
            if any(kw in norm_name for kw in keywords):
                label = proposed_label
                if "beneficiar" in norm_name:
                    hint = "Sum or count of beneficiaries."
                elif "rate" in norm_name or "percentage" in norm_name:
                    hint = "Rate or percentage; consider expressing as %."
                elif "outcome" in norm_name:
                    hint = "Outcome metric; count or distribution."
                break

        # Type-based if no keyword match
        if not label:
            if dtype == "numeric":
                label = "Numeric metric (count/sum/mean)"
                hint = "Aggregate as count, sum, or mean."
            elif dtype == "date":
                label = "Period / Time range"
                hint = "Date or time period."
            elif dtype == "categorical" and "outcome" in norm_name:
                label = "Outcome rate or distribution"
                hint = "Categorical outcome; rate or distribution."
            else:
                continue

        seen_cols.add(name)
        out.append({
            "id": str(uuid.uuid4()),
            "label": label,
            "source_columns": [name],
            "definition_hint": hint or "",
            "inferred_by": "heuristic",
        })

    return out


def infer_metrics_llm(
    column_profiles: list[dict[str, Any]],
    sample_rows: dict[str, list[Any]] | None = None,
    existing_heuristic: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """
    Ask LLM for 3–7 impact-relevant metrics. Returns same schema with inferred_by="llm".
    On missing key or parse failure, returns empty list.
    """
    load_env()
    if not os.getenv("OPENAI_API_KEY", "").strip():
        logger.debug("OPENAI_API_KEY missing; skipping LLM metric inference.")
        return []

    col_desc = ", ".join(
        f"{p.get('name', '')} ({p.get('type', '')})"
        for p in (column_profiles or [])[:20]
    ) or "no columns"
    prompt = (
        "For a nonprofit impact dataset with these columns (name and type): "
        f"{col_desc}. "
        "Suggest 3 to 7 short impact-relevant metrics. "
        "Reply with a JSON array only, each item: {\"label\": \"...\", \"source_columns\": [\"col1\"], \"definition_hint\": \"...\"}. "
        "Use exact column names in source_columns. No other text."
    )
    if sample_rows:
        sample_str = json.dumps({k: (v[:5] if isinstance(v, list) else v) for k, v in list(sample_rows.items())[:10]})
        prompt += f" Sample values (first few): {sample_str}."

    try:
        from langchain_openai import ChatOpenAI
        from langchain_core.messages import HumanMessage

        llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.2)
        response = llm.invoke([HumanMessage(content=prompt)])
        text = (response.content or "").strip()
        # Extract JSON array (handle markdown code block)
        if "```" in text:
            start = text.find("[")
            end = text.rfind("]") + 1
            if start >= 0 and end > start:
                text = text[start:end]
        parsed = json.loads(text)
        if not isinstance(parsed, list):
            return []
        result = []
        for i, item in enumerate(parsed):
            if not isinstance(item, dict):
                continue
            label = item.get("label") or item.get("label_hint") or ""
            cols = item.get("source_columns")
            if isinstance(cols, list):
                cols = [str(c) for c in cols]
            elif cols is not None:
                continue
            else:
                cols = []
            if not label and not cols:
                continue
            result.append({
                "id": str(uuid.uuid4()),
                "label": str(label).strip() or "Metric",
                "source_columns": cols,
                "definition_hint": str(item.get("definition_hint") or item.get("hint") or "").strip(),
                "inferred_by": "llm",
            })
        return result
    except Exception as e:
        logger.warning("LLM metric inference failed: %s", e, exc_info=True)
        return []


def _normalize_label(s: str) -> str:
    """Lowercase, collapse whitespace, remove punctuation for similarity."""
    s = (s or "").lower().strip()
    s = re.sub(r"[^\w\s]", "", s)
    return " ".join(s.split())


def _same_concept(a: dict[str, Any], b: dict[str, Any]) -> bool:
    """True if same concept: label similar (normalized) or source_columns equal."""
    la = _normalize_label(a.get("label") or "")
    lb = _normalize_label(b.get("label") or "")
    if la and lb and la == lb:
        return True
    ca = set((a.get("source_columns") or []))
    cb = set((b.get("source_columns") or []))
    if ca and cb and ca == cb:
        return True
    # Overlap in columns
    if ca & cb:
        return True
    return False


def merge_and_dedupe(
    heuristic_list: list[dict[str, Any]],
    llm_list: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """
    Combine heuristic + LLM lists. Deduplication: same concept = same normalized label or same source_columns;
    prefer one canonical suggestion; mark inferred_by="hybrid" when both suggested similar.
    Assign new unique id to each output item.
    """
    out: list[dict[str, Any]] = []
    used: list[dict[str, Any]] = []

    for h in heuristic_list or []:
        matched = None
        for u in used:
            if _same_concept(h, u):
                matched = u
                break
        if matched:
            matched["inferred_by"] = "hybrid"
            continue
        c = {**h, "id": str(uuid.uuid4())}
        c["inferred_by"] = "heuristic"
        out.append(c)
        used.append(c)

    for L in llm_list or []:
        matched = None
        for u in used:
            if _same_concept(L, u):
                matched = u
                break
        if matched:
            matched["inferred_by"] = "hybrid"
            continue
        c = {**L, "id": str(uuid.uuid4())}
        c["inferred_by"] = "llm"
        out.append(c)
        used.append(c)

    # Re-assign ids in order for stable ordering
    for i, m in enumerate(out):
        m["id"] = m.get("id") or str(uuid.uuid4())
    return out
