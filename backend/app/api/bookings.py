"""Authenticated ticket booking and cancellation routes."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.db.session import get_db
from app.models import User
from app.schemas.bookings import BookingCreate, BookingPage, BookingResponse
from app.services import booking_service
from app.services.booking_service import (
    BookingAlreadyCancelledError,
    BookingEventNotFoundError,
    BookingNotFoundError,
    BookingTotalOutOfRangeError,
    EventAlreadyStartedError,
    InsufficientSeatsError,
    SeatInventoryError,
)


router = APIRouter(tags=["bookings"])
SessionDependency = Annotated[Session, Depends(get_db)]
UserDependency = Annotated[User, Depends(get_current_user)]


@router.post(
    "/events/{event_id}/book",
    response_model=BookingResponse,
    status_code=status.HTTP_201_CREATED,
)
def book_event(
    event_id: int,
    payload: BookingCreate,
    session: SessionDependency,
    user: UserDependency,
) -> BookingResponse:
    try:
        return booking_service.book_tickets(
            session,
            user_id=user.id,
            event_id=event_id,
            tickets=payload.tickets,
        )
    except BookingEventNotFoundError as error:
        raise HTTPException(status_code=404, detail="Event not found") from error
    except EventAlreadyStartedError as error:
        raise HTTPException(status_code=409, detail="The event has already started") from error
    except InsufficientSeatsError as error:
        raise HTTPException(status_code=409, detail="Not enough tickets are available") from error
    except BookingTotalOutOfRangeError as error:
        raise HTTPException(
            status_code=422, detail="Booking total exceeds the supported currency range"
        ) from error


@router.get("/bookings/me", response_model=BookingPage)
def get_my_bookings(
    session: SessionDependency,
    user: UserDependency,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> BookingPage:
    items, total = booking_service.list_my_bookings(
        session, user_id=user.id, limit=limit, offset=offset
    )
    return BookingPage(items=items, total=total, limit=limit, offset=offset)


@router.post("/bookings/{booking_id}/cancel", response_model=BookingResponse)
def cancel_my_booking(
    booking_id: int,
    session: SessionDependency,
    user: UserDependency,
) -> BookingResponse:
    try:
        return booking_service.cancel_booking(
            session, booking_id=booking_id, user_id=user.id
        )
    except BookingNotFoundError as error:
        raise HTTPException(status_code=404, detail="Booking not found") from error
    except BookingAlreadyCancelledError as error:
        raise HTTPException(status_code=409, detail="Booking has already been cancelled") from error
    except BookingEventNotFoundError as error:
        raise HTTPException(status_code=409, detail="The associated event no longer exists") from error
    except EventAlreadyStartedError as error:
        raise HTTPException(status_code=409, detail="The event has already started") from error
    except SeatInventoryError as error:
        raise HTTPException(status_code=409, detail="Seats cannot safely be restored") from error
