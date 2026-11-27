# Video plan (about 10 minutes) and demo steps

The assignment asks for Parts 1, 2 and 3 in this order. Timings are a guide.

## Before recording

* Wake the deployed app: open `https://<service>.onrender.com/docs` a minute in advance
  (free instances sleep after 15 minutes).
* Start from the seed data: `POST /admin/reset-database` with your `X-Reset-Token`
  (or skip this if nothing was changed since deployment).
* Have a terminal in the project folder with `DATABASE_URL` pointing at a **local** database.

## 0:00-0:30 Introduction

Team members, stack (PostgreSQL 16, Python, SQLAlchemy 2, FastAPI), what the system manages.

## 0:30-2:30 Part 1 - database creation and population

1. Show `sql/01_schema.sql` briefly: a composite key (`paper_version`), a CHECK
   (`chk_review_score_range`, `chk_paper_status`), `ON DELETE CASCADE` from `paper`, the
   composite FK `fk_session_chair_in_pool`, the partial unique index for corresponding authors.
2. Run `python part2/run_part2.py`.
3. In the output (or `part2/part2_output.txt`): **TASK 1** constraint list from the catalog,
   **TASK 2** row counts of all 15 tables and the business-rule table with all zeros.

## 2:30-6:00 Part 2 - numbered queries

Scroll through `part2/part2_output.txt`, pausing on:

* **3.1** before / after / rollback of Arman's phone (identified by email).
* **3.2** the single `CASE` update: Astana +7 days, others +3.
* **4.1** dependent-row counts before and after the delete (cascade), users/tracks/conferences
  unchanged, Amina's other papers kept, then rollback.
* **4.2** sessions 3 and 6 deleted, non-empty and Almaty sessions kept.
* **5.1-5.4**, **6.1-6.4** (point at the zero rows for empty track / reviewer / conference and
  the 2.29 average in 6.4), **7** (80.00, 66.67, NULL), **8** (view rows; papers 4 and 10 are
  not in the view; `table_type = VIEW`).

## 6:00-9:30 Part 3 - deployed application

Open `/docs`. For each request: **Try it out → choose the example → (fill the path id) → Execute**.

| # | Endpoint | Example / path id | Expected |
|---|---|---|---|
| 1 | `POST /users` | *Valid: new user with both roles* | 201, note the `user_id` (13) |
| 2 | `PATCH /users/{user_id}` | id 13, *Valid: change the phone number* | 200 |
| 3 | `GET /users/{user_id}` | 13 | profiles, pool `[1]` |
| 4 | `DELETE /users/{user_id}` | 1 | 409 `user_in_use` (Arman authored papers, wrote reviews) |
| 5 | `POST /papers` | *Valid: new submitted paper* | 201, note `paper_id` (14) |
| 6 | `PATCH /papers/{paper_id}` | 4, *Valid: replace authors and keywords* | 200 |
| 7 | `POST /papers/{paper_id}/versions` | 4, default body | 201, `current_version_no` 2 |
| 8 | `DELETE /papers/{paper_id}` | 14 | 200 with cascaded row counts |
| 9 | `POST /reviews` | *Valid: Dana reviews paper 4* | 201, note `review_id` (17) |
| 10 | `PATCH /reviews/{review_id}` | 17, *Valid: change the score* | 200 |
| 11 | `DELETE /reviews/{review_id}` | 17 | 200 |
| 12 | `POST /reviews` | *Rejected: self-review - Arman reviews his own paper 1* | **409 self_review_rejected** |
| 13 | `PATCH /papers/{paper_id}` | 4, *Rejected: add Arman as author of paper 4* | **409 self_review_rejected** (authorship change) |
| 14 | `POST /sessions` | *Valid: new ACDB session* | 201, note `session_id` (7) |
| 15 | `PATCH /sessions/{session_id}` | 7, *Valid: change title and room* | 200 |
| 16 | `DELETE /sessions/{session_id}` | 7 | 200 |
| 17 | `PATCH /papers/{paper_id}` | 4, *Rejected: paper 4 (ACDB) into session 4 of SRML* | **409 invalid_session_assignment** |
| 18 | `PATCH /papers/{paper_id}` | 8, *Rejected: schedule paper 8, under review* | **409 invalid_session_assignment** |
| 19 | `PATCH /papers/{paper_id}` | 1, *Rejected: reject paper 1 while it is scheduled* | **409 invalid_session_assignment** |
| 20 | `PATCH /papers/{paper_id}` | 4, *Valid: schedule accepted paper 4 in session 3* | 200, then `GET /schedule` shows paper 4 |
| 21 | `POST /reviews` | *Rejected: overall_score 7* and *Dana already reviewed paper 1* | 422 CHECK / 409 UNIQUE with constraint names |

The ids in brackets assume you start from the seed data.

## 9:30-10:00 Wrap-up

Restore the seed data with `POST /admin/reset-database` so graders start from a known state.
