--
-- PostgreSQL database dump
--

\restrict K6d2Iugl2AlWkuZpF2WljaU9fImhtRjA6RSAJintd6xoLkLxFRI74jSGF3CJ8WQ

-- Dumped from database version 16.15 (Ubuntu 16.15-0ubuntu0.24.04.1)
-- Dumped by pg_dump version 16.15 (Ubuntu 16.15-0ubuntu0.24.04.1)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: app_user; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.app_user (
    user_id integer NOT NULL,
    given_name character varying(100) NOT NULL,
    surname character varying(100) NOT NULL,
    email character varying(254) NOT NULL,
    affiliation character varying(200) NOT NULL,
    country character varying(100) NOT NULL,
    phone_number character varying(20) NOT NULL,
    CONSTRAINT chk_app_user_email_format CHECK (((email)::text ~ '^[^@\s]+@[^@\s]+\.[^@\s]+$'::text)),
    CONSTRAINT chk_app_user_email_lowercase CHECK (((email)::text = lower((email)::text))),
    CONSTRAINT chk_app_user_names_not_blank CHECK (((btrim((given_name)::text) <> ''::text) AND (btrim((surname)::text) <> ''::text))),
    CONSTRAINT chk_app_user_phone_format CHECK (((phone_number)::text ~ '^\+?[0-9]{7,15}$'::text))
);


--
-- Name: conference; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.conference (
    conference_id integer NOT NULL,
    name character varying(200) NOT NULL,
    acronym character varying(30) NOT NULL,
    description text NOT NULL,
    city character varying(100) NOT NULL,
    country character varying(100) NOT NULL,
    start_date date NOT NULL,
    end_date date NOT NULL,
    submission_deadline date NOT NULL,
    review_deadline date NOT NULL,
    CONSTRAINT chk_conference_end_not_before_start CHECK ((end_date >= start_date)),
    CONSTRAINT chk_conference_review_before_start CHECK ((review_deadline <= start_date)),
    CONSTRAINT chk_conference_submission_before_review CHECK ((submission_deadline <= review_deadline))
);


--
-- Name: conference_session; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.conference_session (
    session_id integer NOT NULL,
    conference_id integer NOT NULL,
    title character varying(200) NOT NULL,
    session_date date NOT NULL,
    start_time time(0) without time zone NOT NULL,
    end_time time(0) without time zone NOT NULL,
    room_label character varying(50) NOT NULL,
    chair_id integer NOT NULL,
    CONSTRAINT chk_session_end_after_start CHECK ((end_time > start_time))
);


--
-- Name: paper; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.paper (
    paper_id integer NOT NULL,
    track_id integer NOT NULL,
    title character varying(300) NOT NULL,
    abstract text NOT NULL,
    submission_date date DEFAULT CURRENT_DATE NOT NULL,
    status character varying(20) DEFAULT 'submitted'::character varying NOT NULL,
    session_id integer,
    CONSTRAINT chk_paper_scheduled_only_if_accepted CHECK (((session_id IS NULL) OR ((status)::text = 'accepted'::text))),
    CONSTRAINT chk_paper_status CHECK (((status)::text = ANY ((ARRAY['submitted'::character varying, 'under review'::character varying, 'accepted'::character varying, 'rejected'::character varying, 'withdrawn'::character varying])::text[]))),
    CONSTRAINT chk_paper_title_not_blank CHECK ((btrim((title)::text) <> ''::text))
);


--
-- Name: paper_author; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.paper_author (
    paper_id integer NOT NULL,
    author_id integer NOT NULL,
    author_position integer NOT NULL,
    is_corresponding boolean DEFAULT false NOT NULL,
    CONSTRAINT chk_pa_position_positive CHECK ((author_position > 0))
);


--
-- Name: track; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.track (
    track_id integer NOT NULL,
    conference_id integer NOT NULL,
    name character varying(200) NOT NULL,
    description text NOT NULL,
    research_area character varying(100) NOT NULL,
    coordinator_id integer NOT NULL
);


--
-- Name: accepted_paper_schedule; Type: VIEW; Schema: public; Owner: -
--

CREATE VIEW public.accepted_paper_schedule AS
 SELECT p.paper_id,
    p.title AS paper_title,
    c.conference_id,
    c.acronym AS conference_acronym,
    t.name AS track_name,
    s.session_id,
    s.title AS session_title,
    s.session_date,
    s.start_time,
    s.end_time,
    s.room_label,
    (((ch.given_name)::text || ' '::text) || (ch.surname)::text) AS chair_full_name,
    (((ca.given_name)::text || ' '::text) || (ca.surname)::text) AS corresponding_author_name,
    ca.email AS corresponding_author_email
   FROM ((((((public.paper p
     JOIN public.conference_session s ON ((s.session_id = p.session_id)))
     JOIN public.conference c ON ((c.conference_id = s.conference_id)))
     JOIN public.track t ON ((t.track_id = p.track_id)))
     JOIN public.app_user ch ON ((ch.user_id = s.chair_id)))
     LEFT JOIN public.paper_author pa ON (((pa.paper_id = p.paper_id) AND pa.is_corresponding)))
     LEFT JOIN public.app_user ca ON ((ca.user_id = pa.author_id)))
  WHERE ((p.status)::text = 'accepted'::text);


--
-- Name: app_user_user_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.app_user ALTER COLUMN user_id ADD GENERATED BY DEFAULT AS IDENTITY (
    SEQUENCE NAME public.app_user_user_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: author; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.author (
    author_id integer NOT NULL,
    orcid character varying(19),
    CONSTRAINT chk_author_orcid_format CHECK (((orcid)::text ~ '^[0-9]{4}-[0-9]{4}-[0-9]{4}-[0-9]{3}[0-9X]$'::text))
);


--
-- Name: author_research_area; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.author_research_area (
    author_id integer NOT NULL,
    area_label character varying(100) NOT NULL,
    CONSTRAINT chk_ara_label_not_blank CHECK ((btrim((area_label)::text) <> ''::text))
);


--
-- Name: conference_conference_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.conference ALTER COLUMN conference_id ADD GENERATED BY DEFAULT AS IDENTITY (
    SEQUENCE NAME public.conference_conference_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: conference_host; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.conference_host (
    conference_id integer NOT NULL,
    host_name character varying(200) NOT NULL,
    CONSTRAINT chk_ch_host_not_blank CHECK ((btrim((host_name)::text) <> ''::text))
);


--
-- Name: conference_reviewer; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.conference_reviewer (
    conference_id integer NOT NULL,
    reviewer_id integer NOT NULL
);


--
-- Name: conference_session_session_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.conference_session ALTER COLUMN session_id ADD GENERATED BY DEFAULT AS IDENTITY (
    SEQUENCE NAME public.conference_session_session_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: paper_keyword; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.paper_keyword (
    paper_id integer NOT NULL,
    keyword character varying(100) NOT NULL,
    CONSTRAINT chk_pk_keyword_not_blank CHECK ((btrim((keyword)::text) <> ''::text))
);


--
-- Name: paper_paper_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.paper ALTER COLUMN paper_id ADD GENERATED BY DEFAULT AS IDENTITY (
    SEQUENCE NAME public.paper_paper_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: paper_version; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.paper_version (
    paper_id integer NOT NULL,
    version_no integer NOT NULL,
    file_location character varying(500) NOT NULL,
    uploaded_at timestamp(0) without time zone DEFAULT LOCALTIMESTAMP(0) NOT NULL,
    change_note text,
    CONSTRAINT chk_pv_file_location_not_blank CHECK ((btrim((file_location)::text) <> ''::text)),
    CONSTRAINT chk_pv_version_positive CHECK ((version_no > 0))
);


--
-- Name: review; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.review (
    review_id integer NOT NULL,
    paper_id integer NOT NULL,
    reviewer_id integer NOT NULL,
    overall_score integer NOT NULL,
    recommendation character varying(10) NOT NULL,
    comments_for_authors text NOT NULL,
    confidential_comments text,
    review_submission_date date DEFAULT CURRENT_DATE NOT NULL,
    CONSTRAINT chk_review_comments_not_blank CHECK ((btrim(comments_for_authors) <> ''::text)),
    CONSTRAINT chk_review_recommendation CHECK (((recommendation)::text = ANY ((ARRAY['accept'::character varying, 'reject'::character varying])::text[]))),
    CONSTRAINT chk_review_score_range CHECK (((overall_score >= 1) AND (overall_score <= 5)))
);


--
-- Name: review_review_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.review ALTER COLUMN review_id ADD GENERATED BY DEFAULT AS IDENTITY (
    SEQUENCE NAME public.review_review_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: reviewer; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.reviewer (
    reviewer_id integer NOT NULL,
    years_experience integer NOT NULL,
    CONSTRAINT chk_reviewer_experience_nonnegative CHECK ((years_experience >= 0))
);


--
-- Name: reviewer_expertise; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.reviewer_expertise (
    reviewer_id integer NOT NULL,
    area_label character varying(100) NOT NULL,
    CONSTRAINT chk_re_label_not_blank CHECK ((btrim((area_label)::text) <> ''::text))
);


--
-- Name: track_track_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.track ALTER COLUMN track_id ADD GENERATED BY DEFAULT AS IDENTITY (
    SEQUENCE NAME public.track_track_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Data for Name: app_user; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.app_user (user_id, given_name, surname, email, affiliation, country, phone_number) VALUES (1, 'Arman', 'Armanov', 'arman.armanov@example.com', 'Astana Tech Institute', 'Kazakhstan', '+77010000001');
INSERT INTO public.app_user (user_id, given_name, surname, email, affiliation, country, phone_number) VALUES (2, 'Amina', 'Aminova', 'amina.aminova@example.com', 'Steppe University', 'Kazakhstan', '+77010000002');
INSERT INTO public.app_user (user_id, given_name, surname, email, affiliation, country, phone_number) VALUES (3, 'Dana', 'Bekova', 'dana.bekova@example.com', 'Steppe University', 'Kazakhstan', '+77010000003');
INSERT INTO public.app_user (user_id, given_name, surname, email, affiliation, country, phone_number) VALUES (4, 'Timur', 'Sadykov', 'timur.sadykov@example.com', 'Almaty Institute of Computing', 'Kazakhstan', '+77010000004');
INSERT INTO public.app_user (user_id, given_name, surname, email, affiliation, country, phone_number) VALUES (5, 'Aliya', 'Kassymova', 'aliya.kassymova@example.com', 'Astana Tech Institute', 'Kazakhstan', '+77010000005');
INSERT INTO public.app_user (user_id, given_name, surname, email, affiliation, country, phone_number) VALUES (6, 'Nurlan', 'Abenov', 'nurlan.abenov@example.com', 'Caspian Polytechnic', 'Kazakhstan', '+77010000006');
INSERT INTO public.app_user (user_id, given_name, surname, email, affiliation, country, phone_number) VALUES (7, 'Elena', 'Kim', 'elena.kim@example.com', 'Tashkent Data Academy', 'Uzbekistan', '+998900000007');
INSERT INTO public.app_user (user_id, given_name, surname, email, affiliation, country, phone_number) VALUES (8, 'Yerlan', 'Seitkali', 'yerlan.seitkali@example.com', 'Almaty Institute of Computing', 'Kazakhstan', '+77010000008');
INSERT INTO public.app_user (user_id, given_name, surname, email, affiliation, country, phone_number) VALUES (9, 'Saule', 'Ermekova', 'saule.ermekova@example.com', 'Steppe University', 'Kazakhstan', '+77010000009');
INSERT INTO public.app_user (user_id, given_name, surname, email, affiliation, country, phone_number) VALUES (10, 'Ivan', 'Petrov', 'ivan.petrov@example.com', 'Novosibirsk Systems Lab', 'Russia', '+79130000010');
INSERT INTO public.app_user (user_id, given_name, surname, email, affiliation, country, phone_number) VALUES (11, 'Madina', 'Ospanova', 'madina.ospanova@example.com', 'Almaty Institute of Computing', 'Kazakhstan', '+77010000011');
INSERT INTO public.app_user (user_id, given_name, surname, email, affiliation, country, phone_number) VALUES (12, 'Bolat', 'Zhunusov', 'bolat.zhunusov@example.com', 'Bishkek Polytechnic', 'Kyrgyzstan', '+996555000012');


--
-- Data for Name: author; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.author (author_id, orcid) VALUES (1, '0000-0002-4417-3013');
INSERT INTO public.author (author_id, orcid) VALUES (2, '0000-0001-9123-4571');
INSERT INTO public.author (author_id, orcid) VALUES (4, '0000-0003-1840-2262');
INSERT INTO public.author (author_id, orcid) VALUES (5, '0000-0002-7741-0054');
INSERT INTO public.author (author_id, orcid) VALUES (6, '0000-0001-5532-8693');
INSERT INTO public.author (author_id, orcid) VALUES (7, NULL);
INSERT INTO public.author (author_id, orcid) VALUES (8, NULL);
INSERT INTO public.author (author_id, orcid) VALUES (11, '0000-0003-0098-1147');


--
-- Data for Name: author_research_area; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.author_research_area (author_id, area_label) VALUES (1, 'Databases');
INSERT INTO public.author_research_area (author_id, area_label) VALUES (1, 'Query Optimization');
INSERT INTO public.author_research_area (author_id, area_label) VALUES (2, 'Databases');
INSERT INTO public.author_research_area (author_id, area_label) VALUES (2, 'Machine Learning');
INSERT INTO public.author_research_area (author_id, area_label) VALUES (4, 'Machine Learning');
INSERT INTO public.author_research_area (author_id, area_label) VALUES (4, 'Data Engineering');
INSERT INTO public.author_research_area (author_id, area_label) VALUES (5, 'Databases');
INSERT INTO public.author_research_area (author_id, area_label) VALUES (5, 'Machine Learning');
INSERT INTO public.author_research_area (author_id, area_label) VALUES (6, 'Databases');
INSERT INTO public.author_research_area (author_id, area_label) VALUES (6, 'Information Retrieval');
INSERT INTO public.author_research_area (author_id, area_label) VALUES (7, 'Machine Learning');
INSERT INTO public.author_research_area (author_id, area_label) VALUES (7, 'Computer Vision');
INSERT INTO public.author_research_area (author_id, area_label) VALUES (8, 'Computer Vision');
INSERT INTO public.author_research_area (author_id, area_label) VALUES (8, 'Remote Sensing');
INSERT INTO public.author_research_area (author_id, area_label) VALUES (11, 'Natural Language Processing');
INSERT INTO public.author_research_area (author_id, area_label) VALUES (11, 'Machine Learning');


--
-- Data for Name: conference; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.conference (conference_id, name, acronym, description, city, country, start_date, end_date, submission_deadline, review_deadline) VALUES (1, 'Astana Conference on Database Systems', 'ACDB 2027', 'Annual conference on the design, implementation and optimization of database management systems.', 'Astana', 'Kazakhstan', '2027-06-14', '2027-06-16', '2026-09-30', '2026-12-15');
INSERT INTO public.conference (conference_id, name, acronym, description, city, country, start_date, end_date, submission_deadline, review_deadline) VALUES (2, 'Silk Road Symposium on Machine Learning', 'SRML 2027', 'Symposium on machine learning research and applications across Central Asia.', 'Almaty', 'Kazakhstan', '2027-05-19', '2027-05-21', '2026-10-15', '2026-12-20');
INSERT INTO public.conference (conference_id, name, acronym, description, city, country, start_date, end_date, submission_deadline, review_deadline) VALUES (3, 'Eurasian Information Retrieval Workshop', 'EIRW 2027', 'Workshop on search engines, ranking and information access for Eurasian languages.', 'Tashkent', 'Uzbekistan', '2027-04-08', '2027-04-09', '2027-01-15', '2027-02-28');


--
-- Data for Name: conference_host; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.conference_host (conference_id, host_name) VALUES (1, 'Astana Tech Institute');
INSERT INTO public.conference_host (conference_id, host_name) VALUES (1, 'Steppe University');
INSERT INTO public.conference_host (conference_id, host_name) VALUES (2, 'Almaty Institute of Computing');
INSERT INTO public.conference_host (conference_id, host_name) VALUES (3, 'Tashkent Data Academy');


--
-- Data for Name: conference_reviewer; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.conference_reviewer (conference_id, reviewer_id) VALUES (1, 1);
INSERT INTO public.conference_reviewer (conference_id, reviewer_id) VALUES (1, 3);
INSERT INTO public.conference_reviewer (conference_id, reviewer_id) VALUES (1, 4);
INSERT INTO public.conference_reviewer (conference_id, reviewer_id) VALUES (1, 9);
INSERT INTO public.conference_reviewer (conference_id, reviewer_id) VALUES (1, 12);
INSERT INTO public.conference_reviewer (conference_id, reviewer_id) VALUES (2, 3);
INSERT INTO public.conference_reviewer (conference_id, reviewer_id) VALUES (2, 4);
INSERT INTO public.conference_reviewer (conference_id, reviewer_id) VALUES (2, 10);
INSERT INTO public.conference_reviewer (conference_id, reviewer_id) VALUES (2, 11);
INSERT INTO public.conference_reviewer (conference_id, reviewer_id) VALUES (3, 1);
INSERT INTO public.conference_reviewer (conference_id, reviewer_id) VALUES (3, 9);


--
-- Data for Name: conference_session; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.conference_session (session_id, conference_id, title, session_date, start_time, end_time, room_label, chair_id) VALUES (1, 1, 'Query Optimization I', '2027-06-14', '10:00:00', '11:30:00', 'Hall A', 3);
INSERT INTO public.conference_session (session_id, conference_id, title, session_date, start_time, end_time, room_label, chair_id) VALUES (2, 1, 'Machine Learning for Data Systems', '2027-06-15', '14:00:00', '15:30:00', 'Hall B', 9);
INSERT INTO public.conference_session (session_id, conference_id, title, session_date, start_time, end_time, room_label, chair_id) VALUES (3, 1, 'Late-Breaking Results', '2027-06-16', '09:00:00', '10:00:00', 'Room 101', 12);
INSERT INTO public.conference_session (session_id, conference_id, title, session_date, start_time, end_time, room_label, chair_id) VALUES (4, 2, 'Deep Learning in Practice', '2027-05-20', '11:00:00', '12:30:00', 'Auditorium 1', 10);
INSERT INTO public.conference_session (session_id, conference_id, title, session_date, start_time, end_time, room_label, chair_id) VALUES (5, 2, 'Retrieval and Language', '2027-05-21', '15:00:00', '16:00:00', 'Auditorium 2', 11);
INSERT INTO public.conference_session (session_id, conference_id, title, session_date, start_time, end_time, room_label, chair_id) VALUES (6, 1, 'Industry Talks', '2027-06-16', '13:00:00', '14:00:00', 'Hall A', 4);


--
-- Data for Name: paper; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.paper (paper_id, track_id, title, abstract, submission_date, status, session_id) VALUES (1, 1, 'Learned Cardinality Estimation for Adaptive Join Ordering', 'Join ordering decisions depend on accurate cardinality estimates, which classical histograms often miss for correlated predicates. We train lightweight machine learning models on query feedback and plug them into a cost-based optimizer that re-plans joins adaptively. On the JOB benchmark the approach reduces median query latency by 31 percent.', '2026-09-12', 'accepted', 1);
INSERT INTO public.paper (paper_id, track_id, title, abstract, submission_date, status, session_id) VALUES (2, 1, 'Cost-Based Optimization of Recursive SQL Queries', 'Recursive common table expressions are increasingly used for graph analytics inside relational systems, yet most optimizers treat them as black boxes. We introduce cost-based rewrites that push selections into the recursive step and choose between semi-naive and delta-driven evaluation. Experiments on social-network graphs show up to 4x speedups.', '2026-09-20', 'accepted', 1);
INSERT INTO public.paper (paper_id, track_id, title, abstract, submission_date, status, session_id) VALUES (3, 2, 'Feature Stores as Materialized Relational Views', 'Machine Learning pipelines repeatedly recompute the same features from operational data. We model a feature store as a set of incrementally maintained materialized views and show how view maintenance keeps training and serving features consistent with low overhead.', '2026-09-25', 'accepted', 2);
INSERT INTO public.paper (paper_id, track_id, title, abstract, submission_date, status, session_id) VALUES (4, 2, 'Benchmarking Vector Databases for Retrieval-Augmented Generation', 'Vector databases are now a core component of retrieval-augmented generation systems. We benchmark five open-source engines on recall, latency and update throughput under realistic document churn and identify the index structures that degrade most under frequent updates.', '2026-09-28', 'accepted', NULL);
INSERT INTO public.paper (paper_id, track_id, title, abstract, submission_date, status, session_id) VALUES (5, 1, 'Reinforcement Learning for Automatic Index Selection', 'Choosing secondary indexes for a changing workload is a combinatorial problem. We frame index selection as a sequential decision process and train a reinforcement learning agent that recommends index additions and removals within a storage budget.', '2026-09-15', 'withdrawn', NULL);
INSERT INTO public.paper (paper_id, track_id, title, abstract, submission_date, status, session_id) VALUES (6, 2, 'Privacy-Preserving Data Cleaning with Machine Learning', 'Machine learning models can detect and repair dirty records, but training them usually requires access to raw sensitive values. We combine differential privacy with active learning so that data owners can clean tables without revealing individual records to the cleaning service.', '2026-09-29', 'withdrawn', NULL);
INSERT INTO public.paper (paper_id, track_id, title, abstract, submission_date, status, session_id) VALUES (7, 1, 'Adaptive Indexing for Mixed Transactional and Analytical Workloads', 'Hybrid transactional and analytical processing systems must serve point lookups and large scans on the same data. We propose an adaptive indexing scheme that incrementally reorganizes column segments as a side effect of query processing.', '2026-09-18', 'rejected', NULL);
INSERT INTO public.paper (paper_id, track_id, title, abstract, submission_date, status, session_id) VALUES (8, 2, 'Data Versioning for Reproducible Model Training', 'Reproducing machine learning experiments requires knowing exactly which version of each dataset was used. We present a lightweight versioning layer on top of PostgreSQL that records dataset snapshots and links them to training runs.', '2026-09-30', 'under review', NULL);
INSERT INTO public.paper (paper_id, track_id, title, abstract, submission_date, status, session_id) VALUES (9, 4, 'Lightweight Convolutional Networks for Satellite Crop Monitoring', 'We design compact convolutional networks for classifying crop types from multispectral satellite images of northern Kazakhstan. The deep learning models run on low-power edge devices while matching the accuracy of much larger baselines.', '2026-10-05', 'accepted', 4);
INSERT INTO public.paper (paper_id, track_id, title, abstract, submission_date, status, session_id) VALUES (10, 4, 'Self-Supervised Pretraining for Medical Image Segmentation', 'Labelled medical images are scarce and expensive. We show that self-supervised pretraining on unlabelled CT scans improves segmentation of liver lesions when only a few hundred annotated scans are available.', '2026-10-10', 'accepted', NULL);
INSERT INTO public.paper (paper_id, track_id, title, abstract, submission_date, status, session_id) VALUES (11, 5, 'Retrieval-Augmented Question Answering for Kazakh', 'Kazakh is a low-resource language for open-domain question answering. We build a retrieval-augmented pipeline over Kazakh Wikipedia and compare it with answering through machine translation of English resources.', '2026-10-14', 'submitted', NULL);
INSERT INTO public.paper (paper_id, track_id, title, abstract, submission_date, status, session_id) VALUES (12, 5, 'Cross-Lingual Dense Retrieval for Central Asian Languages', 'Dense retrievers trained on English transfer poorly to Turkic languages. We study cross-lingual training strategies for Kazakh, Kyrgyz and Uzbek and release a new evaluation collection of 3000 queries.', '2026-10-12', 'withdrawn', NULL);
INSERT INTO public.paper (paper_id, track_id, title, abstract, submission_date, status, session_id) VALUES (13, 5, 'Prompt Sensitivity in Small Language Models', 'Small language models are attractive for on-device use, but their outputs can change drastically after minor prompt edits. We measure prompt sensitivity across six models and propose a calibration method that reduces variance in task accuracy.', '2026-10-08', 'rejected', NULL);


--
-- Data for Name: paper_author; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.paper_author (paper_id, author_id, author_position, is_corresponding) VALUES (1, 1, 1, true);
INSERT INTO public.paper_author (paper_id, author_id, author_position, is_corresponding) VALUES (1, 5, 2, false);
INSERT INTO public.paper_author (paper_id, author_id, author_position, is_corresponding) VALUES (2, 6, 1, true);
INSERT INTO public.paper_author (paper_id, author_id, author_position, is_corresponding) VALUES (2, 1, 2, false);
INSERT INTO public.paper_author (paper_id, author_id, author_position, is_corresponding) VALUES (3, 4, 1, false);
INSERT INTO public.paper_author (paper_id, author_id, author_position, is_corresponding) VALUES (3, 7, 2, true);
INSERT INTO public.paper_author (paper_id, author_id, author_position, is_corresponding) VALUES (3, 5, 3, false);
INSERT INTO public.paper_author (paper_id, author_id, author_position, is_corresponding) VALUES (4, 7, 1, true);
INSERT INTO public.paper_author (paper_id, author_id, author_position, is_corresponding) VALUES (5, 2, 1, true);
INSERT INTO public.paper_author (paper_id, author_id, author_position, is_corresponding) VALUES (5, 6, 2, false);
INSERT INTO public.paper_author (paper_id, author_id, author_position, is_corresponding) VALUES (6, 2, 1, true);
INSERT INTO public.paper_author (paper_id, author_id, author_position, is_corresponding) VALUES (7, 8, 1, true);
INSERT INTO public.paper_author (paper_id, author_id, author_position, is_corresponding) VALUES (7, 2, 2, false);
INSERT INTO public.paper_author (paper_id, author_id, author_position, is_corresponding) VALUES (8, 5, 1, true);
INSERT INTO public.paper_author (paper_id, author_id, author_position, is_corresponding) VALUES (8, 11, 2, false);
INSERT INTO public.paper_author (paper_id, author_id, author_position, is_corresponding) VALUES (9, 4, 1, true);
INSERT INTO public.paper_author (paper_id, author_id, author_position, is_corresponding) VALUES (9, 8, 2, false);
INSERT INTO public.paper_author (paper_id, author_id, author_position, is_corresponding) VALUES (10, 7, 1, true);
INSERT INTO public.paper_author (paper_id, author_id, author_position, is_corresponding) VALUES (11, 2, 1, true);
INSERT INTO public.paper_author (paper_id, author_id, author_position, is_corresponding) VALUES (12, 6, 1, true);
INSERT INTO public.paper_author (paper_id, author_id, author_position, is_corresponding) VALUES (12, 2, 2, false);
INSERT INTO public.paper_author (paper_id, author_id, author_position, is_corresponding) VALUES (13, 11, 1, true);


--
-- Data for Name: paper_keyword; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.paper_keyword (paper_id, keyword) VALUES (1, 'query optimization');
INSERT INTO public.paper_keyword (paper_id, keyword) VALUES (1, 'cardinality estimation');
INSERT INTO public.paper_keyword (paper_id, keyword) VALUES (1, 'machine learning');
INSERT INTO public.paper_keyword (paper_id, keyword) VALUES (2, 'recursive queries');
INSERT INTO public.paper_keyword (paper_id, keyword) VALUES (2, 'SQL');
INSERT INTO public.paper_keyword (paper_id, keyword) VALUES (2, 'query optimization');
INSERT INTO public.paper_keyword (paper_id, keyword) VALUES (3, 'feature stores');
INSERT INTO public.paper_keyword (paper_id, keyword) VALUES (3, 'materialized views');
INSERT INTO public.paper_keyword (paper_id, keyword) VALUES (3, 'machine learning');
INSERT INTO public.paper_keyword (paper_id, keyword) VALUES (4, 'vector databases');
INSERT INTO public.paper_keyword (paper_id, keyword) VALUES (4, 'benchmarking');
INSERT INTO public.paper_keyword (paper_id, keyword) VALUES (4, 'retrieval-augmented generation');
INSERT INTO public.paper_keyword (paper_id, keyword) VALUES (5, 'index selection');
INSERT INTO public.paper_keyword (paper_id, keyword) VALUES (5, 'reinforcement learning');
INSERT INTO public.paper_keyword (paper_id, keyword) VALUES (6, 'data cleaning');
INSERT INTO public.paper_keyword (paper_id, keyword) VALUES (6, 'privacy');
INSERT INTO public.paper_keyword (paper_id, keyword) VALUES (7, 'indexing');
INSERT INTO public.paper_keyword (paper_id, keyword) VALUES (7, 'HTAP');
INSERT INTO public.paper_keyword (paper_id, keyword) VALUES (8, 'data versioning');
INSERT INTO public.paper_keyword (paper_id, keyword) VALUES (8, 'reproducibility');
INSERT INTO public.paper_keyword (paper_id, keyword) VALUES (9, 'computer vision');
INSERT INTO public.paper_keyword (paper_id, keyword) VALUES (9, 'remote sensing');
INSERT INTO public.paper_keyword (paper_id, keyword) VALUES (9, 'agriculture');
INSERT INTO public.paper_keyword (paper_id, keyword) VALUES (10, 'medical imaging');
INSERT INTO public.paper_keyword (paper_id, keyword) VALUES (10, 'self-supervised learning');
INSERT INTO public.paper_keyword (paper_id, keyword) VALUES (11, 'question answering');
INSERT INTO public.paper_keyword (paper_id, keyword) VALUES (11, 'Kazakh language');
INSERT INTO public.paper_keyword (paper_id, keyword) VALUES (12, 'dense retrieval');
INSERT INTO public.paper_keyword (paper_id, keyword) VALUES (12, 'cross-lingual retrieval');
INSERT INTO public.paper_keyword (paper_id, keyword) VALUES (13, 'language models');
INSERT INTO public.paper_keyword (paper_id, keyword) VALUES (13, 'prompt engineering');


--
-- Data for Name: paper_version; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.paper_version (paper_id, version_no, file_location, uploaded_at, change_note) VALUES (1, 1, 'storage/papers/P0001/v1.pdf', '2026-09-12 10:15:00', 'Initial submission');
INSERT INTO public.paper_version (paper_id, version_no, file_location, uploaded_at, change_note) VALUES (1, 2, 'storage/papers/P0001/v2.pdf', '2026-09-26 18:40:00', 'Fixed typos and clarified Section 4');
INSERT INTO public.paper_version (paper_id, version_no, file_location, uploaded_at, change_note) VALUES (1, 3, 'storage/papers/P0001/v3.pdf', '2026-11-20 09:05:00', 'Camera-ready version');
INSERT INTO public.paper_version (paper_id, version_no, file_location, uploaded_at, change_note) VALUES (2, 1, 'storage/papers/P0002/v1.pdf', '2026-09-20 14:00:00', 'Initial submission');
INSERT INTO public.paper_version (paper_id, version_no, file_location, uploaded_at, change_note) VALUES (2, 3, 'storage/papers/P0002/v3.pdf', '2026-11-18 16:30:00', 'Camera-ready version');
INSERT INTO public.paper_version (paper_id, version_no, file_location, uploaded_at, change_note) VALUES (3, 1, 'storage/papers/P0003/v1.pdf', '2026-09-25 11:20:00', 'Initial submission');
INSERT INTO public.paper_version (paper_id, version_no, file_location, uploaded_at, change_note) VALUES (3, 2, 'storage/papers/P0003/v2.pdf', '2026-11-19 12:00:00', 'Camera-ready version');
INSERT INTO public.paper_version (paper_id, version_no, file_location, uploaded_at, change_note) VALUES (4, 1, 'storage/papers/P0004/v1.pdf', '2026-09-28 08:45:00', NULL);
INSERT INTO public.paper_version (paper_id, version_no, file_location, uploaded_at, change_note) VALUES (5, 1, 'storage/papers/P0005/v1.pdf', '2026-09-15 17:10:00', 'Initial submission');
INSERT INTO public.paper_version (paper_id, version_no, file_location, uploaded_at, change_note) VALUES (5, 2, 'storage/papers/P0005/v2.pdf', '2026-09-29 13:25:00', 'Added experiments on TPC-H');
INSERT INTO public.paper_version (paper_id, version_no, file_location, uploaded_at, change_note) VALUES (6, 1, 'storage/papers/P0006/v1.pdf', '2026-09-29 22:50:00', 'Initial submission');
INSERT INTO public.paper_version (paper_id, version_no, file_location, uploaded_at, change_note) VALUES (7, 1, 'storage/papers/P0007/v1.pdf', '2026-09-18 09:30:00', 'Initial submission');
INSERT INTO public.paper_version (paper_id, version_no, file_location, uploaded_at, change_note) VALUES (8, 1, 'storage/papers/P0008/v1.pdf', '2026-09-30 23:15:00', 'Initial submission');
INSERT INTO public.paper_version (paper_id, version_no, file_location, uploaded_at, change_note) VALUES (9, 1, 'storage/papers/P0009/v1.pdf', '2026-10-05 15:00:00', 'Initial submission');
INSERT INTO public.paper_version (paper_id, version_no, file_location, uploaded_at, change_note) VALUES (9, 2, 'storage/papers/P0009/v2.pdf', '2026-11-21 10:10:00', 'Camera-ready version');
INSERT INTO public.paper_version (paper_id, version_no, file_location, uploaded_at, change_note) VALUES (10, 1, 'storage/papers/P0010/v1.pdf', '2026-10-10 19:05:00', NULL);
INSERT INTO public.paper_version (paper_id, version_no, file_location, uploaded_at, change_note) VALUES (11, 1, 'storage/papers/P0011/v1.pdf', '2026-10-14 21:40:00', 'Initial submission');
INSERT INTO public.paper_version (paper_id, version_no, file_location, uploaded_at, change_note) VALUES (12, 1, 'storage/papers/P0012/v1.pdf', '2026-10-12 16:55:00', 'Initial submission');
INSERT INTO public.paper_version (paper_id, version_no, file_location, uploaded_at, change_note) VALUES (13, 1, 'storage/papers/P0013/v1.pdf', '2026-10-08 12:35:00', 'Initial submission');


--
-- Data for Name: review; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.review (review_id, paper_id, reviewer_id, overall_score, recommendation, comments_for_authors, confidential_comments, review_submission_date) VALUES (1, 1, 3, 5, 'accept', 'Clear motivation and convincing experiments on JOB.', NULL, '2026-10-20');
INSERT INTO public.review (review_id, paper_id, reviewer_id, overall_score, recommendation, comments_for_authors, confidential_comments, review_submission_date) VALUES (2, 1, 9, 4, 'accept', 'Solid work. Please discuss the cost of retraining the estimator.', 'Novelty is moderate but execution is strong.', '2026-10-24');
INSERT INTO public.review (review_id, paper_id, reviewer_id, overall_score, recommendation, comments_for_authors, confidential_comments, review_submission_date) VALUES (3, 2, 3, 4, 'accept', 'Useful rewrites. The cost model assumptions need more justification.', NULL, '2026-10-22');
INSERT INTO public.review (review_id, paper_id, reviewer_id, overall_score, recommendation, comments_for_authors, confidential_comments, review_submission_date) VALUES (4, 2, 4, 4, 'accept', 'Good experimental section. Consider adding a comparison with Datalog engines.', NULL, '2026-10-28');
INSERT INTO public.review (review_id, paper_id, reviewer_id, overall_score, recommendation, comments_for_authors, confidential_comments, review_submission_date) VALUES (5, 3, 1, 5, 'accept', 'Elegant connection between feature stores and view maintenance.', NULL, '2026-10-25');
INSERT INTO public.review (review_id, paper_id, reviewer_id, overall_score, recommendation, comments_for_authors, confidential_comments, review_submission_date) VALUES (6, 3, 3, 4, 'accept', 'Well written. The consistency guarantees could be stated more formally.', NULL, '2026-10-30');
INSERT INTO public.review (review_id, paper_id, reviewer_id, overall_score, recommendation, comments_for_authors, confidential_comments, review_submission_date) VALUES (7, 4, 1, 4, 'accept', 'Timely benchmark. Please release the workload generator.', NULL, '2026-10-27');
INSERT INTO public.review (review_id, paper_id, reviewer_id, overall_score, recommendation, comments_for_authors, confidential_comments, review_submission_date) VALUES (8, 5, 9, 2, 'reject', 'The reward design is not well motivated and baselines are missing.', 'Similar to prior RL index tuners.', '2026-10-19');
INSERT INTO public.review (review_id, paper_id, reviewer_id, overall_score, recommendation, comments_for_authors, confidential_comments, review_submission_date) VALUES (9, 7, 3, 2, 'reject', 'The evaluation does not isolate the benefit of adaptivity.', NULL, '2026-10-21');
INSERT INTO public.review (review_id, paper_id, reviewer_id, overall_score, recommendation, comments_for_authors, confidential_comments, review_submission_date) VALUES (10, 7, 1, 1, 'reject', 'Related work on database cracking is not discussed.', 'Main idea overlaps strongly with database cracking.', '2026-10-23');
INSERT INTO public.review (review_id, paper_id, reviewer_id, overall_score, recommendation, comments_for_authors, confidential_comments, review_submission_date) VALUES (11, 8, 9, 3, 'accept', 'Practical system. The storage overhead analysis should be extended.', NULL, '2026-11-02');
INSERT INTO public.review (review_id, paper_id, reviewer_id, overall_score, recommendation, comments_for_authors, confidential_comments, review_submission_date) VALUES (12, 9, 11, 5, 'accept', 'Strong results on a dataset of real regional importance.', NULL, '2026-11-05');
INSERT INTO public.review (review_id, paper_id, reviewer_id, overall_score, recommendation, comments_for_authors, confidential_comments, review_submission_date) VALUES (13, 9, 10, 4, 'accept', 'Good accuracy and efficiency trade-off. Report energy measurements.', NULL, '2026-11-07');
INSERT INTO public.review (review_id, paper_id, reviewer_id, overall_score, recommendation, comments_for_authors, confidential_comments, review_submission_date) VALUES (14, 10, 11, 4, 'accept', 'Convincing low-label results. Add an ablation on augmentation choices.', NULL, '2026-11-06');
INSERT INTO public.review (review_id, paper_id, reviewer_id, overall_score, recommendation, comments_for_authors, confidential_comments, review_submission_date) VALUES (15, 13, 10, 2, 'reject', 'The calibration method is evaluated on too few tasks.', NULL, '2026-11-08');
INSERT INTO public.review (review_id, paper_id, reviewer_id, overall_score, recommendation, comments_for_authors, confidential_comments, review_submission_date) VALUES (16, 13, 3, 1, 'reject', 'Claims are not supported by the reported variance numbers.', 'Recommend resubmission to a workshop.', '2026-11-09');


--
-- Data for Name: reviewer; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.reviewer (reviewer_id, years_experience) VALUES (1, 4);
INSERT INTO public.reviewer (reviewer_id, years_experience) VALUES (3, 6);
INSERT INTO public.reviewer (reviewer_id, years_experience) VALUES (4, 2);
INSERT INTO public.reviewer (reviewer_id, years_experience) VALUES (9, 8);
INSERT INTO public.reviewer (reviewer_id, years_experience) VALUES (10, 10);
INSERT INTO public.reviewer (reviewer_id, years_experience) VALUES (11, 5);
INSERT INTO public.reviewer (reviewer_id, years_experience) VALUES (12, 0);


--
-- Data for Name: reviewer_expertise; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.reviewer_expertise (reviewer_id, area_label) VALUES (1, 'Databases');
INSERT INTO public.reviewer_expertise (reviewer_id, area_label) VALUES (1, 'Query Optimization');
INSERT INTO public.reviewer_expertise (reviewer_id, area_label) VALUES (3, 'Databases');
INSERT INTO public.reviewer_expertise (reviewer_id, area_label) VALUES (3, 'Data Integration');
INSERT INTO public.reviewer_expertise (reviewer_id, area_label) VALUES (4, 'Databases');
INSERT INTO public.reviewer_expertise (reviewer_id, area_label) VALUES (4, 'Machine Learning');
INSERT INTO public.reviewer_expertise (reviewer_id, area_label) VALUES (9, 'Information Retrieval');
INSERT INTO public.reviewer_expertise (reviewer_id, area_label) VALUES (9, 'Natural Language Processing');
INSERT INTO public.reviewer_expertise (reviewer_id, area_label) VALUES (10, 'Databases');
INSERT INTO public.reviewer_expertise (reviewer_id, area_label) VALUES (10, 'Distributed Systems');
INSERT INTO public.reviewer_expertise (reviewer_id, area_label) VALUES (11, 'Machine Learning');
INSERT INTO public.reviewer_expertise (reviewer_id, area_label) VALUES (11, 'Computer Vision');
INSERT INTO public.reviewer_expertise (reviewer_id, area_label) VALUES (12, 'Software Engineering');


--
-- Data for Name: track; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.track (track_id, conference_id, name, description, research_area, coordinator_id) VALUES (1, 1, 'Query Processing and Optimization', 'Query optimization, cost models and execution engines.', 'Databases', 3);
INSERT INTO public.track (track_id, conference_id, name, description, research_area, coordinator_id) VALUES (2, 1, 'Data Management for Machine Learning', 'Systems support for training and serving learned models.', 'Machine Learning', 1);
INSERT INTO public.track (track_id, conference_id, name, description, research_area, coordinator_id) VALUES (3, 1, 'Data Privacy and Security', 'Access control, privacy and secure query processing.', 'Security', 9);
INSERT INTO public.track (track_id, conference_id, name, description, research_area, coordinator_id) VALUES (4, 2, 'Deep Learning Applications', 'Applied deep learning for vision, health and agriculture.', 'Machine Learning', 11);
INSERT INTO public.track (track_id, conference_id, name, description, research_area, coordinator_id) VALUES (5, 2, 'Language Models and Retrieval', 'Language models, retrieval and question answering.', 'Natural Language Processing', 10);
INSERT INTO public.track (track_id, conference_id, name, description, research_area, coordinator_id) VALUES (6, 3, 'Search and Ranking', 'Ranking models, evaluation and search interfaces.', 'Information Retrieval', 1);


--
-- Name: app_user_user_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.app_user_user_id_seq', 12, true);


--
-- Name: conference_conference_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.conference_conference_id_seq', 3, true);


--
-- Name: conference_session_session_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.conference_session_session_id_seq', 6, true);


--
-- Name: paper_paper_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.paper_paper_id_seq', 13, true);


--
-- Name: review_review_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.review_review_id_seq', 16, true);


--
-- Name: track_track_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.track_track_id_seq', 6, true);


--
-- Name: app_user pk_app_user; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.app_user
    ADD CONSTRAINT pk_app_user PRIMARY KEY (user_id);


--
-- Name: author pk_author; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.author
    ADD CONSTRAINT pk_author PRIMARY KEY (author_id);


--
-- Name: author_research_area pk_author_research_area; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.author_research_area
    ADD CONSTRAINT pk_author_research_area PRIMARY KEY (author_id, area_label);


--
-- Name: conference pk_conference; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.conference
    ADD CONSTRAINT pk_conference PRIMARY KEY (conference_id);


--
-- Name: conference_host pk_conference_host; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.conference_host
    ADD CONSTRAINT pk_conference_host PRIMARY KEY (conference_id, host_name);


--
-- Name: conference_reviewer pk_conference_reviewer; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.conference_reviewer
    ADD CONSTRAINT pk_conference_reviewer PRIMARY KEY (conference_id, reviewer_id);


--
-- Name: conference_session pk_conference_session; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.conference_session
    ADD CONSTRAINT pk_conference_session PRIMARY KEY (session_id);


--
-- Name: paper pk_paper; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.paper
    ADD CONSTRAINT pk_paper PRIMARY KEY (paper_id);


--
-- Name: paper_author pk_paper_author; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.paper_author
    ADD CONSTRAINT pk_paper_author PRIMARY KEY (paper_id, author_id);


--
-- Name: paper_keyword pk_paper_keyword; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.paper_keyword
    ADD CONSTRAINT pk_paper_keyword PRIMARY KEY (paper_id, keyword);


--
-- Name: paper_version pk_paper_version; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.paper_version
    ADD CONSTRAINT pk_paper_version PRIMARY KEY (paper_id, version_no);


--
-- Name: review pk_review; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.review
    ADD CONSTRAINT pk_review PRIMARY KEY (review_id);


--
-- Name: reviewer pk_reviewer; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reviewer
    ADD CONSTRAINT pk_reviewer PRIMARY KEY (reviewer_id);


--
-- Name: reviewer_expertise pk_reviewer_expertise; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reviewer_expertise
    ADD CONSTRAINT pk_reviewer_expertise PRIMARY KEY (reviewer_id, area_label);


--
-- Name: track pk_track; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.track
    ADD CONSTRAINT pk_track PRIMARY KEY (track_id);


--
-- Name: app_user uq_app_user_email; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.app_user
    ADD CONSTRAINT uq_app_user_email UNIQUE (email);


--
-- Name: author uq_author_orcid; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.author
    ADD CONSTRAINT uq_author_orcid UNIQUE (orcid);


--
-- Name: conference uq_conference_acronym; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.conference
    ADD CONSTRAINT uq_conference_acronym UNIQUE (acronym);


--
-- Name: paper_author uq_paper_author_position; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.paper_author
    ADD CONSTRAINT uq_paper_author_position UNIQUE (paper_id, author_position);


--
-- Name: review uq_review_paper_reviewer; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.review
    ADD CONSTRAINT uq_review_paper_reviewer UNIQUE (paper_id, reviewer_id);


--
-- Name: track uq_track_name_per_conference; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.track
    ADD CONSTRAINT uq_track_name_per_conference UNIQUE (conference_id, name);


--
-- Name: ix_conference_reviewer_rev; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_conference_reviewer_rev ON public.conference_reviewer USING btree (reviewer_id);


--
-- Name: ix_paper_author_author; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_paper_author_author ON public.paper_author USING btree (author_id);


--
-- Name: ix_paper_session; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_paper_session ON public.paper USING btree (session_id);


--
-- Name: ix_paper_track; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_paper_track ON public.paper USING btree (track_id);


--
-- Name: ix_review_reviewer; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_review_reviewer ON public.review USING btree (reviewer_id);


--
-- Name: ix_session_chair; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_session_chair ON public.conference_session USING btree (chair_id);


--
-- Name: ix_session_conference; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_session_conference ON public.conference_session USING btree (conference_id);


--
-- Name: ix_track_coordinator; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_track_coordinator ON public.track USING btree (coordinator_id);


--
-- Name: uq_paper_one_corresponding_author; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX uq_paper_one_corresponding_author ON public.paper_author USING btree (paper_id) WHERE is_corresponding;


--
-- Name: author_research_area fk_ara_author; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.author_research_area
    ADD CONSTRAINT fk_ara_author FOREIGN KEY (author_id) REFERENCES public.author(author_id) ON DELETE CASCADE;


--
-- Name: author fk_author_user; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.author
    ADD CONSTRAINT fk_author_user FOREIGN KEY (author_id) REFERENCES public.app_user(user_id) ON DELETE CASCADE;


--
-- Name: conference_host fk_ch_conference; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.conference_host
    ADD CONSTRAINT fk_ch_conference FOREIGN KEY (conference_id) REFERENCES public.conference(conference_id) ON DELETE CASCADE;


--
-- Name: conference_reviewer fk_cr_conference; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.conference_reviewer
    ADD CONSTRAINT fk_cr_conference FOREIGN KEY (conference_id) REFERENCES public.conference(conference_id) ON DELETE CASCADE;


--
-- Name: conference_reviewer fk_cr_reviewer; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.conference_reviewer
    ADD CONSTRAINT fk_cr_reviewer FOREIGN KEY (reviewer_id) REFERENCES public.reviewer(reviewer_id) ON DELETE CASCADE;


--
-- Name: paper_author fk_pa_author; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.paper_author
    ADD CONSTRAINT fk_pa_author FOREIGN KEY (author_id) REFERENCES public.author(author_id);


--
-- Name: paper_author fk_pa_paper; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.paper_author
    ADD CONSTRAINT fk_pa_paper FOREIGN KEY (paper_id) REFERENCES public.paper(paper_id) ON DELETE CASCADE;


--
-- Name: paper fk_paper_session; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.paper
    ADD CONSTRAINT fk_paper_session FOREIGN KEY (session_id) REFERENCES public.conference_session(session_id) ON DELETE SET NULL;


--
-- Name: paper fk_paper_track; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.paper
    ADD CONSTRAINT fk_paper_track FOREIGN KEY (track_id) REFERENCES public.track(track_id);


--
-- Name: paper_keyword fk_pk_paper; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.paper_keyword
    ADD CONSTRAINT fk_pk_paper FOREIGN KEY (paper_id) REFERENCES public.paper(paper_id) ON DELETE CASCADE;


--
-- Name: paper_version fk_pv_paper; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.paper_version
    ADD CONSTRAINT fk_pv_paper FOREIGN KEY (paper_id) REFERENCES public.paper(paper_id) ON DELETE CASCADE;


--
-- Name: reviewer_expertise fk_re_reviewer; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reviewer_expertise
    ADD CONSTRAINT fk_re_reviewer FOREIGN KEY (reviewer_id) REFERENCES public.reviewer(reviewer_id) ON DELETE CASCADE;


--
-- Name: review fk_review_paper; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.review
    ADD CONSTRAINT fk_review_paper FOREIGN KEY (paper_id) REFERENCES public.paper(paper_id) ON DELETE CASCADE;


--
-- Name: review fk_review_reviewer; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.review
    ADD CONSTRAINT fk_review_reviewer FOREIGN KEY (reviewer_id) REFERENCES public.reviewer(reviewer_id);


--
-- Name: reviewer fk_reviewer_user; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reviewer
    ADD CONSTRAINT fk_reviewer_user FOREIGN KEY (reviewer_id) REFERENCES public.app_user(user_id) ON DELETE CASCADE;


--
-- Name: conference_session fk_session_chair; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.conference_session
    ADD CONSTRAINT fk_session_chair FOREIGN KEY (chair_id) REFERENCES public.reviewer(reviewer_id);


--
-- Name: conference_session fk_session_chair_in_pool; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.conference_session
    ADD CONSTRAINT fk_session_chair_in_pool FOREIGN KEY (conference_id, chair_id) REFERENCES public.conference_reviewer(conference_id, reviewer_id);


--
-- Name: conference_session fk_session_conference; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.conference_session
    ADD CONSTRAINT fk_session_conference FOREIGN KEY (conference_id) REFERENCES public.conference(conference_id) ON DELETE CASCADE;


--
-- Name: track fk_track_conference; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.track
    ADD CONSTRAINT fk_track_conference FOREIGN KEY (conference_id) REFERENCES public.conference(conference_id) ON DELETE CASCADE;


--
-- Name: track fk_track_coordinator; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.track
    ADD CONSTRAINT fk_track_coordinator FOREIGN KEY (coordinator_id) REFERENCES public.reviewer(reviewer_id);


--
-- Name: track fk_track_coordinator_in_pool; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.track
    ADD CONSTRAINT fk_track_coordinator_in_pool FOREIGN KEY (conference_id, coordinator_id) REFERENCES public.conference_reviewer(conference_id, reviewer_id);


--
-- PostgreSQL database dump complete
--

\unrestrict K6d2Iugl2AlWkuZpF2WljaU9fImhtRjA6RSAJintd6xoLkLxFRI74jSGF3CJ8WQ

