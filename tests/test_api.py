from fastapi.testclient import TestClient

from backend.app.main import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_submit_issue_runs_intake_workflow():
    response = client.post(
        "/api/v1/issues",
        json={"description": "The collection dashboard shows the wrong total."},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "received"
    assert body["description"] == "The collection dashboard shows the wrong total."
    assert len(body["timeline"]) == 1
