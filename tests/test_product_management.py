def complete_feature_issue(client):
    created = client.post(
        "/api/v1/issues",
        json={"description": "We need an option to download reports as CSV."},
    )
    assert created.status_code == 201
    issue_id = created.json()["issue_id"]

    answers = [
        "The reporting dashboard.",
        "Collection managers should download monthly reports as CSV.",
        "Collection managers.",
        "It will reduce manual report preparation.",
        "No additional business constraints are known.",
    ]
    response = created
    for answer in answers:
        response = client.post(
            f"/api/v1/issues/{issue_id}/messages",
            json={"message": answer},
        )
        assert response.status_code == 200
    assert response.json()["is_complete"] is True
    assert response.json()["classification"]["category"] == "new_feature"
    return issue_id


def create_plan(client, issue_id):
    response = client.post(
        f"/api/v1/product/issues/{issue_id}/plans",
        json={"created_by": "Product Manager"},
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_generates_versioned_prd_and_linked_tickets(client):
    issue_id = complete_feature_issue(client)

    first = create_plan(client, issue_id)
    second = create_plan(client, issue_id)

    assert first["version"] == 1
    assert first["status"] == "draft"
    assert second["version"] == 2
    assert second["status"] == "draft"
    assert len(second["tickets"]) >= 2
    assert all(ticket["owner"] is None for ticket in second["tickets"])
    assert all(ticket["status"] == "open" for ticket in second["tickets"])

    listed = client.get(f"/api/v1/product/issues/{issue_id}/plans")
    assert listed.status_code == 200
    assert [plan["version"] for plan in listed.json()] == [2, 1]
    assert listed.json()[0]["status"] == "draft"
    assert listed.json()[1]["status"] == "superseded"

    # Product-management audit events must remain in the issue snapshot timeline,
    # otherwise later issue updates can skip events when appending to the event table.
    continued = client.post(
        f"/api/v1/issues/{issue_id}/messages",
        json={"message": "Keep the existing report columns unchanged."},
    )
    assert continued.status_code == 200
    restored = client.get(f"/api/v1/issues/{issue_id}")
    assert restored.status_code == 200
    assert any(
        event["event_type"] == "product_plan_generated"
        for event in restored.json()["timeline"]
    )


def test_conflicting_requirements_block_approval_until_resolved(client):
    issue_id = complete_feature_issue(client)
    plan = create_plan(client, issue_id)

    conflict = client.post(
        f"/api/v1/product/plans/{plan['prd_id']}/conflicts",
        json={
            "title": "CSV export retention disagreement",
            "description": "The product guide says exports expire after one day, but the business rule says exports remain available for seven days.",
            "source_ids": ["GUIDE-01", "RULE-07"],
        },
    )
    assert conflict.status_code == 201

    decision = client.post(
        f"/api/v1/product/plans/{plan['prd_id']}/decisions",
        json={
            "decision": "approved",
            "stakeholder": "Product Owner",
            "comment": "Approve this requirement.",
        },
    )
    assert decision.status_code == 409

    resolved = client.post(
        f"/api/v1/product/conflicts/{conflict.json()['conflict_id']}/resolve",
        json={
            "resolution": "The business rule is authoritative; retain exports for seven days.",
            "resolved_by": "Business Owner",
        },
    )
    assert resolved.status_code == 200
    assert resolved.json()["status"] == "resolved"

    decision = client.post(
        f"/api/v1/product/plans/{plan['prd_id']}/decisions",
        json={
            "decision": "approved",
            "stakeholder": "Product Owner",
            "comment": "Approved after the retention rule was clarified.",
        },
    )
    assert decision.status_code == 201
    assert decision.json()["decision"] == "approved"

    plans = client.get(f"/api/v1/product/issues/{issue_id}/plans").json()
    assert plans[0]["status"] == "approved"


def test_blockers_followups_and_closure_validation(client):
    issue_id = complete_feature_issue(client)
    plan = create_plan(client, issue_id)

    decision = client.post(
        f"/api/v1/product/plans/{plan['prd_id']}/decisions",
        json={
            "decision": "approved",
            "stakeholder": "Product Owner",
            "comment": "Scope and acceptance criteria approved.",
        },
    )
    assert decision.status_code == 201

    ticket = plan["tickets"][0]
    assigned = client.patch(
        f"/api/v1/product/tickets/{ticket['ticket_id']}",
        json={"owner": "Engineering Lead", "status": "in_progress"},
    )
    assert assigned.status_code == 200
    assert assigned.json()["owner"] == "Engineering Lead"

    blocker = client.post(
        f"/api/v1/product/issues/{issue_id}/blockers",
        json={
            "ticket_id": ticket["ticket_id"],
            "title": "Waiting for API contract",
            "description": "The reporting API contract needs sign-off before implementation can proceed.",
            "blocker_type": "decision",
            "owner": "API Lead",
        },
    )
    assert blocker.status_code == 201

    follow_up = client.post(
        f"/api/v1/product/issues/{issue_id}/follow-ups",
        json={
            "ticket_id": ticket["ticket_id"],
            "owner": "Product Owner",
            "message": "Confirm the final API contract with the reporting team.",
        },
    )
    assert follow_up.status_code == 201

    summary = client.get(
        f"/api/v1/product/issues/{issue_id}/management"
    ).json()
    assert summary["closure_validation"]["eligible"] is False
    assert summary["closure_validation"]["open_blockers"] == 1
    assert summary["closure_validation"]["pending_follow_ups"] == 1

    closed = client.post(f"/api/v1/product/issues/{issue_id}/close")
    assert closed.status_code == 409

    resolved = client.patch(
        f"/api/v1/product/blockers/{blocker.json()['blocker_id']}",
        json={
            "status": "resolved",
            "resolution": "The API contract was approved and published.",
        },
    )
    assert resolved.status_code == 200
    assert resolved.json()["status"] == "resolved"

    completed = client.post(
        f"/api/v1/product/follow-ups/{follow_up.json()['follow_up_id']}/complete"
    )
    assert completed.status_code == 200
    assert completed.json()["status"] == "completed"

    # A resolved blocker unblocks the ticket; every ticket still needs completion.
    updated_ticket = client.patch(
        f"/api/v1/product/tickets/{ticket['ticket_id']}",
        json={"status": "done"},
    )
    assert updated_ticket.status_code == 200
    for other in plan["tickets"][1:]:
        response = client.patch(
            f"/api/v1/product/tickets/{other['ticket_id']}",
            json={"status": "done"},
        )
        assert response.status_code == 200

    summary = client.get(
        f"/api/v1/product/issues/{issue_id}/management"
    ).json()
    assert summary["closure_validation"]["eligible"] is True

    closed = client.post(f"/api/v1/product/issues/{issue_id}/close")
    assert closed.status_code == 200
    assert closed.json()["status"] == "closed"


def test_product_plan_requires_complete_requirements(client):
    created = client.post(
        "/api/v1/issues",
        json={"description": "We need an option to download reports as CSV."},
    )
    issue_id = created.json()["issue_id"]

    response = client.post(
        f"/api/v1/product/issues/{issue_id}/plans",
        json={},
    )
    assert response.status_code == 409


def test_product_management_returns_404_for_unknown_issue(client):
    response = client.get(
        "/api/v1/product/issues/00000000-0000-0000-0000-000000000000/management"
    )
    assert response.status_code == 404
