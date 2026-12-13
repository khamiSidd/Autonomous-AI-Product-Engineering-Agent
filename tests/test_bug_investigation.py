from pathlib import Path

import pytest

from backend.app.agents.bug_investigation_agent import BugInvestigationAgent
from backend.app.tools.collection_sandbox import CollectionSandboxTools


REPO_ROOT = Path(__file__).resolve().parents[1]


def test_sandbox_tools_expose_api_database_source_and_logs(tmp_path):
    tools = CollectionSandboxTools(repo_root=REPO_ROOT, artifact_dir=tmp_path)

    api = tools.inspect_api()
    database = tools.query_database(
        "SELECT status, SUM(amount) AS total FROM payments GROUP BY status"
    )
    source = tools.read_source("sandbox/collection_app/summary.py")
    logs = tools.inspect_logs()

    assert api["status_code"] == 200
    assert api["body"]["total_collected"] == 40.0
    totals = {row["status"]: row["total"] for row in database["rows"]}
    assert totals["settled"] == 350.0
    assert "status = 'pending'" in source["content"]
    assert any("GET /api/collections/summary" in line for line in logs["lines"])


def test_investigator_proposes_and_tests_fix_in_isolated_workspace(tmp_path):
    tools = CollectionSandboxTools(repo_root=REPO_ROOT, artifact_dir=tmp_path)
    investigator = BugInvestigationAgent(tools=tools)

    report = investigator.investigate(
        {
            "issue_id": "TEST-ISSUE-1",
            "description": "The collection dashboard shows incorrect numbers.",
        }
    )

    assert report["status"] == "fix_proposed_tests_passed"
    assert report["requires_human_review"] is True
    assert report["test_result"]["passed"] is True
    assert report["proposed_patch"]["isolated"] is True
    assert report["proposed_patch"]["original_source_modified"] is False

    original_source = tools.read_source("sandbox/collection_app/summary.py")["content"]
    assert "WHERE status = 'pending'" in original_source
    assert "WHERE status = 'settled'" not in original_source


def test_database_tool_rejects_write_queries(tmp_path):
    tools = CollectionSandboxTools(repo_root=REPO_ROOT, artifact_dir=tmp_path)

    with pytest.raises(ValueError, match="Only SELECT"):
        tools.query_database("DELETE FROM payments")


def test_source_tool_rejects_paths_outside_allowlist(tmp_path):
    tools = CollectionSandboxTools(repo_root=REPO_ROOT, artifact_dir=tmp_path)

    with pytest.raises(ValueError, match="allowlist"):
        tools.read_source("../../.env")
