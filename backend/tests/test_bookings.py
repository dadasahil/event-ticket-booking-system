"""API tests for ticket reservation, history, and cancellation."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.core.security import create_access_token
from app.db.base import Base
from app.db.session import get_db
from app.models import Booking, Event, User
from main import app


@pytest.fixture
def booking_client(monkeypatch: pytest.MonkeyPatch, tmp_path):
    monkeypatch.setenv("JWT_SECRET_KEY", "test-only-signing-key-at-least-32-bytes")
    monkeypatch.setenv("JWT_ALGORITHM", "HS256")
    monkeypatch.setenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30")
    database_path = tmp_path / "booking-tests.sqlite3"
    engine = create_engine(
        f"sqlite+pysqlite:///{database_path}",
        connect_args={"check_same_thread": False, "timeout": 20},
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)
    with session_factory() as session:
        session.add_all(
            [
                User(id=1, name="Admin", email="admin@example.com", hashed_password="hash", role="admin"),
                User(id=2, name="User Two", email="two@example.com", hashed_password="hash", role="user"),
                User(id=3, name="User Three", email="three@example.com", hashed_password="hash", role="user"),
            ]
        )
        future = datetime.now(timezone.utc) + timedelta(days=30)
        session.add_all(
            [
                Event(id=1, organizer_id=1, event_code="EVT-FUTURE", name="Future Concert", venue="Central Hall", category="Music", event_datetime=future, ticket_price=Decimal("123.45"), total_seats=5, available_seats=5),
                Event(id=2, organizer_id=1, event_code="EVT-PAST", name="Past Concert", venue="Central Hall", category="Music", event_datetime=datetime.now(timezone.utc) - timedelta(days=1), ticket_price=Decimal("50.00"), total_seats=5, available_seats=5),
                Event(id=3, organizer_id=1, event_code="EVT-SOLD", name="Sold Out", venue="Central Hall", category="Music", event_datetime=future, ticket_price=Decimal("50.00"), total_seats=1, available_seats=0),
                Event(id=4, organizer_id=1, event_code="EVT-LAST", name="Last Seat", venue="Central Hall", category="Music", event_datetime=future, ticket_price=Decimal("25.00"), total_seats=1, available_seats=1),
            ]
        )
        session.commit()

    def override_get_db():
        with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            yield client, session_factory
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def _headers(user_id: int = 2) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(user_id)}"}


def _book(client: TestClient, *, event_id: int = 1, tickets=2, user_id: int = 2):
    return client.post(
        f"/api/events/{event_id}/book",
        json={"tickets": tickets},
        headers=_headers(user_id),
    )


def test_successful_booking_calculates_historical_total_and_reduces_seats(booking_client):
    client, session_factory = booking_client

    response = _book(client, tickets=2)

    assert response.status_code == 201, response.text
    booking = response.json()
    assert booking["status"] == "confirmed"
    assert booking["tickets"] == 2
    assert Decimal(booking["total_price"]) == Decimal("246.90")
    with session_factory() as session:
        assert session.get(Event, 1).available_seats == 3
        saved = session.get(Booking, booking["id"])
        assert saved is not None
        assert saved.status == "confirmed"
        assert saved.total_price == Decimal("246.90")


@pytest.mark.parametrize("tickets", [0, -1, 1.5, "two", "2"])
def test_booking_rejects_invalid_ticket_quantities(booking_client, tickets):
    client, session_factory = booking_client

    response = _book(client, tickets=tickets)

    assert response.status_code == 422
    with session_factory() as session:
        assert session.get(Event, 1).available_seats == 5
        assert session.scalar(select(Booking.id)) is None


def test_booking_requires_authentication_and_rejects_missing_events(booking_client):
    client, _ = booking_client
    assert client.post("/api/events/1/book", json={"tickets": 1}).status_code == 401
    assert _book(client, event_id=999, tickets=1).status_code == 404


@pytest.mark.parametrize(
    ("event_id", "tickets", "expected_status"),
    [(1, 6, 409), (3, 1, 409), (2, 1, 409)],
)
def test_failed_booking_does_not_change_seats_or_create_records(
    booking_client, event_id, tickets, expected_status
):
    client, session_factory = booking_client
    with session_factory() as session:
        before = session.get(Event, event_id).available_seats

    response = _book(client, event_id=event_id, tickets=tickets)

    assert response.status_code == expected_status
    with session_factory() as session:
        assert session.get(Event, event_id).available_seats == before
        assert session.scalar(select(Booking.id).where(Booking.event_id == event_id)) is None


def test_my_bookings_only_returns_the_current_users_history_and_paginates(booking_client):
    client, _ = booking_client
    first = _book(client, tickets=1, user_id=2)
    second = _book(client, tickets=1, user_id=3)
    assert first.status_code == second.status_code == 201

    response = client.get("/api/bookings/me", headers=_headers(2))
    page = client.get("/api/bookings/me", params={"limit": 1, "offset": 0}, headers=_headers(2))

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["id"] == first.json()["id"]
    assert response.json()["items"][0]["event"]["name"] == "Future Concert"
    assert page.json()["limit"] == 1
    assert page.json()["items"][0]["user_id"] == 2


def test_cancellation_restores_seats_once_and_updates_status(booking_client):
    client, session_factory = booking_client
    booking = _book(client, tickets=2).json()

    cancelled = client.post(
        f"/api/bookings/{booking['id']}/cancel", headers=_headers(2)
    )
    repeated = client.post(
        f"/api/bookings/{booking['id']}/cancel", headers=_headers(2)
    )

    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"
    assert repeated.status_code == 409
    with session_factory() as session:
        assert session.get(Event, 1).available_seats == 5
        assert session.get(Booking, booking["id"]).status == "cancelled"


def test_concurrent_cancellation_restores_a_booking_only_once(booking_client):
    client, session_factory = booking_client
    booking = _book(client, tickets=1).json()

    def cancel():
        with TestClient(app) as concurrent_client:
            return concurrent_client.post(
                f"/api/bookings/{booking['id']}/cancel", headers=_headers(2)
            ).status_code

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(lambda _index: cancel(), range(2)))

    assert sorted(results) == [200, 409]
    with session_factory() as session:
        assert session.get(Event, 1).available_seats == 5
        assert session.get(Booking, booking["id"]).status == "cancelled"


def test_booking_cannot_be_cancelled_by_another_user_or_after_event_start(booking_client):
    client, session_factory = booking_client
    booking = _book(client, tickets=1, user_id=2).json()

    forbidden = client.post(
        f"/api/bookings/{booking['id']}/cancel", headers=_headers(3)
    )
    assert forbidden.status_code == 404
    with session_factory() as session:
        event = session.get(Event, 1)
        event.event_datetime = datetime.now(timezone.utc) - timedelta(minutes=1)
        session.commit()

    too_late = client.post(
        f"/api/bookings/{booking['id']}/cancel", headers=_headers(2)
    )
    assert too_late.status_code == 409
    with session_factory() as session:
        assert session.get(Booking, booking["id"]).status == "confirmed"
        assert session.get(Event, 1).available_seats == 4


def test_booking_price_is_not_changed_by_later_event_price_updates(booking_client):
    client, session_factory = booking_client
    booking = _book(client, tickets=2).json()
    with session_factory() as session:
        event = session.get(Event, 1)
        event.ticket_price = Decimal("999.00")
        session.commit()

    history = client.get("/api/bookings/me", headers=_headers(2)).json()["items"][0]

    assert Decimal(history["total_price"]) == Decimal("246.90")
    with session_factory() as session:
        assert session.get(Booking, booking["id"]).total_price == Decimal("246.90")


def test_booking_total_must_fit_the_stored_currency_precision(booking_client):
    client, session_factory = booking_client
    with session_factory() as session:
        event = session.get(Event, 1)
        event.ticket_price = Decimal("99999999.99")
        session.commit()

    response = _book(client, tickets=2)

    assert response.status_code == 422
    with session_factory() as session:
        assert session.get(Event, 1).available_seats == 5
        assert session.scalar(select(Booking.id)) is None


def test_concurrent_requests_cannot_reserve_the_same_last_seat(booking_client):
    client, session_factory = booking_client

    def reserve(user_id: int):
        with TestClient(app) as concurrent_client:
            return _book(concurrent_client, event_id=4, tickets=1, user_id=user_id).status_code

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(reserve, (2, 3)))

    assert sorted(results) == [201, 409]
    with session_factory() as session:
        assert session.get(Event, 4).available_seats == 0
        assert session.scalar(select(Booking.id).where(Booking.event_id == 4)) is not None
