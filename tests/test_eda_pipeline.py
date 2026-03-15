"""Tests for EDA pipeline: run_eda with fixture upload, edge cases (missing id, re-run overwrites)."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock

import pandas as pd

from ingestion.storage import save_upload, get_upload
from eda import run_eda, get_eda_result
from eda.pipeline.run import DatasetNotFoundError, EDARunError


def _make_profile_json(df: pd.DataFrame) -> str:
    """Minimal ydata-profiling-like JSON for testing (table + variables)."""
    n = len(df)
    n_var = len(df.columns)
    variables = {}
    for col in df.columns:
        s = df[col]
        nc = s.notna().sum()
        nm = s.isna().sum()
        variables[str(col)] = {
            "type": "Numeric" if pd.api.types.is_numeric_dtype(s) else "Text",
            "count": int(nc),
            "n_missing": int(nm),
            "n_distinct": int(s.nunique()),
        }
        if pd.api.types.is_numeric_dtype(s):
            variables[str(col)]["min"] = float(s.min()) if nc else None
            variables[str(col)]["max"] = float(s.max()) if nc else None
            variables[str(col)]["mean"] = float(s.mean()) if nc else None
            variables[str(col)]["std"] = float(s.std()) if nc else None
    return json.dumps({"table": {"n": n, "n_var": n_var}, "variables": variables})


class TestEDAPipeline(unittest.TestCase):
    def test_run_eda_returns_and_persists_result(self) -> None:
        content = b"x,y\n1,2\n3,4\n5,6"
        column_types = [{"name": "x", "type": "numeric"}, {"name": "y", "type": "numeric"}]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            upload_id = save_upload(
                content,
                "fixture.csv",
                size=len(content),
                row_count=3,
                column_types=column_types,
                storage_root=root,
            )
            df = pd.read_csv(Path(get_upload(upload_id, storage_root=root)["file_path"]))

            with patch("eda.pipeline.run._run_profiling") as mock_profile:
                mock_profile.return_value = json.loads(_make_profile_json(df))
                result = run_eda(upload_id, storage_root=root)

            self.assertIn("dataset_id", result)
            self.assertEqual(result["dataset_id"], upload_id)
            self.assertIn("run_at", result)
            self.assertIn("summary_stats", result)
            self.assertIn("column_profiles", result)
            self.assertEqual(result["summary_stats"]["row_count"], 3)
            self.assertEqual(result["summary_stats"]["column_count"], 2)
            self.assertEqual(len(result["column_profiles"]), 2)
            # 02-02
            self.assertIn("narrative", result)
            self.assertIsInstance(result["narrative"], str)
            self.assertIn("suggested_charts", result)
            self.assertIsInstance(result["suggested_charts"], list)
            self.assertIn("issues", result)
            self.assertIsInstance(result["issues"], list)
            self.assertIn("suggested_metrics", result)
            self.assertIsInstance(result["suggested_metrics"], list)

            stored = get_eda_result(upload_id, storage_root=root)
            self.assertIsNotNone(stored)
            self.assertEqual(stored["dataset_id"], upload_id)
            self.assertEqual(stored["summary_stats"]["row_count"], 3)
            self.assertIn("narrative", stored)
            self.assertIn("suggested_charts", stored)
            self.assertIn("issues", stored)
            self.assertIn("suggested_metrics", stored)

    def test_run_eda_nonexistent_id_raises(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaises(DatasetNotFoundError) as ctx:
                run_eda("nonexistent-uuid-12345", storage_root=root)
            self.assertIn("nonexistent-uuid-12345", str(ctx.exception))
        # No row in eda_results
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertIsNone(get_eda_result("nonexistent-uuid-12345", storage_root=root))

    def test_run_eda_twice_overwrites(self) -> None:
        content = b"a\n1\n2"
        column_types = [{"name": "a", "type": "numeric"}]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            upload_id = save_upload(
                content, "small.csv", size=len(content), row_count=2, column_types=column_types, storage_root=root
            )
            df = pd.read_csv(Path(get_upload(upload_id, storage_root=root)["file_path"]))
            profile_dict = json.loads(_make_profile_json(df))

            with patch("eda.pipeline.run._run_profiling", return_value=profile_dict):
                result1 = run_eda(upload_id, storage_root=root)
                result2 = run_eda(upload_id, storage_root=root)

            self.assertEqual(result1["dataset_id"], result2["dataset_id"])
            # Second run overwrites; we only have one stored result
            stored = get_eda_result(upload_id, storage_root=root)
            self.assertIsNotNone(stored)
            self.assertEqual(stored["dataset_id"], upload_id)
            # run_at from second run (or same if within same second)
            self.assertIn("run_at", stored)


if __name__ == "__main__":
    unittest.main()
