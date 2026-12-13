"""Tests for the initial database model metadata."""

from sqlalchemy import CheckConstraint, inspect

from app.db.base import Base
from app.models import Booking, Event, User


def test_initial_models_register_expected_tables() -> None:
    assert set(Base.metadata.tables) == {"users", "events", "bookings"}
    assert User.__tablename__ == "users"
    assert Event.__tablename__ == "events"
    assert Booking.__tablename__ == "bookings"


def test_models_define_foreign_keys_and_relationships() -> None:
    assert next(iter(Event.__table__.c.organizer_id.foreign_keys)).target_fullname == "users.id"
    assert next(iter(Booking.__table__.c.user_id.foreign_keys)).target_fullname == "users.id"
    assert next(iter(Booking.__table__.c.event_id.foreign_keys)).target_fullname == "events.id"

    assert inspect(User).relationships.events.back_populates == "organizer"
    assert inspect(User).relationships.bookings.back_populates == "user"
    assert inspect(Event).relationships.bookings.back_populates == "event"


def test_models_define_unique_email_and_positive_value_constraints() -> None:
    assert User.__table__.c.email.unique is True
    assert Event.__table__.c.event_code.unique is True
    assert User.__table__.c.role.server_default.arg == "user"
    assert Booking.__table__.c.status.server_default.arg == "confirmed"

    checks = {
        constraint.name
        for table in (User.__table__, Event.__table__, Booking.__table__)
        for constraint in table.constraints
        if isinstance(constraint, CheckConstraint)
    }
    assert checks == {
        "ck_users_role_supported",
        "ck_events_total_seats_positive",
        "ck_events_available_seats_range",
        "ck_events_ticket_price_nonnegative",
        "ck_bookings_tickets_positive",
        "ck_bookings_total_price_nonnegative",
        "ck_bookings_status_supported",
    }
