from backend.app.core.config import settings


def test_request_id_and_metrics_endpoint(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.headers.get("X-Request-ID")

    metrics = client.get("/metrics")
    assert metrics.status_code == 200
    assert "agent_http_requests_total" in metrics.text
    assert 'route="/health"' in metrics.text


def test_api_key_is_optional_but_enforced_when_configured(client, monkeypatch):
    monkeypatch.setattr(settings, "api_access_token", "evaluation-secret")

    health = client.get("/health")
    assert health.status_code == 200

    denied = client.post(
        "/api/v1/issues",
        json={"description": "We need an option to schedule reports."},
    )
    assert denied.status_code == 401

    allowed = client.post(
        "/api/v1/issues",
        headers={"X-API-Key": "evaluation-secret"},
        json={"description": "We need an option to schedule reports."},
    )
    assert allowed.status_code == 201
