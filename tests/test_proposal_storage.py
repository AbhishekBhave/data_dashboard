"""Tests for 03-02: proposal persistence (save_proposal, get_proposal)."""

import tempfile
import unittest
from pathlib import Path

from eda.storage import save_confirmed_metrics, save_eda_result
from proposal import generate_proposal, get_proposal, save_proposal


def _minimal_eda_result(dataset_id: str) -> dict:
    return {
        "dataset_id": dataset_id,
        "run_at": "2026-03-14T12:00:00Z",
        "summary_stats": {"row_count": 10, "column_count": 2, "column_names": ["a", "b"]},
        "column_profiles": [
            {"name": "a", "type": "categorical", "null_count": 0, "null_pct": 0.0, "distinct_count": 5},
            {"name": "b", "type": "numeric", "null_count": 0, "null_pct": 0.0, "distinct_count": 10},
        ],
        "narrative": "Summary.",
        "suggested_charts": [{"columns": ["a"], "chart_type": "bar", "reason": "Categorical."}],
        "issues": [],
        "suggested_metrics": [],
    }


class TestProposalStorage(unittest.TestCase):
    def test_save_get_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            spec = {
                "dataset_id": "ds-1",
                "generated_at": "2026-03-14T12:00:00Z",
                "layout": [
                    {"section_title": "Key metrics", "widgets": [{"type": "single_metric", "title": "KPI", "metric_id": "m1", "position": 0}]},
                ],
            }
            save_proposal("ds-1", spec, storage_root=root)
            got = get_proposal("ds-1", storage_root=root)
            self.assertIsNotNone(got)
            assert got is not None
            self.assertEqual(got["dataset_id"], "ds-1")
            self.assertEqual(got["generated_at"], spec["generated_at"])
            self.assertEqual(len(got["layout"]), 1)
            self.assertEqual(got["layout"][0]["widgets"][0]["title"], "KPI")

    def test_get_missing_returns_none(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertIsNone(get_proposal("nonexistent-dataset", storage_root=root))

    def test_overwrite_replaces_proposal(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            save_proposal(
                "ds-1",
                {"dataset_id": "ds-1", "generated_at": "2026-03-14T10:00:00Z", "layout": [{"section_title": "A", "widgets": []}]},
                storage_root=root,
            )
            first = get_proposal("ds-1", storage_root=root)
            self.assertIsNotNone(first)
            self.assertEqual(first["layout"][0]["section_title"], "A")

            save_proposal(
                "ds-1",
                {"dataset_id": "ds-1", "generated_at": "2026-03-14T11:00:00Z", "layout": [{"section_title": "B", "widgets": []}]},
                storage_root=root,
            )
            second = get_proposal("ds-1", storage_root=root)
            self.assertIsNotNone(second)
            self.assertEqual(second["generated_at"], "2026-03-14T11:00:00Z")
            self.assertEqual(second["layout"][0]["section_title"], "B")

    def test_generate_save_get_returns_same_spec(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dataset_id = "ds-persist-1"
            save_eda_result(dataset_id, _minimal_eda_result(dataset_id), storage_root=root)
            save_confirmed_metrics(
                dataset_id,
                [{"id": "m1", "label": "Total", "source_columns": ["b"], "definition_hint": None, "is_custom": False}],
                storage_root=root,
            )
            spec = generate_proposal(dataset_id, storage_root=root)
            save_proposal(dataset_id, spec, storage_root=root)
            retrieved = get_proposal(dataset_id, storage_root=root)
            self.assertIsNotNone(retrieved)
            assert retrieved is not None
            self.assertEqual(retrieved["dataset_id"], spec["dataset_id"])
            self.assertEqual(retrieved["generated_at"], spec["generated_at"])
            self.assertEqual(len(retrieved["layout"]), len(spec["layout"]))
            self.assertEqual(retrieved["layout"][0]["section_title"], "Key metrics")
            self.assertEqual(retrieved["layout"][0]["widgets"][0]["metric_id"], "m1")
