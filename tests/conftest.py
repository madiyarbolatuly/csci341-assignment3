"""Test configuration: every test starts from a freshly seeded test database.

Set TEST_DATABASE_URL to an empty PostgreSQL database that may be reset, e.g.
    createdb conference_test
    TEST_DATABASE_URL=postgresql://postgres:postgres@localhost:5432/conference_test pytest
"""

import os

os.environ["DATABASE_URL"] = os.environ.get(
    "TEST_DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/conference_test")
os.environ["AUTO_INIT_DB"] = "1"
os.environ["RESET_TOKEN"] = "test-token"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.database import reset_database  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture()
def client():
    reset_database()
    with TestClient(app) as test_client:
        yield test_client
