"""Tests for CSV and Excel parsers: column types and validation errors."""

import io
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from ingestion.parsers import parse_csv, parse_excel, detect_column_types


# Strict limits for tests
TEST_LIMITS = {"max_file_size_mb": 1, "max_rows": 10}


class TestDetectColumnTypes(unittest.TestCase):
    def test_numeric_and_text(self) -> None:
        df = pd.DataFrame({"a": [1, 2, 3], "b": ["x", "y", "z"]})
        types = detect_column_types(df)
        self.assertEqual([t["type"] for t in types], ["numeric", "text"])

    def test_categorical_low_cardinality(self) -> None:
        # 3 unique in 10 rows = 0.3, above 0.2; 2 unique in 10 = 0.2 -> categorical
        df = pd.DataFrame({"cat": ["A", "B"] * 5})  # 2 unique, 10 rows
        types = detect_column_types(df)
        self.assertEqual(types[0]["type"], "categorical")

    def test_date_column(self) -> None:
        df = pd.DataFrame({"d": ["2024-01-01", "2024-01-02", "2024-01-03"]})
        types = detect_column_types(df)
        self.assertEqual(types[0]["type"], "date")


class TestParseCsv(unittest.TestCase):
    def test_parse_csv_from_bytes_returns_result(self) -> None:
        csv = b"col1,col2\n1,hello\n2,world\n"
        limits = {"max_file_size_mb": 10, "max_rows": 1000}
        out = parse_csv(csv, limits=limits)
        self.assertIsInstance(out, dict)
        assert isinstance(out, dict)
        self.assertIn("df", out)
        self.assertIn("column_types", out)
        self.assertIn("row_count", out)
        self.assertEqual(out["row_count"], 2)
        self.assertEqual(len(out["column_types"]), 2)
        self.assertEqual(out["column_types"][0]["name"], "col1")
        self.assertEqual(out["column_types"][0]["type"], "numeric")

    def test_parse_csv_over_row_limit_returns_error(self) -> None:
        rows = ["a,b"] + ["1,2"] * 11  # 11 data rows
        csv = "\n".join(rows).encode("utf-8")
        out = parse_csv(csv, limits=TEST_LIMITS)
        self.assertIsInstance(out, str)
        self.assertIn("10", out)  # limit is 10
        self.assertIn("reduce", out)

    def test_parse_csv_over_size_limit_returns_error(self) -> None:
        # > 1 MB
        big = b"x,y\n" + b"1,2\n" * (300 * 1024)  # ~1.2 MB
        out = parse_csv(big, limits=TEST_LIMITS)
        self.assertIsInstance(out, str)
        self.assertIn("1 MB", out)

    def test_parse_csv_invalid_returns_parse_error(self) -> None:
        # Non-existent path produces clear parse error message
        out = parse_csv(Path("/nonexistent/file.csv"), limits=TEST_LIMITS)
        self.assertIsInstance(out, str)
        self.assertIn("CSV", out)

    def test_parse_csv_from_path(self) -> None:
        with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as f:
            f.write(b"x,y\n1,2\n3,4\n")
            path = f.name
        try:
            out = parse_csv(path, limits=TEST_LIMITS)
            self.assertIsInstance(out, dict)
            assert isinstance(out, dict)
            self.assertEqual(out["row_count"], 2)
        finally:
            Path(path).unlink(missing_ok=True)


class TestParseExcel(unittest.TestCase):
    def test_parse_excel_returns_result(self) -> None:
        df = pd.DataFrame({"A": [1, 2], "B": ["x", "y"]})
        buf = io.BytesIO()
        df.to_excel(buf, index=False, engine="openpyxl")
        buf.seek(0)
        raw = buf.getvalue()

        limits = {"max_file_size_mb": 10, "max_rows": 1000}
        out = parse_excel(raw, limits=limits)
        self.assertIsInstance(out, dict)
        assert isinstance(out, dict)
        self.assertEqual(out["row_count"], 2)
        self.assertEqual(len(out["column_types"]), 2)

    def test_parse_excel_over_row_limit_returns_error(self) -> None:
        df = pd.DataFrame({"x": range(11)})
        buf = io.BytesIO()
        df.to_excel(buf, index=False, engine="openpyxl")
        raw = buf.getvalue()
        out = parse_excel(raw, limits=TEST_LIMITS)
        self.assertIsInstance(out, str)
        self.assertIn("10", out)
        self.assertIn("reduce", out)

    def test_parse_excel_invalid_returns_parse_error(self) -> None:
        out = parse_excel(b"not an excel file", limits=TEST_LIMITS)
        self.assertIsInstance(out, str)
        self.assertIn("Excel", out)


if __name__ == "__main__":
    unittest.main()
