"""
Narrative summary (EDA-02): 1–2 sentence summary for nonprofit impact report.
Uses LangChain + OpenAI; fallback when OPENAI_API_KEY missing or API fails.
"""

import logging
import os
from typing import Any

from core.config import load_env

logger = logging.getLogger(__name__)

# OPENAI_API_KEY is required for narrative generation; fallback used when missing or on error.


def generate_narrative(eda_result_so_far: dict[str, Any]) -> str:
    """
    Generate a 1–2 sentence summary of the dataset for a nonprofit impact report.
    Input: current EDA result (summary_stats, column_profiles). On failure returns fallback and logs.
    """
    load_env()
    try:
        if not os.getenv("OPENAI_API_KEY", "").strip():
            return _fallback_narrative(eda_result_so_far)
    except Exception as e:
        logger.warning("Could not check OPENAI_API_KEY: %s", e)
        return _fallback_narrative(eda_result_so_far)

    prompt = _build_prompt(eda_result_so_far)
    try:
        from langchain_openai import ChatOpenAI
        from langchain_core.messages import HumanMessage

        llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.3)
        response = llm.invoke([HumanMessage(content=prompt)])
        text = (response.content or "").strip()
        if not text:
            return _fallback_narrative(eda_result_so_far)
        # Truncate to ~2 sentences (first 400 chars or up to second sentence end)
        if len(text) > 400:
            cut = text[:400].rfind(". ")
            text = text[: cut + 1] if cut >= 0 else text[:400].rsplit(" ", 1)[0] + "."
        return text
    except Exception as e:
        logger.warning("Narrative LLM failed: %s", e, exc_info=True)
        return _fallback_narrative(eda_result_so_far)


def _build_prompt(eda_result_so_far: dict[str, Any]) -> str:
    """Build a short prompt for the LLM from summary_stats and column_profiles."""
    summary = eda_result_so_far.get("summary_stats") or {}
    profiles = eda_result_so_far.get("column_profiles") or []
    row_count = summary.get("row_count", 0)
    column_count = summary.get("column_count", 0)
    column_names = summary.get("column_names", [])
    type_desc = ", ".join(
        f"{p.get('name', '')} ({p.get('type', '')})"
        for p in profiles[:15]
    ) or "no columns"
    null_desc = ", ".join(
        f"{p.get('name', '')}: {p.get('null_pct', 0):.0f}% null"
        for p in profiles if (p.get("null_pct") or 0) > 0
    )[:200] or "no notable nulls"
    return (
        "Summarize this dataset in 1–2 short sentences for a nonprofit impact report. "
        f"Rows: {row_count}. Columns: {column_count}. "
        f"Columns and types: {type_desc}. "
        f"Nulls: {null_desc}. "
        "Keep it concise and neutral."
    )


def _fallback_narrative(eda_result_so_far: dict[str, Any]) -> str:
    """Fallback when API key missing or LLM fails."""
    summary = eda_result_so_far.get("summary_stats") or {}
    n = summary.get("row_count", 0)
    m = summary.get("column_count", 0)
    return f"Dataset contains {n} rows and {m} columns."
