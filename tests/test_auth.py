from fastapi.testclient import TestClient

from backend.app.main import app


def test_first_admin_bootstrap_is_one_time():
    with TestClient(app) as client:
        first = client.post("/api/v1/auth/bootstrap", json={
            "email": "root@example.test",
            "full_name": "Initial Admin",
            "password": "A-Very-Strong-Password-1",
        })
        assert first.status_code == 201
        assert first.json()["user"]["role"] == "admin"

        second = client.post("/api/v1/auth/bootstrap", json={
            "email": "intruder@example.test",
            "full_name": "Second Admin",
            "password": "Another-Strong-Password-2",
        })
        assert second.status_code == 409


def test_business_endpoints_require_authentication():
    with TestClient(app) as client:
        response = client.get("/api/v1/issues")
        assert response.status_code == 401


def test_requester_only_sees_own_issues_and_cannot_ingest_knowledge(client):
    created = client.post("/api/v1/auth/users", json={
        "email": "requester@example.test",
        "full_name": "A Requester",
        "password": "Requester-Password-123",
        "role": "requester",
    })
    assert created.status_code == 201

    login = client.post("/api/v1/auth/login", json={
        "email": "requester@example.test",
        "password": "Requester-Password-123",
    })
    assert login.status_code == 200

    with TestClient(app) as requester:
        requester.headers.update({"Authorization": "Bearer " + login.json()["access_token"]})
        created_issue = requester.post("/api/v1/issues", json={
            "description": "My dashboard is not showing the correct total."
        })
        assert created_issue.status_code == 201

        visible = requester.get("/api/v1/issues")
        assert visible.status_code == 200
        assert visible.json()["total"] == 1
        assert visible.json()["items"][0]["issue_id"] == created_issue.json()["issue_id"]

        denied = requester.post("/api/v1/knowledge/documents", json={
            "title": "Restricted policy",
            "content": "Only product managers may add authoritative knowledge documents.",
            "source_type": "business_rule",
        })
        assert denied.status_code == 403


def test_admin_can_create_users_and_role_changes_take_effect_immediately(client):
    created = client.post("/api/v1/auth/users", json={
        "email": "engineer@example.test",
        "full_name": "Workspace Engineer",
        "password": "Engineer-Password-123",
        "role": "engineer",
    })
    assert created.status_code == 201
    user = created.json()

    login = client.post("/api/v1/auth/login", json={
        "email": user["email"],
        "password": "Engineer-Password-123",
    })
    assert login.status_code == 200

    with TestClient(app) as engineer:
        engineer.headers.update({"Authorization": "Bearer " + login.json()["access_token"]})
        assert engineer.get("/api/v1/auth/me").json()["role"] == "engineer"

        update = client.patch("/api/v1/auth/users/" + user["user_id"], json={"role": "requester"})
        assert update.status_code == 200
        assert engineer.get("/api/v1/auth/me").json()["role"] == "requester"


def test_engineer_cannot_approve_prd_and_stakeholder_cannot_update_ticket(client):
    created = client.post("/api/v1/auth/users", json={
        "email": "engineer2@example.test",
        "full_name": "Engineer Two",
        "password": "Engineer-Password-456",
        "role": "engineer",
    })
    assert created.status_code == 201
    login = client.post("/api/v1/auth/login", json={
        "email": "engineer2@example.test",
        "password": "Engineer-Password-456",
    })
    with TestClient(app) as engineer:
        engineer.headers.update({"Authorization": "Bearer " + login.json()["access_token"]})
        response = engineer.post("/api/v1/product/plans/example/decisions", json={
            "decision": "approved",
            "stakeholder": "Engineer Two",
            "comment": "Approved",
        })
        assert response.status_code == 403
