"""Tests for 03-01: proposal spec contract and generate_proposal."""

import tempfile
import unittest
from pathlib import Path

from eda.storage import save_confirmed_metrics, save_eda_result
from proposal import ProposalNotReadyError, generate_proposal
from proposal.contracts import proposal_spec_shape


def _minimal_eda_result(dataset_id: str) -> dict:
    return {
        "dataset_id": dataset_id,
        "run_at": "2026-03-14T12:00:00Z",
        "summary_stats": {"row_count": 10, "column_count": 2, "column_names": ["category", "count"]},
        "column_profiles": [
            {"name": "category", "type": "categorical", "null_count": 0, "null_pct": 0.0, "distinct_count": 5},
            {"name": "count", "type": "numeric", "null_count": 0, "null_pct": 0.0, "distinct_count": 10},
        ],
        "narrative": "Short summary.",
        "suggested_charts": [
            {"columns": ["category"], "chart_type": "bar", "reason": "Categorical column; use bar chart."},
            {"columns": ["category", "count"], "chart_type": "bar", "reason": "Categorical and numeric; grouped bar."},
        ],
        "issues": [],
        "suggested_metrics": [],
    }


class TestProposalSpecShape(unittest.TestCase):
    def test_contract_example_has_required_keys(self) -> None:
        spec = proposal_spec_shape()
        self.assertIn("dataset_id", spec)
        self.assertIn("generated_at", spec)
        self.assertIn("layout", spec)
        self.assertIsInstance(spec["layout"], list)
        self.assertGreater(len(spec["layout"]), 0)
        section = spec["layout"][0]
        self.assertIn("section_title", section)
        self.assertIn("widgets", section)
        self.assertIsInstance(section["widgets"], list)

    def test_widget_has_type_and_title(self) -> None:
        spec = proposal_spec_shape()
        widget = spec["layout"][0]["widgets"][0]
        self.assertIn("type", widget)
        self.assertIn("title", widget)


class TestGenerateProposal(unittest.TestCase):
    def test_returns_valid_spec_with_metrics_and_charts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dataset_id = "ds-proposal-1"
            save_eda_result(dataset_id, _minimal_eda_result(dataset_id), storage_root=root)
            save_confirmed_metrics(
                dataset_id,
                [
                    {"id": "m1", "label": "Total count", "source_columns": ["count"], "definition_hint": "Sum", "is_custom": False},
                ],
                storage_root=root,
            )
            spec = generate_proposal(dataset_id, storage_root=root)
            self.assertEqual(spec["dataset_id"], dataset_id)
            self.assertIn("generated_at", spec)
            self.assertIsInstance(spec["layout"], list)
            self.assertEqual(len(spec["layout"]), 2)  # Key metrics, Charts
            key_metrics = next(s for s in spec["layout"] if s["section_title"] == "Key metrics")
            charts = next(s for s in spec["layout"] if s["section_title"] == "Charts")
            self.assertEqual(len(key_metrics["widgets"]), 1)
            self.assertEqual(key_metrics["widgets"][0]["type"], "single_metric")
            self.assertEqual(key_metrics["widgets"][0]["title"], "Total count")
            self.assertEqual(key_metrics["widgets"][0]["metric_id"], "m1")
            self.assertEqual(len(charts["widgets"]), 2)
            self.assertEqual(charts["widgets"][0]["type"], "bar")
            self.assertIn("source_columns", charts["widgets"][0])
            self.assertIn("chart_suggestion_ref", charts["widgets"][0])

    def test_raises_when_eda_missing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            save_confirmed_metrics(
                "ds-no-eda",
                [{"id": "m1", "label": "X", "source_columns": [], "definition_hint": None, "is_custom": False}],
                storage_root=root,
            )
            with self.assertRaises(ProposalNotReadyError) as ctx:
                generate_proposal("ds-no-eda", storage_root=root)
            self.assertIn("EDA has not been run", str(ctx.exception))

    def test_raises_when_no_confirmed_metrics(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dataset_id = "ds-no-metrics"
            save_eda_result(dataset_id, _minimal_eda_result(dataset_id), storage_root=root)
            with self.assertRaises(ProposalNotReadyError) as ctx:
                generate_proposal(dataset_id, storage_root=root)
            self.assertIn("No confirmed metrics", str(ctx.exception))

    def test_no_suggested_charts_still_returns_metrics_section(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dataset_id = "ds-charts-empty"
            eda = _minimal_eda_result(dataset_id)
            eda["suggested_charts"] = []
            save_eda_result(dataset_id, eda, storage_root=root)
            save_confirmed_metrics(
                dataset_id,
                [{"id": "m1", "label": "KPI", "source_columns": None, "definition_hint": None, "is_custom": True}],
                storage_root=root,
            )
            spec = generate_proposal(dataset_id, storage_root=root)
            self.assertEqual(len(spec["layout"]), 1)
            self.assertEqual(spec["layout"][0]["section_title"], "Key metrics")
            self.assertEqual(spec["layout"][0]["widgets"][0]["title"], "KPI")
