from tests.conftest import VIN, make_user


def test_crud_flow(client, auth, vehicle):
    vid = vehicle["id"]
    assert client.get(f"/api/vehicles/{vid}", headers=auth).json["make"] == "BMW"
    r = client.patch(f"/api/vehicles/{vid}", headers=auth, json={"mileage": 35000, "status": "in_service"})
    assert r.status_code == 200 and r.json["status"] == "in_service"
    assert client.delete(f"/api/vehicles/{vid}", headers=auth).status_code == 204
    assert client.get(f"/api/vehicles/{vid}", headers=auth).status_code == 404


def test_duplicate_vin_and_invalid_vin(client, auth, vehicle):
    body = {"vin": VIN, "registration_number": "OTHER1", "make": "BMW", "model": "X5", "year": 2021}
    assert client.post("/api/vehicles", headers=auth, json=body).status_code == 409
    body["vin"] = "TOOSHORT"
    assert client.post("/api/vehicles", headers=auth, json=body).status_code == 422


def test_filtering_and_pagination(client, auth, vehicle):
    client.post("/api/vehicles", headers=auth, json={
        "vin": "WBA8E9C50GK654321", "registration_number": "MH02CD5678", "make": "Audi",
        "model": "A4", "year": 2019, "status": "retired"})
    assert client.get("/api/vehicles?make=bmw", headers=auth).json["total"] == 1
    assert client.get("/api/vehicles?status=retired", headers=auth).json["total"] == 1
    assert client.get("/api/vehicles?registration_number=mh01ab1234", headers=auth).json["total"] == 1
    assert client.get("/api/vehicles?q=a4", headers=auth).json["total"] == 1
    page = client.get("/api/vehicles?per_page=1&page=2", headers=auth).json
    assert len(page["items"]) == 1 and page["total"] == 2 and page["pages"] == 2


def test_users_cannot_see_each_others_vehicles(client, vehicle):
    other = make_user(client, "b@test.com")
    assert client.get(f"/api/vehicles/{vehicle['id']}", headers=other).status_code == 404
    assert client.delete(f"/api/vehicles/{vehicle['id']}", headers=other).status_code == 404
    assert client.get("/api/vehicles", headers=other).json["total"] == 0
