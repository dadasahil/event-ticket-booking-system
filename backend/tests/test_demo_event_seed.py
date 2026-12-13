"""Tests for the explicit sample event seed command."""

from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from app.db.base import Base
from app.models import Event, User
from scripts.seed_demo_events import seed_demo_events


def test_demo_event_seed_has_three_upcoming_photo_listings_per_category() -> None:
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)
    try:
        with Session(engine) as session:
            session.add(
                User(
                    name="Demo Admin",
                    email="admin@example.com",
                    hashed_password="test-only",
                    role="admin",
                )
            )
            session.commit()

            assert seed_demo_events(session, organizer_email=" ADMIN@example.com ") == 17
            events = list(session.scalars(select(Event)))
            assert len(events) == 17
            assert {category: sum(event.category == category for event in events) for category in {event.category for event in events}} == {
                "Music": 4,
                "Conference": 3,
                "Sports": 3,
                "Theatre": 4,
                "Film": 3,
            }
            assert all(event.event_datetime > datetime.now(timezone.utc).replace(tzinfo=None) for event in events)
            assert all(event.poster_url and event.poster_url.endswith(".jpg") for event in events)
            poster_directory = Path(__file__).parents[1] / "static" / "demo-posters"
            assert all((poster_directory / event.poster_url.rsplit("/", 1)[-1]).is_file() for event in events)

            anirudh = session.scalar(select(Event).where(Event.event_code == "DEMO-ANIRUDH-RHYTHM"))
            assert anirudh is not None
            assert "fictional" in anirudh.description.casefold()
            assert anirudh.official_url is None

            riverlight = session.scalar(
                select(Event).where(Event.event_code == "RIVERLIGHT-JAZZ")
            )
            assert riverlight is not None
            assert riverlight.name == "Riverlight Jazz Evening"
            assert riverlight.poster_url == "/demo-posters/sample-riverlight-jazz.jpg"
            assert riverlight.official_url is None
            assert "fictional" in riverlight.description.casefold()
            assert riverlight.event_datetime > datetime.now(timezone.utc).replace(tzinfo=None)

            riverlight.total_seats = 240
            riverlight.available_seats = 37
            session.commit()

            assert seed_demo_events(session, organizer_email="admin@example.com") == 0
            assert session.scalar(
                select(Event.available_seats).where(Event.event_code == "RIVERLIGHT-JAZZ")
            ) == 37
            assert session.scalar(select(func.count()).select_from(Event)) == 17
    finally:
        engine.dispose()
