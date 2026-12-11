from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Numeric, func, text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, validates


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('user','admin')", name="user_role_valid"),
        CheckConstraint("email = lower(trim(email)) AND email <> ''", name="user_email_normalized"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, server_default=text("gen_random_uuid()"))
    name: Mapped[str]
    email: Mapped[str] = mapped_column(unique=True)
    password_hash: Mapped[str]
    bookings: Mapped[list["Booking"]] = relationship(back_populates="user", passive_deletes="all")
    role: Mapped[str] = mapped_column(server_default="user")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    @validates("email")
    def normalize_email(self, key, value):
        return value.strip().lower()


class Event(Base):
    __tablename__ = "events"
    __table_args__ = (
        CheckConstraint("event_code = upper(trim(event_code)) AND event_code <> ''", name="event_code_normalized"),
        CheckConstraint("seats_available >= 0", name="event_inventory_nonnegative"),
        CheckConstraint("ticket_price >= 0 AND ticket_price <> 'NaN'", name="event_price_valid"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, server_default=text("gen_random_uuid()"))
    event_code: Mapped[str] = mapped_column(unique=True)
    name: Mapped[str]
    venue: Mapped[str]
    bookings: Mapped[list["Booking"]] = relationship(back_populates="event", passive_deletes="all")
    category: Mapped[str] = mapped_column(index=True)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    ticket_price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    seats_available: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    @validates("event_code")
    def normalize_code(self, key, value):
        return value.strip().upper()


class Booking(Base):
    __tablename__ = "bookings"
    __table_args__ = (
        CheckConstraint("ticket_count >= 1", name="booking_positive_quantity"),
        CheckConstraint("unit_price >= 0 AND unit_price <> 'NaN'", name="booking_price_valid"),
        CheckConstraint("total_price >= 0 AND total_price = unit_price * ticket_count", name="booking_total_valid"),
        CheckConstraint("(status = 'confirmed' AND cancelled_at IS NULL) OR "
                        "(status = 'cancelled' AND cancelled_at IS NOT NULL)", name="booking_status_valid"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, server_default=text("gen_random_uuid()"))
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    event_id: Mapped[UUID] = mapped_column(ForeignKey("events.id"), index=True)
    user: Mapped[User] = relationship(back_populates="bookings")
    event: Mapped[Event] = relationship(back_populates="bookings")
    ticket_count: Mapped[int]
    unit_price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    total_price: Mapped[Decimal] = mapped_column(Numeric(22, 2))
    booked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    status: Mapped[str] = mapped_column(server_default="confirmed")
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
