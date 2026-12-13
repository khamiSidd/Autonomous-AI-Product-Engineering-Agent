import pytest

from backend.app.agents.classification_agent import DemoIssueClassifier
from backend.app.schemas.classification import IssueClassification


@pytest.fixture
def classifier():
    return DemoIssueClassifier()


def test_detects_bug(classifier):
    result = classifier.classify(
        description="The collection dashboard shows incorrect numbers.",
        requirements={},
        messages=[],
        similar_issues=[],
    )

    assert result.category == "bug"
    assert result.needs_human_review is False


def test_detects_new_feature(classifier):
    result = classifier.classify(
        description="We need an option to download reports as CSV.",
        requirements={},
        messages=[],
        similar_issues=[],
    )

    assert result.category == "new_feature"


def test_detects_enhancement(classifier):
    result = classifier.classify(
        description="We should improve the existing agent productivity dashboard.",
        requirements={},
        messages=[],
        similar_issues=[],
    )

    assert result.category == "enhancement"


def test_time_restriction_is_provisional_and_requires_review(classifier):
    result = classifier.classify(
        description="The system is not allowing agents to call customers after 7 PM.",
        requirements={},
        messages=[],
        similar_issues=[],
    )

    assert result.category == "configuration_operational"
    assert result.needs_human_review is True


def test_duplicate_requires_an_existing_issue_match(classifier):
    description = "The collection dashboard shows incorrect numbers."
    result = classifier.classify(
        description=description,
        requirements={},
        messages=[],
        similar_issues=[
            {"issue_id": "ISSUE-100", "description": description, "status": "open"}
        ],
    )

    assert result.category == "duplicate"
    assert result.duplicate_of == "ISSUE-100"
    assert result.needs_human_review is True


def test_duplicate_schema_requires_reference():
    with pytest.raises(ValueError):
        IssueClassification(
            category="duplicate",
            rationale="This appears to duplicate an existing request.",
            confidence=0.9,
        )
