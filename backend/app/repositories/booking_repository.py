"""Persistence queries for ticket booking and cancellation."""

from decimal import Decimal

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session, joinedload

from app.models import Booking, Event


def reserve_event_seats(
    session: Session, *, event_id: int, tickets: int, now
) -> Decimal | None:
    """Atomically reserve seats only when the event is future and capacity remains."""
    statement = (
        update(Event)
        .where(
            Event.id == event_id,
            Event.event_datetime > now,
            Event.available_seats >= tickets,
        )
        .values(available_seats=Event.available_seats - tickets)
        .returning(Event.ticket_price)
        .execution_options(synchronize_session=False)
    )
    row = session.execute(statement).one_or_none()
    if row is None:
        return None
    return Decimal(row.ticket_price)


def get_event(session: Session, event_id: int, *, lock: bool = False) -> Event | None:
    statement = select(Event).where(Event.id == event_id)
    if lock:
        statement = statement.with_for_update()
    return session.scalar(statement)


def create_booking(session: Session, booking: Booking) -> Booking:
    session.add(booking)
    session.commit()
    session.refresh(booking)
    return booking


def get_booking(session: Session, booking_id: int, *, lock: bool = False) -> Booking | None:
    statement = select(Booking).where(Booking.id == booking_id)
    if lock:
        statement = statement.with_for_update()
    return session.scalar(statement)


def claim_booking_for_cancellation(
    session: Session, *, booking_id: int, user_id: int
):
    """Change confirmed to cancelled once, returning the inventory to restore."""
    statement = (
        update(Booking)
        .where(
            Booking.id == booking_id,
            Booking.user_id == user_id,
            Booking.status == "confirmed",
        )
        .values(status="cancelled")
        .returning(Booking.event_id, Booking.tickets)
        .execution_options(synchronize_session=False)
    )
    return session.execute(statement).one_or_none()


def restore_event_seats(
    session: Session, *, event_id: int, tickets: int
) -> bool:
    """Restore seats only when doing so stays within the event's total capacity."""
    statement = (
        update(Event)
        .where(
            Event.id == event_id,
            Event.available_seats + tickets <= Event.total_seats,
        )
        .values(available_seats=Event.available_seats + tickets)
        .returning(Event.id)
        .execution_options(synchronize_session=False)
    )
    return session.execute(statement).one_or_none() is not None


def save_booking(session: Session, booking: Booking) -> Booking:
    session.commit()
    session.refresh(booking)
    return booking


def list_user_bookings(
    session: Session, *, user_id: int, limit: int, offset: int
) -> tuple[list[Booking], int]:
    total = session.scalar(
        select(func.count()).select_from(Booking).where(Booking.user_id == user_id)
    ) or 0
    items = list(
        session.scalars(
            select(Booking)
            .options(joinedload(Booking.event))
            .where(Booking.user_id == user_id)
            .order_by(Booking.booked_at.desc(), Booking.id.desc())
            .limit(limit)
            .offset(offset)
        )
    )
    return items, total
