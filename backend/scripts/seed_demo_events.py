"""Seed fictional upcoming event examples with photo posters."""

import argparse
from datetime import datetime, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.session import get_engine
from app.models import Booking, Event, User


_INDIA = ZoneInfo("Asia/Kolkata")


def _future_date(days: int, hour: int) -> datetime:
    return (datetime.now(_INDIA) + timedelta(days=days)).replace(
        hour=hour, minute=0, second=0, microsecond=0
    )


def _sample_event(code, name, category, venue, days, hour, price, seats, poster, description):
    return {
        "event_code": code,
        "name": name,
        "description": f"Fictional demo listing only. {description} There is no real event or ticket offer.",
        "venue": venue,
        "category": category,
        "event_datetime": _future_date(days, hour),
        "ticket_price": Decimal(price),
        "total_seats": seats,
        "available_seats": seats,
        "poster_url": f"/demo-posters/{poster}",
        "official_url": None,
    }


_DEMO_EVENTS = (
    _sample_event("RIVERLIGHT-JAZZ", "Riverlight Jazz Evening", "Music", "Harbor Arts Hall, Mumbai", 12, 19, "650.00", 240, "sample-riverlight-jazz.jpg", "A warm jazz set by a fictional local ensemble."),
    _sample_event("DEMO-ANIRUDH-RHYTHM", "Anirudh: Rhythm Rewired", "Music", "Skyline Arena, Bengaluru", 16, 19, "2499.00", 5000, "sample-anirudh-rhythm-rewired.jpg", "A fictional concert concept featuring Anirudh; this listing is not a real show or endorsement."),
    _sample_event("DEMO-NEON-RAGA", "Neon Raga Nights", "Music", "Lotus Sound Garden, Hyderabad", 20, 18, "1499.00", 1800, "sample-neon-raga.jpg", "A sample fusion performance pairing electronic sound with Indian classical instruments."),
    _sample_event("DEMO-AURORA-SKIES", "Aurora Skies Live", "Music", "Open Air Pavilion, Pune", 24, 19, "1999.00", 2500, "sample-aurora-skies.jpg", "A made-up synth-pop band and light-show concept."),
    _sample_event("DEMO-FOUNDERS-FUTURES", "Founders & Futures Summit", "Conference", "Cedar Convention Hall, Pune", 10, 9, "3999.00", 1200, "sample-founders-summit.jpg", "Sample talks and workshops for early-stage founders."),
    _sample_event("DEMO-APPLIED-AI", "Applied AI Build Day", "Conference", "Tech Park Auditorium, Chennai", 17, 10, "1999.00", 600, "sample-ai-build-day.jpg", "A fictional hands-on day about building and evaluating AI features."),
    _sample_event("DEMO-DESIGN-SYSTEMS", "Design Systems Forum", "Conference", "Innovation Hub, Kochi", 23, 9, "2499.00", 450, "sample-design-forum.jpg", "A sample forum about design tokens, accessibility, and team workflows."),
    _sample_event("DEMO-CRICKET-FINALS", "City Premier Cricket Finals", "Sports", "Greenfield Grounds, Mumbai", 9, 15, "899.00", 22000, "sample-cricket-finals.jpg", "A fictional local league final and family fan zone."),
    _sample_event("DEMO-MIDNIGHT-MARATHON", "Midnight Marathon 10K", "Sports", "Harbor Loop, Mumbai", 15, 22, "699.00", 3000, "sample-midnight-marathon.jpg", "A made-up night run with a sample course and finisher medals."),
    _sample_event("DEMO-COASTAL-FOOTBALL", "Coastal Football Classic", "Sports", "Coastal Arena, Goa", 22, 17, "799.00", 12000, "sample-coastal-football.jpg", "A fictional friendly tournament for the demo catalogue."),
    _sample_event("MIDNIGHT-GARDEN", "Midnight at the Garden", "Theatre", "Lantern Garden Theatre, Pune", 8, 18, "480.00", 180, "sample-midnight-garden.jpg", "A fictional stage story by the sample theatre group The Lantern Players."),
    _sample_event("DEMO-LAST-TRAIN", "The Last Train to Kalyan", "Theatre", "Prithvi Playhouse, Mumbai", 13, 20, "799.00", 220, "sample-last-train.jpg", "A made-up one-act play about strangers sharing the final train home."),
    _sample_event("DEMO-SHAKUNTALA", "Shakuntala: A Musical", "Theatre", "Ravindra Kalakshetra, Bengaluru", 19, 18, "1299.00", 700, "sample-shakuntala.jpg", "A fictional musical with sample live-orchestra and dance staging."),
    _sample_event("DEMO-IMPROV-STARS", "Improv Under the Stars", "Theatre", "Lalit Courtyard, Delhi", 25, 20, "499.00", 150, "sample-improv-under-stars.jpg", "A fictional improvisation show built around audience suggestions."),
    _sample_event("DEMO-LAST-MONSOON", "The Last Monsoon", "Film", "Moonlight Cinema, Chennai", 11, 19, "350.00", 300, "sample-last-monsoon.jpg", "A made-up film premiere about a family returning to a coastal town."),
    _sample_event("DEMO-PAPER-MOONS", "Paper Moons", "Film", "Indigo Screen, Jaipur", 18, 19, "300.00", 220, "sample-paper-moons.jpg", "A fictional independent film screening followed by a sample discussion."),
    _sample_event("DEMO-CITY-5AM", "A City at 5AM", "Film", "Little Lantern Cinema, Delhi", 26, 20, "325.00", 250, "sample-city-at-5am.jpg", "A fictional city-night film screening for the sample catalogue."),
)


def seed_demo_events(session: Session, *, organizer_email: str) -> int:
    """Insert missing samples or refresh their listing details without resetting inventory."""
    organizer = session.scalar(
        select(User).where(func.lower(User.email) == organizer_email.strip().lower())
    )
    if organizer is None or organizer.role != "admin":
        raise ValueError("Choose an existing administrator account by email before seeding.")

    created_count = 0
    for event_data in _DEMO_EVENTS:
        event = session.scalar(select(Event).where(Event.event_code == event_data["event_code"]))
        if event is None:
            session.add(Event(organizer_id=organizer.id, **event_data))
            created_count += 1
            continue

        was_legacy_past_sample = (
            event.event_code in {"RIVERLIGHT-JAZZ", "MIDNIGHT-GARDEN"}
            and event.event_datetime < datetime.now(_INDIA).replace(tzinfo=None)
        )
        for field_name in (
            "name", "description", "venue", "category", "event_datetime",
            "ticket_price", "poster_url", "official_url",
        ):
            setattr(event, field_name, event_data[field_name])

        if was_legacy_past_sample:
            has_bookings = session.scalar(
                select(Booking.id).where(Booking.event_id == event.id).limit(1)
            )
            if has_bookings is None:
                event.total_seats = event_data["total_seats"]
                event.available_seats = event_data["available_seats"]

    session.commit()
    return created_count


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--organizer-email",
        required=True,
        help="Email address of an existing administrator account",
    )
    args = parser.parse_args()
    with Session(get_engine()) as session:
        try:
            created_count = seed_demo_events(session, organizer_email=args.organizer_email)
        except ValueError as error:
            parser.error(str(error))
    print(f"Seeded {created_count} new fictional upcoming event(s).")
    print("All sample dates and venue details are invented; no real tickets are on sale.")


if __name__ == "__main__":
    main()
