from datetime import datetime, timezone
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_serializer, model_validator
from sqlalchemy import select

from app.auth import Admin, DB, Input, Label, Member, commit_unique
from app.models import Booking, Event

router = APIRouter(prefix="/api/events")
MAX_SEATS = 2**31 - 1
Price = Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=2)]
Quantity = Annotated[int, Field(strict=True, gt=0, le=MAX_SEATS)]


def now():
    return datetime.now(timezone.utc)


class CreateEvent(Input):
    event_code: Label
    name: Label
    venue: Label
    category: Label
    starts_at: AwareDatetime
    ticket_price: Price
    seats_available: Annotated[int, Field(strict=True, ge=0, le=MAX_SEATS)]


class UpdateEvent(Input):
    event_code: Label | None = None
    name: Label | None = None
    venue: Label | None = None
    category: Label | None = None
    starts_at: AwareDatetime | None = None
    ticket_price: Price | None = None

    @model_validator(mode="after")
    def require_changes(self):
        if not self.model_fields_set or any(getattr(self, key) is None for key in self.model_fields_set):
            raise ValueError("Supply at least one non-null event field")
        return self


class EventView(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    event_code: str
    name: str
    venue: str
    category: str
    starts_at: AwareDatetime
    ticket_price: Decimal
    seats_available: int

    @field_serializer("ticket_price")
    def price_string(self, price: Decimal) -> str:
        return format(price, ".2f")


class Seats(Input):
    seats: Quantity


def locked_event(db, event_id):
    event = db.scalar(select(Event).where(Event.id == event_id, Event.deleted_at.is_(None))
                      .with_for_update().execution_options(populate_existing=True))
    if event is None:
        raise HTTPException(404, "Event not found")
    return event


def active_bookings(db, event):
    return db.scalar(select(Booking.id).where(Booking.event_id == event.id,
                                              Booking.status == "confirmed").limit(1)) is not None


def upcoming():
    return select(Event).where(Event.deleted_at.is_(None), Event.starts_at > now()).order_by(Event.starts_at, Event.id)


def save_event(db, event):
    db.expire_on_commit = False
    commit_unique(db, "Event code already exists")
    return event


@router.post("", status_code=201, response_model=EventView)
def create(data: CreateEvent, db: DB, admin: Admin):
    event = Event(**data.model_dump())
    db.add(event)
    return save_event(db, event)


@router.get("", response_model=list[EventView])
def list_events(db: DB, member: Member):
    return db.scalars(upcoming()).all()


@router.put("/{event_id}", response_model=EventView)
def update(event_id: UUID, data: UpdateEvent, db: DB, admin: Admin):
    event = locked_event(db, event_id)
    if data.starts_at and data.starts_at <= now() and active_bookings(db, event):
        raise HTTPException(409, "Confirmed bookings require a future start time")
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(event, key, value)
    return save_event(db, event)


@router.delete("/{event_id}", status_code=204)
def delete(event_id: UUID, db: DB, admin: Admin):
    event = locked_event(db, event_id)
    if active_bookings(db, event):
        raise HTTPException(409, "Event has confirmed bookings")
    event.deleted_at = now()
    db.commit()


@router.post("/{event_id}/add-seats", response_model=EventView)
def add_seats(event_id: UUID, data: Seats, db: DB, admin: Admin):
    event = locked_event(db, event_id)
    if event.seats_available + data.seats > MAX_SEATS:
        raise HTTPException(409, "Seat limit exceeded")
    event.seats_available += data.seats
    return save_event(db, event)
