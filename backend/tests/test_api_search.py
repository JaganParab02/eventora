from datetime import timedelta

from api_support import NOW, client, event, headers


def test_search_filters(client, db):
    auth = headers(client, db, "operator", True)
    path = "/api/events"
    stamp = event()["starts_at"]
    for data in [event(), event("SECOND", name="Other", venue="Field", category="Art",
                                starts_at=(NOW+timedelta(days=5)).isoformat(),ticket_price="8"),
                 event("PAST",starts_at=(NOW-timedelta(days=1)).isoformat()), event("DELETED")]:
        result = client.post(path,headers=auth,json=data)
        assert result.status_code == 201
    client.delete(path+"/"+result.json()["id"],headers=auth)
    path += "/search"
    assert client.get(path).status_code == 401
    filters = {"name":"nCE","venue":"aLl","category":"mUsIc","date_to":stamp,"max_price":"2.50"}
    for query in [*({k:v} for k,v in filters.items()), filters,
                  {"date_from":stamp,"date_to":stamp},{"min_price":"2.50","max_price":"2.50"}]:
        assert [e["event_code"] for e in client.get(path,headers=auth,params=query).json()] == ["SHOW"]
    for query in [{"min_price":9},{"category":"mus"},{"name":"%"}]:
        assert client.get(path,headers=auth,params=query).json() == []
    for query in [{"min_price":3,"max_price":2},{"date_from":stamp,"date_to":NOW.isoformat()}]:
        assert client.get(path,headers=auth,params=query).status_code == 422
