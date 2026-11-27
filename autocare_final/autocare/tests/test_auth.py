def test_register_and_login(client):
    r = client.post("/api/auth/register", json={"name": "A", "email": "A@x.com", "password": "password123"})
    assert r.status_code == 201 and r.json["email"] == "a@x.com"
    r = client.post("/api/auth/login", json={"email": "a@x.com", "password": "password123"})
    assert r.status_code == 200 and "access_token" in r.json


def test_duplicate_email_rejected(client):
    body = {"name": "A", "email": "a@x.com", "password": "password123"}
    client.post("/api/auth/register", json=body)
    assert client.post("/api/auth/register", json=body).status_code == 409


def test_bad_login(client):
    assert client.post("/api/auth/login", json={"email": "no@x.com", "password": "whatever1"}).status_code == 401


def test_validation_errors(client):
    r = client.post("/api/auth/register", json={"name": "A", "email": "bad", "password": "short"})
    assert r.status_code == 422 and "email" in r.json["details"] and "password" in r.json["details"]


def test_protected_route_needs_token(client):
    assert client.get("/api/vehicles").status_code == 401
    assert client.get("/api/vehicles", headers={"Authorization": "Bearer junk"}).status_code == 401
