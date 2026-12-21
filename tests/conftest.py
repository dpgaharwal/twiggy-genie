import os

os.environ.setdefault("DATABASE_URL", "sqlite:///./test_twiggy.db")
os.environ.setdefault("JWT_SECRET", "test-secret")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture(scope="session")
def c():
    with TestClient(app) as client:
        yield client
