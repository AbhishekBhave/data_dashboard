"""Tests for EDA chart suggestions: suggest_charts with fixed column_profiles."""

import unittest

from eda.pipeline.chart_suggestions import suggest_charts


class TestChartSuggestions(unittest.TestCase):
    def test_single_categorical_bar(self) -> None:
        profiles = [
            {"name": "region", "type": "categorical", "null_count": 0, "null_pct": 0, "distinct_count": 5},
        ]
        summary = {"row_count": 100, "column_count": 1, "column_names": ["region"]}
        out = suggest_charts(profiles, summary)
        self.assertGreater(len(out), 0)
        bar = next((c for c in out if c["chart_type"] == "bar" and c["columns"] == ["region"]), None)
        self.assertIsNotNone(bar)
        self.assertIn("reason", bar)

    def test_single_numeric_histogram(self) -> None:
        profiles = [
            {"name": "amount", "type": "numeric", "null_count": 0, "null_pct": 0, "distinct_count": 50},
        ]
        summary = {"row_count": 100, "column_count": 1, "column_names": ["amount"]}
        out = suggest_charts(profiles, summary)
        hist = next((c for c in out if c["chart_type"] == "histogram" and "amount" in c["columns"]), None)
        self.assertIsNotNone(hist)

    def test_single_date_line(self) -> None:
        profiles = [
            {"name": "date", "type": "date", "null_count": 0, "null_pct": 0, "distinct_count": 30},
        ]
        summary = {"row_count": 30, "column_count": 1, "column_names": ["date"]}
        out = suggest_charts(profiles, summary)
        line = next((c for c in out if c["chart_type"] == "line" and c["columns"] == ["date"]), None)
        self.assertIsNotNone(line)
        self.assertIn("time series", (line.get("reason") or "").lower())

    def test_two_columns_scatter_and_bar(self) -> None:
        profiles = [
            {"name": "x", "type": "numeric", "null_count": 0, "null_pct": 0, "distinct_count": 20},
            {"name": "y", "type": "numeric", "null_count": 0, "null_pct": 0, "distinct_count": 20},
        ]
        summary = {"row_count": 20, "column_count": 2, "column_names": ["x", "y"]}
        out = suggest_charts(profiles, summary)
        scatter = next((c for c in out if c["chart_type"] == "scatter" and len(c["columns"]) == 2), None)
        self.assertIsNotNone(scatter)
        self.assertEqual(scatter["columns"], ["x", "y"])

    def test_empty_profiles_returns_empty(self) -> None:
        out = suggest_charts([], {"row_count": 0, "column_count": 0, "column_names": []})
        self.assertEqual(out, [])
