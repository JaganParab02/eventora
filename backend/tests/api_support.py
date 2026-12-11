from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from datetime import datetime, timedelta, timezone
from secrets import token_urlsafe

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db import get_session
from app.main import app
from app.models import User

PASSWORD = token_urlsafe(24)
NOW = datetime.now(timezone.utc)


@pytest.fixture
def client(db, monkeypatch):
    monkeypatch.setenv("JWT_SECRET", token_urlsafe(48))
    def session():
        with Session(db) as value:
            yield value
    app.dependency_overrides[get_session] = session
    try:
        with TestClient(app, raise_server_exceptions=False) as value:
            yield value
    finally:
        app.dependency_overrides.pop(get_session)


def race(*calls):
    barrier = Barrier(len(calls))
    def run(call):
        barrier.wait(timeout=10)
        return call()
    with ThreadPoolExecutor(len(calls)) as pool:
        jobs = [pool.submit(run, call) for call in calls]
        return [job.result(timeout=20) for job in jobs]


def profile(name):
    return {"email": f"{name}@example.org", "name": name, "password": PASSWORD}


def headers(client, db, name, admin=False):
    data = profile(name)
    registered = client.post("/api/auth/register", json=data)
    assert registered.status_code == 201
    if admin:
        with Session(db) as session, session.begin():
            session.query(User).filter_by(email=data["email"]).one().role = "admin"
    login = client.post("/api/auth/login", json={"email": data["email"], "password": PASSWORD})
    return {"Authorization": "Bearer " + login.json()["access_token"]}


def event(code="SHOW", **fields):
    return dict({"event_code": code, "name": "Concert", "category": "Music", "venue": "Hall",
                 "starts_at": (NOW + timedelta(days=2)).isoformat(), "ticket_price": "2.50",
                 "seats_available": 5}, **fields)
