import os
from datetime import timedelta
from uuid import uuid4

import jwt

from api_support import NOW, client, event, headers, race

BASE = "/api/events"


def test_event_lifecycle(client, db):
    admin = headers(client, db, "admin", True)
    member = headers(client, db, "member")
    def create(**kw):
        return client.post(BASE, headers=admin, json=event(**kw))
    first = create(code=" abc ", seats_available=0)
    assert first.status_code == 201
    assert first.json()["event_code"] == "ABC" and first.json()["ticket_price"] == "2.50"
    url = BASE + "/" + first.json()["id"]
    assert create(code="ABC").status_code == 409
    assert create(code="OLD", starts_at=(NOW-timedelta(days=1)).isoformat()).status_code == 201
    assert create(code="LATER", starts_at=(NOW+timedelta(days=4)).isoformat()).status_code == 201
    assert [e["event_code"] for e in client.get(BASE, headers=member).json()] == ["ABC","LATER"]
    for payload in [{"ticket_price":"-1"},{"ticket_price":"1.111"},{"seats_available":True},
                    {"starts_at":"2027-01-01T12:00:00"},{"name":" "}]:
        assert create(**payload).status_code == 422
    for method, path, body in [("POST",BASE,event()),("PUT",url,{"name":"X"}),
                               ("DELETE",url,None),("POST",url+"/add-seats",{"seats":1})]:
        for identity, status in [({},401),(member,403)]:
            assert client.request(method,path,headers=identity,json=body).status_code == status
    assert client.put(url,headers=admin,json={"event_code":"abc","name":"Updated"}).status_code == 200
    assert client.put(url,headers=admin,json={"event_code":"LATER"}).status_code == 409
    assert client.put(url,headers=admin,json={"seats_available":10}).status_code == 422
    add = lambda: client.post(url+"/add-seats",headers=admin,json={"seats":1})
    assert sorted(r.json()["seats_available"] for r in race(add,add)) == [1,2]
    for value in [True, 0, -1, 2.0, "2", None, 2**31]:
        assert client.post(url+"/add-seats",headers=admin,json={"seats":value}).status_code == 422
    assert client.post(url+"/add-seats",headers=admin,json={"seats":2**31-1}).status_code == 409
    assert client.delete(url,headers=admin).status_code == 204
    assert add().status_code == 404
    assert client.put(url,headers=admin,json={"name":"Changed"}).status_code == 404
    assert create(code="ABC").status_code == 409
    assert len(client.get(BASE,headers=member).json()) == 1


def test_token_validation(client, db):
    key = os.environ["JWT_SECRET"]
    claims = {"sub":str(uuid4()), "exp":4102444800}
    for token in ["broken", jwt.encode(claims,key), jwt.encode({**claims,"exp":1},key),
                  jwt.encode(claims,key+"wrong"),jwt.encode(claims,key,algorithm="HS512")]:
        r = client.get(BASE,headers={"Authorization":"Bearer "+token})
        assert r.status_code == 401 and r.headers["www-authenticate"] == "Bearer"
