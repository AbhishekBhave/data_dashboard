"""Tests for EDA narrative: generate_narrative with mock LLM and fallback when API key missing."""

import unittest
from unittest.mock import MagicMock, patch

from eda.pipeline.narrative import generate_narrative, _fallback_narrative


class TestNarrative(unittest.TestCase):
    def test_fallback_narrative(self) -> None:
        result = {"summary_stats": {"row_count": 10, "column_count": 3}, "column_profiles": []}
        text = _fallback_narrative(result)
        self.assertIsInstance(text, str)
        self.assertIn("10", text)
        self.assertIn("3", text)
        self.assertLess(len(text), 100)

    def test_generate_narrative_fallback_when_no_key(self) -> None:
        result = {"summary_stats": {"row_count": 5, "column_count": 2}, "column_profiles": []}
        with patch("eda.pipeline.narrative.load_env"):
            with patch("eda.pipeline.narrative.os.getenv", return_value=""):
                text = generate_narrative(result)
        self.assertIsInstance(text, str)
        self.assertIn("5", text)
        self.assertIn("2", text)
        self.assertLess(len(text), 500)

    def test_generate_narrative_mock_llm_returns_non_empty(self) -> None:
        result = {
            "summary_stats": {"row_count": 100, "column_count": 4, "column_names": ["a", "b", "c", "d"]},
            "column_profiles": [
                {"name": "a", "type": "numeric", "null_pct": 0},
                {"name": "b", "type": "categorical", "null_pct": 5},
            ],
        }
        mock_llm = MagicMock()
        mock_llm.invoke.return_value = type("R", (), {"content": "This dataset has 100 rows and 4 columns, suitable for impact analysis."})()
        mock_openai_module = MagicMock()
        mock_openai_module.ChatOpenAI.return_value = mock_llm
        mock_messages = MagicMock()
        mock_messages.HumanMessage = MagicMock()  # so "from langchain_core.messages import HumanMessage" works
        mock_core = MagicMock()
        mock_core.messages = mock_messages
        with patch("eda.pipeline.narrative.load_env"):
            with patch("eda.pipeline.narrative.os.getenv", return_value="sk-test"):
                with patch.dict("sys.modules", {"langchain_openai": mock_openai_module, "langchain_core": mock_core, "langchain_core.messages": mock_messages}):
                    text = generate_narrative(result)
        self.assertIsInstance(text, str)
        self.assertTrue(len(text) > 0)
        self.assertLess(len(text), 500)
