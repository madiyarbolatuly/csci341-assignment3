"""End-to-end tests of the web application against a real PostgreSQL database."""

NEW_USER = {
    "given_name": "Aruzhan", "surname": "Nurlybekova", "email": "Aruzhan.Nurlybekova@example.com",
    "affiliation": "Steppe University", "country": "Kazakhstan", "phone_number": "+7 701 000 00 13",
    "author": {"orcid": None, "research_areas": ["Databases", " Databases "]},
    "reviewer": {"years_experience": 3, "expertise": ["Databases"], "pool_conference_ids": [1]},
}

NEW_PAPER = {
    "track_id": 3, "title": "Differentially Private Query Answering", "abstract": "Aggregates under DP.",
    "authors": [{"author_id": 5, "author_position": 1, "is_corresponding": True},
                {"author_id": 6, "author_position": 2}],
    "keywords": ["differential privacy", "query answering"],
    "versions": [{"file_location": "storage/papers/new/v1.pdf", "change_note": "Initial submission"}],
}

NEW_REVIEW = {"paper_id": 4, "reviewer_id": 3, "overall_score": 4, "recommendation": "accept",
              "comments_for_authors": "Well-designed benchmark."}

NEW_SESSION = {"conference_id": 1, "title": "Privacy and Security", "session_date": "2027-06-16",
               "start_time": "15:00:00", "end_time": "16:30:00", "room_label": "Room 102", "chair_id": 3}


def count(client, path):
    return len(client.get(path).json())


# --------------------------------------------------------------------------- users

def test_list_users_and_roles(client):
    assert count(client, "/users") == 12
    assert count(client, "/users?role=author") == 8
    assert count(client, "/users?role=reviewer") == 7


def test_create_user_with_both_roles(client):
    r = client.post("/users", json=NEW_USER)
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["email"] == "aruzhan.nurlybekova@example.com"       # stored lower case
    assert body["phone_number"] == "+77010000013"                   # spaces removed
    assert body["roles"] == ["author", "reviewer"]
    assert body["author"]["research_areas"] == ["Databases"]         # de-duplicated
    assert body["reviewer"]["pool_conference_ids"] == [1]
    assert client.get(f"/users/{body['user_id']}").json() == body


def test_user_needs_a_role(client):
    payload = {k: v for k, v in NEW_USER.items() if k not in ("author", "reviewer")}
    r = client.post("/users", json=payload)
    assert r.status_code == 409 and r.json()["error"] == "role_required"


def test_duplicate_email_is_rejected_case_insensitively(client):
    r = client.post("/users", json={**NEW_USER, "email": "ARMAN.ARMANOV@example.com"})
    assert r.status_code == 409
    assert r.json()["constraint"] == "uq_app_user_email"


def test_check_violation_rolls_back_whole_user(client):
    payload = {**NEW_USER, "reviewer": {"years_experience": -1, "expertise": ["Databases"]}}
    r = client.post("/users", json=payload)
    assert r.status_code == 422
    assert r.json()["constraint"] == "chk_reviewer_experience_nonnegative"
    assert count(client, "/users") == 12            # user row was not kept either


def test_invalid_orcid_and_phone(client):
    r = client.post("/users", json={**NEW_USER, "author": {"orcid": "1234", "research_areas": ["X"]}})
    assert r.status_code == 422 and r.json()["constraint"] == "chk_author_orcid_format"
    r = client.post("/users", json={**NEW_USER, "phone_number": "call me"})
    assert r.status_code == 422 and r.json()["constraint"] == "chk_app_user_phone_format"


def test_unknown_pool_conference_rolls_back(client):
    r = client.post("/users", json={**NEW_USER, "reviewer": {"years_experience": 1, "expertise": ["A"],
                                                             "pool_conference_ids": [99]}})
    assert r.status_code == 422
    assert count(client, "/users") == 12


def test_update_user_fields_and_add_reviewer_role(client):
    r = client.patch("/users/1", json={"phone_number": "+77773414141"})
    assert r.status_code == 200 and r.json()["phone_number"] == "+77773414141"
    r = client.patch("/users/5", json={"reviewer": {"years_experience": 2, "expertise": ["Databases"],
                                                    "pool_conference_ids": [1, 2]}})
    assert r.status_code == 200, r.text
    assert r.json()["roles"] == ["author", "reviewer"]
    assert r.json()["reviewer"]["pool_conference_ids"] == [1, 2]


def test_role_in_use_cannot_be_removed(client):
    r = client.patch("/users/1", json={"author": None})
    assert r.status_code == 409 and r.json()["error"] == "role_in_use"
    r = client.patch("/users/3", json={"reviewer": None})
    assert r.status_code == 409 and r.json()["error"] == "role_in_use"


def test_last_role_cannot_be_removed(client):
    created = client.post("/users", json={**NEW_USER, "reviewer": None}).json()
    r = client.patch(f"/users/{created['user_id']}", json={"author": None})
    assert r.status_code == 409 and r.json()["error"] == "role_required"


def test_pool_membership_in_use(client):
    r = client.patch("/users/3", json={"reviewer": {"years_experience": 6, "expertise": ["Databases"],
                                                    "pool_conference_ids": []}})
    assert r.status_code == 409 and r.json()["error"] == "pool_membership_in_use"


def test_delete_user(client):
    r = client.delete("/users/1")
    assert r.status_code == 409 and r.json()["error"] == "user_in_use"
    created = client.post("/users", json=NEW_USER).json()
    r = client.delete(f"/users/{created['user_id']}")
    assert r.status_code == 200
    assert client.get(f"/users/{created['user_id']}").status_code == 404
    assert count(client, "/users") == 12


# --------------------------------------------------------------------------- papers

def test_create_and_get_paper(client):
    r = client.post("/papers", json=NEW_PAPER)
    assert r.status_code == 201, r.text
    paper = r.json()
    assert paper["status"] == "submitted" and paper["session"] is None
    assert [a["author_id"] for a in paper["authors"]] == [5, 6]
    assert paper["current_version_no"] == 1
    assert sorted(paper["keywords"]) == ["differential privacy", "query answering"]
    assert client.get(f"/papers/{paper['paper_id']}").json() == paper


def test_paper_requires_exactly_one_corresponding_author(client):
    authors = [{"author_id": 5, "author_position": 1, "is_corresponding": True},
               {"author_id": 6, "author_position": 2, "is_corresponding": True}]
    r = client.post("/papers", json={**NEW_PAPER, "authors": authors})
    assert r.status_code == 409 and r.json()["error"] == "corresponding_author_required"


def test_paper_author_must_have_author_role(client):
    r = client.post("/papers", json={**NEW_PAPER, "authors": [{"author_id": 3, "author_position": 1,
                                                               "is_corresponding": True}]})
    assert r.status_code == 422


def test_bad_status_is_rejected_by_check_constraint_and_rolled_back(client):
    r = client.post("/papers", json={**NEW_PAPER, "status": "pending"})
    assert r.status_code == 422 and r.json()["constraint"] == "chk_paper_status"
    assert count(client, "/papers") == 13


def test_new_paper_cannot_be_scheduled_unless_accepted(client):
    r = client.post("/papers", json={**NEW_PAPER, "track_id": 1, "session_id": 3})
    assert r.status_code == 409 and r.json()["error"] == "invalid_session_assignment"
    r = client.post("/papers", json={**NEW_PAPER, "track_id": 1, "status": "accepted", "session_id": 3})
    assert r.status_code == 201 and r.json()["session"]["session_id"] == 3


def test_valid_session_assignment(client):
    r = client.patch("/papers/4", json={"session_id": 3})
    assert r.status_code == 200, r.text
    assert r.json()["session"]["session_id"] == 3
    assert 4 in [row["paper_id"] for row in client.get("/schedule").json()]


def test_session_from_other_conference_is_rejected(client):
    r = client.patch("/papers/4", json={"session_id": 4})
    assert r.status_code == 409
    body = r.json()
    assert body["error"] == "invalid_session_assignment" and "conference" in body["detail"]
    assert client.get("/papers/4").json()["session"] is None


def test_non_accepted_paper_cannot_be_scheduled(client):
    r = client.patch("/papers/8", json={"session_id": 3})
    assert r.status_code == 409 and r.json()["error"] == "invalid_session_assignment"


def test_status_change_of_scheduled_paper_is_rejected(client):
    r = client.patch("/papers/1", json={"status": "rejected"})
    assert r.status_code == 409 and r.json()["error"] == "invalid_session_assignment"
    assert client.get("/papers/1").json()["status"] == "accepted"
    r = client.patch("/papers/1", json={"status": "rejected", "session_id": None})
    assert r.status_code == 200 and r.json()["session"] is None


def test_track_change_to_other_conference_of_scheduled_paper_is_rejected(client):
    r = client.patch("/papers/1", json={"track_id": 4})
    assert r.status_code == 409 and r.json()["error"] == "invalid_session_assignment"


def test_track_change_requires_reviewers_in_new_pool(client):
    r = client.patch("/papers/7", json={"track_id": 4})     # reviewers 3 and 1; 1 not in SRML pool
    assert r.status_code == 409 and r.json()["error"] == "reviewer_not_in_pool"


def test_authorship_change_that_creates_self_review_is_rejected(client):
    authors = [{"author_id": 7, "author_position": 1, "is_corresponding": True},
               {"author_id": 1, "author_position": 2}]
    r = client.patch("/papers/4", json={"authors": authors})
    assert r.status_code == 409 and r.json()["error"] == "self_review_rejected"
    assert [a["author_id"] for a in client.get("/papers/4").json()["authors"]] == [7]


def test_replace_authors_and_keywords(client):
    # swap positions of the two authors of paper 1: delete-then-insert avoids UNIQUE clashes
    authors = [{"author_id": 5, "author_position": 1, "is_corresponding": True},
               {"author_id": 1, "author_position": 2}]
    r = client.patch("/papers/1", json={"authors": authors, "keywords": ["joins", "learned optimizers"],
                                        "title": "Learned Join Ordering"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert [(a["author_id"], a["is_corresponding"]) for a in body["authors"]] == [(5, True), (1, False)]
    assert body["keywords"] == ["joins", "learned optimizers"]
    assert body["title"] == "Learned Join Ordering"


def test_version_crud(client):
    r = client.post("/papers/4/versions", json={"file_location": "storage/papers/P0004/v2.pdf"})
    assert r.status_code == 201 and r.json()["current_version_no"] == 2
    r = client.patch("/papers/4/versions/2", json={"change_note": "Camera-ready version"})
    assert r.status_code == 200 and r.json()["versions"][0]["change_note"] == "Camera-ready version"
    r = client.post("/papers/4/versions", json={"version_no": 2, "file_location": "dup.pdf"})
    assert r.status_code == 409 and r.json()["constraint"] == "pk_paper_version"
    r = client.post("/papers/4/versions", json={"version_no": 0, "file_location": "zero.pdf"})
    assert r.status_code == 422 and r.json()["constraint"] == "chk_pv_version_positive"
    assert client.delete("/papers/4/versions/2").status_code == 200
    r = client.delete("/papers/4/versions/1")
    assert r.status_code == 409 and r.json()["error"] == "version_required"
    assert [v["version_no"] for v in client.get("/papers/1/versions").json()] == [3, 2, 1]


def test_delete_paper_cascades(client):
    r = client.delete("/papers/5")
    assert r.status_code == 200
    assert r.json()["details"]["cascaded"] == {"authorships": 2, "keywords": 2, "versions": 2, "reviews": 1}
    assert client.get("/papers/5").status_code == 404
    assert client.get("/reviews/8").status_code == 404
    assert count(client, "/users") == 12


# --------------------------------------------------------------------------- reviews

def test_create_update_delete_review(client):
    r = client.post("/reviews", json=NEW_REVIEW)
    assert r.status_code == 201, r.text
    review_id = r.json()["review_id"]
    assert r.json()["reviewer_name"] == "Dana Bekova"
    r = client.patch(f"/reviews/{review_id}", json={"overall_score": 3, "recommendation": "reject"})
    assert r.status_code == 200 and r.json()["overall_score"] == 3
    assert client.delete(f"/reviews/{review_id}").status_code == 200
    assert client.get(f"/reviews/{review_id}").status_code == 404


def test_self_review_is_rejected(client):
    for paper_id, reviewer_id in ((1, 1), (9, 4), (8, 11)):
        r = client.post("/reviews", json={**NEW_REVIEW, "paper_id": paper_id, "reviewer_id": reviewer_id})
        assert r.status_code == 409, r.text
        assert r.json()["error"] == "self_review_rejected"
    assert count(client, "/reviews") == 16


def test_reassigning_review_to_author_is_rejected(client):
    r = client.patch("/reviews/1", json={"reviewer_id": 1})
    assert r.status_code == 409 and r.json()["error"] == "self_review_rejected"


def test_review_value_checks(client):
    r = client.post("/reviews", json={**NEW_REVIEW, "overall_score": 7})
    assert r.status_code == 422 and r.json()["constraint"] == "chk_review_score_range"
    r = client.post("/reviews", json={**NEW_REVIEW, "recommendation": "maybe"})
    assert r.status_code == 422 and r.json()["constraint"] == "chk_review_recommendation"
    r = client.post("/reviews", json={**NEW_REVIEW, "comments_for_authors": "  "})
    assert r.status_code == 422 and r.json()["constraint"] == "chk_review_comments_not_blank"


def test_one_review_per_reviewer_and_paper(client):
    r = client.post("/reviews", json={**NEW_REVIEW, "paper_id": 1, "reviewer_id": 3})
    assert r.status_code == 409 and r.json()["constraint"] == "uq_review_paper_reviewer"


def test_reviewer_must_be_in_pool_and_have_role(client):
    r = client.post("/reviews", json={**NEW_REVIEW, "reviewer_id": 10})
    assert r.status_code == 409 and r.json()["error"] == "reviewer_not_in_pool"
    r = client.post("/reviews", json={**NEW_REVIEW, "reviewer_id": 2})
    assert r.status_code == 422


# --------------------------------------------------------------------------- sessions

def test_session_crud(client):
    r = client.post("/sessions", json=NEW_SESSION)
    assert r.status_code == 201, r.text
    session_id = r.json()["session_id"]
    r = client.patch(f"/sessions/{session_id}", json={"room_label": "Main Hall"})
    assert r.status_code == 200 and r.json()["room_label"] == "Main Hall"
    assert client.delete(f"/sessions/{session_id}").status_code == 200
    assert client.get(f"/sessions/{session_id}").status_code == 404


def test_session_checks(client):
    r = client.post("/sessions", json={**NEW_SESSION, "start_time": "17:00:00"})
    assert r.status_code == 422 and r.json()["constraint"] == "chk_session_end_after_start"
    r = client.post("/sessions", json={**NEW_SESSION, "chair_id": 10})
    assert r.status_code == 409 and r.json()["error"] == "chair_not_in_pool"
    r = client.post("/sessions", json={**NEW_SESSION, "session_date": "2027-07-01"})
    assert r.status_code == 409 and r.json()["error"] == "session_date_outside_conference"


def test_moving_session_with_papers_to_other_conference_is_rejected(client):
    r = client.patch("/sessions/1", json={"conference_id": 2, "session_date": "2027-05-20", "chair_id": 3})
    assert r.status_code == 409 and r.json()["error"] == "invalid_session_assignment"
    r = client.patch("/sessions/3", json={"conference_id": 2, "session_date": "2027-05-20", "chair_id": 10})
    assert r.status_code == 200 and r.json()["conference_id"] == 2


def test_delete_session_unschedules_its_papers(client):
    r = client.delete("/sessions/1")
    assert r.status_code == 200 and r.json()["details"]["unscheduled_paper_ids"] == [1, 2]
    assert client.get("/papers/1").json()["session"] is None
    assert client.get("/papers/1").json()["status"] == "accepted"


# --------------------------------------------------------------------------- reference data and admin

def test_reference_data(client):
    conferences = client.get("/conferences").json()
    assert [c["acronym"] for c in conferences] == ["ACDB 2027", "SRML 2027", "EIRW 2027"]
    assert conferences[2]["tracks"][0]["paper_count"] == 0
    assert len(client.get("/tracks?conference_id=1").json()) == 3
    labels = client.get("/labels").json()
    assert "Databases" in labels["expertise"] and labels["recommendations"] == ["accept", "reject"]


def test_schedule_view(client):
    rows = client.get("/schedule").json()
    assert [r["paper_id"] for r in rows] == [1, 2, 3, 9]
    assert rows[0]["chair_full_name"] == "Dana Bekova"


def test_unknown_ids_give_404(client):
    for path in ("/users/999", "/papers/999", "/reviews/999", "/sessions/999", "/conferences/999"):
        r = client.get(path)
        assert r.status_code == 404 and r.json()["error"] == "not_found"


def test_reset_database(client):
    client.delete("/papers/5")
    assert client.post("/admin/reset-database").status_code == 403
    r = client.post("/admin/reset-database", headers={"X-Reset-Token": "test-token"})
    assert r.status_code == 200
    assert count(client, "/papers") == 13


def test_home_and_docs(client):
    assert "Swagger" in client.get("/").text
    assert client.get("/docs").status_code == 200
    assert client.get("/openapi.json").status_code == 200
