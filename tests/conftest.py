import pytest

from backend.app.database import models  # noqa: F401
from backend.app.database.session import Base, engine


@pytest.fixture(autouse=True)
def reset_database():
    """Give each test a clean database while exercising the configured DB engine."""

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


@pytest.fixture
def client():
    from fastapi.testclient import TestClient

    from backend.app.main import app

    with TestClient(app) as test_client:
        yield test_client
