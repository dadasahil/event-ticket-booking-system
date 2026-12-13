"""PostgreSQL integration tests for the database foundation.

Set POSTGRES_TEST_DB_NAME to a dedicated database ending in ``_test`` to run
these tests. They create and remove a uniquely named schema inside that test
database, never tables in the configured development database.
"""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import os
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from app.db.base import Base
from app.db.config import get_database_url
from app.models import Booking, Event, User
from app.services.booking_service import (
    BookingAlreadyCancelledError,
    InsufficientSeatsError,
    book_tickets,
    cancel_booking,
)


@pytest.fixture(scope="module")
def postgres_database():
    database_name = os.getenv("POSTGRES_TEST_DB_NAME")
    if not database_name:
        pytest.skip("Set POSTGRES_TEST_DB_NAME to a dedicated *_test database")
    if not database_name.endswith("_test"):
        pytest.fail("PostgreSQL integration tests require a database ending in _test")

    database_url = get_database_url().set(database=database_name)
    schema_name = f"foundation_test_{uuid4().hex}"
    admin_engine = create_engine(database_url, pool_pre_ping=True)
    with admin_engine.begin() as connection:
        actual_database = connection.scalar(text("SELECT current_database()"))
        if actual_database != database_name:
            pytest.fail("Connected PostgreSQL database does not match the test database")
        connection.exec_driver_sql(f'CREATE SCHEMA "{schema_name}"')
    admin_engine.dispose()

    engine = create_engine(
        database_url,
        connect_args={"options": f"-csearch_path={schema_name}"},
        pool_pre_ping=True,
        pool_size=6,
        max_overflow=0,
    )
    try:
        with engine.connect() as connection:
            assert connection.scalar(text("SELECT current_schema()")) == schema_name
        yield engine, sessionmaker(bind=engine, expire_on_commit=False)
    finally:
        engine.dispose()
        cleanup_engine = create_engine(database_url, pool_pre_ping=True)
        try:
            with cleanup_engine.begin() as connection:
                connection.exec_driver_sql(f'DROP SCHEMA IF EXISTS "{schema_name}" CASCADE')
        finally:
            cleanup_engine.dispose()


@pytest.fixture(autouse=True)
def clean_isolated_schema(postgres_database):
    engine, _ = postgres_database
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)


def _create_user(session, *, email: str = "customer@example.test") -> User:
    user = User(name="Test Customer", email=email, hashed_password="test-hash")
    session.add(user)
    session.flush()
    return user


def _create_event(
    session,
    *,
    organizer_id: int,
    seats: int = 5,
    event_code: str = "EVT-PG-TEST",
) -> Event:
    event = Event(
        organizer_id=organizer_id,
        event_code=event_code,
        name="PostgreSQL Test Event",
        description="Disposable integration-test data",
        venue="Test Hall",
        category="Concert",
        event_datetime=datetime.now(timezone.utc) + timedelta(days=30),
        ticket_price=Decimal("25.00"),
        total_seats=seats,
        available_seats=seats,
    )
    session.add(event)
    session.flush()
    return event


def _seed_user_and_event(session_factory, *, seats: int = 5) -> tuple[int, int]:
    with session_factory() as session:
        user = _create_user(session)
        event = _create_event(session, organizer_id=user.id, seats=seats)
        session.commit()
        return user.id, event.id


def test_postgresql_connection_session_and_relationships(postgres_database) -> None:
    engine, session_factory = postgres_database
    with engine.connect() as connection:
        assert connection.dialect.name == "postgresql"
        assert connection.scalar(text("SELECT 1")) == 1
        assert connection.scalar(text("SELECT current_database()")) == os.getenv(
            "POSTGRES_TEST_DB_NAME"
        )

    with session_factory() as session:
        user = _create_user(session)
        event = _create_event(session, organizer_id=user.id)
        booking = Booking(
            user=user,
            event=event,
            tickets=2,
            total_price=Decimal("50.00"),
        )
        session.add(booking)
        session.commit()

        assert session.get(User, user.id).bookings[0].id == booking.id
        assert session.get(Event, event.id).bookings[0].id == booking.id
        assert session.get(Booking, booking.id).user.email == "customer@example.test"
        assert session.get(Booking, booking.id).event.event_code == "EVT-PG-TEST"


def test_postgresql_unique_user_email_and_event_code(postgres_database) -> None:
    _, session_factory = postgres_database
    with session_factory() as session:
        user = _create_user(session)
        _create_event(session, organizer_id=user.id)
        session.commit()

        session.add(User(name="Duplicate", email=user.email, hashed_password="hash"))
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()

        session.add(
            Event(
                organizer_id=user.id,
                event_code="EVT-PG-TEST",
                name="Duplicate Event",
                venue="Test Hall",
                category="Concert",
                event_datetime=datetime.now(timezone.utc) + timedelta(days=30),
                ticket_price=Decimal("10.00"),
                total_seats=1,
                available_seats=1,
            )
        )
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()


def test_postgresql_role_and_booking_status_constraints(postgres_database) -> None:
    _, session_factory = postgres_database
    with session_factory() as session:
        session.add(
            User(
                name="Invalid Role",
                email="invalid-role@example.test",
                hashed_password="test-hash",
                role="organizer",
            )
        )
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()

        user = _create_user(session)
        event = _create_event(session, organizer_id=user.id)
        session.commit()
        session.add(
            Booking(
                user_id=user.id,
                event_id=event.id,
                tickets=1,
                total_price=Decimal("25.00"),
                status="pending",
            )
        )
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()


@pytest.mark.parametrize(
    ("ticket_price", "total_seats", "available_seats"),
    [
        (Decimal("-1.00"), 5, 5),
        (Decimal("25.00"), 0, 0),
        (Decimal("25.00"), 5, -1),
        (Decimal("25.00"), 5, 6),
    ],
)
def test_postgresql_event_price_and_seat_constraints(
    postgres_database, ticket_price, total_seats, available_seats
) -> None:
    _, session_factory = postgres_database
    with session_factory() as session:
        user = _create_user(session)
        session.commit()
        session.add(
            Event(
                organizer_id=user.id,
                event_code="EVT-INVALID",
                name="Invalid Event",
                venue="Test Hall",
                category="Concert",
                event_datetime=datetime.now(timezone.utc) + timedelta(days=30),
                ticket_price=ticket_price,
                total_seats=total_seats,
                available_seats=available_seats,
            )
        )
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()


def test_postgresql_booking_constraints_and_foreign_keys(postgres_database) -> None:
    _, session_factory = postgres_database
    with session_factory() as session:
        user = _create_user(session)
        event = _create_event(session, organizer_id=user.id)
        session.commit()

        invalid_bookings = [
            Booking(user_id=user.id, event_id=event.id, tickets=0, total_price=Decimal("0.00")),
            Booking(user_id=user.id, event_id=event.id, tickets=1, total_price=Decimal("-1.00")),
            Booking(user_id=999_999, event_id=event.id, tickets=1, total_price=Decimal("25.00")),
            Booking(user_id=user.id, event_id=999_999, tickets=1, total_price=Decimal("25.00")),
        ]
        for booking in invalid_bookings:
            session.add(booking)
            with pytest.raises(IntegrityError):
                session.commit()
            session.rollback()

        foreign_keys = inspect(session.bind).get_foreign_keys("bookings")
        assert {item["referred_table"] for item in foreign_keys} == {"users", "events"}


def test_postgresql_failed_booking_rolls_back_reserved_seats(postgres_database) -> None:
    _, session_factory = postgres_database
    _, event_id = _seed_user_and_event(session_factory, seats=5)

    with session_factory() as session:
        with pytest.raises(IntegrityError):
            book_tickets(session, user_id=999_999, event_id=event_id, tickets=2)

    with session_factory() as session:
        event = session.get(Event, event_id)
        assert event.available_seats == 5
        assert session.query(Booking).count() == 0


def test_postgresql_cancellation_restores_seats_once(postgres_database) -> None:
    _, session_factory = postgres_database
    user_id, event_id = _seed_user_and_event(session_factory, seats=5)

    with session_factory() as session:
        booking = book_tickets(session, user_id=user_id, event_id=event_id, tickets=2)
        booking_id = booking.id
    with session_factory() as session:
        cancelled = cancel_booking(session, booking_id=booking_id, user_id=user_id)
        assert cancelled.status == "cancelled"
    with session_factory() as session:
        assert session.get(Event, event_id).available_seats == 5
        with pytest.raises(BookingAlreadyCancelledError):
            cancel_booking(session, booking_id=booking_id, user_id=user_id)


def test_postgresql_concurrent_bookings_cannot_oversell(postgres_database) -> None:
    _, session_factory = postgres_database
    user_id, event_id = _seed_user_and_event(session_factory, seats=5)

    def reserve_three_seats() -> str:
        with session_factory() as session:
            try:
                book_tickets(session, user_id=user_id, event_id=event_id, tickets=3)
            except InsufficientSeatsError:
                return "unavailable"
            return "booked"

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(lambda _: reserve_three_seats(), range(2)))

    assert sorted(results) == ["booked", "unavailable"]
    with session_factory() as session:
        assert session.get(Event, event_id).available_seats == 2
        assert session.query(Booking).filter_by(event_id=event_id).count() == 1


def test_postgresql_concurrent_cancellation_restores_seats_once(postgres_database) -> None:
    _, session_factory = postgres_database
    user_id, event_id = _seed_user_and_event(session_factory, seats=5)
    with session_factory() as session:
        booking_id = book_tickets(
            session, user_id=user_id, event_id=event_id, tickets=2
        ).id

    def cancel_once() -> str:
        with session_factory() as session:
            try:
                cancel_booking(session, booking_id=booking_id, user_id=user_id)
            except BookingAlreadyCancelledError:
                return "already_cancelled"
            return "cancelled"

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(lambda _: cancel_once(), range(2)))

    assert sorted(results) == ["already_cancelled", "cancelled"]
    with session_factory() as session:
        assert session.get(Event, event_id).available_seats == 5
        assert session.get(Booking, booking_id).status == "cancelled"
