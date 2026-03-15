"""Tests for EDA issues: detect_issues with all-null column and constant column."""

import unittest

import pandas as pd

from eda.pipeline.issues import detect_issues


class TestIssues(unittest.TestCase):
    def test_all_null_column_error(self) -> None:
        df = pd.DataFrame({"a": [1, 2, 3], "b": [None, None, None]})
        profiles = [
            {"name": "a", "type": "numeric", "null_count": 0, "null_pct": 0, "distinct_count": 3},
            {"name": "b", "type": "text", "null_count": 3, "null_pct": 100, "distinct_count": 0},
        ]
        out = detect_issues(df, profiles)
        all_null = next((i for i in out if "entirely null" in (i.get("message") or "") and i.get("column") == "b"), None)
        self.assertIsNotNone(all_null)
        self.assertEqual(all_null["severity"], "error")

    def test_zero_variance_numeric_warning(self) -> None:
        df = pd.DataFrame({"constant": [5, 5, 5]})
        profiles = [
            {"name": "constant", "type": "numeric", "null_count": 0, "null_pct": 0, "distinct_count": 1, "min": 5, "max": 5},
        ]
        out = detect_issues(df, profiles)
        zv = next((i for i in out if "zero variance" in (i.get("message") or "").lower() and i.get("column") == "constant"), None)
        self.assertIsNotNone(zv)
        self.assertEqual(zv["severity"], "warning")

    def test_zero_variance_categorical_warning(self) -> None:
        df = pd.DataFrame({"same": ["x", "x", "x"]})
        profiles = [
            {"name": "same", "type": "categorical", "null_count": 0, "null_pct": 0, "distinct_count": 1},
        ]
        out = detect_issues(df, profiles)
        zv = next((i for i in out if "one distinct" in (i.get("message") or "").lower()), None)
        self.assertIsNotNone(zv)
        self.assertEqual(zv["severity"], "warning")

    def test_high_null_rate_warning(self) -> None:
        df = pd.DataFrame({"half_null": [1, None, None, None]})  # 75% null
        profiles = [
            {"name": "half_null", "type": "numeric", "null_count": 3, "null_pct": 75, "distinct_count": 1},
        ]
        out = detect_issues(df, profiles)
        high = next((i for i in out if "High null" in (i.get("message") or "") and i.get("column") == "half_null"), None)
        self.assertIsNotNone(high)
        self.assertEqual(high["severity"], "warning")
