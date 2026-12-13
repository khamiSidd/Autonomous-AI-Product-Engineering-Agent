from typing import Protocol

from langchain.chat_models import init_chat_model

from backend.app.core.config import settings
from backend.app.schemas.product import ProductPlanDraft, TicketDraft


class ProductPlanGenerator(Protocol):
    def generate(self, issue_state: dict, knowledge_context: list[dict]) -> ProductPlanDraft:
        ...


class DemoProductPlanGenerator:
    """Deterministic PRD and ticket generator for mock mode and repeatable tests."""

    def generate(self, issue_state: dict, knowledge_context: list[dict]) -> ProductPlanDraft:
        description = issue_state.get("description", "Requested product change")
        requirements = issue_state.get("requirements") or {}
        classification = issue_state.get("classification") or {}
        category = classification.get("category", "new_feature")
        investigation = issue_state.get("investigation_report") or {}

        area = requirements.get("affected_area") or "the affected product workflow"
        outcome = (
            requirements.get("expected_behavior")
            or requirements.get("desired_outcome")
            or f"Resolve the reported problem in {area}."
        )
        current = requirements.get("current_behavior") or description
        users = requirements.get("affected_users") or "the affected users"
        impact = requirements.get("business_impact") or "Reduce user friction and operational effort."
        root_cause = investigation.get("root_cause")

        if category == "bug" and root_cause:
            problem = f"{description} Root cause from sandbox investigation: {root_cause}"
        else:
            problem = f"{description} Current context: {current}"

        acceptance = [
            f"{outcome}",
            "The change is covered by automated tests.",
            "Existing supported behaviour remains unchanged outside the stated scope.",
        ]
        if requirements.get("reproduction_steps"):
            acceptance.append(
                f"Verify the reported scenario using these reproduction details: {requirements['reproduction_steps']}"
            )

        if category == "bug":
            ticket_drafts = [
                TicketDraft(
                    ticket_type="backend",
                    title=f"Correct behaviour in {area}",
                    description=f"Investigate and implement the verified correction. Expected outcome: {outcome}",
                    priority="high",
                    acceptance_criteria=[
                        "The incorrect behaviour is no longer reproducible.",
                        outcome,
                    ],
                ),
                TicketDraft(
                    ticket_type="testing",
                    title=f"Add regression coverage for {area}",
                    description="Add automated regression tests for the original failure and expected behaviour.",
                    priority="high",
                    acceptance_criteria=[
                        "A regression test fails against the original defect.",
                        "The regression test passes with the corrected implementation.",
                    ],
                    dependencies=[1],
                ),
            ]
        elif category == "configuration_operational":
            ticket_drafts = [
                TicketDraft(
                    ticket_type="research",
                    title=f"Confirm operating rule for {area}",
                    description="Verify the authoritative policy, permission, schedule, and operational owner before changing system behaviour.",
                    priority="high",
                    acceptance_criteria=[
                        "The authoritative rule and its source are recorded.",
                        "Any conflicting source is explicitly resolved by an accountable stakeholder.",
                    ],
                ),
                TicketDraft(
                    ticket_type="operations",
                    title=f"Apply approved operating change for {area}",
                    description=f"Implement only the configuration or operational change approved by the responsible stakeholder. {outcome}",
                    priority="medium",
                    acceptance_criteria=[
                        "The approved configuration is applied in the intended environment.",
                        "The resulting behaviour is verified and documented.",
                    ],
                    dependencies=[1],
                ),
            ]
        else:
            ticket_drafts = [
                TicketDraft(
                    ticket_type="backend",
                    title=f"Implement service support for {area}",
                    description=f"Implement the server-side changes required for the request. Desired outcome: {outcome}",
                    priority="high" if category == "new_feature" else "medium",
                    acceptance_criteria=[
                        outcome,
                        "The API contract is documented and validated.",
                    ],
                ),
                TicketDraft(
                    ticket_type="frontend",
                    title=f"Deliver user workflow for {area}",
                    description=f"Expose the requested capability to {users} with appropriate loading, validation, and error states.",
                    priority="medium",
                    acceptance_criteria=[
                        "The user can complete the intended workflow.",
                        "Validation and error states are understandable.",
                    ],
                    dependencies=[1],
                ),
                TicketDraft(
                    ticket_type="testing",
                    title=f"Test and document {area}",
                    description="Add unit and end-to-end coverage for the changed behaviour and document known constraints.",
                    priority="medium",
                    acceptance_criteria=[
                        "Automated tests cover the main success path and important failure paths.",
                        "The documented acceptance criteria are traceable to test results.",
                    ],
                    dependencies=[1, 2],
                ),
            ]

        conflict_note = (
            "Retrieved knowledge contains possible source conflicts. Resolve these before approval."
            if any(item.get("possible_conflict") for item in knowledge_context)
            else None
        )
        risks = [
            "Implementation estimates and system dependencies require engineering validation.",
            "No real assignees are inferred; ticket ownership must be supplied by a project stakeholder.",
        ]
        if conflict_note:
            risks.append(conflict_note)
        if requirements.get("constraints"):
            risks.extend([f"Constraint: {value}" for value in requirements["constraints"]])

        return ProductPlanDraft(
            title=f"{category.replace('_', ' ').title()}: {area[:120]}",
            problem_statement=problem,
            goals=[
                outcome,
                impact,
                f"Make the intended workflow reliable for {users}.",
            ],
            non_goals=[
                "Unrelated product areas or workflows not described in the issue.",
                "Production deployment or automatic release without human approval.",
            ],
            user_stories=[
                f"As {users}, I want {outcome.lower()} so that {impact.lower()}",
            ],
            functional_requirements=[
                f"The system shall support the expected outcome: {outcome}",
                "The implementation shall preserve auditable evidence and a testable acceptance path.",
            ],
            acceptance_criteria=acceptance,
            risks=risks,
            tickets=ticket_drafts,
        )


class LLMProductPlanGenerator:
    """Structured-output PRD/ticket generation using the configured chat model."""

    def __init__(self, *, provider: str, model_name: str) -> None:
        model = init_chat_model(model_name, model_provider=provider, temperature=0)
        self.structured_model = model.with_structured_output(ProductPlanDraft)

    def generate(self, issue_state: dict, knowledge_context: list[dict]) -> ProductPlanDraft:
        prompt = f"""
You are a product manager and engineering planning agent.

Create a concise, actionable product requirements document and a small,
ordered set of engineering tickets from the supplied issue state.

Requirements:
- Keep confirmed facts separate from assumptions.
- Do not invent owners, dates, estimates, API details, or policy decisions.
- Preserve the meaning of the requester’s expected outcome.
- Write measurable acceptance criteria.
- Create 2-6 useful tickets, with dependencies represented as 1-based ticket positions.
- Ticket types must be backend, frontend, data, testing, operations, or research.
- Prioritise based on user impact and stated urgency, not guessed deadlines.
- Include risks where source material is missing, stale, or contradictory.
- Never resolve conflicting policy or product requirements yourself. Flag the
  conflict as a risk and require a named stakeholder decision.
- These are drafts; the PRD must not be marked approved by the generator.

Issue state:
{issue_state}

Retrieved organisational knowledge:
{knowledge_context}
"""
        result = self.structured_model.invoke(prompt)
        if isinstance(result, ProductPlanDraft):
            return result
        return ProductPlanDraft.model_validate(result)


def build_product_plan_generator() -> ProductPlanGenerator:
    provider = settings.llm_provider.strip().lower()
    if provider == "mock":
        return DemoProductPlanGenerator()
    if provider not in {"google_genai", "openai"}:
        raise ValueError(f"Unsupported APP_LLM_PROVIDER '{provider}'.")
    if not settings.llm_model.strip():
        raise ValueError("APP_LLM_MODEL must be set when using a real LLM provider.")
    return LLMProductPlanGenerator(
        provider=provider,
        model_name=settings.llm_model.strip(),
    )
