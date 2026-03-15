"""Persist dashboard proposals in SQLite (same DB as uploads: uploads_meta.db). One proposal per dataset; re-generate overwrites."""

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _db_path(storage_root: Path | None) -> Path:
    root = storage_root or _PROJECT_ROOT
    return root / "uploads_meta.db"


def _get_connection(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def _init_proposals_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS dashboard_proposals (
            dataset_id TEXT PRIMARY KEY,
            generated_at TEXT NOT NULL,
            spec_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    conn.commit()


def _init_feedback_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS proposal_feedback (
            dataset_id TEXT PRIMARY KEY,
            submitted_at TEXT NOT NULL,
            approved INTEGER NOT NULL,
            edits_json TEXT NOT NULL,
            free_text TEXT,
            created_at TEXT NOT NULL
        )
        """
    )
    conn.commit()


def save_proposal(
    dataset_id: str,
    spec: dict[str, Any],
    storage_root: Path | None = None,
) -> None:
    """
    Save a proposal spec for a dataset. One proposal per dataset; re-save overwrites.
    spec must be JSON-serializable (e.g. output of generate_proposal).
    """
    db_path = _db_path(storage_root)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    generated_at = spec.get("generated_at", "")
    spec_json = json.dumps(spec, default=str)
    created_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    conn = _get_connection(db_path)
    try:
        _init_proposals_table(conn)
        conn.execute(
            """
            INSERT OR REPLACE INTO dashboard_proposals (dataset_id, generated_at, spec_json, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (dataset_id, generated_at, spec_json, created_at),
        )
        conn.commit()
    finally:
        conn.close()


def get_proposal(
    dataset_id: str,
    storage_root: Path | None = None,
) -> dict[str, Any] | None:
    """Return the stored proposal spec for the dataset, or None if not found."""
    db_path = _db_path(storage_root)
    if not db_path.is_file():
        return None
    conn = _get_connection(db_path)
    try:
        _init_proposals_table(conn)
        row = conn.execute(
            "SELECT spec_json FROM dashboard_proposals WHERE dataset_id = ?",
            (dataset_id,),
        ).fetchone()
    finally:
        conn.close()

    if row is None:
        return None
    return json.loads(row["spec_json"])


def save_feedback(
    dataset_id: str,
    feedback: dict[str, Any],
    storage_root: Path | None = None,
) -> None:
    """
    Save one round of feedback for the proposal. One feedback per dataset; re-save overwrites.
    feedback: approved (bool), edits (list of {type, target_id?, detail?}), free_text (str|None).
    """
    db_path = _db_path(storage_root)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    submitted_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    approved = 1 if feedback.get("approved") else 0
    edits = feedback.get("edits") or []
    edits_json = json.dumps(edits, default=str)
    free_text = feedback.get("free_text") or ""
    created_at = submitted_at

    conn = _get_connection(db_path)
    try:
        _init_proposals_table(conn)
        _init_feedback_table(conn)
        conn.execute(
            """
            INSERT OR REPLACE INTO proposal_feedback (dataset_id, submitted_at, approved, edits_json, free_text, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (dataset_id, submitted_at, approved, edits_json, free_text, created_at),
        )
        conn.commit()
    finally:
        conn.close()


def get_feedback(
    dataset_id: str,
    storage_root: Path | None = None,
) -> dict[str, Any] | None:
    """Return the stored feedback for the proposal, or None if not found."""
    db_path = _db_path(storage_root)
    if not db_path.is_file():
        return None
    conn = _get_connection(db_path)
    try:
        _init_feedback_table(conn)
        row = conn.execute(
            "SELECT submitted_at, approved, edits_json, free_text FROM proposal_feedback WHERE dataset_id = ?",
            (dataset_id,),
        ).fetchone()
    finally:
        conn.close()

    if row is None:
        return None
    edits = json.loads(row["edits_json"]) if row["edits_json"] else []
    return {
        "approved": bool(row["approved"]),
        "edits": edits,
        "free_text": row["free_text"] or "",
        "submitted_at": row["submitted_at"],
    }
