from datetime import datetime, timedelta, timezone

from backend.app.knowledge.service import KnowledgeService


def test_knowledge_document_can_be_ingested_and_retrieved():
    service = KnowledgeService()
    created = service.add_document(
        title="Collections reconciliation runbook",
        content=(
            "The daily collection total must reconcile with the payments ledger. "
            "Check settled transactions and excluded reversals."
        ),
        source_type="product_document",
        source_id="RUNBOOK-001",
        version="1.0",
    )

    results = service.search("daily collection total payments ledger")

    assert created["source_type"] == "product_document"
    assert results
    assert results[0]["source_id"] == "RUNBOOK-001"
    assert results[0]["similarity"] > 0.5


def test_superseding_a_document_deactivates_the_old_version():
    service = KnowledgeService()
    old = service.add_document(
        title="Calling policy",
        content="Agents may call customers until 8 PM.",
        source_type="business_rule",
        source_id="POLICY-001",
        version="1",
    )
    new = service.add_document(
        title="Calling policy",
        content="Agents may call customers until 7 PM.",
        source_type="business_rule",
        source_id="POLICY-002",
        version="2",
        source_updated_at=datetime.now(timezone.utc),
        supersedes_id=old["knowledge_id"],
    )

    results = service.search("Agents may call customers after 7 PM")

    assert new["is_stale"] is False
    assert len(results) == 1
    assert results[0]["knowledge_id"] == new["knowledge_id"]


def test_stale_source_is_marked_in_search_results():
    service = KnowledgeService()
    service.add_document(
        title="Old dialer operating procedure",
        content="The dialer retries failed calls after a configured delay.",
        source_type="product_document",
        source_id="DIALER-OLD",
        source_updated_at=datetime.now(timezone.utc) - timedelta(days=400),
    )

    results = service.search("dialer retries failed calls")

    assert results
    assert results[0]["is_stale"] is True


def test_conflicting_active_versions_are_flagged():
    service = KnowledgeService()
    service.add_document(
        title="Customer calling window",
        content="Agents may call customers until 7 PM.",
        source_type="business_rule",
        source_id="CALLING-OLD",
        metadata={"entity_key": "customer_calling_window"},
    )
    service.add_document(
        title="Customer calling window",
        content="Agents may call customers until 8 PM.",
        source_type="business_rule",
        source_id="CALLING-NEW",
        metadata={"entity_key": "customer_calling_window"},
    )

    results = service.search("customer calling window agents call")

    assert len(results) == 2
    assert all(item["possible_conflict"] for item in results)


def test_issue_is_persisted_and_indexed_for_future_retrieval():
    from backend.app.services.issue_service import create_issue, get_issue

    first = create_issue("The collection dashboard shows incorrect numbers.")
    restored = get_issue(first["issue_id"])

    assert restored is not None
    assert restored["issue_id"] == first["issue_id"]
    assert restored["messages"] == first["messages"]

    second = create_issue("The collection dashboard shows incorrect numbers.")
    assert any(
        item["issue_id"] == first["issue_id"]
        for item in second["similar_issues"]
    )
