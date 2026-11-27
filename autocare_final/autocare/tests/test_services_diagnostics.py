from datetime import date, timedelta


def iso(days):
    return (date.today() + timedelta(days=days)).isoformat()


def test_service_history_and_odometer_sync(client, auth, vehicle):
    vid = vehicle["id"]
    r = client.post(f"/api/vehicles/{vid}/services", headers=auth, json={
        "service_type": "Oil change", "service_date": iso(-5), "mileage": 32000, "cost": 120.50,
        "next_service_date": iso(10)})
    assert r.status_code == 201 and r.json["cost"] == 120.5
    assert client.get(f"/api/vehicles/{vid}", headers=auth).json["mileage"] == 32000
    assert client.get(f"/api/vehicles/{vid}/services", headers=auth).json["total"] == 1


def test_service_validation(client, auth, vehicle):
    vid = vehicle["id"]
    future = {"service_type": "x", "service_date": iso(3)}
    assert client.post(f"/api/vehicles/{vid}/services", headers=auth, json=future).status_code == 422
    bad = {"service_type": "x", "service_date": iso(-1), "next_service_date": iso(-10)}
    assert client.post(f"/api/vehicles/{vid}/services", headers=auth, json=bad).status_code == 422


def test_upcoming_maintenance(client, auth, vehicle):
    vid = vehicle["id"]
    client.post(f"/api/vehicles/{vid}/services", headers=auth, json={
        "service_type": "Brake check", "service_date": iso(-100), "next_service_date": iso(-2)})
    rows = client.get("/api/maintenance/upcoming?days=30", headers=auth).json
    assert len(rows) == 1 and rows[0]["overdue"] is True


def test_dtc_lifecycle(client, auth, vehicle):
    vid = vehicle["id"]
    r = client.post(f"/api/vehicles/{vid}/diagnostics", headers=auth, json={
        "code": "p0301", "description": "Cylinder 1 misfire", "severity": "high"})
    assert r.status_code == 201 and r.json["code"] == "P0301"
    assert client.post(f"/api/vehicles/{vid}/diagnostics", headers=auth,
                       json={"code": "ZZZ"}).status_code == 422
    assert client.get("/api/diagnostics?status=open&severity=high", headers=auth).json["total"] == 1
    done = client.patch(f"/api/diagnostics/{r.json['id']}/resolve", headers=auth)
    assert done.json["status"] == "resolved" and done.json["resolved_at"]
    assert client.get("/api/diagnostics?status=open", headers=auth).json["total"] == 0


def test_health_report(client, auth, vehicle):
    vid = vehicle["id"]
    client.post(f"/api/vehicles/{vid}/diagnostics", headers=auth, json={"code": "P0420", "severity": "critical"})
    client.post(f"/api/vehicles/{vid}/services", headers=auth, json={
        "service_type": "Inspection", "service_date": iso(-60), "cost": 200, "next_service_date": iso(-1)})
    h = client.get(f"/api/reports/vehicles/{vid}/health", headers=auth).json
    assert h["health"]["score"] == 100 - 35 - 15 and h["health"]["rating"] == "fair"
    s = client.get("/api/reports/summary", headers=auth).json
    assert s["total_vehicles"] == 1 and s["total_service_cost"] == 200.0
    assert s["open_dtcs_by_severity"] == {"critical": 1}
