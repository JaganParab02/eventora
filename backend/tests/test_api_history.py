from api_support import client
from booking_support import setup_event


def test_private_booking_history(client,db):
    url, admin, owner = setup_event(client,db)
    def book(auth):
        return client.post(url+"/book",headers=auth,json={"tickets":1}).json()
    old = book(owner)
    client.post("/api/bookings/"+old["id"]+"/cancel",headers=owner)
    client.put(url,headers=admin,json={"ticket_price":"4.75"})
    recent = book(owner)
    other = book(admin)
    path = "/api/bookings/me"
    assert client.get(path).status_code == 401
    records = client.get(path,headers=owner).json()
    assert [r["id"] for r in records] == [recent["id"],old["id"]]
    assert [(r["total_price"],r["status"]) for r in records] == [("4.75","confirmed"),("2.50","cancelled")]
    assert all(r["event_name"]=="Concert" and r["booked_at"] and r["starts_at"] for r in records)
    assert [r["id"] for r in client.get(path,headers=admin).json()] == [other["id"]]
    assert client.get(path,headers=admin,params={"user_id":old["id"]}).status_code == 422
