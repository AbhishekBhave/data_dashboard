"""Tests for EDA metric inference (02-03): heuristic, LLM mock, merge/dedupe, integration."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import pandas as pd

from ingestion.storage import save_upload, get_upload
from eda import run_eda, get_eda_result
from eda.pipeline.metric_inference import (
    infer_metrics_heuristic,
    infer_metrics_llm,
    merge_and_dedupe,
)


class TestHeuristicMetrics(unittest.TestCase):
    def test_beneficiaries_served_gets_label(self) -> None:
        profiles = [
            {"name": "beneficiaries_served", "type": "numeric", "null_count": 0, "null_pct": 0, "distinct_count": 10},
        ]
        out = infer_metrics_heuristic(profiles, None)
        self.assertGreater(len(out), 0)
        labels = [m["label"] for m in out]
        self.assertTrue(any("beneficiar" in l.lower() for l in labels))
        m = next((x for x in out if "beneficiar" in x["label"].lower()), out[0])
        self.assertEqual(m["source_columns"], ["beneficiaries_served"])
        self.assertEqual(m["inferred_by"], "heuristic")
        self.assertIn("id", m)
        self.assertIn("definition_hint", m)

    def test_outcome_rate_gets_label(self) -> None:
        profiles = [
            {"name": "outcome_rate", "type": "numeric", "null_count": 0, "null_pct": 0, "distinct_count": 5},
        ]
        out = infer_metrics_heuristic(profiles, None)
        self.assertGreater(len(out), 0)
        self.assertTrue(any("rate" in m["label"].lower() or "outcome" in m["label"].lower() for m in out))
        m = next((x for x in out if x["source_columns"] == ["outcome_rate"]), out[0])
        self.assertEqual(m["inferred_by"], "heuristic")

    def test_numeric_column_gets_generic_metric(self) -> None:
        profiles = [
            {"name": "some_count", "type": "numeric", "null_count": 0, "null_pct": 0, "distinct_count": 3},
        ]
        out = infer_metrics_heuristic(profiles, None)
        self.assertGreater(len(out), 0)
        self.assertIn("source_columns", out[0])
        self.assertEqual(out[0]["source_columns"], ["some_count"])


class TestLLMAndMerge(unittest.TestCase):
    def test_infer_metrics_llm_no_key_returns_empty(self) -> None:
        profiles = [{"name": "a", "type": "numeric"}]
        with patch("eda.pipeline.metric_inference.load_env"):
            with patch("eda.pipeline.metric_inference.os.getenv", return_value=""):
                out = infer_metrics_llm(profiles, None, [])
        self.assertEqual(out, [])

    def test_merge_dedupe_marks_hybrid_when_same_concept(self) -> None:
        heuristic_list = [
            {"id": "h1", "label": "Total beneficiaries", "source_columns": ["beneficiaries"], "definition_hint": "", "inferred_by": "heuristic"},
        ]
        llm_list = [
            {"id": "l1", "label": "Total Beneficiaries", "source_columns": ["beneficiaries"], "definition_hint": "Count", "inferred_by": "llm"},
        ]
        merged = merge_and_dedupe(heuristic_list, llm_list)
        self.assertEqual(len(merged), 1)
        self.assertEqual(merged[0]["inferred_by"], "hybrid")
        self.assertIn("id", merged[0])

    def test_merge_keeps_both_when_different(self) -> None:
        heuristic_list = [
            {"id": "h1", "label": "Total beneficiaries", "source_columns": ["beneficiaries"], "definition_hint": "", "inferred_by": "heuristic"},
        ]
        llm_list = [
            {"id": "l1", "label": "Program participation rate", "source_columns": ["program_id"], "definition_hint": "", "inferred_by": "llm"},
        ]
        merged = merge_and_dedupe(heuristic_list, llm_list)
        self.assertEqual(len(merged), 2)
        by_label = {m["label"]: m for m in merged}
        self.assertIn("Total beneficiaries", by_label)
        self.assertIn("Program participation rate", by_label)


class TestIntegrationSuggestedMetrics(unittest.TestCase):
    def test_run_eda_includes_suggested_metrics(self) -> None:
        content = b"beneficiaries_served,outcome_rate\n10,0.5\n20,0.8\n30,0.9"
        column_types = [
            {"name": "beneficiaries_served", "type": "numeric"},
            {"name": "outcome_rate", "type": "numeric"},
        ]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            upload_id = save_upload(
                content,
                "impact.csv",
                size=len(content),
                row_count=3,
                column_types=column_types,
                storage_root=root,
            )
            df = pd.read_csv(Path(get_upload(upload_id, storage_root=root)["file_path"]))

            with patch("eda.pipeline.run._run_profiling") as mock_profile:
                mock_profile.return_value = {
                    "table": {"n": 3, "n_var": 2},
                    "variables": {
                        "beneficiaries_served": {"type": "Numeric", "count": 3, "n_missing": 0, "n_distinct": 3, "min": 10, "max": 30, "mean": 20, "std": 10},
                        "outcome_rate": {"type": "Numeric", "count": 3, "n_missing": 0, "n_distinct": 3, "min": 0.5, "max": 0.9, "mean": 0.73, "std": 0.2},
                    },
                }
                with patch("eda.pipeline.metric_inference.infer_metrics_llm", return_value=[]):
                    result = run_eda(upload_id, storage_root=root)

            self.assertIn("suggested_metrics", result)
            self.assertIsInstance(result["suggested_metrics"], list)
            self.assertGreater(len(result["suggested_metrics"]), 0)
            for m in result["suggested_metrics"]:
                self.assertIn("id", m)
                self.assertIn("label", m)
                self.assertIn("source_columns", m)
                self.assertIn("inferred_by", m)
                self.assertIn(m["inferred_by"], ("heuristic", "llm", "hybrid"))

            stored = get_eda_result(upload_id, storage_root=root)
            self.assertIsNotNone(stored)
            self.assertIn("suggested_metrics", stored)
            self.assertEqual(len(stored["suggested_metrics"]), len(result["suggested_metrics"]))


if __name__ == "__main__":
    unittest.main()
