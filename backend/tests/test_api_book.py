from uuid import uuid4

from api_support import NOW, client, event
from booking_support import setup_event, state, locked_race, sql_hook, fail_write


def test_booking_rules(client, db, monkeypatch):
    url, admin, member = setup_event(client,db)
    def book(body):
        return client.post(url+"/book",headers=member,json=body)
    assert client.post(url+"/book",json={"tickets":1}).status_code == 401
    for body in [{}, *({"tickets":v} for v in [None,True,0,-1,2.0,1.5,"2",2**31])]:
        assert book(body).status_code == 422
    assert book({"tickets":6}).status_code == 409
    with sql_hook(db,fail_write("INSERT INTO bookings")):
        assert book({"tickets":1}).status_code == 500
    assert state(db,url) == (5,0)
    one = book({"tickets":1})
    assert one.status_code == 201 and one.json()["unit_price"] == "2.50"
    assert book({"tickets":4}).json()["total_price"] == "10.00"
    assert book({"tickets":1}).status_code == 409
    assert client.delete(url,headers=admin).status_code == 409
    assert client.put(url,headers=admin,json={"starts_at":NOW.isoformat()}).status_code == 409
    assert client.post(f"/api/events/{uuid4()}/book",headers=member,json={"tickets":1}).status_code == 404
    another = client.post("/api/events",headers=admin,json=event("OLD",starts_at=NOW.isoformat())).json()
    old = "/api/events/"+another["id"]
    from app import events
    monkeypatch.setattr(events, "now", lambda: NOW)
    assert client.post(old+"/book",headers=member,json={"tickets":1}).status_code == 409
    client.delete(old,headers=admin)
    assert client.post(old+"/book",headers=member,json={"tickets":1}).status_code == 404


def test_competing_bookings(client, db):
    url, _, member = setup_event(client,db)
    def book(n):
        return client.post(url+"/book",headers=member,json={"tickets":n})
    results = locked_race(db,lambda:book(3),lambda:book(4))
    assert sorted(r.status_code for r in results) == [201,409]
    winner = next(r.json()["ticket_count"] for r in results if r.status_code == 201)
    assert state(db,url) == (5-winner,1)


def test_event_start_rechecked_after_row_lock(client, db, monkeypatch):
    from datetime import timedelta
    from sqlalchemy import event as sql_event
    from app import events

    starts = NOW + timedelta(hours=1)
    url, _, member = setup_event(client, db, starts_at=starts.isoformat())
    clock = [NOW]
    monkeypatch.setattr(events, "now", lambda: clock[0])

    def advance_on_acquisition(conn, cursor, statement, params, context, many):
        if "FROM events" in statement and "FOR UPDATE" in statement:
            clock[0] = starts

    sql_event.listen(db, "after_cursor_execute", advance_on_acquisition)
    try:
        result = client.post(url + "/book", headers=member, json={"tickets": 1})
    finally:
        sql_event.remove(db, "after_cursor_execute", advance_on_acquisition)
    assert clock[0] == starts
    assert result.status_code == 409
    assert state(db, url) == (5, 0)
