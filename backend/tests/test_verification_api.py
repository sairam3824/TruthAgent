from fastapi.testclient import TestClient

from src.main import app


client = TestClient(app)


def test_verify_requires_input():
    response = client.post("/api/verify", json={}, headers={"host": "localhost"})
    assert response.status_code == 422


def test_cases_endpoint_returns_seeded_data():
    response = client.get("/api/cases", headers={"host": "localhost"})
    assert response.status_code == 200
    payload = response.json()
    assert len(payload) >= 100
    assert payload[0]["id"]
