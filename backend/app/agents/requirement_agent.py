import json
from typing import Protocol

from langchain.chat_models import init_chat_model

from backend.app.schemas.requirement import RequirementAnalysis, RequirementProfile


class RequirementAnalyzer(Protocol):
    """Contract implemented by demo and real LLM-backed requirement analyzers."""

    def analyze(
        self,
        *,
        description: str,
        messages: list[dict[str, str]],
        current_profile: dict,
        last_question_field: str | None,
    ) -> RequirementAnalysis:
        ...


class DemoRequirementAnalyzer:
    """Deterministic local analyzer used for tests and API-key-free demos.

    This is a development fallback, not the final autonomous reasoning layer.
    Select a real provider through APP_LLM_PROVIDER to enable LLM analysis.
    """

    BUG_FIELDS = (
        "affected_area",
        "current_behavior",
        "expected_behavior",
        "affected_users",
        "time_context",
    )
    FEATURE_FIELDS = (
        "affected_area",
        "desired_outcome",
        "affected_users",
        "business_impact",
        "constraints",
    )
    QUESTIONS = {
        "affected_area": "Which product area, screen, or workflow is affected?",
        "current_behavior": "What exactly happens currently when you try this?",
        "expected_behavior": "What did you expect to happen instead?",
        "desired_outcome": "What should users be able to achieve with this capability?",
        "affected_users": "Who is affected by this, and is it affecting everyone or a specific group?",
        "business_impact": "What business outcome should improve, and how would you measure that improvement?",
        "time_context": "When did this start, and can you reproduce it consistently?",
        "constraints": "Are there any business rules, permissions, or technical constraints we must respect?",
    }

    FEATURE_HINTS = (
        "we need",
        "we want",
        "please add",
        "new feature",
        "build an option",
        "introduce",
        "enable users to",
    )

    def analyze(
        self,
        *,
        description: str,
        messages: list[dict[str, str]],
        current_profile: dict,
        last_question_field: str | None,
    ) -> RequirementAnalysis:
        profile = RequirementProfile.model_validate(current_profile or {}).model_dump()
        latest_user_message = next(
            (
                item["content"].strip()
                for item in reversed(messages)
                if item.get("role") == "user" and item.get("content", "").strip()
            ),
            "",
        )

        # In demo mode, a reply is associated with the field requested in the
        # previous turn. The LLM mode instead extracts all supported facts.
        if last_question_field and latest_user_message:
            if last_question_field in {"constraints", "evidence"}:
                profile[last_question_field] = [
                    *profile.get(last_question_field, []),
                    latest_user_message,
                ]
            elif not profile.get(last_question_field):
                profile[last_question_field] = latest_user_message

        lowered = description.lower()
        is_feature_request = any(hint in lowered for hint in self.FEATURE_HINTS)
        field_order = self.FEATURE_FIELDS if is_feature_request else self.BUG_FIELDS
        missing = [field for field in field_order if not profile.get(field)]

        if missing:
            next_field = missing[0]
            next_question = self.QUESTIONS[next_field]
            is_complete = False
            summary = "More context is needed before this request can be handed to the next workflow."
        else:
            next_field = None
            next_question = None
            is_complete = True
            summary = "The demo requirement profile contains the minimum context configured for this workflow."

        return RequirementAnalysis(
            profile=RequirementProfile.model_validate(profile),
            missing_information=missing,
            next_question=next_question,
            next_question_field=next_field,
            is_complete=is_complete,
            summary=summary,
            confidence=0.55,
        )


class LLMRequirementAnalyzer:
    """Structured-output requirement analysis through a LangChain chat model."""

    def __init__(self, *, provider: str, model_name: str) -> None:
        model = init_chat_model(
            model_name,
            model_provider=provider,
            temperature=0,
        )
        self.structured_model = model.with_structured_output(RequirementAnalysis)

    def analyze(
        self,
        *,
        description: str,
        messages: list[dict[str, str]],
        current_profile: dict,
        last_question_field: str | None,
    ) -> RequirementAnalysis:
        prompt = f"""
You are the requirement-gathering agent in an AI product and engineering platform.

Your task is to understand the request, not to classify it or propose an implementation yet.
Read the complete conversation and the facts already captured.

Rules:
- Preserve only facts explicitly supported by the user's messages.
- Do not invent the affected module, expected result, business impact, or technical cause.
- Extract every relevant fact the user has already supplied; do not only fill the field asked about previously.
- Ask exactly one concise, contextual follow-up question when important ambiguity remains.
- Do not ask for information already present in the conversation.
- Do not apply a rigid questionnaire. Choose the next question based on the request and what is still unclear.
- For a reported malfunction, clarify affected area, current behaviour, expected behaviour, impact, and timing as relevant.
- For a proposed capability, clarify the underlying outcome, target users, business value, and constraints as relevant.
- Treat these fields as guidance, not mandatory fields for every request.
- Mark complete only when there is enough context for a downstream agent to decide the appropriate next action.
- If the user has not supplied a fact, keep its profile field null or empty.
- next_question_field should be the profile field most directly answered by next_question, or null if no question is needed.
- missing_information should contain concise field names, not prose.

Initial request:
{description}

Existing structured facts:
{json.dumps(current_profile, ensure_ascii=False)}

Conversation in chronological order:
{json.dumps(messages, ensure_ascii=False)}
"""
        result = self.structured_model.invoke(prompt)
        if isinstance(result, RequirementAnalysis):
            return result
        return RequirementAnalysis.model_validate(result)


def build_requirement_analyzer(settings) -> RequirementAnalyzer:
    provider = settings.llm_provider.strip().lower()

    if provider == "mock":
        return DemoRequirementAnalyzer()

    supported_providers = {"google_genai", "openai"}
    if provider not in supported_providers:
        raise ValueError(
            f"Unsupported APP_LLM_PROVIDER '{provider}'. "
            "Use 'mock', 'google_genai', or 'openai'."
        )

    if not settings.llm_model.strip():
        raise ValueError("APP_LLM_MODEL must be set when using a real LLM provider.")

    try:
        return LLMRequirementAnalyzer(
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
