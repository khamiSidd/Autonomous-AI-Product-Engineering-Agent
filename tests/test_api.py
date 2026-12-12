def test_health_endpoint(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_submit_issue_starts_requirement_gathering(client):
    response = client.post(
        "/api/v1/issues",
        json={"description": "The collection dashboard shows incorrect numbers."},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "collecting_requirements"
    assert body["next_question"]
    assert body["is_complete"] is False
    assert body["classification"] is None
    assert len(body["messages"]) == 2


def test_follow_up_message_continues_issue_conversation(client):
    created = client.post(
        "/api/v1/issues",
        json={"description": "The collection dashboard shows incorrect numbers."},
    )
    issue_id = created.json()["issue_id"]

    response = client.post(
        f"/api/v1/issues/{issue_id}/messages",
        json={"message": "It is the daily collections dashboard."},
    )

    assert response.status_code == 200
    body = response.json()
    assert len(body["messages"]) == 4
    assert body["messages"][2]["role"] == "user"
    assert body["messages"][3]["role"] == "assistant"


def test_get_issue_returns_latest_conversation(client):
    created = client.post(
        "/api/v1/issues",
        json={"description": "The collection dashboard shows incorrect numbers."},
    )
    issue_id = created.json()["issue_id"]

    response = client.get(f"/api/v1/issues/{issue_id}")

    assert response.status_code == 200
    assert response.json()["issue_id"] == issue_id


def test_submit_issue_rejects_short_description(client):
    response = client.post("/api/v1/issues", json={"description": "Bug"})

    assert response.status_code == 422


def test_unknown_issue_returns_404(client):
    response = client.get("/api/v1/issues/00000000-0000-0000-0000-000000000000")

    assert response.status_code == 404


def test_completed_requirements_route_to_classification(client):
    response = client.post(
        "/api/v1/issues",
        json={"description": "The collection dashboard shows incorrect numbers."},
    )
    issue_id = response.json()["issue_id"]

    answers = [
        "The daily collections dashboard.",
        "It displays 500 as the total collected.",
        "It should display 650 based on the collection records.",
        "All collection managers are affected.",
        "It started this morning and happens on every refresh.",
    ]

    for answer in answers:
        response = client.post(
            f"/api/v1/issues/{issue_id}/messages",
            json={"message": answer},
        )
        assert response.status_code == 200

    body = response.json()
    assert body["is_complete"] is True
    assert body["classification"]["category"] == "bug"
    assert body["status"] == "classified"
    assert any(
        event["event_type"] == "issue_classified"
        for event in body["timeline"]
    )


def test_ingest_and_search_knowledge_from_api(client):
    created = client.post(
        "/api/v1/knowledge/documents",
        json={
            "title": "Collections reconciliation guide",
            "content": "Daily collection totals reconcile against the settled payments ledger.",
            "source_type": "product_document",
            "source_id": "DOC-001",
            "version": "1.0",
        },
    )
    assert created.status_code == 201

    response = client.get(
        "/api/v1/knowledge/search",
        params={"q": "daily collection totals settled payments ledger"},
    )

    assert response.status_code == 200
    assert response.json()["results"][0]["source_id"] == "DOC-001"
