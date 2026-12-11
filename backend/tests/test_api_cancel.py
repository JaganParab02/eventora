from datetime import timedelta
from uuid import uuid4

from api_support import NOW, client
from booking_support import setup_event, state, locked_race, sql_hook, fail_write


def test_cancel_rules_and_double_cancel(client, db, monkeypatch):
    url, admin, owner = setup_event(client,db)
    booking = client.post(url+"/book",headers=owner,json={"tickets":3}).json()
    path = "/api/bookings/"+booking["id"]+"/cancel"
    cancel = lambda: client.post(path,headers=owner)
    assert client.post(path).status_code == 401
    assert client.post(path,headers=admin).status_code == 403
    assert client.post(f"/api/bookings/{uuid4()}/cancel",headers=owner).status_code == 404
    from app import events
    with monkeypatch.context() as patch:
        patch.setattr(events,"now",lambda:NOW+timedelta(days=2))
        assert cancel().status_code == 409
    with sql_hook(db,fail_write("UPDATE bookings")):
        assert cancel().status_code == 500
    assert state(db,url) == (2,1)
    results = locked_race(db,cancel,cancel)
    assert sorted(r.status_code for r in results) == [200,409]
    restored = next(r.json() for r in results if r.status_code == 200)
    assert restored["status"] == "cancelled" and restored["cancelled_at"]
    assert restored["total_price"] == "7.50" and state(db,url) == (5,1)
    assert client.delete(url,headers=admin).status_code == 204


def test_mixed_writers_and_restore_overflow(client,db):
    url, admin, owner = setup_event(client,db)
    book = lambda: client.post(url+"/book",headers=owner,json={"tickets":1})
    path = "/api/bookings/"+book().json()["id"]+"/cancel"
    add = lambda: client.post(url+"/add-seats",headers=admin,json={"seats":2})
    assert sorted(r.status_code for r in locked_race(db,book,add,lambda:client.post(path,headers=owner))) == [200,200,201]
    assert state(db,url) == (6,2)
    another = book().json()
    assert client.post(url+"/add-seats",headers=admin,json={"seats":2**31-1-5}).status_code == 200
    assert client.post("/api/bookings/"+another["id"]+"/cancel",headers=owner).status_code == 409
