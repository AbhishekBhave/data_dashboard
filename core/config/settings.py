"""Load environment and expose upload limit constants (generous for nonprofit datasets)."""

import os
from pathlib import Path

from dotenv import load_dotenv

# Load .env from project root (parent of core/)
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
_ENV_FILE = _PROJECT_ROOT / ".env"


def load_env() -> None:
    """Load environment variables from .env file. Safe to call multiple times."""
    load_dotenv(_ENV_FILE)


# --- Upload limits (generous; clear error when exceeded) ---

# Max file size in megabytes (default 50 MB)
MAX_FILE_SIZE_MB = 50

# Max rows per dataset (default 500_000)
MAX_ROWS = 500_000


def get_limits() -> dict[str, int]:
    """Return current upload limits (for validation and error messages)."""
    load_env()
    max_mb = int(os.getenv("MAX_FILE_SIZE_MB", str(MAX_FILE_SIZE_MB)))
    max_rows = int(os.getenv("MAX_ROWS", str(MAX_ROWS)))
    return {"max_file_size_mb": max_mb, "max_rows": max_rows}
