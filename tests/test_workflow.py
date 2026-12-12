from backend.app.graph.workflow import issue_graph


def test_issue_graph_registers_intake_event():
    initial_state = {
        "issue_id": "test-issue-1",
        "description": "The collection dashboard shows the wrong total.",
        "status": "new",
        "created_at": "2026-12-12T12:00:00+00:00",
        "timeline": [],
    }

    result = issue_graph.invoke(initial_state)

    assert result["status"] == "received"
    assert len(result["timeline"]) == 1
    assert result["timeline"][0]["event_type"] == "issue_received"
