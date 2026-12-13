"""Tests for the API health check."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import SQLAlchemyError

from app.db.session import get_db

from main import app

client = TestClient(app)


@pytest.fixture
def clear_database_override():
    yield
    app.dependency_overrides.pop(get_db, None)


def test_health_check_returns_ok() -> None:
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_cors_allows_the_local_vite_frontend() -> None:
    response = client.options(
        "/api/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_database_health_check_reports_reachable_database(clear_database_override) -> None:
    class FakeResult:
        @staticmethod
        def scalar_one() -> int:
            return 1

    class FakeSession:
        @staticmethod
        def execute(statement):
            assert str(statement) == "SELECT 1"
            return FakeResult()

    def override_get_db():
        yield FakeSession()

    app.dependency_overrides[get_db] = override_get_db

    response = client.get("/api/health/db")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "reachable"}


def test_database_health_check_hides_database_errors(clear_database_override) -> None:
    class FakeSession:
        @staticmethod
        def execute(_statement):
            raise SQLAlchemyError("sensitive connection details")

    def override_get_db():
        yield FakeSession()

    app.dependency_overrides[get_db] = override_get_db

    response = client.get("/api/health/db")

    assert response.status_code == 503
    assert response.json() == {"detail": "Database unavailable"}
    assert "sensitive connection details" not in response.text


def test_cors_headers_are_present_on_unhandled_server_errors(clear_database_override) -> None:
    class FakeSession:
        @staticmethod
        def execute(_statement):
            raise RuntimeError("unexpected internal failure")

    def override_get_db():
        yield FakeSession()

    app.dependency_overrides[get_db] = override_get_db
    error_client = TestClient(app, raise_server_exceptions=False)

    response = error_client.get(
        "/api/health/db",
        headers={"Origin": "http://localhost:5173"},
    )

    assert response.status_code == 500
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
