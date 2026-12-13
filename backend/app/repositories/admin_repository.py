"""Aggregate and list data used by the administrator dashboard."""

from datetime import datetime

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.models import Booking, Event


def get_dashboard_summary(session: Session, *, now: datetime) -> dict[str, int]:
    upcoming_filter = Event.event_datetime >= now
    return {
        "total_events": session.scalar(select(func.count()).select_from(Event)) or 0,
        "upcoming_events": session.scalar(
            select(func.count()).select_from(Event).where(upcoming_filter)
        ) or 0,
        "total_bookings": session.scalar(select(func.count()).select_from(Booking)) or 0,
        "available_seats": session.scalar(
            select(func.coalesce(func.sum(Event.available_seats), 0)).where(upcoming_filter)
        ) or 0,
    }


def list_all_events(
    session: Session, *, now: datetime, limit: int, offset: int
) -> tuple[list[Event], int]:
    total = session.scalar(select(func.count()).select_from(Event)) or 0
    upcoming_first = case((Event.event_datetime >= now, 0), else_=1)
    items = list(
        session.scalars(
            select(Event)
            .order_by(upcoming_first.asc(), Event.event_datetime.asc(), Event.id.asc())
            .limit(limit)
            .offset(offset)
        )
    )
    return items, total
