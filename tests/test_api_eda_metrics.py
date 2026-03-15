"""Tests for 02-07: GET /datasets/{id}/eda, GET /datasets/{id}/metrics, POST /datasets/{id}/eda/run."""

import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

# Import app after path setup so get_upload etc. are patchable on app.api.main
import sys
_project_root = Path(__file__).resolve().parent.parent
if str(_project_root) not in sys.path:
    sys.path.insert(0, str(_project_root))

from app.api.main import app

client = TestClient(app)


class TestGetDatasetEDA(unittest.TestCase):
    def test_eda_not_run_returns_404(self) -> None:
        with patch("app.api.main.get_upload") as mock_get_upload, patch("app.api.main.get_eda_result") as mock_get_eda:
            mock_get_upload.return_value = {"id": "ds-1", "filename": "a.csv"}
            mock_get_eda.return_value = None
            r = client.get("/datasets/ds-1/eda")
        self.assertEqual(r.status_code, 404)
        self.assertIn("EDA not run", r.json()["detail"])

    def test_dataset_not_found_returns_404(self) -> None:
        with patch("app.api.main.get_upload") as mock_get_upload:
            mock_get_upload.return_value = None
            r = client.get("/datasets/nonexistent/eda")
        self.assertEqual(r.status_code, 404)
        self.assertIn("Dataset not found", r.json()["detail"])

    def test_eda_returns_full_result(self) -> None:
        with patch("app.api.main.get_upload") as mock_get_upload, patch("app.api.main.get_eda_result") as mock_get_eda:
            mock_get_upload.return_value = {"id": "ds-1"}
            mock_get_eda.return_value = {
                "dataset_id": "ds-1",
                "run_at": "2026-03-15T12:00:00Z",
                "summary_stats": {"row_count": 10, "column_count": 2, "column_names": ["a", "b"]},
                "column_profiles": [{"name": "a", "type": "numeric"}, {"name": "b", "type": "text"}],
                "narrative": "A short summary.",
                "suggested_charts": [{"columns": ["a"], "chart_type": "histogram", "reason": "Numeric."}],
                "issues": [],
                "suggested_metrics": [{"id": "m1", "label": "Total a", "source_columns": ["a"], "inferred_by": "heuristic"}],
            }
            r = client.get("/datasets/ds-1/eda")
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertEqual(body["dataset_id"], "ds-1")
        self.assertEqual(body["narrative"], "A short summary.")
        self.assertEqual(body["run_at"], "2026-03-15T12:00:00Z")
        self.assertIn("suggested_charts", body)
        self.assertIn("issues", body)
        self.assertIn("suggested_metrics", body)
        self.assertEqual(len(body["suggested_charts"]), 1)
        self.assertEqual(len(body["suggested_metrics"]), 1)


class TestGetDatasetMetrics(unittest.TestCase):
    def test_dataset_not_found_returns_404(self) -> None:
        with patch("app.api.main.get_upload") as mock_get_upload:
            mock_get_upload.return_value = None
            r = client.get("/datasets/nonexistent/metrics")
        self.assertEqual(r.status_code, 404)

    def test_no_metrics_returns_empty_list(self) -> None:
        with patch("app.api.main.get_upload") as mock_get_upload, patch("app.api.main.get_confirmed_metrics") as mock_get_metrics:
            mock_get_upload.return_value = {"id": "ds-1"}
            mock_get_metrics.return_value = []
            r = client.get("/datasets/ds-1/metrics")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), [])

    def test_returns_confirmed_metrics_list(self) -> None:
        with patch("app.api.main.get_upload") as mock_get_upload, patch("app.api.main.get_confirmed_metrics") as mock_get_metrics:
            mock_get_upload.return_value = {"id": "ds-1"}
            mock_get_metrics.return_value = [
                {"id": "cm1", "label": "Total beneficiaries", "source_columns": ["ben"], "definition_hint": "Sum", "is_custom": False, "created_at": "2026-03-15T10:00:00Z"},
            ]
            r = client.get("/datasets/ds-1/metrics")
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertEqual(len(body), 1)
        self.assertEqual(body[0]["label"], "Total beneficiaries")
        self.assertEqual(body[0]["source_columns"], ["ben"])
        self.assertFalse(body[0]["is_custom"])


class TestPostDatasetEDARun(unittest.TestCase):
    def test_dataset_not_found_returns_404(self) -> None:
        with patch("app.api.main.get_upload") as mock_get_upload:
            mock_get_upload.return_value = None
            r = client.post("/datasets/nonexistent/eda/run")
        self.assertEqual(r.status_code, 404)

    def test_run_eda_returns_result(self) -> None:
        with patch("app.api.main.get_upload") as mock_get_upload, patch("app.api.main.run_eda") as mock_run_eda:
            mock_get_upload.return_value = {"id": "ds-1"}
            mock_run_eda.return_value = {"dataset_id": "ds-1", "run_at": "2026-03-15T12:00:00Z", "narrative": "Done."}
            r = client.post("/datasets/ds-1/eda/run")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["dataset_id"], "ds-1")
        self.assertEqual(r.json()["narrative"], "Done.")


if __name__ == "__main__":
    unittest.main()
