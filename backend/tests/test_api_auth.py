from argon2 import PasswordHasher
from sqlalchemy.orm import Session

from api_support import PASSWORD, client, profile, race
from app.models import User


def test_register_login_and_race(client, db):
    data = profile("Person")
    create = lambda: client.post("/api/auth/register", json=data)
    assert sorted(r.status_code for r in race(create, create)) == [201, 409]
    with Session(db) as session:
        user = session.query(User).one()
        assert user.email == "person@example.org" and user.role == "user"
        assert PasswordHasher().verify(user.password_hash, PASSWORD)
    login = {"email": data["email"], "password": PASSWORD}
    result = client.post("/api/auth/login", json=login).json()
    assert result["access_token"] and result["expires_in"] > 0
    assert set(result["user"]) == {"id","email","role","name"}
    for fields in [{"role":"admin"}, {"email":"invalid"}, {"password":"short"}, {"name":"  "}]:
        response = client.post("/api/auth/register", json={**data, **fields})
        assert response.status_code == 422 and PASSWORD not in response.text
    assert client.post("/api/auth/login", json={**login,"password":"wrong"}).status_code == 401
    assert client.post("/api/auth/login", json={**login,"email":"missing@example.org"}).status_code == 401
