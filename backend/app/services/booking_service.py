"""Booking workflows with atomic seat inventory changes."""

from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models import Booking
from app.repositories import booking_repository


class BookingEventNotFoundError(LookupError):
    """Raised when a booking references a missing event."""


class BookingNotFoundError(LookupError):
    """Raised when a booking is missing or belongs to a different user."""


class EventAlreadyStartedError(ValueError):
    """Raised when an event can no longer be booked or cancelled."""


class InsufficientSeatsError(ValueError):
    """Raised when an event has fewer available seats than requested."""


class BookingAlreadyCancelledError(ValueError):
    """Raised when a cancelled booking is cancelled again."""


class BookingTotalOutOfRangeError(ValueError):
    """Raised when the historical total does not fit the database column."""


class SeatInventoryError(ValueError):
    """Raised when stored seat inventory cannot safely be restored."""


_MAX_TOTAL_PRICE = Decimal("99999999.99")


def _is_future_event(event_datetime: datetime, now: datetime) -> bool:
    if event_datetime.tzinfo is None or event_datetime.utcoffset() is None:
        event_datetime = event_datetime.replace(tzinfo=timezone.utc)
    return event_datetime > now


def book_tickets(
    session: Session, *, user_id: int, event_id: int, tickets: int
) -> Booking:
    now = datetime.now(timezone.utc)
    ticket_price = booking_repository.reserve_event_seats(
        session, event_id=event_id, tickets=tickets, now=now
    )
    if ticket_price is None:
        session.rollback()
        event = booking_repository.get_event(session, event_id)
        if event is None:
            raise BookingEventNotFoundError
        if not _is_future_event(event.event_datetime, now):
            raise EventAlreadyStartedError
        raise InsufficientSeatsError

    total_price = (ticket_price * tickets).quantize(Decimal("0.01"))
    if total_price > _MAX_TOTAL_PRICE:
        session.rollback()
        raise BookingTotalOutOfRangeError

    booking = Booking(
        user_id=user_id,
        event_id=event_id,
        tickets=tickets,
        total_price=total_price,
        status="confirmed",
    )
    try:
        return booking_repository.create_booking(session, booking)
    except SQLAlchemyError:
        session.rollback()
        raise


def list_my_bookings(
    session: Session, *, user_id: int, limit: int, offset: int
) -> tuple[list[Booking], int]:
    return booking_repository.list_user_bookings(
        session, user_id=user_id, limit=limit, offset=offset
    )


def cancel_booking(
    session: Session, *, booking_id: int, user_id: int
) -> Booking:
    now = datetime.now(timezone.utc)
    claimed_booking = booking_repository.claim_booking_for_cancellation(
        session, booking_id=booking_id, user_id=user_id
    )
    if claimed_booking is None:
        session.rollback()
        existing_booking = booking_repository.get_booking(session, booking_id)
        if existing_booking is None or existing_booking.user_id != user_id:
            raise BookingNotFoundError
        raise BookingAlreadyCancelledError

    event_id, tickets = claimed_booking
    event = booking_repository.get_event(session, event_id, lock=True)
    if event is None:
        session.rollback()
        raise BookingEventNotFoundError
    if not _is_future_event(event.event_datetime, now):
        session.rollback()
        raise EventAlreadyStartedError
    if not booking_repository.restore_event_seats(
        session, event_id=event_id, tickets=tickets
    ):
        session.rollback()
        raise SeatInventoryError

    booking = booking_repository.get_booking(session, booking_id)
    if booking is None:
        session.rollback()
        raise BookingNotFoundError
    try:
        return booking_repository.save_booking(session, booking)
    except SQLAlchemyError:
        session.rollback()
        raise
