"""Persist EDA results and confirmed metrics in SQLite (same DB as uploads: uploads_meta.db). One result per dataset; re-run overwrites."""

import json
import sqlite3
import uuid
from pathlib import Path
from typing import Any

_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
_DEFAULT_DB_PATH = _PROJECT_ROOT / "uploads_meta.db"


def _db_path(storage_root: Path | None) -> Path:
    root = storage_root or _PROJECT_ROOT
    return root / "uploads_meta.db"


def _get_connection(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def _init_eda_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS eda_results (
            dataset_id TEXT PRIMARY KEY,
            run_at TEXT NOT NULL,
            result_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    conn.commit()


def _init_confirmed_metrics_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS confirmed_metrics (
            id TEXT PRIMARY KEY,
            dataset_id TEXT NOT NULL,
            label TEXT NOT NULL,
            source_columns TEXT,
            definition_hint TEXT,
            is_custom INTEGER NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    conn.commit()


def _utc_now_iso() -> str:
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def save_eda_result(
    dataset_id: str,
    result_dict: dict[str, Any],
    storage_root: Path | None = None,
) -> None:
    """
    Save EDA result for a dataset. One result per dataset; re-run overwrites.
    result_dict must be JSON-serializable (str, int, float, list, dict, bool, None).
    """
    db_path = _db_path(storage_root)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    run_at = result_dict.get("run_at") or _utc_now_iso()
    result_dict = {**result_dict, "run_at": run_at}
    json_str = json.dumps(result_dict, default=str)
    created_at = _utc_now_iso()

    conn = _get_connection(db_path)
    try:
        _init_eda_table(conn)
        conn.execute(
            """
            INSERT OR REPLACE INTO eda_results (dataset_id, run_at, result_json, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (dataset_id, run_at, json_str, created_at),
        )
        conn.commit()
    finally:
        conn.close()


def get_eda_result(
    dataset_id: str,
    storage_root: Path | None = None,
) -> dict[str, Any] | None:
    """Return the stored EDA result for the dataset, or None if not found."""
    db_path = _db_path(storage_root)
    if not db_path.is_file():
        return None
    conn = _get_connection(db_path)
    try:
        _init_eda_table(conn)
        row = conn.execute(
            "SELECT result_json FROM eda_results WHERE dataset_id = ?",
            (dataset_id,),
        ).fetchone()
    finally:
        conn.close()

    if row is None:
        return None
    return json.loads(row["result_json"])


def save_confirmed_metrics(
    dataset_id: str,
    metrics: list[dict[str, Any]],
    storage_root: Path | None = None,
) -> None:
    """
    Replace all confirmed metrics for the dataset with the given list.
    Each metric dict: id (str), label (str), source_columns (list[str] or None), definition_hint (str or None), is_custom (bool).
    """
    db_path = _db_path(storage_root)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = _get_connection(db_path)
    try:
        _init_eda_table(conn)
        _init_confirmed_metrics_table(conn)
        conn.execute("DELETE FROM confirmed_metrics WHERE dataset_id = ?", (dataset_id,))
        now = _utc_now_iso()
        for m in metrics:
            mid = m.get("id") or str(uuid.uuid4())
            label = m.get("label") or ""
            source_columns = m.get("source_columns")
            sc_json = json.dumps(source_columns) if source_columns is not None else None
            definition_hint = m.get("definition_hint")
            is_custom = 1 if m.get("is_custom") else 0
            conn.execute(
                """
                INSERT INTO confirmed_metrics (id, dataset_id, label, source_columns, definition_hint, is_custom, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (mid, dataset_id, label, sc_json, definition_hint, is_custom, now),
            )
        conn.commit()
    finally:
        conn.close()


def get_confirmed_metrics(
    dataset_id: str,
    storage_root: Path | None = None,
) -> list[dict[str, Any]]:
    """
    Return list of confirmed metrics for the dataset. Each dict: id, label, source_columns (list), definition_hint (str|None), is_custom (bool), created_at.
    """
    db_path = _db_path(storage_root)
    if not db_path.is_file():
        return []
    conn = _get_connection(db_path)
    try:
        _init_confirmed_metrics_table(conn)
        rows = conn.execute(
            "SELECT id, label, source_columns, definition_hint, is_custom, created_at FROM confirmed_metrics WHERE dataset_id = ? ORDER BY created_at",
            (dataset_id,),
        ).fetchall()
    finally:
        conn.close()

    out = []
    for r in rows:
        sc = r["source_columns"]
        source_columns = json.loads(sc) if sc else []
        if not isinstance(source_columns, list):
            source_columns = []
        out.append({
            "id": r["id"],
            "label": r["label"],
            "source_columns": source_columns,
            "definition_hint": r["definition_hint"],
            "is_custom": bool(r["is_custom"]),
            "created_at": r["created_at"],
        })
    return out
