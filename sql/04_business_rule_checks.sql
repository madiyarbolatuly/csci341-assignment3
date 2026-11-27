-- =====================================================================
-- CSCI 341 Assignment 3
-- 04_business_rule_checks.sql : verifies that the Assignment 1 business
-- rules hold in the current data. Every row should report 0 violations.
-- (Read-only; safe to run at any time.)
-- =====================================================================

SELECT 'R1  user has neither an author nor a reviewer role' AS rule, COUNT(*) AS violations
FROM app_user u
WHERE NOT EXISTS (SELECT 1 FROM author a WHERE a.author_id = u.user_id)
  AND NOT EXISTS (SELECT 1 FROM reviewer r WHERE r.reviewer_id = u.user_id)
UNION ALL
SELECT 'R2  author without a research area', COUNT(*)
FROM author a
WHERE NOT EXISTS (SELECT 1 FROM author_research_area x WHERE x.author_id = a.author_id)
UNION ALL
SELECT 'R3  reviewer without an expertise label', COUNT(*)
FROM reviewer r
WHERE NOT EXISTS (SELECT 1 FROM reviewer_expertise x WHERE x.reviewer_id = r.reviewer_id)
UNION ALL
SELECT 'R4  paper without exactly one corresponding author', COUNT(*)
FROM paper p
WHERE (SELECT COUNT(*) FROM paper_author pa
       WHERE pa.paper_id = p.paper_id AND pa.is_corresponding) <> 1
UNION ALL
SELECT 'R5  paper without a keyword', COUNT(*)
FROM paper p
WHERE NOT EXISTS (SELECT 1 FROM paper_keyword k WHERE k.paper_id = p.paper_id)
UNION ALL
SELECT 'R6  paper without a version', COUNT(*)
FROM paper p
WHERE NOT EXISTS (SELECT 1 FROM paper_version v WHERE v.paper_id = p.paper_id)
UNION ALL
SELECT 'R7  author positions of a paper are not 1..n', COUNT(*)
FROM (SELECT paper_id
      FROM paper_author
      GROUP BY paper_id
      HAVING MIN(author_position) <> 1 OR MAX(author_position) <> COUNT(*)) gaps
UNION ALL
SELECT 'R8  conference without a host institution or a track', COUNT(*)
FROM conference c
WHERE NOT EXISTS (SELECT 1 FROM conference_host h WHERE h.conference_id = c.conference_id)
   OR NOT EXISTS (SELECT 1 FROM track t WHERE t.conference_id = c.conference_id)
UNION ALL
SELECT 'R9  track coordinator or session chair outside the reviewer pool', COUNT(*)
FROM (SELECT conference_id, coordinator_id AS reviewer_id FROM track
      UNION ALL
      SELECT conference_id, chair_id FROM conference_session) roles
WHERE NOT EXISTS (SELECT 1 FROM conference_reviewer cr
                  WHERE cr.conference_id = roles.conference_id
                    AND cr.reviewer_id = roles.reviewer_id)
UNION ALL
SELECT 'R10 session date outside the conference dates', COUNT(*)
FROM conference_session s
JOIN conference c ON c.conference_id = s.conference_id
WHERE s.session_date NOT BETWEEN c.start_date AND c.end_date
UNION ALL
SELECT 'R11 self-review (reviewer authored the paper)', COUNT(*)
FROM review rv
JOIN paper_author pa ON pa.paper_id = rv.paper_id AND pa.author_id = rv.reviewer_id
UNION ALL
SELECT 'R12 review by a reviewer outside the paper''s conference pool', COUNT(*)
FROM review rv
JOIN paper p ON p.paper_id = rv.paper_id
JOIN track t ON t.track_id = p.track_id
WHERE NOT EXISTS (SELECT 1 FROM conference_reviewer cr
                  WHERE cr.conference_id = t.conference_id
                    AND cr.reviewer_id = rv.reviewer_id)
UNION ALL
SELECT 'R13 scheduled paper not accepted or in another conference', COUNT(*)
FROM paper p
JOIN conference_session s ON s.session_id = p.session_id
JOIN track t ON t.track_id = p.track_id
WHERE p.status <> 'accepted' OR s.conference_id <> t.conference_id
UNION ALL
SELECT 'R14 paper submitted after its conference submission deadline', COUNT(*)
FROM paper p
JOIN track t ON t.track_id = p.track_id
JOIN conference c ON c.conference_id = t.conference_id
WHERE p.submission_date > c.submission_deadline
UNION ALL
SELECT 'R15 review dated before submission or after the review deadline', COUNT(*)
FROM review rv
JOIN paper p ON p.paper_id = rv.paper_id
JOIN track t ON t.track_id = p.track_id
JOIN conference c ON c.conference_id = t.conference_id
WHERE rv.review_submission_date < p.submission_date
   OR rv.review_submission_date > c.review_deadline
UNION ALL
SELECT 'R16 version uploaded before the paper was submitted', COUNT(*)
FROM paper_version v
JOIN paper p ON p.paper_id = v.paper_id
WHERE v.uploaded_at::date < p.submission_date;
