from datetime import datetime
from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app import events
from app.auth import DB, Input, Member
from app.events import Quantity, locked_event
from app.models import Booking

router = APIRouter(prefix="/api")


class Tickets(Input):
    tickets: Quantity


class BookingView(BaseModel):
    id: UUID
    event_id: UUID
    event_name: str
    starts_at: datetime
    ticket_count: int
    unit_price: Decimal
    total_price: Decimal
    booked_at: datetime
    status: str
    cancelled_at: datetime | None

    @classmethod
    def from_booking(cls, booking):
        return cls(id=booking.id, event_id=booking.event_id, event_name=booking.event.name,
                   starts_at=booking.event.starts_at, ticket_count=booking.ticket_count,
                   unit_price=booking.unit_price, total_price=booking.total_price,
                   booked_at=booking.booked_at, status=booking.status, cancelled_at=booking.cancelled_at)


def persist_booking(db, booking):
    db.flush()
    response = BookingView.from_booking(booking)
    db.commit()
    return response


def reserve(db, event_id, user_id, count):
    event = locked_event(db, event_id)
    timestamp = events.now()
    if event.starts_at <= timestamp:
        raise HTTPException(409, "Event has started")
    if count > event.seats_available:
        raise HTTPException(409, "Insufficient available seats")
    event.seats_available -= count
    db.flush()
    booking = Booking(event=event, user_id=user_id, ticket_count=count, booked_at=timestamp,
                      unit_price=event.ticket_price, total_price=event.ticket_price * count)
    db.add(booking)
    return persist_booking(db, booking)


@router.post("/events/{event_id}/book", status_code=201, response_model=BookingView)
def book(event_id: UUID, data: Tickets, db: DB, member: Member):
    return reserve(db, event_id, member.id, data.tickets)
