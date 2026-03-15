"""Tests for 02-04: EDA triggered on upload; upload success not blocked by EDA failure."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from ingestion.upload import run_upload_pipeline
from ingestion.storage import get_upload
from eda import get_eda_result


def _make_profile_json(df: pd.DataFrame) -> str:
    """Minimal ydata-profiling-like JSON for testing."""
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


class TestUploadTriggersEDA(unittest.TestCase):
    """Integration: upload pipeline triggers EDA; EDA result exists for upload_id."""

    def test_upload_pipeline_triggers_eda_result_stored(self) -> None:
        content = b"a,b\n1,2\n3,4"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch("eda.pipeline.run._run_profiling") as mock_profile:
                df = pd.read_csv(pd.io.common.BytesIO(content))
                mock_profile.return_value = json.loads(_make_profile_json(df))
                result = run_upload_pipeline(content, "data.csv", storage_root=root)

            self.assertIsInstance(result, dict)
            self.assertNotIsInstance(result, str)
            self.assertIn("upload_id", result)
            upload_id = result["upload_id"]
            self.assertEqual(result["filename"], "data.csv")
            self.assertEqual(result["row_count"], 2)

            # Upload is stored
            meta = get_upload(upload_id, storage_root=root)
            self.assertIsNotNone(meta)
            self.assertEqual(meta["filename"], "data.csv")

            # EDA was triggered and result is stored
            eda_result = get_eda_result(upload_id, storage_root=root)
            self.assertIsNotNone(eda_result)
            self.assertEqual(eda_result["dataset_id"], upload_id)
            self.assertIn("run_at", eda_result)
            self.assertIn("summary_stats", eda_result)
            self.assertIn("column_profiles", eda_result)
            self.assertIn("narrative", eda_result)
            self.assertIn("suggested_charts", eda_result)
            self.assertIn("issues", eda_result)
            self.assertIn("suggested_metrics", eda_result)

    def test_eda_failure_does_not_block_upload_success(self) -> None:
        content = b"x,y\n1,2"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch("eda.run_eda", side_effect=RuntimeError("simulated EDA failure")):
                result = run_upload_pipeline(content, "small.csv", storage_root=root)

            # Upload still succeeds
            self.assertIsInstance(result, dict)
            self.assertIn("upload_id", result)
            upload_id = result["upload_id"]
            self.assertEqual(result["filename"], "small.csv")

            # Upload is stored
            meta = get_upload(upload_id, storage_root=root)
            self.assertIsNotNone(meta)

            # EDA result may be missing (EDA failed)
            eda_result = get_eda_result(upload_id, storage_root=root)
            self.assertIsNone(eda_result)
