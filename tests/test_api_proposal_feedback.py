"""Tests for 03-05: GET/POST /datasets/{id}/proposal, GET/POST /datasets/{id}/feedback."""

import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

_project_root = Path(__file__).resolve().parent.parent
import sys
if str(_project_root) not in sys.path:
    sys.path.insert(0, str(_project_root))

from app.api.main import app

client = TestClient(app)


def _proposal_spec() -> dict:
    return {
        "dataset_id": "ds-1",
        "generated_at": "2026-03-15T12:00:00Z",
        "layout": [
            {"section_title": "Key metrics", "widgets": [{"type": "single_metric", "title": "Total", "metric_id": "m1", "position": 0}]},
            {"section_title": "Charts", "widgets": [{"type": "bar", "title": "By category", "source_columns": ["cat", "n"], "chart_suggestion_ref": "Categorical.", "position": 0}]},
        ],
    }


def _feedback_response() -> dict:
    return {
        "approved": False,
        "edits": [{"type": "add_filter", "target_id": "program", "detail": "Filter by program"}],
        "free_text": "Emphasize beneficiaries.",
        "submitted_at": "2026-03-15T13:00:00Z",
    }


class TestGetDatasetProposal(unittest.TestCase):
    def test_dataset_not_found_returns_404(self) -> None:
        with patch("app.api.main.get_upload") as mock_upload:
            mock_upload.return_value = None
            r = client.get("/datasets/nonexistent/proposal")
        self.assertEqual(r.status_code, 404)
        self.assertIn("Dataset not found", r.json()["detail"])

    def test_proposal_not_generated_returns_404(self) -> None:
        with patch("app.api.main.get_upload") as mock_upload, patch("app.api.main.get_proposal") as mock_proposal:
            mock_upload.return_value = {"id": "ds-1"}
            mock_proposal.return_value = None
            r = client.get("/datasets/ds-1/proposal")
        self.assertEqual(r.status_code, 404)
        self.assertIn("Proposal not generated", r.json()["detail"])

    def test_returns_proposal_spec(self) -> None:
        spec = _proposal_spec()
        with patch("app.api.main.get_upload") as mock_upload, patch("app.api.main.get_proposal") as mock_proposal:
            mock_upload.return_value = {"id": "ds-1"}
            mock_proposal.return_value = spec
            r = client.get("/datasets/ds-1/proposal")
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertEqual(body["dataset_id"], "ds-1")
        self.assertEqual(body["generated_at"], spec["generated_at"])
        self.assertEqual(len(body["layout"]), 2)
        self.assertEqual(body["layout"][0]["section_title"], "Key metrics")
        self.assertEqual(len(body["layout"][0]["widgets"]), 1)
        self.assertEqual(body["layout"][1]["widgets"][0]["type"], "bar")


class TestPostDatasetProposal(unittest.TestCase):
    def test_dataset_not_found_returns_404(self) -> None:
        with patch("app.api.main.get_upload") as mock_upload:
            mock_upload.return_value = None
            r = client.post("/datasets/nonexistent/proposal")
        self.assertEqual(r.status_code, 404)

    def test_proposal_not_ready_returns_422(self) -> None:
        from proposal import ProposalNotReadyError
        with patch("app.api.main.get_upload") as mock_upload, patch("app.api.main.generate_proposal") as mock_gen:
            mock_upload.return_value = {"id": "ds-1"}
            mock_gen.side_effect = ProposalNotReadyError("No confirmed metrics.")
            r = client.post("/datasets/ds-1/proposal")
        self.assertEqual(r.status_code, 422)
        self.assertIn("No confirmed metrics", r.json()["detail"])

    def test_generates_and_returns_spec(self) -> None:
        spec = _proposal_spec()
        with patch("app.api.main.get_upload") as mock_upload, patch("app.api.main.generate_proposal") as mock_gen, patch("app.api.main.save_proposal") as mock_save:
            mock_upload.return_value = {"id": "ds-1"}
            mock_gen.return_value = spec
            r = client.post("/datasets/ds-1/proposal")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["dataset_id"], "ds-1")
        mock_save.assert_called_once_with("ds-1", spec)


class TestGetDatasetFeedback(unittest.TestCase):
    def test_dataset_not_found_returns_404(self) -> None:
        with patch("app.api.main.get_upload") as mock_upload:
            mock_upload.return_value = None
            r = client.get("/datasets/nonexistent/feedback")
        self.assertEqual(r.status_code, 404)

    def test_feedback_not_submitted_returns_404(self) -> None:
        with patch("app.api.main.get_upload") as mock_upload, patch("app.api.main.get_feedback") as mock_fb:
            mock_upload.return_value = {"id": "ds-1"}
            mock_fb.return_value = None
            r = client.get("/datasets/ds-1/feedback")
        self.assertEqual(r.status_code, 404)
        self.assertIn("Feedback not submitted", r.json()["detail"])

    def test_returns_feedback(self) -> None:
        fb = _feedback_response()
        with patch("app.api.main.get_upload") as mock_upload, patch("app.api.main.get_feedback") as mock_fb:
            mock_upload.return_value = {"id": "ds-1"}
            mock_fb.return_value = fb
            r = client.get("/datasets/ds-1/feedback")
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertFalse(body["approved"])
        self.assertEqual(len(body["edits"]), 1)
        self.assertEqual(body["edits"][0]["type"], "add_filter")
        self.assertEqual(body["edits"][0]["target_id"], "program")
        self.assertEqual(body["free_text"], "Emphasize beneficiaries.")
        self.assertIn("submitted_at", body)


class TestPostDatasetFeedback(unittest.TestCase):
    def test_dataset_not_found_returns_404(self) -> None:
        with patch("app.api.main.get_upload") as mock_upload:
            mock_upload.return_value = None
            r = client.post("/datasets/nonexistent/feedback", json={"approved": True, "edits": [], "free_text": ""})
        self.assertEqual(r.status_code, 404)

    def test_invalid_edit_type_returns_422(self) -> None:
        with patch("app.api.main.get_upload") as mock_upload:
            mock_upload.return_value = {"id": "ds-1"}
            r = client.post(
                "/datasets/ds-1/feedback",
                json={"approved": False, "edits": [{"type": "invalid_type", "target_id": None, "detail": None}], "free_text": ""},
            )
        self.assertEqual(r.status_code, 422)
        self.assertIn("Invalid edit type", r.json()["detail"])

    def test_saves_and_returns_feedback(self) -> None:
        fb = _feedback_response()
        with patch("app.api.main.get_upload") as mock_upload, patch("app.api.main.save_feedback") as mock_save, patch("app.api.main.get_feedback") as mock_get:
            mock_upload.return_value = {"id": "ds-1"}
            mock_get.return_value = fb
            r = client.post(
                "/datasets/ds-1/feedback",
                json={
                    "approved": False,
                    "edits": [{"type": "add_filter", "target_id": "program", "detail": "Filter by program"}],
                    "free_text": "Emphasize beneficiaries.",
                },
            )
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertFalse(body["approved"])
        self.assertEqual(body["edits"][0]["type"], "add_filter")
        mock_save.assert_called_once()
        call_args = mock_save.call_args[0]
        self.assertEqual(call_args[0], "ds-1")
        self.assertEqual(call_args[1]["approved"], False)
        self.assertEqual(len(call_args[1]["edits"]), 1)
        self.assertEqual(call_args[1]["free_text"], "Emphasize beneficiaries.")


if __name__ == "__main__":
    unittest.main()
