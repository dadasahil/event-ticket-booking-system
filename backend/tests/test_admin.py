"""Tests for administrator dashboard statistics and event listing."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import create_access_token
from app.db.base import Base
from app.db.session import get_db
from app.models import Booking, Event, User
from main import app


@pytest.fixture
def admin_client(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("JWT_SECRET_KEY", "test-only-signing-key-at-least-32-bytes")
    monkeypatch.setenv("JWT_ALGORITHM", "HS256")
    monkeypatch.setenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30")
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)
    with session_factory() as session:
        session.add_all(
            [
                User(id=1, name="Admin", email="admin@example.com", hashed_password="hash", role="admin"),
                User(id=2, name="User", email="user@example.com", hashed_password="hash", role="user"),
            ]
        )
        now = datetime.now(timezone.utc)
        session.add_all(
            [
                Event(id=1, organizer_id=1, event_code="EVT-FUTURE", name="Future Event", venue="Hall A", category="Music", event_datetime=now + timedelta(days=30), ticket_price=Decimal("100.00"), total_seats=20, available_seats=7),
                Event(id=2, organizer_id=1, event_code="EVT-PAST", name="Past Event", venue="Hall B", category="Film", event_datetime=now - timedelta(days=1), ticket_price=Decimal("50.00"), total_seats=10, available_seats=4),
            ]
        )
        session.flush()
        session.add_all(
            [
                Booking(user_id=2, event_id=1, tickets=2, total_price=Decimal("200.00"), status="confirmed"),
                Booking(user_id=2, event_id=2, tickets=1, total_price=Decimal("50.00"), status="cancelled"),
            ]
        )
        session.commit()

    def override_get_db():
        with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def _headers(user_id: int = 1):
    return {"Authorization": f"Bearer {create_access_token(user_id)}"}


def test_admin_dashboard_is_protected_and_returns_real_aggregates(admin_client):
    assert admin_client.get("/api/admin/dashboard").status_code == 401
    assert admin_client.get("/api/admin/dashboard", headers=_headers(2)).status_code == 403

    response = admin_client.get("/api/admin/dashboard", headers=_headers())

    assert response.status_code == 200
    assert response.json() == {
        "total_events": 2,
        "upcoming_events": 1,
        "total_bookings": 2,
        "available_seats": 7,
    }


def test_admin_event_list_includes_past_events_and_uses_pagination(admin_client):
    assert admin_client.get("/api/admin/events", headers=_headers(2)).status_code == 403

    response = admin_client.get(
        "/api/admin/events", params={"limit": 1, "offset": 0}, headers=_headers()
    )

    assert response.status_code == 200
    assert response.json()["total"] == 2
    assert len(response.json()["items"]) == 1
    next_page = admin_client.get(
        "/api/admin/events", params={"limit": 1, "offset": 1}, headers=_headers()
    ).json()
    assert next_page["items"][0]["name"] == "Past Event"
