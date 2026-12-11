from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Event, User


@pytest.fixture
def parents(db):
    with Session(db) as session, session.begin():
        from datetime import datetime, timezone

        user = User(name="Owner", email=" OWNER@example.org ", password_hash="fixture")
        event = Event(event_code=" show ", name="Show", category="Music", venue="Hall",
                      starts_at=datetime.now(timezone.utc), ticket_price=Decimal("1.25"), seats_available=4)
        session.add_all([user, event])
        session.flush()
        assert (user.email, event.event_code) == ("owner@example.org", "SHOW")
        return {"user_id": user.id, "event_id": event.id}


def insert_booking(conn, parents, **overrides):
    values = {**parents, "tickets": 2, "unit": Decimal("1.25"), "total": Decimal("2.50"),
              "status": "confirmed", "cancelled": None, **overrides}
    return conn.execute(text("""
        INSERT INTO bookings(user_id,event_id,ticket_count,unit_price,total_price,status,cancelled_at)
        VALUES (:user_id,:event_id,:tickets,:unit,:total,:status,:cancelled) RETURNING id
    """), values).scalar_one()


def test_booking_indexes(db):
    assert "bookings" in inspect(db).get_table_names()
    assert {tuple(i["column_names"]) for i in inspect(db).get_indexes("bookings")} >= {
        ("user_id",), ("event_id",)
    }


@pytest.mark.parametrize("overrides", [
    {"tickets": 0, "total": 0}, {"unit": -1, "total": -2}, {"total": -1},
    {"total": 3}, {"unit": "NaN", "total": "NaN"}, {"status": "unknown"},
    {"status": "cancelled"}, {"cancelled": "2026-01-01T00:00:00Z"},
    {"event_id": uuid4()}, {"user_id": uuid4()}, {"user_id": None},
])
def test_failed_booking_rolls_back_prior_inventory_write(db, parents, overrides):
    with pytest.raises(IntegrityError), db.begin() as conn:
        conn.execute(text("UPDATE events SET seats_available=2"))
        insert_booking(conn, parents, **overrides)
    with db.connect() as conn:
        assert conn.scalar(text("SELECT seats_available FROM events")) == 4
        assert conn.scalar(text("SELECT count(*) FROM bookings")) == 0


def test_history_survives_price_change_and_protects_parents(db, parents):
    with db.begin() as conn:
        booking_id = insert_booking(conn, parents)
        conn.execute(text("UPDATE events SET ticket_price=9"))
    with Session(db) as session:
        event = session.get(Event, parents["event_id"])
        booking, = event.bookings
        assert booking.id == booking_id and booking.user.bookings == [booking]
        assert (booking.unit_price, booking.total_price) == (Decimal("1.25"), Decimal("2.50"))
    for table in ("events", "users"):
        with pytest.raises(IntegrityError), db.begin() as conn:
            conn.exec_driver_sql(f"DELETE FROM {table}")
    with pytest.raises(IntegrityError), db.begin() as conn:
        conn.execute(text("UPDATE bookings SET unit_price=2, total_price=4"))
    with db.begin() as conn:
        conn.execute(text("UPDATE bookings SET status='cancelled', cancelled_at=now()"))
        assert conn.scalar(text("SELECT total_price FROM bookings")) == Decimal("2.50")
