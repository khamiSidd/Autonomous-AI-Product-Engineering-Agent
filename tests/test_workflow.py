from backend.app.services.issue_service import add_issue_message, create_issue, get_issue


def test_new_issue_starts_requirement_gathering():
    result = create_issue("The collection dashboard shows incorrect numbers.")

    assert result["status"] == "collecting_requirements"
    assert result["is_complete"] is False
    assert result["next_question"]
    assert result["messages"][0]["role"] == "user"
    assert result["messages"][1]["role"] == "assistant"
    assert result["timeline"][0]["event_type"] == "issue_created"


def test_follow_up_updates_the_same_persisted_issue():
    created = create_issue("The collection dashboard shows incorrect numbers.")
    issue_id = created["issue_id"]
    asked_field = created["next_question_field"]

    result = add_issue_message(issue_id, "The issue is on the daily collections dashboard.")

    assert result is not None
    assert result["issue_id"] == issue_id
    assert result["requirements"][asked_field] == (
        "The issue is on the daily collections dashboard."
    )
    assert len(result["messages"]) == 4
    assert result["messages"][2]["role"] == "user"
    assert result["messages"][3]["role"] == "assistant"

    restored = get_issue(issue_id)
    assert restored is not None
    assert restored["messages"] == result["messages"]


def test_unknown_issue_is_not_updated():
    assert add_issue_message("missing-issue-id", "Additional context.") is None
