from contextlib import contextmanager
from threading import Barrier
from uuid import UUID

from sqlalchemy import event as sql_event, select, func
from sqlalchemy.orm import Session

from api_support import event, headers, race
from app.models import Booking, Event


def setup_event(client, db, **fields):
    admin = headers(client,db,"admin",True)
    member = headers(client,db,"customer")
    created = client.post("/api/events",headers=admin,json=event(**fields))
    return "/api/events/"+created.json()["id"], admin, member


def state(db, url):
    with Session(db) as s:
        return s.get(Event, UUID(url.rsplit("/",1)[1])).seats_available, s.scalar(select(func.count(Booking.id)))


@contextmanager
def sql_hook(db, hook):
    sql_event.listen(db, "before_cursor_execute", hook)
    try:
        yield
    finally:
        sql_event.remove(db, "before_cursor_execute", hook)


def locked_race(db, *calls):
    barrier = Barrier(len(calls))
    connections = set()
    def synchronize(conn, cursor, statement, params, ctx, many):
        if "FROM events" in statement and "FOR UPDATE" in statement:
            connections.add(conn.connection.driver_connection.info.backend_pid)
            barrier.wait(timeout=8)
    with sql_hook(db, synchronize):
        responses = race(*calls)
    assert len(connections) == len(calls)
    return responses


def fail_write(prefix):
    def hook(conn, cursor, statement, params, ctx, many):
        if statement.startswith(prefix):
            raise RuntimeError("Injected failure")
    return hook
