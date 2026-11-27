"""FastAPI application entry point.

Run locally:   uvicorn app.main:app --reload
Swagger UI:    http://localhost:8000/docs
"""

from __future__ import annotations

import html
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Header
from fastapi.encoders import jsonable_encoder
from fastapi.responses import HTMLResponse
from sqlalchemy import text

from . import config
from .database import engine, ensure_database, reset_database
from .errors import AppError, register_error_handlers
from .routers import papers, reference, reviews, sessions, users
from .schemas import Message

log = logging.getLogger("uvicorn.error")

TABLES = ("app_user", "author", "author_research_area", "reviewer", "reviewer_expertise", "conference",
          "conference_host", "conference_reviewer", "track", "conference_session", "paper",
          "paper_keyword", "paper_author", "paper_version", "review")


@asynccontextmanager
async def lifespan(_: FastAPI):
    if config.AUTO_INIT_DB:
        log.info("Database check: %s", ensure_database())
    yield


DESCRIPTION = """
Administrative API for the **Research Conference and Paper Review Management System**
(CSCI 341, Assignment 3, Part 3). Use **Try it out** on any endpoint; most request bodies
offer a dropdown of named examples, including requests that are expected to be rejected.

* **Full CRUD**: users (with author / reviewer profiles), papers (with authors, keywords,
  versions), reviews and sessions.
* **Read-only**: conferences, tracks, reviewer pools, host institutions, labels, schedule view.
* **Required checks**: self-reviews are rejected (when saving a review and when changing a
  paper's authors); session assignments must use accepted papers from the same conference.
* Failed operations return JSON with `error`, `detail` and, for database constraint failures,
  the `constraint` name. Each request runs in a single transaction.
"""

app = FastAPI(
    title="Conference Paper Review Management",
    version="1.0.0",
    description=DESCRIPTION,
    lifespan=lifespan,
    openapi_tags=[
        {"name": "users", "description": "Users and their author / reviewer profiles"},
        {"name": "papers", "description": "Papers with authorship, keywords and versions; session assignment"},
        {"name": "reviews", "description": "Completed reviews"},
        {"name": "sessions", "description": "Conference sessions"},
        {"name": "reference data (read-only)", "description": "Seeded supporting data"},
        {"name": "schedule", "description": "The accepted_paper_schedule view"},
        {"name": "admin", "description": "Health check and seed reset"},
    ],
)
register_error_handlers(app)
for module in (users, papers, reviews, sessions, reference):
    app.include_router(module.router)

BODY_EXAMPLES = {
    ("/users", "post"): users.CREATE_EXAMPLES,
    ("/users/{user_id}", "patch"): users.UPDATE_EXAMPLES,
    ("/papers", "post"): papers.CREATE_EXAMPLES,
    ("/papers/{paper_id}", "patch"): papers.UPDATE_EXAMPLES,
    ("/reviews", "post"): reviews.CREATE_EXAMPLES,
    ("/reviews/{review_id}", "patch"): reviews.UPDATE_EXAMPLES,
    ("/sessions", "post"): sessions.CREATE_EXAMPLES,
    ("/sessions/{session_id}", "patch"): sessions.UPDATE_EXAMPLES,
}
_default_openapi = app.openapi


def openapi_keeping_null_examples() -> dict:
    """FastAPI drops null values while building the OpenAPI document, which would turn the
    example {"session_id": null} into {}. Copy the request-body examples back unchanged."""
    if app.openapi_schema:
        return app.openapi_schema
    schema = _default_openapi()
    for (path, method), examples in BODY_EXAMPLES.items():
        documented = schema["paths"][path][method]["requestBody"]["content"]["application/json"]["examples"]
        for name, example in examples.items():
            documented[name]["value"] = jsonable_encoder(example["value"])
    return schema


app.openapi = openapi_keeping_null_examples


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def home() -> str:
    with engine.connect() as conn:
        counts = [(t, conn.execute(text(f"SELECT COUNT(*) FROM {t}")).scalar()) for t in TABLES]
    rows = "".join(f"<tr><td>{html.escape(t)}</td><td>{n}</td></tr>" for t, n in counts)
    return f"""<!doctype html><html><head><meta charset="utf-8"><title>Conference Review API</title>
<style>body{{font-family:system-ui,sans-serif;max-width:760px;margin:40px auto;padding:0 16px;line-height:1.5}}
table{{border-collapse:collapse}}td{{border:1px solid #ccc;padding:2px 10px}}</style></head><body>
<h1>Conference Paper Review Management</h1>
<p>CSCI 341 Assignment 3 &middot; FastAPI + SQLAlchemy + PostgreSQL</p>
<p><a href="/docs"><b>Open the interactive API (Swagger UI)</b></a> &middot; <a href="/redoc">ReDoc</a>
&middot; <a href="/schedule">Schedule view (JSON)</a> &middot; <a href="/health">Health</a></p>
<h3>Current row counts</h3><table>{rows}</table></body></html>"""


@app.get("/health", tags=["admin"], summary="Health check (also tests the database connection)")
def health() -> dict:
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return {"status": "ok", "database": "reachable"}


@app.post("/admin/reset-database", response_model=Message, tags=["admin"],
          summary="Restore the seed data (requires the X-Reset-Token header)")
def reset(x_reset_token: str | None = Header(default=None)) -> Message:
    if config.RESET_TOKEN is None:
        raise AppError(403, "reset_disabled", "Set the RESET_TOKEN environment variable to enable resets.")
    if x_reset_token != config.RESET_TOKEN:
        raise AppError(403, "forbidden", "Missing or wrong X-Reset-Token header.")
    reset_database()
    return Message(message="Database recreated from sql/01_schema.sql, 02_seed.sql and 03_view.sql.")
