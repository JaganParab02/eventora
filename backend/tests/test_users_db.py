import pytest
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError


def test_user_table_exists(db):
    assert "users" in inspect(db).get_table_names()


def test_user_defaults_and_uniqueness(db):
    insert = text("INSERT INTO users(name,email,password_hash) VALUES ('A','a@example.org','fixture') RETURNING id,role,created_at")
    with db.begin() as conn:
        uid, role, created = conn.execute(insert).one()
        assert uid.version == 4 and role == "user" and created.utcoffset().total_seconds() == 0
    with pytest.raises(IntegrityError), db.begin() as conn:
        conn.execute(insert)


@pytest.mark.parametrize("name,email,role", [
    (None, "a@example.org", "user"), ("A", " A@example.org ", "user"),
    ("A", "a@example.org", "owner"),
])
def test_invalid_user_rejected(db, name, email, role):
    with pytest.raises(IntegrityError), db.begin() as conn:
        conn.execute(text("INSERT INTO users(name,email,role,password_hash) VALUES (:n,:e,:r,'fixture')"),
                     {"n": name, "e": email, "r": role})
