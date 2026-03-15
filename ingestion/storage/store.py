"""Persist uploaded files and metadata (uploads/ + SQLite) for Phase 2 consumption."""

import json
import re
import sqlite3
import uuid
from pathlib import Path
from typing import Any

_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
_DEFAULT_UPLOADS_DIR = _PROJECT_ROOT / "uploads"
_DEFAULT_DB_PATH = _PROJECT_ROOT / "uploads_meta.db"


def _uploads_dir_and_db(storage_root: Path | None) -> tuple[Path, Path]:
    root = storage_root or _PROJECT_ROOT
    return root / "uploads", root / "uploads_meta.db"


def _ensure_uploads_dir(uploads_dir: Path) -> Path:
    uploads_dir.mkdir(parents=True, exist_ok=True)
    return uploads_dir


def _sanitize_filename(filename: str) -> str:
    """Keep extension and safe chars; strip path components."""
    base = Path(filename).name
    safe = re.sub(r"[^\w.\-]", "_", base)
    return safe or "upload"


def _get_connection(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def _init_db(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS uploads (
            id TEXT PRIMARY KEY,
            filename TEXT NOT NULL,
            size INTEGER NOT NULL,
            row_count INTEGER NOT NULL,
            column_types TEXT NOT NULL,
            created_at TEXT NOT NULL,
            file_path TEXT NOT NULL
        )
        """
    )
    conn.commit()


def save_upload(
    file_path_or_bytes: Path | str | bytes,
    filename: str,
    *,
    size: int,
    row_count: int,
    column_types: list[dict[str, str]],
    storage_root: Path | None = None,
) -> str:
    """
    Write file to disk and record metadata. Returns upload id.

    :param file_path_or_bytes: Path to existing file, or raw bytes of file content.
    :param filename: Original filename (e.g. "data.csv").
    :param size: File size in bytes.
    :param row_count: Number of data rows.
    :param column_types: List of {"name": str, "type": str} (numeric, date, text, categorical).
    :param storage_root: Optional base path for uploads/ and DB (for tests).
    """
    uploads_dir, db_path = _uploads_dir_and_db(storage_root)
    upload_id = str(uuid.uuid4())
    safe_name = _sanitize_filename(filename)
    rel_path = f"{upload_id}_{safe_name}"
    dest = _ensure_uploads_dir(uploads_dir) / rel_path

    if isinstance(file_path_or_bytes, bytes):
        dest.write_bytes(file_path_or_bytes)
    else:
        src = Path(file_path_or_bytes)
        if not src.is_file():
            raise FileNotFoundError(f"File not found: {src}")
        dest.write_bytes(src.read_bytes())

    created_at = _utc_now_iso()
    column_types_json = json.dumps(column_types)

    conn = _get_connection(db_path)
    try:
        _init_db(conn)
        conn.execute(
            """
            INSERT INTO uploads (id, filename, size, row_count, column_types, created_at, file_path)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (upload_id, filename, size, row_count, column_types_json, created_at, rel_path),
        )
        conn.commit()
    finally:
        conn.close()

    return upload_id


def get_upload(upload_id: str, storage_root: Path | None = None) -> dict[str, Any] | None:
    """
    Return metadata and absolute path to file, or None if not found.
    Keys: id, filename, size, row_count, column_types (list), created_at, file_path (absolute).
    """
    uploads_dir, db_path = _uploads_dir_and_db(storage_root)
    conn = _get_connection(db_path)
    try:
        _init_db(conn)
        row = conn.execute("SELECT * FROM uploads WHERE id = ?", (upload_id,)).fetchone()
    finally:
        conn.close()

    if row is None:
        return None

    return {
        "id": row["id"],
        "filename": row["filename"],
        "size": row["size"],
        "row_count": row["row_count"],
        "column_types": json.loads(row["column_types"]),
        "created_at": row["created_at"],
        "file_path": str(uploads_dir / row["file_path"]),
    }


def list_uploads(storage_root: Path | None = None) -> list[dict[str, Any]]:
    """
    Return list of summary metadata: id, filename, row_count, created_at.
    """
    _, db_path = _uploads_dir_and_db(storage_root)
    conn = _get_connection(db_path)
    try:
        _init_db(conn)
        rows = conn.execute(
            "SELECT id, filename, row_count, created_at FROM uploads ORDER BY created_at DESC"
        ).fetchall()
    finally:
        conn.close()

    return [
        {
            "id": r["id"],
            "filename": r["filename"],
            "row_count": r["row_count"],
            "created_at": r["created_at"],
        }
        for r in rows
    ]


def _utc_now_iso() -> str:
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
