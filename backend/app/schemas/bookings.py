"""Request and response models for booking and cancellation operations."""

from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class BookingCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tickets: int = Field(gt=0, le=2_147_483_647, strict=True)


class BookedEventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    event_code: str
    name: str
    description: str | None
    venue: str
    category: str
    event_datetime: datetime
    ticket_price: Decimal


class BookingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    event_id: int
    tickets: int
    total_price: Decimal
    status: Literal["confirmed", "cancelled"]
    booked_at: datetime
    event: BookedEventResponse


class BookingPage(BaseModel):
    items: list[BookingResponse]
    total: int
    limit: int
    offset: int
