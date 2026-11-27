"""Engine, sessions and database initialisation from the SQL scripts in sql/."""

from __future__ import annotations

from collections.abc import Iterator

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from . import config

_url = config.database_url()
engine: Engine = create_engine(
    _url,
    pool_pre_ping=True,      # survive idle disconnects on free hosting
    pool_size=5,
    max_overflow=5,
    # disable server-side prepared statements so pooled (PgBouncer) URLs also work
    connect_args={"prepare_threshold": None} if "+psycopg" in _url else {},
)
SessionLocal = sessionmaker(bind=engine)

SEED_SCRIPTS = ("01_schema.sql", "02_seed.sql", "03_view.sql")


def get_db() -> Iterator[Session]:
    """FastAPI dependency: one session (and transaction) per request.

    Endpoints commit explicitly once all related changes succeeded; closing the
    session rolls back anything that was not committed.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def split_sql(script: str) -> list[str]:
    """Split a SQL script on semicolons that are outside string literals."""
    statements: list[str] = []
    buf: list[str] = []
    i, n, in_string = 0, len(script), False
    while i < n:
        ch = script[i]
        if in_string:
            buf.append(ch)
            if ch == "'":
                if i + 1 < n and script[i + 1] == "'":
                    buf.append("'")
                    i += 1
                else:
                    in_string = False
        elif ch == "'":
            in_string = True
            buf.append(ch)
        elif script.startswith("--", i):
            newline = script.find("\n", i)
            i = n if newline == -1 else newline
            continue
        elif ch == ";":
            statement = "".join(buf).strip()
            if statement:
                statements.append(statement)
            buf = []
        else:
            buf.append(ch)
        i += 1
    tail = "".join(buf).strip()
    if tail:
        statements.append(tail)
    return statements


def run_scripts(names: tuple[str, ...], eng: Engine | None = None) -> None:
    """Execute SQL scripts from sql/ in one transaction."""
    with (eng or engine).begin() as conn:
        for name in names:
            for statement in split_sql((config.SQL_DIR / name).read_text(encoding="utf-8")):
                conn.exec_driver_sql(statement)


def reset_database(eng: Engine | None = None) -> None:
    """Drop and recreate all tables, load the seed data and create the view."""
    run_scripts(SEED_SCRIPTS, eng)


def ensure_database(eng: Engine | None = None) -> str:
    """Initialise an empty database on first start; never touches existing data."""
    with (eng or engine).connect() as conn:
        has_tables = conn.execute(text("SELECT to_regclass('public.app_user') IS NOT NULL")).scalar()
        has_view = conn.execute(text("SELECT to_regclass('public.accepted_paper_schedule') IS NOT NULL")).scalar()
    if not has_tables:
        reset_database(eng)
        return "created schema and loaded seed data"
    if not has_view:
        run_scripts(("03_view.sql",), eng)
        return "created missing view"
    return "existing database used"
