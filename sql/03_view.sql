-- =====================================================================
-- CSCI 341 Assignment 3 - Task 8
-- 03_view.sql : accepted_paper_schedule (an ordinary view, not a table)
--
-- One row per paper assigned to a session. Accepted papers without a
-- session have paper.session_id IS NULL and are removed by the inner join
-- with conference_session. The corresponding author is joined with a LEFT
-- JOIN; the partial unique index uq_paper_one_corresponding_author
-- guarantees at most one match, so the join never duplicates a paper.
-- Ordering is applied when the view is queried.
-- =====================================================================

CREATE OR REPLACE VIEW accepted_paper_schedule AS
SELECT p.paper_id,
       p.title                            AS paper_title,
       c.conference_id,
       c.acronym                          AS conference_acronym,
       t.name                             AS track_name,
       s.session_id,
       s.title                            AS session_title,
       s.session_date,
       s.start_time,
       s.end_time,
       s.room_label,
       ch.given_name || ' ' || ch.surname AS chair_full_name,
       ca.given_name || ' ' || ca.surname AS corresponding_author_name,
       ca.email                           AS corresponding_author_email
FROM paper p
JOIN conference_session s ON s.session_id = p.session_id
JOIN conference c         ON c.conference_id = s.conference_id
JOIN track t              ON t.track_id = p.track_id
JOIN app_user ch          ON ch.user_id = s.chair_id
LEFT JOIN paper_author pa ON pa.paper_id = p.paper_id
                         AND pa.is_corresponding
LEFT JOIN app_user ca     ON ca.user_id = pa.author_id
WHERE p.status = 'accepted';
