"""Tests for ingestion storage: save_upload, get_upload, list_uploads."""

import tempfile
import unittest
from pathlib import Path

from ingestion.storage import save_upload, get_upload, list_uploads


class TestStorage(unittest.TestCase):
    def test_save_get_list_uploads(self) -> None:
        content = b"col1,col2\n1,a\n2,b\n"
        column_types = [{"name": "col1", "type": "numeric"}, {"name": "col2", "type": "text"}]

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Save from bytes
            upload_id = save_upload(
                content,
                "test.csv",
                size=len(content),
                row_count=2,
                column_types=column_types,
                storage_root=root,
            )
            self.assertIsNotNone(upload_id)
            self.assertEqual(len(upload_id), 36)  # uuid4 hex length

            # Get by id
            meta = get_upload(upload_id, storage_root=root)
            self.assertIsNotNone(meta)
            assert meta is not None
            self.assertEqual(meta["filename"], "test.csv")
            self.assertEqual(meta["size"], len(content))
            self.assertEqual(meta["row_count"], 2)
            self.assertEqual(meta["column_types"], column_types)
            self.assertIn("created_at", meta)
            self.assertIn("file_path", meta)
            self.assertTrue(Path(meta["file_path"]).is_file())
            self.assertEqual(Path(meta["file_path"]).read_bytes(), content)

            # List returns the upload
            items = list_uploads(storage_root=root)
            self.assertEqual(len(items), 1)
            self.assertEqual(items[0]["id"], upload_id)
            self.assertEqual(items[0]["filename"], "test.csv")
            self.assertEqual(items[0]["row_count"], 2)
            self.assertIn("created_at", items[0])

    def test_get_upload_missing_returns_none(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertIsNone(get_upload("nonexistent-id", storage_root=root))

    def test_list_uploads_empty(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(list_uploads(storage_root=root), [])


if __name__ == "__main__":
    unittest.main()
