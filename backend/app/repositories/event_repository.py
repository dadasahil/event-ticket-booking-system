"""Database queries and persistence operations for events."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Booking, Event


class DuplicateEventCodeError(ValueError):
    """Raised when an event code is already in use."""


def get_event(session: Session, event_id: int, *, lock: bool = False) -> Event | None:
    statement = select(Event).where(Event.id == event_id)
    if lock:
        statement = statement.with_for_update()
    return session.scalar(statement)


def event_code_exists(session: Session, event_code: str, *, excluding_id: int | None = None) -> bool:
    statement = select(Event.id).where(Event.event_code == event_code)
    if excluding_id is not None:
        statement = statement.where(Event.id != excluding_id)
    return session.scalar(statement) is not None


def create_event(session: Session, event: Event) -> Event:
    session.add(event)
    try:
        session.commit()
    except IntegrityError as error:
        session.rollback()
        if event_code_exists(session, event.event_code):
            raise DuplicateEventCodeError from error
        raise
    session.refresh(event)
    return event


def save_event(session: Session, event: Event) -> Event:
    try:
        session.commit()
    except IntegrityError as error:
        session.rollback()
        if event_code_exists(session, event.event_code, excluding_id=event.id):
            raise DuplicateEventCodeError from error
        raise
    session.refresh(event)
    return event


def list_upcoming_events(
    session: Session, *, now: datetime, limit: int, offset: int
) -> tuple[list[Event], int]:
    filters = Event.event_datetime >= now
    total = session.scalar(select(func.count()).select_from(Event).where(filters)) or 0
    items = list(
        session.scalars(
            select(Event)
            .where(filters)
            .order_by(Event.event_datetime.asc(), Event.id.asc())
            .limit(limit)
            .offset(offset)
        )
    )
    return items, total


def list_past_events(
    session: Session, *, now: datetime, limit: int, offset: int
) -> tuple[list[Event], int]:
    """Return completed events newest first for the public history gallery."""
    filters = Event.event_datetime < now
    total = session.scalar(select(func.count()).select_from(Event).where(filters)) or 0
    items = list(
        session.scalars(
            select(Event)
            .where(filters)
            .order_by(Event.event_datetime.desc(), Event.id.desc())
            .limit(limit)
            .offset(offset)
        )
    )
    return items, total


def search_events(
    session: Session,
    *,
    now: datetime,
    limit: int,
    offset: int,
    name: str | None = None,
    venue: str | None = None,
    category: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    min_price: Decimal | None = None,
    max_price: Decimal | None = None,
) -> tuple[list[Event], int]:
    filters = [Event.event_datetime >= now]
    if name:
        filters.append(Event.name.ilike(f"%{name.strip()}%"))
    if venue:
        filters.append(Event.venue.ilike(f"%{venue.strip()}%"))
    if category:
        filters.append(func.lower(Event.category) == category.strip().casefold())
    if date_from is not None:
        filters.append(Event.event_datetime >= date_from)
    if date_to is not None:
        filters.append(Event.event_datetime <= date_to)
    if min_price is not None:
        filters.append(Event.ticket_price >= min_price)
    if max_price is not None:
        filters.append(Event.ticket_price <= max_price)

    total = session.scalar(select(func.count()).select_from(Event).where(*filters)) or 0
    items = list(
        session.scalars(
            select(Event)
            .where(*filters)
            .order_by(Event.event_datetime.asc(), Event.id.asc())
            .limit(limit)
            .offset(offset)
        )
    )
    return items, total


def has_booking_history(session: Session, event_id: int) -> bool:
    return session.scalar(select(Booking.id).where(Booking.event_id == event_id).limit(1)) is not None


def delete_event(session: Session, event: Event) -> None:
    session.delete(event)
    session.commit()
