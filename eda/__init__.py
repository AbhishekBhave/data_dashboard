"""
EDA package: run profiling on a stored dataset and persist structured result (02-01).
Public API: run_eda(dataset_id), get_eda_result(dataset_id).
02-01 does not include narrative, suggested_charts, issues, or suggested_metrics.
"""

from eda.pipeline.run import run_eda
from eda.storage import get_eda_result

__all__ = ["run_eda", "get_eda_result"]
