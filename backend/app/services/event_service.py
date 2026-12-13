"""Event management use cases and business rules."""

from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models import Event
from app.repositories import event_repository
from app.schemas.events import EventCreate, EventUpdate


class EventNotFoundError(LookupError):
    """Raised when an event does not exist."""


class EventHasBookingsError(ValueError):
    """Raised when deletion would discard booking history."""


class InvalidSeatCapacityError(ValueError):
    """Raised when an update would invalidate sold or reserved seats."""


def get_event(session: Session, *, event_id: int) -> Event | None:
    """Return one event without exposing repository details to the route layer."""
    return event_repository.get_event(session, event_id)


def create_event(session: Session, *, organizer_id: int, data: EventCreate) -> Event:
    if event_repository.event_code_exists(session, data.event_code):
        raise event_repository.DuplicateEventCodeError
    event = Event(
        organizer_id=organizer_id,
        event_code=data.event_code,
        name=data.name,
        description=data.description,
        official_url=data.official_url,
        venue=data.venue,
        category=data.category,
        event_datetime=data.event_datetime,
        ticket_price=data.ticket_price,
        total_seats=data.total_seats,
        available_seats=data.total_seats,
    )
    return event_repository.create_event(session, event)


def list_upcoming_events(session: Session, *, limit: int, offset: int):
    return event_repository.list_upcoming_events(
        session, now=datetime.now(timezone.utc), limit=limit, offset=offset
    )


def list_past_events(session: Session, *, limit: int, offset: int):
    """Return completed event history without changing the booking catalogue."""
    return event_repository.list_past_events(
        session, now=datetime.now(timezone.utc), limit=limit, offset=offset
    )


def search_events(
    session: Session,
    *,
    limit: int,
    offset: int,
    name: str | None = None,
    venue: str | None = None,
    category: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    min_price: Decimal | None = None,
    max_price: Decimal | None = None,
):
    for filter_name, filter_value in (
        ("date_from", date_from),
        ("date_to", date_to),
    ):
        if filter_value is not None and (
            filter_value.tzinfo is None or filter_value.utcoffset() is None
        ):
            raise ValueError(f"{filter_name} must include a timezone")
    if date_from is not None and date_to is not None and date_from > date_to:
        raise ValueError("date_from must be earlier than or equal to date_to")
    if min_price is not None and max_price is not None and min_price > max_price:
        raise ValueError("min_price must be less than or equal to max_price")
    return event_repository.search_events(
        session,
        now=datetime.now(timezone.utc),
        limit=limit,
        offset=offset,
        name=name,
        venue=venue,
        category=category,
        date_from=date_from,
        date_to=date_to,
        min_price=min_price,
        max_price=max_price,
    )


def update_event(session: Session, *, event_id: int, data: EventUpdate) -> Event:
    event = event_repository.get_event(session, event_id, lock=True)
    if event is None:
        raise EventNotFoundError

    changes = data.model_dump(exclude_unset=True)
    new_event_code = changes.get("event_code")
    if new_event_code and event_repository.event_code_exists(
        session, new_event_code, excluding_id=event_id
    ):
        raise event_repository.DuplicateEventCodeError

    if "total_seats" in changes:
        reserved_seats = event.total_seats - event.available_seats
        new_total = changes["total_seats"]
        if new_total < reserved_seats:
            raise InvalidSeatCapacityError
        event.available_seats = new_total - reserved_seats
        event.total_seats = new_total

    for field_name, value in changes.items():
        if field_name != "total_seats":
            setattr(event, field_name, value)
    return event_repository.save_event(session, event)


def delete_event(session: Session, *, event_id: int) -> str | None:
    event = event_repository.get_event(session, event_id, lock=True)
    if event is None:
        raise EventNotFoundError
    if event_repository.has_booking_history(session, event_id):
        raise EventHasBookingsError
    poster_url = event.poster_url
    event_repository.delete_event(session, event)
    return poster_url


def add_seats(session: Session, *, event_id: int, seats: int) -> Event:
    event = event_repository.get_event(session, event_id, lock=True)
    if event is None:
        raise EventNotFoundError
    if event.total_seats + seats > 2_147_483_647:
        raise InvalidSeatCapacityError
    event.total_seats += seats
    event.available_seats += seats
    return event_repository.save_event(session, event)


def update_event_poster(
    session: Session, *, event_id: int, poster_url: str
) -> tuple[Event, str | None]:
    """Replace an event poster and return the previous image URL for cleanup."""
    event = event_repository.get_event(session, event_id, lock=True)
    if event is None:
        raise EventNotFoundError
    previous_poster_url = event.poster_url
    event.poster_url = poster_url
    return event_repository.save_event(session, event), previous_poster_url
