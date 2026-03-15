"""Tests for ingestion validation: file size, row count, parse error messages."""

import unittest

from ingestion.validation import (
    validate_file_size,
    validate_row_count,
    format_parse_error,
)


class TestValidateFileSize(unittest.TestCase):
    def test_over_limit_returns_error(self) -> None:
        limits = {"max_file_size_mb": 1, "max_rows": 1000}
        one_mb = 1024 * 1024
        err = validate_file_size(one_mb + 1, limits=limits)
        self.assertIsNotNone(err)
        self.assertIn("1 MB", err)
        self.assertIn("smaller", err)

    def test_at_limit_returns_none(self) -> None:
        limits = {"max_file_size_mb": 2, "max_rows": 1000}
        exactly_two_mb = 2 * 1024 * 1024
        self.assertIsNone(validate_file_size(exactly_two_mb, limits=limits))

    def test_under_limit_returns_none(self) -> None:
        limits = {"max_file_size_mb": 10, "max_rows": 1000}
        self.assertIsNone(validate_file_size(100, limits=limits))


class TestValidateRowCount(unittest.TestCase):
    def test_over_limit_returns_error(self) -> None:
        limits = {"max_file_size_mb": 50, "max_rows": 100}
        err = validate_row_count(101, limits=limits)
        self.assertIsNotNone(err)
        self.assertIn("100", err)
        self.assertIn("reduce", err)

    def test_at_limit_returns_none(self) -> None:
        limits = {"max_file_size_mb": 50, "max_rows": 500}
        self.assertIsNone(validate_row_count(500, limits=limits))

    def test_under_limit_returns_none(self) -> None:
        limits = {"max_file_size_mb": 50, "max_rows": 1000}
        self.assertIsNone(validate_row_count(0, limits=limits))


class TestFormatParseError(unittest.TestCase):
    def test_csv_message(self) -> None:
        msg = format_parse_error("csv", "invalid encoding")
        self.assertIn("could not be parsed as CSV", msg)
        self.assertIn("invalid encoding", msg)

    def test_excel_message(self) -> None:
        msg = format_parse_error("excel", "first sheet is empty")
        self.assertIn("could not be parsed as Excel", msg)
        self.assertIn("first sheet is empty", msg)

    def test_xlsx_message(self) -> None:
        msg = format_parse_error("xlsx", "not a valid xlsx file")
        self.assertIn("Excel", msg)
        self.assertIn("not a valid xlsx file", msg)


if __name__ == "__main__":
    unittest.main()
