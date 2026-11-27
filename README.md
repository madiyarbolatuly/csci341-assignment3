# CSCI 341 Assignment 3 - Research Conference and Paper Review Management System

PostgreSQL database, Part 2 query program (Python + SQLAlchemy) and a deployed FastAPI web
application. Team members, contributions, the video link and the application URL are in the
executive summary and in `links.txt`.

## Contents

| Path | What it is |
|---|---|
| `sql/01_schema.sql` | Part 1: all tables, keys and constraints (re-runnable, drops old objects first) |
| `sql/02_seed.sql` | Part 1: fictional sample data |
| `sql/03_view.sql` | Task 8: the `accepted_paper_schedule` view |
| `sql/04_business_rule_checks.sql` | Read-only query that verifies the business rules (every row must show 0) |
| `database/conference_db_dump.sql` | Plain `pg_dump` export of schema, seed data and view |
| `part2/run_part2.py` | Part 2: runs tasks 1-8 through SQLAlchemy and prints SQL, parameters and results |
| `part2/part2_output.txt` | Captured output of the last run |
| `app/` | Part 3: FastAPI application (`main.py`, `models.py`, `rules.py`, `routers/`, ...) |
| `tests/` | 43 end-to-end tests of the web application (pytest), including a replay of every Swagger example |
| `requirements.txt`, `requirements-dev.txt` | Dependencies (runtime / with test tools) |
| `render.yaml`, `Procfile`, `.python-version` | Deployment configuration |
| `DEMO.md` | Video plan and copy-paste demo steps |
| `links.txt` | Video URL, application URL, reset token |

## 1. Software versions

| Software | Version used |
|---|---|
| PostgreSQL | 16.15 (the scripts in `sql/` need PostgreSQL 12 or newer) |
| Python | 3.13 (3.10 or newer required) |
| SQLAlchemy | 2.1.9 |
| psycopg (PostgreSQL driver) | 3.3.9 |
| FastAPI / Pydantic / Uvicorn | 0.165.0 / 2.13.5 / 0.54.0 |
| pytest / httpx2 (tests only) | 9.1.1 / 2.13.1 |
| Hosting | Render (free web service) + Neon (free PostgreSQL) |

## 2. Quick start (local)

```bash
createdb conference_db                         # or create it in pgAdmin
python -m venv .venv
source .venv/bin/activate                      # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Linux/macOS                                  # Windows PowerShell: $env:DATABASE_URL="..."
export DATABASE_URL=postgresql://postgres:YOUR_PASSWORD@localhost:5432/conference_db

python part2/run_part2.py                      # Part 2 (creates and seeds the database first)
uvicorn app.main:app --reload                  # Part 3: open http://localhost:8000/docs
```

`DATABASE_URL` may start with `postgres://`, `postgresql://` or `postgresql+psycopg://`; the
programs switch to the psycopg 3 driver automatically. The default is
`postgresql://postgres:postgres@localhost:5432/conference_db`.

## 3. Creating, populating and restoring the database

Any of the following produces the initial dataset. Options A and B can be repeated at any
time to restore it, because `01_schema.sql` drops and recreates every table.

**A. Through Python (Part 2, tasks 1 and 2).** `python part2/run_part2.py` executes
`01_schema.sql` and `02_seed.sql`, runs every task (mutations are rolled back) and finally
creates the view, so the database ends in the seed state.

**B. With psql or pgAdmin.**
```bash
psql -d conference_db -f sql/01_schema.sql -f sql/02_seed.sql -f sql/03_view.sql
```
In pgAdmin, open each file in the Query Tool and run them in this order.

**C. From the pg_dump export.**
```bash
createdb conference_restore
psql -d conference_restore -f database/conference_db_dump.sql
```
The dump was produced with `pg_dump --no-owner --no-privileges --column-inserts` (data as
INSERT statements). Like every plain dump from current PostgreSQL releases it starts with a
psql `\restrict` line, so restore it with `psql` (psql builds released before August 2025
print "invalid command \restrict" and continue normally). To restore inside pgAdmin, use option B.

**D. In the running web application.** If `RESET_TOKEN` is set, `POST /admin/reset-database`
with header `X-Reset-Token: <token>` recreates the seed data. On startup the application
also creates and seeds an empty database automatically (`AUTO_INIT_DB=1`, the default).

**Check:** `psql -d conference_db -f sql/04_business_rule_checks.sql` must report 0 for every
rule (it is also printed by task 2).

## 4. Part 2 - running the queries

```bash
python part2/run_part2.py                 # writes part2/part2_output.txt as well
python part2/run_part2.py --output ""     # console only
```

* Every statement runs through SQLAlchemy (`text()` with bound parameters, and
  `exec_driver_sql` for the DDL/seed scripts). The program prints each statement, its bound
  parameters and its result table; sections are labelled `TASK 1` ... `TASK 8`.
* Updates and deletions show the rows before, the statement, the rows after (inside the
  transaction), then `ROLLBACK` and the restored rows. Row counts are printed again before
  the retrieval queries to prove they run on the original seed data.
* Filtering, joins and aggregation are all done in SQL; Python only prints.
* Task 1 drops and recreates the tables, so do not point `DATABASE_URL` at the deployed
  database during grading unless you want to reset it to the seed data.

### Query parameter values and expected results on the seed data

| Task | Bound parameters | Result |
|---|---|---|
| 3.1 | `email = arman.armanov@example.com`, `new_phone = +77773414141` | 1 row updated (`+77010000001` to `+77773414141`) |
| 3.2 | `astana_city = Astana`, `astana_days = 7`, `other_days = 3` | ACDB (Astana) 2026-12-15 to 12-22; SRML (Almaty) 2026-12-20 to 12-23; EIRW (Tashkent) 2027-02-28 to 03-03 |
| 4.1 | `email = amina.aminova@example.com`, `status = withdrawn` | papers 5 and 6 deleted, cascading 3 authorships, 4 keywords, 3 versions, 1 review; Amina's papers 7, 11, 12 and all users, tracks and conferences kept |
| 4.2 | `city = Astana` | empty Astana sessions 3 and 6 deleted; non-empty sessions 1, 2 and Almaty sessions 4, 5 kept |
| 5.1 | `status = accepted` | 6 papers: 1, 2, 3, 4, 9, 10 |
| 5.2 | `phrase = machine learning` (`ILIKE '%' \|\| :phrase \|\| '%'`) | 4 papers: 1, 3, 6, 8 (three different capitalisations) |
| 5.3 | `paper_id = 1` | versions 3, 2, 1 |
| 5.4 | `conference_id = 1`, `area = Databases`, `min_years = 3` | reviewers 1 (Arman Armanov) and 3 (Dana Bekova) |
| 6.1 | - | 6 tracks; empty tracks 3 and 6 show 0 papers and 0 authors |
| 6.2 | - | 7 reviewers; reviewer 12 has 0 reviews and a NULL average |
| 6.3 | `accepted = accepted` | ACDB 8 papers / 4 accepted / 3.45; SRML 5 / 2 / 3.20; EIRW 0 / 0 / NULL |
| 6.4 | - | average 16 / 7 = 2.29 reviews per reviewer; reviewers 3 (5 reviews), 1 (3), 9 (3) |
| 7 | `accepted = accepted`, `rejected = rejected` | ACDB 80.00 %, SRML 66.67 %, EIRW NULL |
| 8 | - | 4 rows: papers 1, 2, 3, 9; accepted papers 4 and 10 have no session and are excluded |

## 5. Part 3 - web application

```bash
uvicorn app.main:app --reload             # http://localhost:8000/docs (Swagger UI)
pip install -r requirements-dev.txt
createdb conference_test                  # pytest resets this database before every test
TEST_DATABASE_URL=postgresql://postgres:YOUR_PASSWORD@localhost:5432/conference_test pytest
```

The interface is the interactive API documentation (Swagger UI at `/docs`). Request bodies
offer a dropdown of named examples, including requests that must be rejected, so every
check can be demonstrated with **Try it out → Execute**. `/` shows current row counts.

| Resource | Endpoints | Notes |
|---|---|---|
| Users | `GET/POST /users`, `GET/PATCH/DELETE /users/{id}` | author profile (ORCID, research areas) and reviewer profile (experience, expertise, reviewer-pool conferences) are managed in the same requests |
| Papers | `GET/POST /papers`, `GET/PATCH/DELETE /papers/{id}` | authorship and keywords are created/replaced with the paper; `PATCH` also changes status, track and session assignment |
| Versions | `GET/POST /papers/{id}/versions`, `PATCH/DELETE /papers/{id}/versions/{no}` | new versions default to current + 1 |
| Reviews | `GET/POST /reviews`, `GET/PATCH/DELETE /reviews/{id}` | completed reviews only |
| Sessions | `GET/POST /sessions`, `GET/PATCH/DELETE /sessions/{id}` | papers are assigned with `PATCH /papers/{id} {"session_id": ...}` |
| Read-only | `GET /conferences`, `/conferences/{id}`, `/tracks`, `/labels`, `/schedule` | `/schedule` reads the `accepted_paper_schedule` view |
| Admin | `GET /health`, `POST /admin/reset-database` | reset needs `X-Reset-Token` |

**Transactions and errors.** Each request uses one database transaction and commits once,
after all related rows (for example a paper with its authors, keywords and versions) were
written; any failure rolls everything back. Rejections are returned as JSON:
`{"error": ..., "detail": ...}`. Database constraint failures also return the `constraint`
name and PostgreSQL's message (409 for UNIQUE/FOREIGN KEY, 422 for CHECK/NOT NULL);
business-rule rejections return 409; unknown ids return 404.

### Deployment (Render + Neon, both free)

Render's free PostgreSQL is deleted 30 days after creation, so the database runs on Neon's
free plan (no time limit) and only the web service runs on Render.

1. Push this folder to a GitHub repository.
2. Neon (neon.com): create a project, region *AWS Europe Central 1 (Frankfurt)*, and copy the
   connection string from **Connect** (`postgresql://...neon.tech/neondb?sslmode=require...`).
3. Render (render.com): **New → Blueprint**, pick the repository; `render.yaml` is detected.
   Paste the Neon string as `DATABASE_URL` and apply. (Manual alternative: **New → Web
   Service**, build `pip install -r requirements.txt`, start
   `uvicorn app.main:app --host 0.0.0.0 --port $PORT`, plus the `DATABASE_URL` variable.)
4. On first start the log shows `Database check: created schema and loaded seed data`.
5. Open `https://<service>.onrender.com/docs`. A free Render service sleeps after 15 minutes
   without traffic and the first request then takes up to a minute.
6. The generated `RESET_TOKEN` is under the service's **Environment** tab; copy it to
   `links.txt` if the TAs should be able to restore the seed data.

## 6. Schema and keys

The relations, attributes and keys follow the Appendix A reference schema. All primary keys
of entity tables are `INTEGER GENERATED BY DEFAULT AS IDENTITY`; the seed script inserts
explicit ids and then moves the identity sequences past them. Every constraint is named.

| Relation | Primary key | Foreign keys (ON DELETE) | Other constraints |
|---|---|---|---|
| `app_user` | `user_id` | - | `uq_app_user_email` UNIQUE(email); email lower case and format; phone 7-15 digits; names not blank |
| `author` | `author_id` | `author_id` → app_user (CASCADE) | `uq_author_orcid` UNIQUE(orcid); ORCID format; orcid optional |
| `author_research_area` | (`author_id`, `area_label`) | `author_id` → author (CASCADE) | label not blank |
| `reviewer` | `reviewer_id` | `reviewer_id` → app_user (CASCADE) | `years_experience >= 0` |
| `reviewer_expertise` | (`reviewer_id`, `area_label`) | `reviewer_id` → reviewer (CASCADE) | label not blank |
| `conference` | `conference_id` | - | UNIQUE(acronym); `end_date >= start_date`; submission deadline ≤ review deadline ≤ start date |
| `conference_host` | (`conference_id`, `host_name`) | `conference_id` → conference (CASCADE) | host not blank |
| `conference_reviewer` | (`conference_id`, `reviewer_id`) | → conference (CASCADE); → reviewer (CASCADE) | - |
| `track` | `track_id` | → conference (CASCADE); `coordinator_id` → reviewer (reject); (`conference_id`, `coordinator_id`) → conference_reviewer (reject) | UNIQUE(conference_id, name) |
| `conference_session` | `session_id` | → conference (CASCADE); `chair_id` → reviewer (reject); (`conference_id`, `chair_id`) → conference_reviewer (reject) | `end_time > start_time` |
| `paper` | `paper_id` | `track_id` → track (reject); `session_id` → conference_session (SET NULL), optional | status in (submitted, under review, accepted, rejected, withdrawn); `session_id IS NULL OR status = 'accepted'`; title not blank |
| `paper_keyword` | (`paper_id`, `keyword`) | → paper (CASCADE) | keyword not blank |
| `paper_author` | (`paper_id`, `author_id`) | → paper (CASCADE); → author (reject) | UNIQUE(paper_id, author_position); `author_position > 0`; partial unique index `uq_paper_one_corresponding_author` (at most one corresponding author) |
| `paper_version` | (`paper_id`, `version_no`) | → paper (CASCADE) | `version_no > 0`; file_location not blank; change_note optional |
| `review` | `review_id` | → paper (CASCADE); → reviewer (reject) | UNIQUE(paper_id, reviewer_id); `overall_score BETWEEN 1 AND 5` (INTEGER); recommendation in (accept, reject); comments not blank; confidential_comments optional |

"reject" = `NO ACTION`: PostgreSQL refuses to delete a referenced row. All foreign keys use
`ON UPDATE NO ACTION`; identity keys are never updated.

**Multivalued attributes** (research areas, expertise, host institutions, keywords) are
stored one value per row in their own relations; there are no comma-separated lists.
Authorship and reviewer pools are relationship relations.

**Versions** are identified by (`paper_id`, `version_no`); gaps are allowed (paper 2 has
versions 1 and 3) and the current version is `MAX(version_no)`, so it is not stored twice.

### Deletion behaviour

| Deleting a ... | Effect |
|---|---|
| paper | CASCADE to its versions (required), authorships, keywords and reviews |
| session | its papers stay accepted but become unscheduled (`SET NULL`) |
| conference | CASCADE to its hosts, reviewer-pool rows, tracks and sessions; rejected while any of its tracks has papers; users and reviewers are never deleted |
| user | CASCADE to the author/reviewer rows, their labels and pool memberships; rejected while the user is a paper author, wrote a review, coordinates a track or chairs a session (the web app explains which) |
| review, version | only that row (the app keeps at least one version per paper) |

Foreign keys are never disabled; the required deletions (task 4) succeed through the
cascades above.

## 7. Required application checks

Both checks live in `app/rules.py` and run before anything is written; a violation returns
HTTP 409 with a message naming the paper, reviewer or session involved.

1. **No self-reviews** (`error: self_review_rejected`)
   * when a review is saved (`POST /reviews`, and `PATCH /reviews/{id}` when the paper or
     reviewer changes): rejected if the reviewer is in `paper_author` for that paper;
   * when a paper's authors change (`PATCH /papers/{id}` with `authors`): rejected if any new
     author has already reviewed that paper.
2. **Valid session assignments** (`error: invalid_session_assignment`). A scheduled paper must
   be accepted and its track and session must belong to the same conference. The check runs
   on the paper's state *after* the requested change, so it covers:
   * assigning a session (`POST /papers` with `session_id`, `PATCH /papers/{id}` with `session_id`);
   * changing the status of a scheduled paper (e.g. accepted to rejected) - rejected; sending
     `"session_id": null` in the same request unschedules it instead;
   * changing a scheduled paper's track to a track of another conference - rejected;
   * moving a session to another conference while it holds papers (`PATCH /sessions/{id}`) - rejected.

   Policy: invalid changes are rejected rather than silently unassigning the paper.
   Additionally the database CHECK `chk_paper_scheduled_only_if_accepted` guarantees that a
   scheduled paper is accepted even if the application were bypassed. Tracks are read-only in
   the application, so a track cannot move to another conference through it.

## 8. Other business rules

All of them hold in the sample data (`sql/04_business_rule_checks.sql` prints 0 violations).

| Rule | Enforced? |
|---|---|
| Every user has an author role, a reviewer role, or both | Yes - application (create, update, role removal) |
| An author has at least one research area; a reviewer at least one expertise label | Yes - application |
| Exactly one corresponding author per paper | Yes - database (partial unique index: at most one) + application (exactly one) |
| A paper has at least one author, keyword and version | Yes - application (required on create; lists cannot be emptied; last version cannot be deleted) |
| Track coordinators and session chairs belong to the conference's reviewer pool | Yes - database (composite foreign keys) + application message for sessions |
| A reviewer only reviews papers of conferences whose pool they belong to | Yes - application (review save, track change to another conference, pool removal) |
| Session date lies within the conference dates | Yes - application (session create/update) |
| Submission deadline ≤ review deadline ≤ conference start | Yes - database CHECK |
| Emails are unique regardless of letter case | Yes - database (UNIQUE + lower-case CHECK); the app lower-cases input |
| Author positions of a paper are 1..n without gaps | No - holds in the sample data (positive and unique positions are enforced) |
| Every conference has at least one host institution and track | No - seeded, read-only tables |
| Papers are submitted by the conference submission deadline | No - holds in the sample data |
| Reviews are dated between paper submission and the review deadline | No - holds in the sample data |
| A version is not uploaded before the paper's submission date | No - holds in the sample data |

## 9. Design assumptions

* Status values are stored exactly as listed in the assignment, including `under review`
  with a space; recommendations are `accept` / `reject`.
* Only completed reviews exist, so every review attribute except `confidential_comments` is
  mandatory and the comments for authors may not be blank.
* Each paper belongs to one track and, through it, to one conference. A paper's session is
  `paper.session_id` (NULL = not scheduled), which allows at most one session per paper.
* Emails are stored in lower case; phone numbers are 7-15 digits with an optional leading
  `+` (the app removes spaces, dashes and brackets). ORCID is optional, unique and must have
  the form `0000-0000-0000-000X`.
* `uploaded_at` is a timestamp without time zone, `session_date`/`start_time`/`end_time` are
  separate DATE and TIME columns; file locations are paths (no real uploads).
* Conferences, tracks, host institutions and labels are seeded and read-only in the web app;
  reviewer-pool memberships are edited through the reviewer profile of a user.
* Authentication is not implemented (not required). The reset endpoint is protected by a token.
* Averages in Part 2 are rounded to two decimals for display; counting and averaging are done
  in SQL over the populations the tasks specify (6.4 includes reviewers with zero reviews).
* Task 5.2 matches the phrase "machine learning" anywhere in the abstract, ignoring case
  (`ILIKE`); task 5.4 compares the expertise label exactly with `Databases`.
* Sample data dates: the three conferences take place in 2027; papers were submitted in
  September-October 2026 and reviews completed in October-November 2026.

## 10. Changes relative to the reference schema

No relation or attribute was added, removed or renamed. Additions are constraints only:
explicit constraint names, the optional composite foreign keys for coordinators and chairs,
the partial unique index for corresponding authors, `chk_paper_scheduled_only_if_accepted`,
the deadline-order CHECKs, lower-case/format checks for emails, phone numbers and ORCID,
not-blank checks for labels and text, UNIQUE(acronym), UNIQUE(conference_id, track name),
and indexes on foreign-key columns.

## 11. Sample data overview

* 12 users: author-only 2, 5, 6, 7, 8; reviewer-only 3, 9, 10, 12; both roles 1, 4, 11.
  Arman Armanov is user 1, Amina Aminova user 2.
* 3 conferences: 1 ACDB 2027 (Astana), 2 SRML 2027 (Almaty), 3 EIRW 2027 (Tashkent, no papers).
* 6 tracks (3 and 6 empty), 6 sessions (3 and 6 are empty Astana sessions, 5 is an empty
  Almaty session).
* 13 papers covering all five statuses: accepted 1, 2, 3, 9 (scheduled) and 4, 10 (not
  scheduled); rejected 7, 13; under review 8; submitted 11; withdrawn 5, 6 (Amina is the
  corresponding author) and 12 (Amina is a co-author only).
* 22 authorships (paper 3's corresponding author is in position 2), 31 keywords,
  19 versions (papers 1, 2, 3, 5, 9 have several; paper 2 has a gap), 16 completed reviews
  with review counts 5, 3, 3, 2, 2, 1 and 0 per reviewer.
