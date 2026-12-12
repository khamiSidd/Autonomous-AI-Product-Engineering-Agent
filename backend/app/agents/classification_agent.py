import json
import re
from typing import Protocol

from langchain.chat_models import init_chat_model

from backend.app.schemas.classification import IssueClassification


class IssueClassifier(Protocol):
    """Contract implemented by demo and real LLM-backed classifiers."""

    def classify(
        self,
        *,
        description: str,
        requirements: dict,
        messages: list[dict[str, str]],
        similar_issues: list[dict],
    ) -> IssueClassification:
        ...


class DemoIssueClassifier:
    """Conservative deterministic classifier for local development and tests.

    Duplicate detection is only performed when an existing-issue candidate is
    supplied. The production retrieval layer will populate those candidates.
    """

    BUG_HINTS = (
        "incorrect",
        "wrong number",
        "not working",
        "does not work",
        "doesn't work",
        "not allowing",
        "fails",
        "failure",
        "error",
        "crash",
        "stuck",
        "very slow",
        "stopped working",
        "not receiving",
        "not delivered",
    )
    CONFIG_HINTS = (
        "after 7 pm",
        "after 7pm",
        "outside business hours",
        "permission",
        "configured",
        "configuration",
        "policy",
        "restricted",
        "allowed hours",
        "access rule",
        "calling hours",
    )
    FEATURE_HINTS = (
        "new feature",
        "add an option",
        "need an option",
        "download reports",
        "introduce",
        "we need ai to",
        "build a feature",
        "enable users to",
    )
    ENHANCEMENT_HINTS = (
        "improve",
        "enhance",
        "make it faster",
        "optimize",
        "streamline",
        "upgrade the existing",
    )

    @staticmethod
    def _normalise(value: str) -> str:
        return " ".join(re.findall(r"[a-z0-9]+", value.lower()))

    def classify(
        self,
        *,
        description: str,
        requirements: dict,
        messages: list[dict[str, str]],
        similar_issues: list[dict],
    ) -> IssueClassification:
        normalised_request = self._normalise(description)

        # Do not call something a duplicate merely because it shares a broad
        # topic. The prototype only accepts an exact normalised match.
        for candidate in similar_issues:
            candidate_description = self._normalise(
                str(candidate.get("description", ""))
            )
            candidate_id = candidate.get("issue_id")
            if (
                candidate_id
                and candidate_description
                and candidate_description == normalised_request
            ):
                return IssueClassification(
                    category="duplicate",
                    rationale=(
                        "The request matches the description of an existing issue. "
                        "It is linked as a duplicate rather than treated as a new request."
                    ),
                    evidence=[
                        f"Exact normalised description match with issue {candidate_id}."
                    ],
                    confidence=0.99,
                    needs_human_review=True,
                    duplicate_of=str(candidate_id),
                )

        context = " ".join(
            [
                description,
                *[
                    str(value)
                    for value in requirements.values()
                    if isinstance(value, (str, int, float))
                ],
                *[
                    item.get("content", "")
                    for item in messages
                    if item.get("role") == "user"
                ],
            ]
        ).lower()

        if any(hint in context for hint in self.CONFIG_HINTS):
            return IssueClassification(
                category="configuration_operational",
                rationale=(
                    "The request mentions a policy, permission, configuration, or "
                    "time-based restriction. The governing rule must be checked before "
                    "treating this as a software defect."
                ),
                evidence=["The request contains a configuration or policy-related signal."],
                confidence=0.55,
                needs_human_review=True,
            )

        if any(hint in context for hint in self.BUG_HINTS):
            return IssueClassification(
                category="bug",
                rationale=(
                    "The reported behaviour indicates that an existing capability may "
                    "not be working as expected."
                ),
                evidence=["The request describes incorrect, failing, unavailable, or degraded behaviour."],
                confidence=0.82,
            )

        if any(hint in context for hint in self.FEATURE_HINTS):
            return IssueClassification(
                category="new_feature",
                rationale="The request asks for a capability or option that is not described as existing.",
                evidence=["The request contains an explicit request to introduce a capability."],
                confidence=0.78,
            )

        if any(hint in context for hint in self.ENHANCEMENT_HINTS):
            return IssueClassification(
                category="enhancement",
                rationale="The request asks to improve or optimise an existing workflow or capability.",
                evidence=["The request describes improving an existing outcome or capability."],
                confidence=0.72,
            )

        return IssueClassification(
            category="new_feature",
            rationale=(
                "The request does not contain enough deterministic signals to identify "
                "a more specific category. This provisional category requires human review."
            ),
            evidence=["No decisive classification signal was found by the demo classifier."],
            confidence=0.30,
            needs_human_review=True,
        )


class LLMIssueClassifier:
    """Provider-neutral structured classification using a LangChain chat model."""

    def __init__(self, *, provider: str, model_name: str) -> None:
        model = init_chat_model(
            model_name,
            model_provider=provider,
            temperature=0,
        )
        self.structured_model = model.with_structured_output(IssueClassification)

    def classify(
        self,
        *,
        description: str,
        requirements: dict,
        messages: list[dict[str, str]],
        similar_issues: list[dict],
    ) -> IssueClassification:
        prompt = f"""
You are the classification agent in an AI product and engineering platform.

Choose exactly one category:
- bug: an existing capability is malfunctioning or behaving contrary to its intended behaviour.
- new_feature: a capability does not currently exist and is being requested.
- enhancement: an existing capability should be improved, extended, or made more efficient.
- configuration_operational: the outcome may be explained by settings, permissions, a business rule, policy, schedule, or operational setup.
- duplicate: the same underlying request is already represented by a supplied existing issue candidate.

Rules:
- Use the full conversation and the structured requirement profile.
- Cite concrete signals from the request in evidence.
- Do not infer a compliance policy or configuration merely because a user mentions a time restriction. Treat that as a reason to verify the applicable rule and set needs_human_review=true.
- Do not label an item as duplicate unless one of the supplied candidates represents the same underlying issue. Topic similarity alone is insufficient.
- For duplicate, set duplicate_of to the exact candidate issue_id.
- If evidence is ambiguous, choose the best provisional category, lower confidence, and set needs_human_review=true.
- Do not invent root causes or claim that an issue has been investigated.
- Confidence is a subjective ranking signal, not a calibrated probability.

Initial request:
{description}

Structured requirements:
{json.dumps(requirements, ensure_ascii=False)}

Conversation:
{json.dumps(messages, ensure_ascii=False)}

Existing issue candidates:
{json.dumps(similar_issues, ensure_ascii=False)}
"""
        result = self.structured_model.invoke(prompt)
        if isinstance(result, IssueClassification):
            return result
        return IssueClassification.model_validate(result)


def build_issue_classifier(settings) -> IssueClassifier:
    provider = settings.llm_provider.strip().lower()

    if provider == "mock":
        return DemoIssueClassifier()

    if provider not in {"google_genai", "openai"}:
        raise ValueError(
            f"Unsupported APP_LLM_PROVIDER '{provider}'. "
            "Use 'mock', 'google_genai', or 'openai'."
        )

    if not settings.llm_model.strip():
        raise ValueError("APP_LLM_MODEL must be set when using a real LLM provider.")

    try:
        return LLMIssueClassifier(
            provider=provider,
            model_name=settings.llm_model.strip(),
        )
    except ImportError as exc:
        package = (
            "requirements-gemini.txt"
            if provider == "google_genai"
            else "requirements-openai.txt"
        )
        raise RuntimeError(
            f"The {provider} integration is not installed. "
            f"Install it with: pip install -r {package}"
        ) from exc
