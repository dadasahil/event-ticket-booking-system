"""Request and response models for event discovery and management."""

from datetime import datetime
from decimal import Decimal
import re
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


_EVENT_CODE = re.compile(r"^[A-Z0-9][A-Z0-9_-]{0,49}$")


def _validated_official_url(value: object) -> object:
    if isinstance(value, str):
        value = value.strip() or None
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError("Official ticket page must be an HTTP or HTTPS URL")
    parsed = urlsplit(value)
    if (
        parsed.scheme not in {"http", "https"}
        or not parsed.netloc
        or parsed.username
        or parsed.password
    ):
        raise ValueError("Official ticket page must be an HTTP or HTTPS URL")
    return value


class _StrictRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")


class EventCreate(_StrictRequest):
    event_code: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    official_url: str | None = Field(default=None, max_length=2048)
    venue: str = Field(min_length=1, max_length=255)
    category: str = Field(min_length=1, max_length=100)
    event_datetime: datetime
    ticket_price: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    total_seats: int = Field(ge=1, le=2_147_483_647, strict=True)

    @field_validator("event_code", mode="before")
    @classmethod
    def normalize_event_code(cls, value: object) -> object:
        if isinstance(value, str):
            value = value.strip().upper()
            if not _EVENT_CODE.fullmatch(value):
                raise ValueError("Event code may contain letters, numbers, hyphens, and underscores")
        return value

    @field_validator("name", "venue", "category", mode="before")
    @classmethod
    def trim_required_text(cls, value: object) -> object:
        if isinstance(value, str):
            value = value.strip()
            if not value:
                raise ValueError("This field must not be blank")
        return value

    @field_validator("description", mode="before")
    @classmethod
    def normalize_description(cls, value: object) -> object:
        if isinstance(value, str):
            value = value.strip()
            return value or None
        return value

    @field_validator("official_url", mode="before")
    @classmethod
    def validate_official_url(cls, value: object) -> object:
        return _validated_official_url(value)

    @field_validator("event_datetime")
    @classmethod
    def require_timezone_aware_datetime(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Event date and time must include a timezone")
        return value


class EventUpdate(_StrictRequest):
    event_code: str | None = Field(default=None, min_length=1, max_length=50)
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    official_url: str | None = Field(default=None, max_length=2048)
    venue: str | None = Field(default=None, min_length=1, max_length=255)
    category: str | None = Field(default=None, min_length=1, max_length=100)
    event_datetime: datetime | None = None
    ticket_price: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    total_seats: int | None = Field(default=None, ge=1, le=2_147_483_647, strict=True)

    @field_validator("event_code", mode="before")
    @classmethod
    def normalize_event_code(cls, value: object) -> object:
        if isinstance(value, str):
            value = value.strip().upper()
            if not _EVENT_CODE.fullmatch(value):
                raise ValueError("Event code may contain letters, numbers, hyphens, and underscores")
        return value

    @field_validator("name", "venue", "category", mode="before")
    @classmethod
    def trim_required_text(cls, value: object) -> object:
        if isinstance(value, str):
            value = value.strip()
            if not value:
                raise ValueError("This field must not be blank")
        return value

    @field_validator("description", mode="before")
    @classmethod
    def normalize_description(cls, value: object) -> object:
        if isinstance(value, str):
            value = value.strip()
            return value or None
        return value

    @field_validator("official_url", mode="before")
    @classmethod
    def validate_official_url(cls, value: object) -> object:
        return _validated_official_url(value)

    @field_validator("event_datetime")
    @classmethod
    def validate_event_datetime(cls, value: datetime | None) -> datetime | None:
        if value is not None:
            if value.tzinfo is None or value.utcoffset() is None:
                raise ValueError("Event date and time must include a timezone")
        return value

    @model_validator(mode="after")
    def require_at_least_one_change_and_non_null_required_fields(self):
        if not self.model_fields_set:
            raise ValueError("At least one event field must be provided")
        nullable = {"description", "official_url"}
        for field_name in self.model_fields_set - nullable:
            if getattr(self, field_name) is None:
                raise ValueError(f"{field_name} cannot be null")
        return self


class EventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    organizer_id: int
    event_code: str
    name: str
    description: str | None
    poster_url: str | None
    official_url: str | None
    venue: str
    category: str
    event_datetime: datetime
    ticket_price: Decimal
    total_seats: int
    available_seats: int
    created_at: datetime


class EventPage(BaseModel):
    items: list[EventResponse]
    total: int
    limit: int
    offset: int


class AddSeatsRequest(_StrictRequest):
    seats: int = Field(gt=0, le=2_147_483_647, strict=True)
