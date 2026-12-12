from fastapi.testclient import TestClient

from backend.app.main import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_submit_issue_starts_requirement_gathering():
    response = client.post("/api/v1/issues", json={"description": "The collection dashboard shows incorrect numbers."})
    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "collecting_requirements"
    assert body["next_question"]
    assert body["is_complete"] is False
    assert body["classification"] is None
    assert body["investigation_report"] is None
    assert len(body["messages"]) == 2


def test_follow_up_message_continues_issue_conversation():
    created = client.post("/api/v1/issues", json={"description": "The collection dashboard shows incorrect numbers."})
    issue_id = created.json()["issue_id"]
    response = client.post(f"/api/v1/issues/{issue_id}/messages", json={"message": "It is the daily collections dashboard."})
    assert response.status_code == 200
    body = response.json()
    assert len(body["messages"]) == 4
    assert body["messages"][2]["role"] == "user"
    assert body["messages"][3]["role"] == "assistant"


def test_get_issue_returns_latest_conversation():
    created = client.post("/api/v1/issues", json={"description": "The collection dashboard shows incorrect numbers."})
    issue_id = created.json()["issue_id"]
    response = client.get(f"/api/v1/issues/{issue_id}")
    assert response.status_code == 200
    assert response.json()["issue_id"] == issue_id


def test_issue_list_endpoint_returns_persisted_summaries():
    created = client.post("/api/v1/issues", json={"description": "The collection dashboard shows incorrect numbers."})
    issue_id = created.json()["issue_id"]
    response = client.get("/api/v1/issues", params={"limit": 10, "offset": 0})
    assert response.status_code == 200
    body = response.json()
    assert body["total"] >= 1
    listed = next(item for item in body["items"] if item["issue_id"] == issue_id)
    assert listed["status"] == "collecting_requirements"
    assert listed["is_complete"] is False


def test_issue_list_endpoint_validates_pagination():
    assert client.get("/api/v1/issues", params={"limit": 0}).status_code == 422


def test_submit_issue_rejects_short_description():
    assert client.post("/api/v1/issues", json={"description": "Bug"}).status_code == 422


def test_unknown_issue_returns_404():
    assert client.get("/api/v1/issues/00000000-0000-0000-0000-000000000000").status_code == 404


def test_completed_bug_requirements_route_to_investigation():
    response = client.post("/api/v1/issues", json={"description": "The collection dashboard shows incorrect numbers."})
    issue_id = response.json()["issue_id"]
    answers = [
        "The daily collections dashboard.", "It displays 500 as the total collected.",
        "It should display 650 based on the collection records.", "All collection managers are affected.",
        "It started this morning and happens on every refresh.",
    ]
    for answer in answers:
        response = client.post(f"/api/v1/issues/{issue_id}/messages", json={"message": answer})
        assert response.status_code == 200
    body = response.json()
    assert body["is_complete"] is True
    assert body["classification"]["category"] == "bug"
    assert body["status"] == "fix_proposed_pending_review"
    assert body["investigation_report"]["status"] == "fix_proposed_tests_passed"
    assert body["investigation_report"]["test_result"]["passed"] is True
    assert body["investigation_report"]["requires_human_review"] is True
    assert any(event["event_type"] == "bug_investigation_completed" for event in body["timeline"])


def test_ingest_and_search_knowledge_from_api():
    created = client.post("/api/v1/knowledge/documents", json={
        "title": "Collections reconciliation guide",
        "content": "Daily collection totals reconcile against the settled payments ledger.",
        "source_type": "product_document", "source_id": "DOC-001", "version": "1.0",
    })
    assert created.status_code == 201
    response = client.get("/api/v1/knowledge/search", params={"q": "daily collection totals settled payments ledger"})
    assert response.status_code == 200
    assert response.json()["results"][0]["source_id"] == "DOC-001"
