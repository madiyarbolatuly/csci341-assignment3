"""Settings read from environment variables."""

from __future__ import annotations

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SQL_DIR = PROJECT_ROOT / "sql"

DEFAULT_DATABASE_URL = "postgresql://postgres:postgres@localhost:5432/conference_db"


def database_url() -> str:
    """Return DATABASE_URL rewritten so that SQLAlchemy uses the psycopg 3 driver.

    Hosting providers usually hand out postgres:// or postgresql:// URLs.
    """
    url = os.environ.get("DATABASE_URL", DEFAULT_DATABASE_URL).strip()
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix):]
    return url


def _flag(name: str, default: str) -> bool:
    return os.environ.get(name, default).strip().lower() not in {"0", "false", "no", "off", ""}


# Create the schema and load the seed data at startup if the tables do not exist yet.
AUTO_INIT_DB = _flag("AUTO_INIT_DB", "1")

# When set, POST /admin/reset-database restores the seed data (send the token in X-Reset-Token).
RESET_TOKEN = os.environ.get("RESET_TOKEN", "").strip() or None
