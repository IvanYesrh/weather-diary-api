import pytest
from fastapi.testclient import TestClient

from app import database
from app.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", str(tmp_path / "test.db"))
    database.init_db()
    with TestClient(app) as test_client:
        yield test_client


def make_location(client):
    response = client.post("/locations", json={"name": "Бухарест", "latitude": 44.4268, "longitude": 26.1025})
    assert response.status_code == 201
    return response.json()


def test_location_and_tuple_coordinates(client):
    location = make_location(client)
    assert location["coordinates"] == [44.4268, 26.1025]
    assert client.get(f"/locations/{location['id']}").json()["name"] == "Бухарест"


def test_create_and_filter_observation(client):
    location = make_location(client)
    response = client.post("/observations", json={
        "location_id": location["id"], "observed_at": "2026-12-14T09:00:00Z",
        "weather": {"temperature": 4.2, "humidity": 72, "pressure": 1015, "wind_speed": 3.1, "description": "Облачно"},
        "precipitation": ["rain", "rain"]
    })
    assert response.status_code == 201
    observation = response.json()
    assert observation["weather"]["temperature"] == 4.2
    assert observation["precipitation"] == ["rain"]
    assert len(client.get("/observations", params={"location_id": location["id"]}).json()) == 1
    assert client.get("/observations", params={"location_id": 999}).json() == []


def test_invalid_precipitation_and_missing_location(client):
    response = client.post("/observations", json={
        "location_id": 1, "observed_at": "2026-12-14T09:00:00Z",
        "weather": {"temperature": 4, "humidity": 50, "pressure": 1000, "wind_speed": 2},
        "precipitation": ["storm"]
    })
    assert response.status_code == 422
    response = client.post("/observations", json={
        "location_id": 1, "observed_at": "2026-12-14T09:00:00Z",
        "weather": {"temperature": 4, "humidity": 50, "pressure": 1000, "wind_speed": 2}
    })
    assert response.status_code == 404
