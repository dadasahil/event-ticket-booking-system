"""Public event discovery and administrator event-management routes."""

from datetime import datetime
from decimal import Decimal
from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    Query,
    Response,
    UploadFile,
    status,
)
from sqlalchemy.orm import Session

from app.api.dependencies import require_admin
from app.db.session import get_db
from app.models import User
from app.repositories.event_repository import DuplicateEventCodeError
from app.schemas.events import (
    AddSeatsRequest,
    EventCreate,
    EventPage,
    EventResponse,
    EventUpdate,
)
from app.services import event_service
from app.services import poster_storage
from app.services.event_service import (
    EventHasBookingsError,
    EventNotFoundError,
    InvalidSeatCapacityError,
)


router = APIRouter(prefix="/events", tags=["events"])
SessionDependency = Annotated[Session, Depends(get_db)]
AdminDependency = Annotated[User, Depends(require_admin)]


def _page(items, total: int, limit: int, offset: int) -> EventPage:
    return EventPage(items=items, total=total, limit=limit, offset=offset)


@router.get("", response_model=EventPage, summary="List upcoming events")
def list_events(
    session: SessionDependency,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> EventPage:
    items, total = event_service.list_upcoming_events(session, limit=limit, offset=offset)
    return _page(items, total, limit, offset)


@router.get("/search", response_model=EventPage, summary="Search upcoming events")
def search_events(
    session: SessionDependency,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
    name: Annotated[str | None, Query(min_length=1, max_length=200)] = None,
    venue: Annotated[str | None, Query(min_length=1, max_length=255)] = None,
    category: Annotated[str | None, Query(min_length=1, max_length=100)] = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    min_price: Annotated[Decimal | None, Query(ge=0, max_digits=10, decimal_places=2)] = None,
    max_price: Annotated[Decimal | None, Query(ge=0, max_digits=10, decimal_places=2)] = None,
) -> EventPage:
    try:
        items, total = event_service.search_events(
            session,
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
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    return _page(items, total, limit, offset)


@router.get("/past", response_model=EventPage, summary="List completed events")
def list_past_events(
    session: SessionDependency,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> EventPage:
    """List historical events separately; completed events cannot be booked."""
    items, total = event_service.list_past_events(session, limit=limit, offset=offset)
    return _page(items, total, limit, offset)


@router.post("", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
def create_event(
    payload: EventCreate,
    session: SessionDependency,
    admin: AdminDependency,
) -> EventResponse:
    try:
        return event_service.create_event(session, organizer_id=admin.id, data=payload)
    except DuplicateEventCodeError as error:
        raise HTTPException(status_code=409, detail="Event code is already in use") from error


@router.get("/{event_id}", response_model=EventResponse, summary="Get event details")
def get_event(event_id: int, session: SessionDependency) -> EventResponse:
    event = event_service.get_event(session, event_id=event_id)
    if event is None:
        raise HTTPException(status_code=404, detail="Event not found")
    return event


@router.put("/{event_id}", response_model=EventResponse)
def update_event(
    event_id: int,
    payload: EventUpdate,
    session: SessionDependency,
    _admin: AdminDependency,
) -> EventResponse:
    try:
        return event_service.update_event(session, event_id=event_id, data=payload)
    except EventNotFoundError as error:
        raise HTTPException(status_code=404, detail="Event not found") from error
    except DuplicateEventCodeError as error:
        raise HTTPException(status_code=409, detail="Event code is already in use") from error
    except InvalidSeatCapacityError as error:
        raise HTTPException(
            status_code=409, detail="Total seats cannot be lower than seats already reserved"
        ) from error


@router.put("/{event_id}/poster", response_model=EventResponse)
async def upload_event_poster(
    event_id: int,
    session: SessionDependency,
    _admin: AdminDependency,
    image: Annotated[
        UploadFile,
        File(description="JPEG, PNG, or WebP poster; maximum 5 MiB"),
    ],
) -> EventResponse:
    """Upload or replace an event poster. Only administrators may upload images."""
    contents = await image.read(poster_storage.MAX_POSTER_BYTES + 1)
    try:
        poster_url = poster_storage.save_poster(contents, image.content_type)
    except poster_storage.PosterTooLargeError as error:
        raise HTTPException(
            status_code=413, detail="Poster images must be 5 MiB or smaller"
        ) from error
    except poster_storage.InvalidPosterError as error:
        raise HTTPException(status_code=415, detail="Upload a JPEG, PNG, or WebP image") from error
    finally:
        await image.close()

    try:
        event, previous_poster_url = event_service.update_event_poster(
            session, event_id=event_id, poster_url=poster_url
        )
    except EventNotFoundError as error:
        poster_storage.delete_uploaded_poster(poster_url)
        raise HTTPException(status_code=404, detail="Event not found") from error
    except Exception:
        poster_storage.delete_uploaded_poster(poster_url)
        raise

    poster_storage.delete_uploaded_poster(previous_poster_url)
    return event


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_event(
    event_id: int,
    session: SessionDependency,
    _admin: AdminDependency,
) -> Response:
    try:
        poster_url = event_service.delete_event(session, event_id=event_id)
    except EventNotFoundError as error:
        raise HTTPException(status_code=404, detail="Event not found") from error
    except EventHasBookingsError as error:
        raise HTTPException(
            status_code=409,
            detail="Events with booking history cannot be deleted",
        ) from error
    poster_storage.delete_uploaded_poster(poster_url)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{event_id}/add-seats", response_model=EventResponse)
def add_seats(
    event_id: int,
    payload: AddSeatsRequest,
    session: SessionDependency,
    _admin: AdminDependency,
) -> EventResponse:
    try:
        return event_service.add_seats(session, event_id=event_id, seats=payload.seats)
    except EventNotFoundError as error:
        raise HTTPException(status_code=404, detail="Event not found") from error
    except InvalidSeatCapacityError as error:
        raise HTTPException(
            status_code=409,
            detail="Seat capacity would exceed the supported maximum",
        ) from error
