"""API tests for public event discovery and administrator event management."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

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
def event_client(monkeypatch: pytest.MonkeyPatch):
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
                User(id=1, name="Admin", email="admin@example.com", hashed_password="test", role="admin"),
                User(id=2, name="User", email="user@example.com", hashed_password="test", role="user"),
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


def _headers(user_id: int = 1) -> dict[str, str]:
    token = create_access_token(user_id)
    return {"Authorization": f"Bearer {token}"}


def _event_payload(**overrides) -> dict:
    payload = {
        "event_code": "EVT-001",
        "name": "Summer Concert",
        "description": "An evening of live music.",
        "venue": "Central Hall",
        "category": "Music",
        "event_datetime": (datetime.now(timezone.utc) + timedelta(days=30)).isoformat(),
        "ticket_price": "1250.00",
        "total_seats": 100,
    }
    payload.update(overrides)
    return payload


def _create_event(client: TestClient, **overrides) -> dict:
    response = client.post(
        "/api/events", json=_event_payload(**overrides), headers=_headers()
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_public_listing_returns_upcoming_events_in_date_order_and_paginates(event_client):
    client, _ = event_client
    later = _create_event(client, event_code="EVT-LATER", name="Later", event_datetime=(datetime.now(timezone.utc) + timedelta(days=60)).isoformat())
    sooner = _create_event(client, event_code="EVT-SOONER", name="Sooner", event_datetime=(datetime.now(timezone.utc) + timedelta(days=15)).isoformat())

    response = client.get("/api/events", params={"limit": 1, "offset": 0})

    assert response.status_code == 200
    assert response.json()["total"] == 2
    assert [item["id"] for item in response.json()["items"]] == [sooner["id"]]
    assert later["id"] != sooner["id"]


def test_public_listing_excludes_past_events_and_handles_empty_results(event_client):
    client, _ = event_client
    response = client.get("/api/events")
    assert response.status_code == 200
    assert response.json() == {"items": [], "total": 0, "limit": 20, "offset": 0}

    _create_event(client, event_datetime=(datetime.now(timezone.utc) + timedelta(days=1)).isoformat())
    assert client.get("/api/events").json()["total"] == 1


def test_admin_can_create_past_event_and_public_past_listing_is_separate(event_client):
    client, _ = event_client
    older = _create_event(
        client,
        event_code="EVT-OLDER-PAST",
        event_datetime=(datetime.now(timezone.utc) - timedelta(days=50)).isoformat(),
    )
    recent = _create_event(
        client,
        event_code="EVT-RECENT-PAST",
        event_datetime=(datetime.now(timezone.utc) - timedelta(days=10)).isoformat(),
    )
    upcoming = _create_event(
        client,
        event_code="EVT-UPCOMING",
        event_datetime=(datetime.now(timezone.utc) + timedelta(days=10)).isoformat(),
    )

    past_page = client.get("/api/events/past")
    upcoming_page = client.get("/api/events")

    assert past_page.status_code == 200
    assert past_page.json()["total"] == 2
    assert [item["id"] for item in past_page.json()["items"]] == [recent["id"], older["id"]]
    assert [item["id"] for item in upcoming_page.json()["items"]] == [upcoming["id"]]


def test_admin_can_move_an_event_into_past_and_it_remains_in_history(event_client):
    client, _ = event_client
    event = _create_event(client)

    response = client.put(
        f"/api/events/{event['id']}",
        json={"event_datetime": (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()},
        headers=_headers(),
    )

    assert response.status_code == 200, response.text
    assert response.json()["id"] == event["id"]
    assert client.get("/api/events/past").json()["total"] == 1


def test_event_search_combines_text_category_date_and_price_filters(event_client):
    client, _ = event_client
    matching = _create_event(client, name="Indie Film Night", venue="Riverside", category="Film", ticket_price="500.00")
    _create_event(client, event_code="EVT-OTHER", name="Jazz Night", venue="Riverside", category="Music", ticket_price="900.00")

    response = client.get(
        "/api/events/search",
        params={
            "name": "film",
            "venue": "river",
            "category": "film",
            "date_from": (datetime.now(timezone.utc) + timedelta(days=1)).isoformat(),
            "date_to": (datetime.now(timezone.utc) + timedelta(days=45)).isoformat(),
            "min_price": "400",
            "max_price": "600",
        },
    )

    assert response.status_code == 200
    assert [item["id"] for item in response.json()["items"]] == [matching["id"]]


@pytest.mark.parametrize(
    "params",
    [
        {"min_price": "500", "max_price": "100"},
        {
            "date_from": (datetime.now(timezone.utc) + timedelta(days=10)).isoformat(),
            "date_to": (datetime.now(timezone.utc) + timedelta(days=1)).isoformat(),
        },
    ],
)
def test_event_search_rejects_inverted_ranges(event_client, params):
    client, _ = event_client
    assert client.get("/api/events/search", params=params).status_code == 422


@pytest.mark.parametrize("date_filter", ["date_from", "date_to"])
def test_event_search_rejects_timezone_naive_date_filters(event_client, date_filter):
    client, _ = event_client

    response = client.get(
        "/api/events/search",
        params={date_filter: "2030-01-01T00:00:00"},
    )

    assert response.status_code == 422


def test_event_create_requires_admin_and_returns_persisted_event(event_client):
    client, _ = event_client

    assert client.post("/api/events", json=_event_payload()).status_code == 401
    assert client.post("/api/events", json=_event_payload(), headers=_headers(2)).status_code == 403
    response = client.post(
        "/api/events",
        json=_event_payload(
            event_code="evt-lowercase",
            official_url=" https://tickets.example.com/summer-concert ",
        ),
        headers=_headers(),
    )

    assert response.status_code == 201
    assert response.json()["event_code"] == "EVT-LOWERCASE"
    assert response.json()["available_seats"] == 100
    assert response.json()["organizer_id"] == 1
    assert response.json()["official_url"] == "https://tickets.example.com/summer-concert"


def test_event_poster_upload_requires_admin_and_saves_a_valid_raster_image(
    event_client, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
):
    from app.services import poster_storage

    monkeypatch.setattr(poster_storage, "get_upload_directory", lambda: tmp_path)
    client, session_factory = event_client
    event = _create_event(client)
    png_bytes = b"\x89PNG\r\n\x1a\n" + b"valid test image bytes"

    assert client.put(
        f"/api/events/{event['id']}/poster",
        files={"image": ("poster.png", png_bytes, "image/png")},
    ).status_code == 401

    response = client.put(
        f"/api/events/{event['id']}/poster",
        files={"image": ("poster.png", png_bytes, "image/png")},
        headers=_headers(),
    )

    assert response.status_code == 200, response.text
    poster_url = response.json()["poster_url"]
    assert poster_url.startswith("/uploads/")
    saved_poster = tmp_path / poster_url.rsplit("/", 1)[-1]
    assert saved_poster.read_bytes() == png_bytes
    with session_factory() as session:
        assert session.get(Event, event["id"]).poster_url == poster_url


def test_event_delete_removes_an_uploaded_poster(event_client, monkeypatch, tmp_path):
    from app.services import poster_storage

    monkeypatch.setattr(poster_storage, "get_upload_directory", lambda: tmp_path)
    client, _ = event_client
    event = _create_event(client)
    uploaded = client.put(
        f"/api/events/{event['id']}/poster",
        files={"image": ("poster.png", b"\x89PNG\r\n\x1a\nimage", "image/png")},
        headers=_headers(),
    )
    poster = tmp_path / uploaded.json()["poster_url"].rsplit("/", 1)[-1]

    assert poster.exists()
    assert client.delete(f"/api/events/{event['id']}", headers=_headers()).status_code == 204
    assert not poster.exists()


def test_event_poster_upload_rejects_svg_mismatched_types_and_oversized_images(
    event_client, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
):
    from app.services import poster_storage

    monkeypatch.setattr(poster_storage, "get_upload_directory", lambda: tmp_path)
    client, _ = event_client
    event = _create_event(client)
    url = f"/api/events/{event['id']}/poster"
    headers = _headers()

    svg = client.put(
        url,
        files={"image": ("poster.svg", b"<svg xmlns='http://www.w3.org/2000/svg' />", "image/svg+xml")},
        headers=headers,
    )
    mismatched = client.put(
        url,
        files={"image": ("poster.png", b"not a png", "image/png")},
        headers=headers,
    )
    oversized = client.put(
        url,
        files={"image": ("poster.png", b"\x89PNG\r\n\x1a\n" + b"x" * (5 * 1024 * 1024), "image/png")},
        headers=headers,
    )

    assert svg.status_code == 415
    assert mismatched.status_code == 415
    assert oversized.status_code == 413
    assert list(tmp_path.iterdir()) == []


def test_replacing_event_poster_removes_the_previous_uploaded_file(
    event_client, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
):
    from app.services import poster_storage

    monkeypatch.setattr(poster_storage, "get_upload_directory", lambda: tmp_path)
    client, _ = event_client
    event = _create_event(client)
    url = f"/api/events/{event['id']}/poster"
    headers = _headers()

    first = client.put(
        url,
        files={"image": ("first.png", b"\x89PNG\r\n\x1a\nfirst", "image/png")},
        headers=headers,
    )
    first_file = tmp_path / first.json()["poster_url"].rsplit("/", 1)[-1]
    second = client.put(
        url,
        files={"image": ("second.jpg", b"\xff\xd8\xffsecond", "image/jpeg")},
        headers=headers,
    )

    assert first.status_code == second.status_code == 200
    assert not first_file.exists()
    assert len(list(tmp_path.iterdir())) == 1


def test_bundled_demo_poster_is_served_without_authentication(event_client):
    client, _ = event_client

    response = client.get("/demo-posters/riverlight-jazz.svg")

    assert response.status_code == 200
    assert "Fictional Riverlight Jazz Evening" in response.text


def test_event_create_rejects_duplicate_code_and_invalid_fields(event_client):
    client, _ = event_client
    _create_event(client)

    duplicate = client.post("/api/events", json=_event_payload(), headers=_headers())
    assert duplicate.status_code == 409
    invalid_cases = [
        {"category": "  "},
        {"ticket_price": "-0.01"},
        {"total_seats": 0},
        {"event_code": ""},
        {"official_url": "javascript:alert(1)"},
        {"official_url": "https://user:secret@example.com/tickets"},
    ]
    for overrides in invalid_cases:
        response = client.post("/api/events", json=_event_payload(**overrides), headers=_headers())
        assert response.status_code == 422, response.text


def test_event_update_validates_duplicates_and_preserves_reserved_capacity(event_client):
    client, session_factory = event_client
    event = _create_event(client, total_seats=10)
    other = _create_event(client, event_code="EVT-002")
    with session_factory() as session:
        stored_event = session.get(Event, event["id"])
        assert stored_event is not None
        stored_event.available_seats = 4
        session.add(Booking(user_id=2, event_id=event["id"], tickets=6, total_price=Decimal("7500.00"), status="confirmed"))
        session.commit()

    too_small = client.put(
        f"/api/events/{event['id']}",
        json={"total_seats": 5},
        headers=_headers(),
    )
    assert too_small.status_code == 409
    duplicate = client.put(
        f"/api/events/{event['id']}",
        json={"event_code": other["event_code"]},
        headers=_headers(),
    )
    assert duplicate.status_code == 409

    updated = client.put(
        f"/api/events/{event['id']}", json={"total_seats": 12}, headers=_headers()
    )
    assert updated.status_code == 200
    assert updated.json()["total_seats"] == 12
    assert updated.json()["available_seats"] == 6
    assert client.put("/api/events/999", json={"name": "Missing"}, headers=_headers()).status_code == 404


def test_event_delete_preserves_booking_history_and_deletes_unbooked_event(event_client):
    client, session_factory = event_client
    protected = _create_event(client)
    deletable = _create_event(client, event_code="EVT-DELETE")
    with session_factory() as session:
        session.add(Booking(user_id=2, event_id=protected["id"], tickets=1, total_price=Decimal("1250.00"), status="cancelled"))
        session.commit()

    assert client.delete(f"/api/events/{protected['id']}", headers=_headers()).status_code == 409
    assert client.delete(f"/api/events/{deletable['id']}", headers=_headers()).status_code == 204
    assert client.delete("/api/events/999", headers=_headers()).status_code == 404
    with session_factory() as session:
        assert session.query(Booking).filter_by(event_id=protected["id"]).count() == 1


def test_add_seats_increases_total_and_available_and_requires_positive_integer(event_client):
    client, _ = event_client
    event = _create_event(client, total_seats=10)

    added = client.post(
        f"/api/events/{event['id']}/add-seats", json={"seats": 15}, headers=_headers()
    )
    assert added.status_code == 200
    assert added.json()["total_seats"] == 25
    assert added.json()["available_seats"] == 25
    assert client.post(f"/api/events/{event['id']}/add-seats", json={"seats": 0}, headers=_headers()).status_code == 422
    assert client.post(f"/api/events/{event['id']}/add-seats", json={"seats": 1.5}, headers=_headers()).status_code == 422
    assert client.post(f"/api/events/{event['id']}/add-seats", json={"seats": 1}, headers=_headers(2)).status_code == 403
    assert client.post("/api/events/999/add-seats", json={"seats": 1}, headers=_headers()).status_code == 404
    assert client.post(
        f"/api/events/{event['id']}/add-seats",
        json={"seats": 2_147_483_647},
        headers=_headers(),
    ).status_code == 409


def test_admin_mutations_reject_regular_users_and_timezone_less_event_dates(event_client):
    client, _ = event_client
    event = _create_event(client)

    assert client.put(
        f"/api/events/{event['id']}", json={"name": "Edited"}, headers=_headers(2)
    ).status_code == 403
    assert client.delete(f"/api/events/{event['id']}", headers=_headers(2)).status_code == 403
    invalid_date = client.post(
        "/api/events",
        json=_event_payload(
            event_code="EVT-NAIVE",
            event_datetime=(datetime.now() + timedelta(days=1)).isoformat(),
        ),
        headers=_headers(),
    )
    assert invalid_date.status_code == 422
