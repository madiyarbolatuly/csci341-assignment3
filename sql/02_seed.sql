-- =====================================================================
-- CSCI 341 Assignment 3 - Research Conference and Paper Review System
-- 02_seed.sql : fictional sample data (run after 01_schema.sql)
--
-- Coverage of the sample-data requirements (see README for details):
--   12 users: author-only (2,5,6,7,8), reviewer-only (3,9,10,12), both (1,4,11)
--   3 conferences: 1 = Astana, 2 = Almaty, 3 = Tashkent (no papers)
--   13 papers with all five statuses, 19 versions, 16 completed reviews
--   empty tracks 3 and 6, empty Astana sessions 3 and 6, empty Almaty session 5
--   reviewer 12 has no reviews; accepted papers 4 and 10 have no session
--   Amina Aminova (user 2) is corresponding author of withdrawn papers 5 and 6
-- =====================================================================

-- ---------------------------------------------------------------------
-- Users
-- ---------------------------------------------------------------------
INSERT INTO app_user (user_id, given_name, surname, email, affiliation, country, phone_number) VALUES
 (1,  'Arman',  'Armanov',   'arman.armanov@example.com',   'Astana Tech Institute',         'Kazakhstan', '+77010000001'),
 (2,  'Amina',  'Aminova',   'amina.aminova@example.com',   'Steppe University',             'Kazakhstan', '+77010000002'),
 (3,  'Dana',   'Bekova',    'dana.bekova@example.com',     'Steppe University',             'Kazakhstan', '+77010000003'),
 (4,  'Timur',  'Sadykov',   'timur.sadykov@example.com',   'Almaty Institute of Computing', 'Kazakhstan', '+77010000004'),
 (5,  'Aliya',  'Kassymova', 'aliya.kassymova@example.com', 'Astana Tech Institute',         'Kazakhstan', '+77010000005'),
 (6,  'Nurlan', 'Abenov',    'nurlan.abenov@example.com',   'Caspian Polytechnic',           'Kazakhstan', '+77010000006'),
 (7,  'Elena',  'Kim',       'elena.kim@example.com',       'Tashkent Data Academy',         'Uzbekistan', '+998900000007'),
 (8,  'Yerlan', 'Seitkali',  'yerlan.seitkali@example.com', 'Almaty Institute of Computing', 'Kazakhstan', '+77010000008'),
 (9,  'Saule',  'Ermekova',  'saule.ermekova@example.com',  'Steppe University',             'Kazakhstan', '+77010000009'),
 (10, 'Ivan',   'Petrov',    'ivan.petrov@example.com',     'Novosibirsk Systems Lab',       'Russia',     '+79130000010'),
 (11, 'Madina', 'Ospanova',  'madina.ospanova@example.com', 'Almaty Institute of Computing', 'Kazakhstan', '+77010000011'),
 (12, 'Bolat',  'Zhunusov',  'bolat.zhunusov@example.com',  'Bishkek Polytechnic',           'Kyrgyzstan', '+996555000012');

-- Author role (ORCID is optional: users 7 and 8 have none)
INSERT INTO author (author_id, orcid) VALUES
 (1,  '0000-0002-4417-3013'),
 (2,  '0000-0001-9123-4571'),
 (4,  '0000-0003-1840-2262'),
 (5,  '0000-0002-7741-0054'),
 (6,  '0000-0001-5532-8693'),
 (7,  NULL),
 (8,  NULL),
 (11, '0000-0003-0098-1147');

INSERT INTO author_research_area (author_id, area_label) VALUES
 (1,  'Databases'),                   (1,  'Query Optimization'),
 (2,  'Databases'),                   (2,  'Machine Learning'),
 (4,  'Machine Learning'),            (4,  'Data Engineering'),
 (5,  'Databases'),                   (5,  'Machine Learning'),
 (6,  'Databases'),                   (6,  'Information Retrieval'),
 (7,  'Machine Learning'),            (7,  'Computer Vision'),
 (8,  'Computer Vision'),             (8,  'Remote Sensing'),
 (11, 'Natural Language Processing'), (11, 'Machine Learning');

-- Reviewer role (reviewer 12 has 0 years of experience and will have no reviews)
INSERT INTO reviewer (reviewer_id, years_experience) VALUES
 (1, 4), (3, 6), (4, 2), (9, 8), (10, 10), (11, 5), (12, 0);

INSERT INTO reviewer_expertise (reviewer_id, area_label) VALUES
 (1,  'Databases'),             (1,  'Query Optimization'),
 (3,  'Databases'),             (3,  'Data Integration'),
 (4,  'Databases'),             (4,  'Machine Learning'),
 (9,  'Information Retrieval'), (9,  'Natural Language Processing'),
 (10, 'Databases'),             (10, 'Distributed Systems'),
 (11, 'Machine Learning'),      (11, 'Computer Vision'),
 (12, 'Software Engineering');

-- ---------------------------------------------------------------------
-- Conferences, host institutions and reviewer pools
-- ---------------------------------------------------------------------
INSERT INTO conference (conference_id, name, acronym, description, city, country,
                        start_date, end_date, submission_deadline, review_deadline) VALUES
 (1, 'Astana Conference on Database Systems', 'ACDB 2027',
     'Annual conference on the design, implementation and optimization of database management systems.',
     'Astana', 'Kazakhstan', '2027-06-14', '2027-06-16', '2026-09-30', '2026-12-15'),
 (2, 'Silk Road Symposium on Machine Learning', 'SRML 2027',
     'Symposium on machine learning research and applications across Central Asia.',
     'Almaty', 'Kazakhstan', '2027-05-19', '2027-05-21', '2026-10-15', '2026-12-20'),
 (3, 'Eurasian Information Retrieval Workshop', 'EIRW 2027',
     'Workshop on search engines, ranking and information access for Eurasian languages.',
     'Tashkent', 'Uzbekistan', '2027-04-08', '2027-04-09', '2027-01-15', '2027-02-28');

INSERT INTO conference_host (conference_id, host_name) VALUES
 (1, 'Astana Tech Institute'),
 (1, 'Steppe University'),
 (2, 'Almaty Institute of Computing'),
 (3, 'Tashkent Data Academy');

INSERT INTO conference_reviewer (conference_id, reviewer_id) VALUES
 (1, 1), (1, 3), (1, 4), (1, 9), (1, 12),
 (2, 3), (2, 4), (2, 10), (2, 11),
 (3, 1), (3, 9);

-- ---------------------------------------------------------------------
-- Tracks (3 and 6 are empty) and sessions (3, 5 and 6 are empty)
-- ---------------------------------------------------------------------
INSERT INTO track (track_id, conference_id, name, description, research_area, coordinator_id) VALUES
 (1, 1, 'Query Processing and Optimization',   'Query optimization, cost models and execution engines.',     'Databases',                   3),
 (2, 1, 'Data Management for Machine Learning', 'Systems support for training and serving learned models.',   'Machine Learning',            1),
 (3, 1, 'Data Privacy and Security',            'Access control, privacy and secure query processing.',        'Security',                    9),
 (4, 2, 'Deep Learning Applications',           'Applied deep learning for vision, health and agriculture.',   'Machine Learning',            11),
 (5, 2, 'Language Models and Retrieval',        'Language models, retrieval and question answering.',          'Natural Language Processing', 10),
 (6, 3, 'Search and Ranking',                   'Ranking models, evaluation and search interfaces.',           'Information Retrieval',       1);

INSERT INTO conference_session (session_id, conference_id, title, session_date, start_time, end_time, room_label, chair_id) VALUES
 (1, 1, 'Query Optimization I',              '2027-06-14', '10:00', '11:30', 'Hall A',       3),
 (2, 1, 'Machine Learning for Data Systems', '2027-06-15', '14:00', '15:30', 'Hall B',       9),
 (3, 1, 'Late-Breaking Results',             '2027-06-16', '09:00', '10:00', 'Room 101',     12),
 (4, 2, 'Deep Learning in Practice',         '2027-05-20', '11:00', '12:30', 'Auditorium 1', 10),
 (5, 2, 'Retrieval and Language',            '2027-05-21', '15:00', '16:00', 'Auditorium 2', 11),
 (6, 1, 'Industry Talks',                    '2027-06-16', '13:00', '14:00', 'Hall A',       4);

-- ---------------------------------------------------------------------
-- Papers (conference 1: papers 1-8, conference 2: papers 9-13)
-- ---------------------------------------------------------------------
INSERT INTO paper (paper_id, track_id, title, abstract, submission_date, status, session_id) VALUES
 (1, 1, 'Learned Cardinality Estimation for Adaptive Join Ordering',
     'Join ordering decisions depend on accurate cardinality estimates, which classical histograms often miss for correlated predicates. We train lightweight machine learning models on query feedback and plug them into a cost-based optimizer that re-plans joins adaptively. On the JOB benchmark the approach reduces median query latency by 31 percent.',
     '2026-09-12', 'accepted', 1),
 (2, 1, 'Cost-Based Optimization of Recursive SQL Queries',
     'Recursive common table expressions are increasingly used for graph analytics inside relational systems, yet most optimizers treat them as black boxes. We introduce cost-based rewrites that push selections into the recursive step and choose between semi-naive and delta-driven evaluation. Experiments on social-network graphs show up to 4x speedups.',
     '2026-09-20', 'accepted', 1),
 (3, 2, 'Feature Stores as Materialized Relational Views',
     'Machine Learning pipelines repeatedly recompute the same features from operational data. We model a feature store as a set of incrementally maintained materialized views and show how view maintenance keeps training and serving features consistent with low overhead.',
     '2026-09-25', 'accepted', 2),
 (4, 2, 'Benchmarking Vector Databases for Retrieval-Augmented Generation',
     'Vector databases are now a core component of retrieval-augmented generation systems. We benchmark five open-source engines on recall, latency and update throughput under realistic document churn and identify the index structures that degrade most under frequent updates.',
     '2026-09-28', 'accepted', NULL),
 (5, 1, 'Reinforcement Learning for Automatic Index Selection',
     'Choosing secondary indexes for a changing workload is a combinatorial problem. We frame index selection as a sequential decision process and train a reinforcement learning agent that recommends index additions and removals within a storage budget.',
     '2026-09-15', 'withdrawn', NULL),
 (6, 2, 'Privacy-Preserving Data Cleaning with Machine Learning',
     'Machine learning models can detect and repair dirty records, but training them usually requires access to raw sensitive values. We combine differential privacy with active learning so that data owners can clean tables without revealing individual records to the cleaning service.',
     '2026-09-29', 'withdrawn', NULL),
 (7, 1, 'Adaptive Indexing for Mixed Transactional and Analytical Workloads',
     'Hybrid transactional and analytical processing systems must serve point lookups and large scans on the same data. We propose an adaptive indexing scheme that incrementally reorganizes column segments as a side effect of query processing.',
     '2026-09-18', 'rejected', NULL),
 (8, 2, 'Data Versioning for Reproducible Model Training',
     'Reproducing machine learning experiments requires knowing exactly which version of each dataset was used. We present a lightweight versioning layer on top of PostgreSQL that records dataset snapshots and links them to training runs.',
     '2026-09-30', 'under review', NULL),
 (9, 4, 'Lightweight Convolutional Networks for Satellite Crop Monitoring',
     'We design compact convolutional networks for classifying crop types from multispectral satellite images of northern Kazakhstan. The deep learning models run on low-power edge devices while matching the accuracy of much larger baselines.',
     '2026-10-05', 'accepted', 4),
 (10, 4, 'Self-Supervised Pretraining for Medical Image Segmentation',
     'Labelled medical images are scarce and expensive. We show that self-supervised pretraining on unlabelled CT scans improves segmentation of liver lesions when only a few hundred annotated scans are available.',
     '2026-10-10', 'accepted', NULL),
 (11, 5, 'Retrieval-Augmented Question Answering for Kazakh',
     'Kazakh is a low-resource language for open-domain question answering. We build a retrieval-augmented pipeline over Kazakh Wikipedia and compare it with answering through machine translation of English resources.',
     '2026-10-14', 'submitted', NULL),
 (12, 5, 'Cross-Lingual Dense Retrieval for Central Asian Languages',
     'Dense retrievers trained on English transfer poorly to Turkic languages. We study cross-lingual training strategies for Kazakh, Kyrgyz and Uzbek and release a new evaluation collection of 3000 queries.',
     '2026-10-12', 'withdrawn', NULL),
 (13, 5, 'Prompt Sensitivity in Small Language Models',
     'Small language models are attractive for on-device use, but their outputs can change drastically after minor prompt edits. We measure prompt sensitivity across six models and propose a calibration method that reduces variance in task accuracy.',
     '2026-10-08', 'rejected', NULL);

-- Authorship: exactly one corresponding author per paper (paper 3: position 2)
INSERT INTO paper_author (paper_id, author_id, author_position, is_corresponding) VALUES
 (1, 1, 1, TRUE),   (1, 5, 2, FALSE),
 (2, 6, 1, TRUE),   (2, 1, 2, FALSE),
 (3, 4, 1, FALSE),  (3, 7, 2, TRUE),   (3, 5, 3, FALSE),
 (4, 7, 1, TRUE),
 (5, 2, 1, TRUE),   (5, 6, 2, FALSE),
 (6, 2, 1, TRUE),
 (7, 8, 1, TRUE),   (7, 2, 2, FALSE),
 (8, 5, 1, TRUE),   (8, 11, 2, FALSE),
 (9, 4, 1, TRUE),   (9, 8, 2, FALSE),
 (10, 7, 1, TRUE),
 (11, 2, 1, TRUE),
 (12, 6, 1, TRUE),  (12, 2, 2, FALSE),
 (13, 11, 1, TRUE);

INSERT INTO paper_keyword (paper_id, keyword) VALUES
 (1, 'query optimization'),  (1, 'cardinality estimation'), (1, 'machine learning'),
 (2, 'recursive queries'),   (2, 'SQL'),                    (2, 'query optimization'),
 (3, 'feature stores'),      (3, 'materialized views'),     (3, 'machine learning'),
 (4, 'vector databases'),    (4, 'benchmarking'),           (4, 'retrieval-augmented generation'),
 (5, 'index selection'),     (5, 'reinforcement learning'),
 (6, 'data cleaning'),       (6, 'privacy'),
 (7, 'indexing'),            (7, 'HTAP'),
 (8, 'data versioning'),     (8, 'reproducibility'),
 (9, 'computer vision'),     (9, 'remote sensing'),         (9, 'agriculture'),
 (10, 'medical imaging'),    (10, 'self-supervised learning'),
 (11, 'question answering'), (11, 'Kazakh language'),
 (12, 'dense retrieval'),    (12, 'cross-lingual retrieval'),
 (13, 'language models'),    (13, 'prompt engineering');

-- Versions: identified by (paper_id, version_no); paper 2 has a gap (1, 3)
INSERT INTO paper_version (paper_id, version_no, file_location, uploaded_at, change_note) VALUES
 (1, 1, 'storage/papers/P0001/v1.pdf', '2026-09-12 10:15:00', 'Initial submission'),
 (1, 2, 'storage/papers/P0001/v2.pdf', '2026-09-26 18:40:00', 'Fixed typos and clarified Section 4'),
 (1, 3, 'storage/papers/P0001/v3.pdf', '2026-11-20 09:05:00', 'Camera-ready version'),
 (2, 1, 'storage/papers/P0002/v1.pdf', '2026-09-20 14:00:00', 'Initial submission'),
 (2, 3, 'storage/papers/P0002/v3.pdf', '2026-11-18 16:30:00', 'Camera-ready version'),
 (3, 1, 'storage/papers/P0003/v1.pdf', '2026-09-25 11:20:00', 'Initial submission'),
 (3, 2, 'storage/papers/P0003/v2.pdf', '2026-11-19 12:00:00', 'Camera-ready version'),
 (4, 1, 'storage/papers/P0004/v1.pdf', '2026-09-28 08:45:00', NULL),
 (5, 1, 'storage/papers/P0005/v1.pdf', '2026-09-15 17:10:00', 'Initial submission'),
 (5, 2, 'storage/papers/P0005/v2.pdf', '2026-09-29 13:25:00', 'Added experiments on TPC-H'),
 (6, 1, 'storage/papers/P0006/v1.pdf', '2026-09-29 22:50:00', 'Initial submission'),
 (7, 1, 'storage/papers/P0007/v1.pdf', '2026-09-18 09:30:00', 'Initial submission'),
 (8, 1, 'storage/papers/P0008/v1.pdf', '2026-09-30 23:15:00', 'Initial submission'),
 (9, 1, 'storage/papers/P0009/v1.pdf', '2026-10-05 15:00:00', 'Initial submission'),
 (9, 2, 'storage/papers/P0009/v2.pdf', '2026-11-21 10:10:00', 'Camera-ready version'),
 (10, 1, 'storage/papers/P0010/v1.pdf', '2026-10-10 19:05:00', NULL),
 (11, 1, 'storage/papers/P0011/v1.pdf', '2026-10-14 21:40:00', 'Initial submission'),
 (12, 1, 'storage/papers/P0012/v1.pdf', '2026-10-12 16:55:00', 'Initial submission'),
 (13, 1, 'storage/papers/P0013/v1.pdf', '2026-10-08 12:35:00', 'Initial submission');

-- ---------------------------------------------------------------------
-- Completed reviews. Review counts per reviewer: 3 -> 5, 1 -> 3, 9 -> 3,
-- 10 -> 2, 11 -> 2, 4 -> 1, 12 -> 0 (average 16 / 7 = 2.29).
-- No reviewer reviews a paper they authored, and every reviewer belongs
-- to the reviewer pool of the paper's conference.
-- ---------------------------------------------------------------------
INSERT INTO review (review_id, paper_id, reviewer_id, overall_score, recommendation,
                    comments_for_authors, confidential_comments, review_submission_date) VALUES
 (1,  1, 3,  5, 'accept', 'Clear motivation and convincing experiments on JOB.', NULL, '2026-10-20'),
 (2,  1, 9,  4, 'accept', 'Solid work. Please discuss the cost of retraining the estimator.', 'Novelty is moderate but execution is strong.', '2026-10-24'),
 (3,  2, 3,  4, 'accept', 'Useful rewrites. The cost model assumptions need more justification.', NULL, '2026-10-22'),
 (4,  2, 4,  4, 'accept', 'Good experimental section. Consider adding a comparison with Datalog engines.', NULL, '2026-10-28'),
 (5,  3, 1,  5, 'accept', 'Elegant connection between feature stores and view maintenance.', NULL, '2026-10-25'),
 (6,  3, 3,  4, 'accept', 'Well written. The consistency guarantees could be stated more formally.', NULL, '2026-10-30'),
 (7,  4, 1,  4, 'accept', 'Timely benchmark. Please release the workload generator.', NULL, '2026-10-27'),
 (8,  5, 9,  2, 'reject', 'The reward design is not well motivated and baselines are missing.', 'Similar to prior RL index tuners.', '2026-10-19'),
 (9,  7, 3,  2, 'reject', 'The evaluation does not isolate the benefit of adaptivity.', NULL, '2026-10-21'),
 (10, 7, 1,  1, 'reject', 'Related work on database cracking is not discussed.', 'Main idea overlaps strongly with database cracking.', '2026-10-23'),
 (11, 8, 9,  3, 'accept', 'Practical system. The storage overhead analysis should be extended.', NULL, '2026-11-02'),
 (12, 9, 11, 5, 'accept', 'Strong results on a dataset of real regional importance.', NULL, '2026-11-05'),
 (13, 9, 10, 4, 'accept', 'Good accuracy and efficiency trade-off. Report energy measurements.', NULL, '2026-11-07'),
 (14, 10, 11, 4, 'accept', 'Convincing low-label results. Add an ablation on augmentation choices.', NULL, '2026-11-06'),
 (15, 13, 10, 2, 'reject', 'The calibration method is evaluated on too few tasks.', NULL, '2026-11-08'),
 (16, 13, 3,  1, 'reject', 'Claims are not supported by the reported variance numbers.', 'Recommend resubmission to a workshop.', '2026-11-09');

-- ---------------------------------------------------------------------
-- Move the identity sequences past the explicitly inserted keys so that
-- rows created later by the web application get fresh ids.
-- ---------------------------------------------------------------------
SELECT setval(pg_get_serial_sequence('app_user', 'user_id'), (SELECT MAX(user_id) FROM app_user));
SELECT setval(pg_get_serial_sequence('conference', 'conference_id'), (SELECT MAX(conference_id) FROM conference));
SELECT setval(pg_get_serial_sequence('track', 'track_id'), (SELECT MAX(track_id) FROM track));
SELECT setval(pg_get_serial_sequence('conference_session', 'session_id'), (SELECT MAX(session_id) FROM conference_session));
SELECT setval(pg_get_serial_sequence('paper', 'paper_id'), (SELECT MAX(paper_id) FROM paper));
SELECT setval(pg_get_serial_sequence('review', 'review_id'), (SELECT MAX(review_id) FROM review));
