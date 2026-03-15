"""Tests for EDA storage: save_eda_result, get_eda_result (round-trip, table creation)."""

import tempfile
import unittest
from pathlib import Path

from eda.storage import save_eda_result, get_eda_result, save_confirmed_metrics, get_confirmed_metrics


class TestEDAStorage(unittest.TestCase):
    def test_save_get_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            result = {
                "dataset_id": "test-ds-1",
                "run_at": "2026-03-14T12:00:00Z",
                "summary_stats": {"row_count": 10, "column_count": 2, "column_names": ["a", "b"]},
                "column_profiles": [
                    {"name": "a", "type": "numeric", "null_count": 0, "null_pct": 0.0, "distinct_count": 5},
                    {"name": "b", "type": "text", "null_count": 1, "null_pct": 10.0, "distinct_count": 3},
                ],
            }
            save_eda_result("test-ds-1", result, storage_root=root)
            got = get_eda_result("test-ds-1", storage_root=root)
            self.assertIsNotNone(got)
            assert got is not None
            self.assertEqual(got["dataset_id"], "test-ds-1")
            self.assertEqual(got["run_at"], result["run_at"])
            self.assertEqual(got["summary_stats"], result["summary_stats"])
            self.assertEqual(len(got["column_profiles"]), 2)
            self.assertEqual(got["column_profiles"][0]["name"], "a")
            self.assertEqual(got["column_profiles"][1]["null_pct"], 10.0)

    def test_get_missing_returns_none(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertIsNone(get_eda_result("nonexistent-dataset", storage_root=root))

    def test_re_run_overwrites(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            save_eda_result(
                "ds-1",
                {"dataset_id": "ds-1", "run_at": "2026-03-14T10:00:00Z", "summary_stats": {}, "column_profiles": []},
                storage_root=root,
            )
            first = get_eda_result("ds-1", storage_root=root)
            self.assertIsNotNone(first)
            self.assertEqual(first["run_at"], "2026-03-14T10:00:00Z")

            save_eda_result(
                "ds-1",
                {"dataset_id": "ds-1", "run_at": "2026-03-14T11:00:00Z", "summary_stats": {"row_count": 1}, "column_profiles": []},
                storage_root=root,
            )
            second = get_eda_result("ds-1", storage_root=root)
            self.assertIsNotNone(second)
            self.assertEqual(second["run_at"], "2026-03-14T11:00:00Z")
            self.assertEqual(second["summary_stats"]["row_count"], 1)


class TestConfirmedMetricsStorage(unittest.TestCase):
    """Tests for 02-06: save_confirmed_metrics, get_confirmed_metrics (round-trip, replace-all)."""

    def test_save_get_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            metrics = [
                {"id": "m1", "label": "Total beneficiaries", "source_columns": ["beneficiaries"], "definition_hint": "Sum", "is_custom": False},
                {"id": "m2", "label": "Custom KPI", "source_columns": None, "definition_hint": None, "is_custom": True},
            ]
            save_confirmed_metrics("dataset-1", metrics, storage_root=root)
            got = get_confirmed_metrics("dataset-1", storage_root=root)
            self.assertEqual(len(got), 2)
            self.assertEqual(got[0]["id"], "m1")
            self.assertEqual(got[0]["label"], "Total beneficiaries")
            self.assertEqual(got[0]["source_columns"], ["beneficiaries"])
            self.assertEqual(got[0]["definition_hint"], "Sum")
            self.assertFalse(got[0]["is_custom"])
            self.assertEqual(got[1]["label"], "Custom KPI")
            self.assertEqual(got[1]["source_columns"], [])
            self.assertIsNone(got[1]["definition_hint"])
            self.assertTrue(got[1]["is_custom"])
            self.assertIn("created_at", got[0])

    def test_replace_all_for_dataset(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            save_confirmed_metrics("ds-a", [{"id": "1", "label": "A", "source_columns": [], "definition_hint": None, "is_custom": False}], storage_root=root)
            self.assertEqual(len(get_confirmed_metrics("ds-a", storage_root=root)), 1)
            save_confirmed_metrics("ds-a", [
                {"id": "2", "label": "B", "source_columns": ["x"], "definition_hint": "hint", "is_custom": False},
                {"id": "3", "label": "C", "source_columns": None, "definition_hint": None, "is_custom": True},
            ], storage_root=root)
            got = get_confirmed_metrics("ds-a", storage_root=root)
            self.assertEqual(len(got), 2)
            self.assertEqual(got[0]["label"], "B")
            self.assertEqual(got[1]["label"], "C")

    def test_get_empty_when_none(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(get_confirmed_metrics("no-dataset", storage_root=root), [])


if __name__ == "__main__":
    unittest.main()
