import os, sys, tempfile
os.environ["USE_SQLITE"] = "1"
os.environ["SQLITE_PATH"] = tempfile.mktemp(suffix=".db")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app import app
client = app.test_client()

def test_health():
    data = client.get("/api/health").get_json()
    assert data["status"] == "healthy"
    assert data["database"] == "connected"

def test_seeded_zones_and_stats():
    assert len(client.get("/api/zones").get_json()["zones"]) == 4
    assert client.get("/api/stats").get_json()["total"] == 4

def test_create_water_delete():
    created = client.post("/api/zones", json={
        "name":"Test Zone","crop":"Lettuce","location":"West Wing","grower":"Test Grower",
        "moisture":40,"temperature":22.5,"priority":"High"})
    assert created.status_code == 201
    zone = created.get_json()["zone"]
    assert zone["status"] == "Critical"
    watered = client.patch(f"/api/zones/{zone['id']}").get_json()["zone"]
    assert watered["moisture"] == 55
    assert client.delete(f"/api/zones/{zone['id']}").status_code == 200

def test_metrics():
    response = client.get("/metrics")
    assert response.status_code == 200
    assert b"terrabloom_app_up 1" in response.data
