from decimal import Decimal

import pytest
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError

INSERT = text("""
    INSERT INTO events(event_code,name,venue,category,starts_at,ticket_price,seats_available)
    VALUES (:code,'Concert','Hall','Music',now(),:price,:seats)
    RETURNING id, ticket_price, created_at, updated_at, deleted_at
""")


def test_event_indexes_and_defaults(db):
    assert "events" in inspect(db).get_table_names()
    assert {tuple(i["column_names"]) for i in inspect(db).get_indexes("events")} >= {
        ("starts_at",), ("category",)
    }
    with db.begin() as conn:
        uid, price, created, updated, deleted = conn.execute(
            INSERT, {"code": "ABC", "price": "10.99", "seats": 0}
        ).one()
        assert uid.version == 4 and price == Decimal("10.99")
        assert created == updated and created.tzinfo and deleted is None


@pytest.mark.parametrize("code,price,seats", [
    (" abc ", 0, 0), ("", 0, 0), ("ABC", -1, 0), ("ABC", "NaN", 0),
    ("ABC", 1, -1), ("ABC", None, 0),
])
def test_invalid_event_rejected(db, code, price, seats):
    with pytest.raises(IntegrityError), db.begin() as conn:
        conn.execute(INSERT, {"code": code, "price": price, "seats": seats})


def test_soft_deleted_event_reserves_code(db):
    values = {"code": "ABC", "price": 0, "seats": 1}
    with db.begin() as conn:
        conn.execute(INSERT, values)
        conn.execute(text("UPDATE events SET deleted_at=now() WHERE event_code='ABC'"))
    with pytest.raises(IntegrityError), db.begin() as conn:
        conn.execute(INSERT, values)
