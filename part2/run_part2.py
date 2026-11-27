#!/usr/bin/env python3
"""CSCI 341 Assignment 3 - Part 2: SQL operations through Python and SQLAlchemy.

Runs tasks 1-8 in order against a PostgreSQL database. Every statement is
printed together with its bound parameters and its result. Updates and
deletions show before/after results inside a transaction that is then rolled
back, so every task runs against the original seed dataset.

Usage (from the project root):
    pip install -r requirements.txt
    export DATABASE_URL=postgresql://postgres:postgres@localhost:5432/conference_db
    python part2/run_part2.py                 # also writes part2/part2_output.txt
    python part2/run_part2.py --output other.txt

WARNING: task 1 drops and recreates all tables, so the target database is
reset to the seed data. Point DATABASE_URL at a database you can reset.
"""

from __future__ import annotations

import argparse
import datetime as dt
import decimal
import os
import sys
import textwrap
from pathlib import Path

import sqlalchemy
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Connection, Engine

ROOT = Path(__file__).resolve().parent.parent
SQL_DIR = ROOT / "sql"
DEFAULT_URL = "postgresql://postgres:postgres@localhost:5432/conference_db"
MAX_CELL = 70


# ---------------------------------------------------------------------------
# Helpers: connection URL, SQL script splitting, printing
# ---------------------------------------------------------------------------

def database_url() -> str:
    """Read DATABASE_URL and make SQLAlchemy use the psycopg 3 driver."""
    url = os.environ.get("DATABASE_URL", DEFAULT_URL)
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix):]
    return url


def split_sql(script: str) -> list[str]:
    """Split a SQL script into statements on semicolons outside string literals.

    Line comments (--) are dropped. The scripts in sql/ use no dollar-quoting.
    """
    statements: list[str] = []
    buf: list[str] = []
    i, n, in_string = 0, len(script), False
    while i < n:
        ch = script[i]
        if in_string:
            buf.append(ch)
            if ch == "'":
                if i + 1 < n and script[i + 1] == "'":  # escaped quote ''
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


class Tee:
    """Write everything printed to the console and to an output file."""

    def __init__(self, path: Path | None):
        self.console = sys.stdout
        self.file = path.open("w", encoding="utf-8") if path else None

    def write(self, data: str) -> int:
        self.console.write(data)
        if self.file:
            self.file.write(data)
        return len(data)

    def flush(self) -> None:
        self.console.flush()
        if self.file:
            self.file.flush()

    def close(self) -> None:
        if self.file:
            self.file.close()


def task_header(number: str, title: str) -> None:
    print("\n" + "=" * 100)
    print(f"TASK {number}  {title}")
    print("=" * 100)


def step(title: str) -> None:
    print(f"\n--- {title}")


def fmt(value) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, dt.datetime):
        return value.isoformat(sep=" ")
    if isinstance(value, (dt.date, dt.time)):
        return value.isoformat()
    if isinstance(value, decimal.Decimal):
        return format(value, "f")
    text_value = str(value)
    return text_value if len(text_value) <= MAX_CELL else text_value[: MAX_CELL - 3] + "..."


def print_table(columns: list[str], rows) -> None:
    cells = [[fmt(v) for v in row] for row in rows]
    widths = [len(c) for c in columns]
    for row in cells:
        widths = [max(w, len(c)) for w, c in zip(widths, row)]
    line = "+" + "+".join("-" * (w + 2) for w in widths) + "+"
    print(line)
    print("| " + " | ".join(c.ljust(w) for c, w in zip(columns, widths)) + " |")
    print(line)
    for row in cells:
        print("| " + " | ".join(c.ljust(w) for c, w in zip(row, widths)) + " |")
    print(line)


def show_sql(sql: str, params: dict | None = None) -> None:
    print(textwrap.indent(textwrap.dedent(sql).strip(), "    ") + ";")
    if params:
        bound = ", ".join(f":{k} = {v!r}" for k, v in params.items())
        print(f"    -- bound parameters: {bound}")


DML_VERBS = {"UPDATE": "updated", "DELETE": "deleted", "INSERT": "inserted"}


def run(conn: Connection, sql: str, params: dict | None = None):
    """Show a statement, execute it with bound parameters and show its result."""
    sql = textwrap.dedent(sql).strip()
    show_sql(sql, params)
    result = conn.execute(text(sql), params or {})
    verb = DML_VERBS.get(sql.split()[0].upper())
    if result.returns_rows:
        rows = result.fetchall()
        print_table(list(result.keys()), rows)
        if verb:  # UPDATE/DELETE ... RETURNING
            print(f"-> {len(rows)} row(s) {verb} (listed via RETURNING)")
        else:
            print(f"({len(rows)} row{'' if len(rows) == 1 else 's'} returned)")
        return rows
    print(f"-> {result.rowcount} row(s) {verb or 'affected'}")
    return result.rowcount


ROW_COUNTS_SQL = """
    SELECT 'app_user' AS table_name, COUNT(*) AS row_count FROM app_user
    UNION ALL SELECT 'author',               COUNT(*) FROM author
    UNION ALL SELECT 'author_research_area', COUNT(*) FROM author_research_area
    UNION ALL SELECT 'reviewer',             COUNT(*) FROM reviewer
    UNION ALL SELECT 'reviewer_expertise',   COUNT(*) FROM reviewer_expertise
    UNION ALL SELECT 'conference',           COUNT(*) FROM conference
    UNION ALL SELECT 'conference_host',      COUNT(*) FROM conference_host
    UNION ALL SELECT 'conference_reviewer',  COUNT(*) FROM conference_reviewer
    UNION ALL SELECT 'track',                COUNT(*) FROM track
    UNION ALL SELECT 'conference_session',   COUNT(*) FROM conference_session
    UNION ALL SELECT 'paper',                COUNT(*) FROM paper
    UNION ALL SELECT 'paper_keyword',        COUNT(*) FROM paper_keyword
    UNION ALL SELECT 'paper_author',         COUNT(*) FROM paper_author
    UNION ALL SELECT 'paper_version',        COUNT(*) FROM paper_version
    UNION ALL SELECT 'review',               COUNT(*) FROM review
"""


# ---------------------------------------------------------------------------
# Tasks 1 and 2: create and populate
# ---------------------------------------------------------------------------

def task_1_create(engine: Engine) -> None:
    task_header("1", "CREATE STATEMENTS - tables and required constraints (sql/01_schema.sql)")
    statements = split_sql((SQL_DIR / "01_schema.sql").read_text(encoding="utf-8"))
    with engine.begin() as conn:  # one transaction: all or nothing
        for number, statement in enumerate(statements, start=1):
            print(f"\n-- 1.{number}")
            print(statement + ";")
            conn.exec_driver_sql(statement)
    print(f"\nExecuted {len(statements)} DDL statements and committed.")

    with engine.connect() as conn:
        step("1.a Tables created")
        run(conn, """
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = 'public' AND table_type = 'BASE TABLE'
            ORDER BY table_name
        """)
        step("1.b Constraints created (from the system catalog)")
        run(conn, """
            SELECT conrelid::regclass::text AS table_name,
                   conname                  AS constraint_name,
                   CASE contype WHEN 'p' THEN 'PRIMARY KEY'
                                WHEN 'f' THEN 'FOREIGN KEY'
                                WHEN 'u' THEN 'UNIQUE'
                                WHEN 'c' THEN 'CHECK' END AS constraint_type,
                   CASE confdeltype WHEN 'c' THEN 'CASCADE'
                                    WHEN 'n' THEN 'SET NULL'
                                    WHEN 'a' THEN 'NO ACTION (reject)'
                                    WHEN 'r' THEN 'RESTRICT' END AS on_delete
            FROM pg_constraint
            WHERE connamespace = 'public'::regnamespace
            ORDER BY conrelid::regclass::text, contype, conname
        """)
        step("1.c Partial unique index (at most one corresponding author per paper)")
        run(conn, """
            SELECT indexname, indexdef
            FROM pg_indexes
            WHERE schemaname = 'public' AND indexname = 'uq_paper_one_corresponding_author'
        """)


def task_2_insert(engine: Engine) -> None:
    task_header("2", "INSERT STATEMENTS - seed data (sql/02_seed.sql)")
    statements = split_sql((SQL_DIR / "02_seed.sql").read_text(encoding="utf-8"))
    with engine.begin() as conn:
        for number, statement in enumerate(statements, start=1):
            print(f"\n-- 2.{number}")
            print(statement + ";")
            result = conn.exec_driver_sql(statement)
            if statement.upper().startswith("INSERT"):
                print(f"-> {result.rowcount} row(s) inserted")
            else:
                print(f"-> sequence set to {result.scalar()}")
    print(f"\nExecuted {len(statements)} statements and committed.")

    with engine.connect() as conn:
        step("2.a Row count of every table")
        run(conn, ROW_COUNTS_SQL)
        step("2.b Business rules that must hold in the sample data (0 = rule holds)")
        rule_sql = split_sql((SQL_DIR / "04_business_rule_checks.sql").read_text(encoding="utf-8"))[0]
        run(conn, rule_sql)


# ---------------------------------------------------------------------------
# Task 3: updates (each in its own transaction, rolled back afterwards)
# ---------------------------------------------------------------------------

def task_3_1(engine: Engine) -> None:
    task_header("3.1", "Update Arman Armanov's phone number (user identified by email)")
    select_sql = """
        SELECT user_id, given_name, surname, email, phone_number
        FROM app_user
        WHERE email = :email
    """
    update_sql = """
        UPDATE app_user
        SET phone_number = :new_phone
        WHERE email = :email
    """
    who = {"email": "arman.armanov@example.com"}
    with engine.connect() as conn:
        trans = conn.begin()
        step("Before")
        run(conn, select_sql, who)
        step("Update")
        run(conn, update_sql, {"new_phone": "+77773414141", **who})
        step("After (inside the transaction)")
        run(conn, select_sql, who)
        trans.rollback()
        print("\nROLLBACK - seed data restored")
    with engine.connect() as conn:
        step("After rollback")
        run(conn, select_sql, who)


def task_3_2(engine: Engine) -> None:
    task_header("3.2", "Extend review deadlines: +7 days in Astana, +3 days elsewhere (one conditional UPDATE)")
    select_sql = """
        SELECT conference_id, acronym, city, review_deadline
        FROM conference
        ORDER BY conference_id
    """
    update_sql = """
        UPDATE conference
        SET review_deadline = review_deadline
                              + CASE WHEN city = :astana_city
                                     THEN CAST(:astana_days AS INTEGER)
                                     ELSE CAST(:other_days AS INTEGER)
                                END
    """
    params = {"astana_city": "Astana", "astana_days": 7, "other_days": 3}
    with engine.connect() as conn:
        trans = conn.begin()
        step("Before")
        run(conn, select_sql)
        step("Update (PostgreSQL date arithmetic: DATE + INTEGER days = DATE)")
        run(conn, update_sql, params)
        step("After (inside the transaction)")
        run(conn, select_sql)
        trans.rollback()
        print("\nROLLBACK - seed data restored")
    with engine.connect() as conn:
        step("After rollback")
        run(conn, select_sql)


# ---------------------------------------------------------------------------
# Task 4: deletions (each in its own transaction, rolled back afterwards)
# ---------------------------------------------------------------------------

TABLE_TOTALS_SQL = """
    SELECT (SELECT COUNT(*) FROM paper)         AS papers,
           (SELECT COUNT(*) FROM paper_author)  AS authorships,
           (SELECT COUNT(*) FROM paper_keyword) AS keywords,
           (SELECT COUNT(*) FROM paper_version) AS versions,
           (SELECT COUNT(*) FROM review)        AS reviews,
           (SELECT COUNT(*) FROM app_user)      AS users,
           (SELECT COUNT(*) FROM track)         AS tracks,
           (SELECT COUNT(*) FROM conference)    AS conferences
"""


def task_4_1(engine: Engine) -> None:
    task_header("4.1", "Delete withdrawn papers whose corresponding author is Amina Aminova")
    amina = {"email": "amina.aminova@example.com"}
    papers_of_amina_sql = """
        SELECT p.paper_id, p.title, p.status, pa.author_position, pa.is_corresponding
        FROM paper p
        JOIN paper_author pa ON pa.paper_id = p.paper_id
        JOIN app_user u      ON u.user_id = pa.author_id
        WHERE u.email = :email
        ORDER BY p.paper_id
    """
    dependents_sql = """
        SELECT p.paper_id,
               (SELECT COUNT(*) FROM paper_author  x WHERE x.paper_id = p.paper_id) AS authorships,
               (SELECT COUNT(*) FROM paper_keyword x WHERE x.paper_id = p.paper_id) AS keywords,
               (SELECT COUNT(*) FROM paper_version x WHERE x.paper_id = p.paper_id) AS versions,
               (SELECT COUNT(*) FROM review        x WHERE x.paper_id = p.paper_id) AS reviews
        FROM unnest(CAST(:paper_ids AS INTEGER[])) AS p(paper_id)
        ORDER BY p.paper_id
    """
    delete_sql = """
        DELETE FROM paper p
        WHERE p.status = :status
          AND EXISTS (SELECT 1
                      FROM paper_author pa
                      JOIN app_user u ON u.user_id = pa.author_id
                      WHERE pa.paper_id = p.paper_id
                        AND pa.is_corresponding
                        AND u.email = :email)
        RETURNING p.paper_id, p.title
    """
    target_sql = """
        SELECT p.paper_id
        FROM paper p
        WHERE p.status = :status
          AND EXISTS (SELECT 1
                      FROM paper_author pa
                      JOIN app_user u ON u.user_id = pa.author_id
                      WHERE pa.paper_id = p.paper_id
                        AND pa.is_corresponding
                        AND u.email = :email)
        ORDER BY p.paper_id
    """
    params = {"status": "withdrawn", **amina}
    with engine.connect() as conn:
        trans = conn.begin()
        step("Before: every paper Amina Aminova authored (corresponding flag shown)")
        run(conn, papers_of_amina_sql, amina)
        step("Before: papers matching the delete condition")
        target_ids = [row.paper_id for row in run(conn, target_sql, params)]
        step("Before: dependent rows of those papers")
        run(conn, dependents_sql, {"paper_ids": target_ids})
        step("Before: table totals")
        run(conn, TABLE_TOTALS_SQL)
        step("Delete (dependent authorship, keyword, version and review rows go via ON DELETE CASCADE)")
        run(conn, delete_sql, params)
        step("After: dependent rows of the deleted papers")
        run(conn, dependents_sql, {"paper_ids": target_ids})
        step("After: table totals (users, tracks and conferences unchanged)")
        run(conn, TABLE_TOTALS_SQL)
        step("After: Amina's remaining (unrelated) papers are kept")
        run(conn, papers_of_amina_sql, amina)
        trans.rollback()
        print("\nROLLBACK - seed data restored")
    with engine.connect() as conn:
        step("After rollback: table totals")
        run(conn, TABLE_TOTALS_SQL)


def task_4_2(engine: Engine) -> None:
    task_header("4.2", "Delete empty sessions of conferences held in Astana")
    sessions_sql = """
        SELECT s.session_id, s.title, c.conference_id, c.acronym, c.city,
               COUNT(p.paper_id) AS assigned_papers
        FROM conference_session s
        JOIN conference c  ON c.conference_id = s.conference_id
        LEFT JOIN paper p  ON p.session_id = s.session_id
        GROUP BY s.session_id, s.title, c.conference_id, c.acronym, c.city
        ORDER BY s.session_id
    """
    delete_sql = """
        DELETE FROM conference_session s
        USING conference c
        WHERE c.conference_id = s.conference_id
          AND c.city = :city
          AND NOT EXISTS (SELECT 1 FROM paper p WHERE p.session_id = s.session_id)
        RETURNING s.session_id, s.conference_id, s.title
    """
    conference_count_sql = "SELECT COUNT(*) AS conferences FROM conference"
    with engine.connect() as conn:
        trans = conn.begin()
        step("Before: all sessions with their number of assigned papers")
        run(conn, sessions_sql)
        run(conn, conference_count_sql)
        step("Delete")
        run(conn, delete_sql, {"city": "Astana"})
        step("After: non-empty sessions and non-Astana sessions are kept")
        run(conn, sessions_sql)
        run(conn, conference_count_sql)
        trans.rollback()
        print("\nROLLBACK - seed data restored")
    with engine.connect() as conn:
        step("After rollback")
        run(conn, sessions_sql)


# ---------------------------------------------------------------------------
# Tasks 5-7: retrieval queries (read-only, against the seed data)
# ---------------------------------------------------------------------------

def task_5(engine: Engine) -> None:
    with engine.connect() as conn:
        step("Seed data check before the retrieval queries (row counts must equal task 2)")
        run(conn, ROW_COUNTS_SQL)

        task_header("5.1", "Accepted papers with corresponding author, track and conference (one row per paper)")
        run(conn, """
            SELECT p.paper_id,
                   p.title,
                   u.given_name || ' ' || u.surname AS corresponding_author,
                   u.email                          AS corresponding_email,
                   t.name                           AS track_name,
                   c.conference_id,
                   c.acronym
            FROM paper p
            JOIN track t      ON t.track_id = p.track_id
            JOIN conference c ON c.conference_id = t.conference_id
            LEFT JOIN paper_author pa ON pa.paper_id = p.paper_id
                                     AND pa.is_corresponding
            LEFT JOIN app_user u      ON u.user_id = pa.author_id
            WHERE p.status = :status
            ORDER BY p.paper_id
        """, {"status": "accepted"})

        task_header("5.2", "Papers whose abstract contains 'machine learning' (case-insensitive)")
        run(conn, """
            SELECT paper_id, title
            FROM paper
            WHERE abstract ILIKE '%' || :phrase || '%'
            ORDER BY paper_id
        """, {"phrase": "machine learning"})

        task_header("5.3", "All versions of a selected paper, newest first")
        run(conn, """
            SELECT version_no, file_location, uploaded_at
            FROM paper_version
            WHERE paper_id = :paper_id
            ORDER BY version_no DESC
        """, {"paper_id": 1})

        task_header("5.4", "Reviewers in a conference's pool with 'Databases' expertise and >= 3 years of experience")
        run(conn, """
            SELECT u.user_id                        AS reviewer_id,
                   u.given_name || ' ' || u.surname AS full_name,
                   u.email
            FROM conference_reviewer cr
            JOIN reviewer r ON r.reviewer_id = cr.reviewer_id
            JOIN app_user u ON u.user_id = r.reviewer_id
            WHERE cr.conference_id = :conference_id
              AND r.years_experience >= :min_years
              AND EXISTS (SELECT 1
                          FROM reviewer_expertise e
                          WHERE e.reviewer_id = r.reviewer_id
                            AND e.area_label = :area)
            ORDER BY u.user_id
        """, {"conference_id": 1, "area": "Databases", "min_years": 3})


def task_6(engine: Engine) -> None:
    with engine.connect() as conn:
        task_header("6.1", "Per track: distinct papers and distinct authors (tracks without papers included)")
        run(conn, """
            SELECT t.track_id,
                   t.name                       AS track_name,
                   t.conference_id,
                   COUNT(DISTINCT p.paper_id)   AS paper_count,
                   COUNT(DISTINCT pa.author_id) AS distinct_author_count
            FROM track t
            LEFT JOIN paper p         ON p.track_id = t.track_id
            LEFT JOIN paper_author pa ON pa.paper_id = p.paper_id
            GROUP BY t.track_id, t.name, t.conference_id
            ORDER BY t.track_id
        """)

        task_header("6.2", "Per reviewer: completed reviews and average overall score (reviewers without reviews included)")
        run(conn, """
            SELECT r.reviewer_id,
                   u.given_name || ' ' || u.surname  AS full_name,
                   COUNT(rv.review_id)               AS review_count,
                   ROUND(AVG(rv.overall_score), 2)   AS avg_overall_score
            FROM reviewer r
            JOIN app_user u     ON u.user_id = r.reviewer_id
            LEFT JOIN review rv ON rv.reviewer_id = r.reviewer_id
            GROUP BY r.reviewer_id, u.given_name, u.surname
            ORDER BY r.reviewer_id
        """)

        task_header("6.3", "Per conference: papers, accepted papers, average review score (no double counting)")
        run(conn, """
            WITH paper_stats AS (
                SELECT t.conference_id,
                       COUNT(*)                                     AS total_papers,
                       COUNT(*) FILTER (WHERE p.status = :accepted) AS accepted_papers
                FROM paper p
                JOIN track t ON t.track_id = p.track_id
                GROUP BY t.conference_id
            ),
            review_stats AS (
                SELECT t.conference_id,
                       AVG(rv.overall_score) AS avg_overall_score
                FROM review rv
                JOIN paper p ON p.paper_id = rv.paper_id
                JOIN track t ON t.track_id = p.track_id
                GROUP BY t.conference_id
            )
            SELECT c.conference_id,
                   c.acronym,
                   COALESCE(ps.total_papers, 0)       AS total_papers,
                   COALESCE(ps.accepted_papers, 0)    AS accepted_papers,
                   ROUND(rs.avg_overall_score, 2)     AS avg_overall_score
            FROM conference c
            LEFT JOIN paper_stats ps  ON ps.conference_id = c.conference_id
            LEFT JOIN review_stats rs ON rs.conference_id = c.conference_id
            ORDER BY c.conference_id
        """, {"accepted": "accepted"})

        task_header("6.4", "Reviewers with more completed reviews than the average per reviewer (CTE)")
        run(conn, """
            WITH reviewer_counts AS (
                SELECT r.reviewer_id,
                       COUNT(rv.review_id) AS review_count
                FROM reviewer r
                LEFT JOIN review rv ON rv.reviewer_id = r.reviewer_id
                GROUP BY r.reviewer_id
            ),
            overall AS (
                SELECT AVG(review_count) AS avg_reviews_per_reviewer
                FROM reviewer_counts
            )
            SELECT rc.reviewer_id,
                   u.given_name || ' ' || u.surname        AS full_name,
                   rc.review_count,
                   ROUND(o.avg_reviews_per_reviewer, 2)    AS avg_reviews_per_reviewer
            FROM reviewer_counts rc
            JOIN app_user u ON u.user_id = rc.reviewer_id
            CROSS JOIN overall o
            WHERE rc.review_count > o.avg_reviews_per_reviewer
            ORDER BY rc.review_count DESC, rc.reviewer_id
        """)


def task_7(engine: Engine) -> None:
    with engine.connect() as conn:
        task_header("7", "Derived attribute: acceptance rate per conference")
        run(conn, """
            SELECT c.conference_id,
                   c.acronym,
                   COUNT(p.paper_id) FILTER (WHERE p.status = :accepted) AS accepted_count,
                   COUNT(p.paper_id) FILTER (WHERE p.status = :rejected) AS rejected_count,
                   ROUND(100.0 * COUNT(p.paper_id) FILTER (WHERE p.status = :accepted)
                         / NULLIF(COUNT(p.paper_id) FILTER (WHERE p.status IN (:accepted, :rejected)), 0),
                         2) AS acceptance_rate_pct
            FROM conference c
            LEFT JOIN track t ON t.conference_id = c.conference_id
            LEFT JOIN paper p ON p.track_id = t.track_id
            GROUP BY c.conference_id, c.acronym
            ORDER BY c.conference_id
        """, {"accepted": "accepted", "rejected": "rejected"})


# ---------------------------------------------------------------------------
# Task 8: view
# ---------------------------------------------------------------------------

def task_8(engine: Engine) -> None:
    task_header("8", "VIEW accepted_paper_schedule (sql/03_view.sql)")
    view_sql = split_sql((SQL_DIR / "03_view.sql").read_text(encoding="utf-8"))[0]
    step("Create the view")
    with engine.begin() as conn:
        show_sql(view_sql)
        conn.exec_driver_sql(view_sql)
    print("-> view created and committed")

    with engine.connect() as conn:
        step("Query the view")
        run(conn, """
            SELECT *
            FROM accepted_paper_schedule
            ORDER BY conference_id, session_date, start_time, session_id, paper_id
        """)
        step("Accepted papers and whether they appear in the view (papers 4 and 10 have no session)")
        run(conn, """
            SELECT p.paper_id, p.title, p.session_id,
                   EXISTS (SELECT 1 FROM accepted_paper_schedule v
                           WHERE v.paper_id = p.paper_id) AS in_view
            FROM paper p
            WHERE p.status = :status
            ORDER BY p.paper_id
        """, {"status": "accepted"})
        step("The view is stored as a query, not as a copy of the data")
        run(conn, """
            SELECT table_name, table_type
            FROM information_schema.tables
            WHERE table_schema = 'public' AND table_name = :name
        """, {"name": "accepted_paper_schedule"})


# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output", default=str(Path(__file__).with_name("part2_output.txt")),
                        help="file that receives a copy of the output ('' to disable)")
    args = parser.parse_args()

    tee = Tee(Path(args.output) if args.output else None)
    sys.stdout = tee
    try:
        engine = create_engine(database_url())
        with engine.connect() as conn:
            server = conn.execute(text("SELECT version()")).scalar()
        print("CSCI 341 Assignment 3 - Part 2 output")
        print(f"Run at        : {dt.datetime.now().isoformat(sep=' ', timespec='seconds')}")
        print(f"Database      : {engine.url.render_as_string(hide_password=True)}")
        print(f"Server        : {server}")
        print(f"Python        : {sys.version.split()[0]}   SQLAlchemy: {sqlalchemy.__version__}")

        task_1_create(engine)
        task_2_insert(engine)
        task_3_1(engine)
        task_3_2(engine)
        task_4_1(engine)
        task_4_2(engine)
        task_5(engine)
        task_6(engine)
        task_7(engine)
        task_8(engine)
        print("\nAll tasks completed. The database now holds the seed data and the view.")
    finally:
        sys.stdout = tee.console
        tee.close()


if __name__ == "__main__":
    main()
