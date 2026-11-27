"""Every request-body example offered in Swagger UI behaves as its label says.

Each example runs against freshly seeded data: labels starting with "Valid" must
succeed (2xx) and labels starting with "Rejected" must be refused (409 or 422).
"""

from app.database import reset_database

# path ids to use for examples of endpoints that take an id
PATH_IDS = {
    "/users/{user_id}": {"phone": 1, "add_reviewer_role": 5, "remove_author_role_in_use": 1},
    "/papers/{paper_id}": {"assign_valid": 4, "assign_other_conference": 4, "assign_not_accepted": 8,
                           "status_of_scheduled_paper": 1, "unschedule_and_reject": 1,
                           "author_who_reviewed": 4, "authors_and_keywords": 4},
    "/reviews/{review_id}": {"score": 1, "self_review": 1, "score_out_of_range": 1},
    "/sessions/{session_id}": {"rename": 1, "move_conference": 1},
}


def test_every_swagger_example_behaves_as_labelled(client):
    spec = client.get("/openapi.json").json()
    checked = 0
    for path, item in spec["paths"].items():
        for method, operation in item.items():
            body = operation.get("requestBody", {}).get("content", {}).get("application/json", {})
            for name, example in body.get("examples", {}).items():
                summary = example["summary"]
                url = path
                if "{" in path:
                    url = path.split("{")[0] + str(PATH_IDS[path][name])
                reset_database()
                response = client.request(method.upper(), url, json=example["value"])
                if summary.startswith("Valid"):
                    assert response.status_code in (200, 201), (summary, response.text)
                else:
                    assert summary.startswith("Rejected"), summary
                    assert response.status_code in (409, 422), (summary, response.text)
                checked += 1
    assert checked >= 35
