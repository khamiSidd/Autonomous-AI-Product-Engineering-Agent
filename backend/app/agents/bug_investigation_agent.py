import json
from typing import Literal, Protocol

from langchain.chat_models import init_chat_model
from pydantic import BaseModel, Field

from backend.app.core.config import settings
from backend.app.schemas.investigation import BugInvestigationReport
from backend.app.tools.collection_sandbox import CollectionSandboxTools


class FixProposal(BaseModel):
    """Structured proposed correction for the seeded collection sandbox."""

    file_path: Literal["sandbox/collection_app/summary.py"]
    proposed_file_content: str = Field(min_length=20, max_length=20000)
    root_cause: str = Field(min_length=10, max_length=2000)
    evidence: list[str] = Field(min_length=1)
    confidence: float = Field(ge=0.0, le=1.0)


class BugFixProposer(Protocol):
    def propose(
        self,
        *,
        source: str,
        api_observation: dict,
        database_observation: dict,
        log_observation: dict,
    ) -> FixProposal:
        ...


class DemoBugFixProposer:
    """Deterministic fix proposer for the intentionally seeded demo defect."""

    def propose(
        self,
        *,
        source: str,
        api_observation: dict,
        database_observation: dict,
        log_observation: dict,
    ) -> FixProposal:
        expected = source.replace(
            "WHERE status = 'pending'",
            "WHERE status = 'settled'",
            1,
        ).replace(
            '"counted_status": "pending"',
            '"counted_status": "settled"',
            1,
        )
        return FixProposal(
            file_path="sandbox/collection_app/summary.py",
            proposed_file_content=expected,
            root_cause=(
                "The collection summary SQL query aggregates pending payments. "
                "The metric is total collected, so it must aggregate settled payments."
            ),
            evidence=[
                "The summary endpoint reports 40.0 INR.",
                "The read-only payments query shows 350.0 INR in settled payments and 40.0 INR pending.",
                "The inspected source filters the total using status = 'pending'.",
            ],
            confidence=0.99,
        )


class LLMBugFixProposer:
    """Structured LLM patch proposal constrained to the demo's allowlisted file."""

    def __init__(self, *, provider: str, model_name: str) -> None:
        model = init_chat_model(model_name, model_provider=provider, temperature=0)
        self.structured_model = model.with_structured_output(FixProposal)

    def propose(
        self,
        *,
        source: str,
        api_observation: dict,
        database_observation: dict,
        log_observation: dict,
    ) -> FixProposal:
        prompt = f"""
You are a careful software debugging agent working ONLY in an isolated
collection-management demonstration sandbox.

Diagnose the mismatch using the supplied API result, read-only database
observation, application log, and source file.

Safety and patch constraints:
- Propose a complete replacement only for sandbox/collection_app/summary.py.
- Preserve the existing function and response contract.
- The intended metric is the sum of payments whose status is 'settled'.
- Correct both the SQL filter and counted_status response field.
- Make the smallest correction that is supported by evidence.
- Do not suggest changes to any other file or to production systems.
- Do not claim tests passed; a separate sandbox test runner will verify the proposal.
- Include concrete evidence and a root-cause explanation.

Source:
{source}

API observation:
{json.dumps(api_observation, ensure_ascii=False)}

Read-only database observation:
{json.dumps(database_observation, ensure_ascii=False)}

Application logs:
{json.dumps(log_observation, ensure_ascii=False)}
"""
        result = self.structured_model.invoke(prompt)
        if isinstance(result, FixProposal):
            return result
        return FixProposal.model_validate(result)


def build_bug_fix_proposer(settings) -> BugFixProposer:
    provider = settings.llm_provider.strip().lower()
    if provider == "mock":
        return DemoBugFixProposer()
    if provider not in {"google_genai", "openai"}:
        raise ValueError(f"Unsupported APP_LLM_PROVIDER '{provider}'.")
    if not settings.llm_model.strip():
        raise ValueError("APP_LLM_MODEL must be set when using a real LLM provider.")
    return LLMBugFixProposer(
        provider=provider,
        model_name=settings.llm_model.strip(),
    )


class BugInvestigationAgent:
    """Investigate the seeded bug and test a bounded patch in an isolated copy.

    For this known demonstration defect, an invalid or failing first proposal
    gets one deterministic recovery attempt. This is deliberately not a generic
    automatic code-repair or production-deployment mechanism.
    """

    def __init__(
        self,
        *,
        tools: CollectionSandboxTools | None = None,
        proposer: BugFixProposer | None = None,
    ) -> None:
        self.tools = tools or CollectionSandboxTools()
        self.proposer = proposer or build_bug_fix_proposer(settings)

    def investigate(self, issue_state: dict) -> dict:
        """Collect observations, propose a patch, test it, and recover once safely."""

        api_observation = self.tools.inspect_api()
        database_observation = self.tools.query_database(
            """
            SELECT status, SUM(amount) AS total_amount
            FROM payments
            GROUP BY status
            ORDER BY status
            """
        )
        log_observation = self.tools.inspect_logs()
        source_observation = self.tools.read_source("sandbox/collection_app/summary.py")

        body = api_observation.get("body", {})
        actual_total = body.get("total_collected")
        status_totals = {
            row["status"]: float(row["total_amount"] or 0.0)
            for row in database_observation.get("rows", [])
        }
        expected_total = status_totals.get("settled", 0.0)

        if api_observation.get("status_code") != 200:
            return BugInvestigationReport(
                status="investigation_needs_review",
                root_cause="The sandbox API did not return HTTP 200; a calculation diagnosis cannot be trusted.",
                evidence=[f"Sandbox API returned HTTP {api_observation.get('status_code')}."],
                api_observation=api_observation,
                database_observation=database_observation,
                log_observation=log_observation,
                source_path=source_observation["path"],
                limitations=["No patch was proposed because the sandbox API check failed."],
            ).model_dump()

        if actual_total == expected_total:
            return BugInvestigationReport(
                status="no_defect_observed",
                root_cause="The API total matches the settled-payment total in the sandbox database.",
                evidence=[
                    f"API total: {actual_total}.",
                    f"Settled-payment total: {expected_total}.",
                ],
                api_observation=api_observation,
                database_observation=database_observation,
                log_observation=log_observation,
                source_path=source_observation["path"],
                limitations=["This investigation covers only the seeded collection summary scenario."],
            ).model_dump()

        recovery_attempted = False
        recovery_notes: list[str] = []
        proposal = None
        workspace = None
        test_result = None

        try:
            proposal = self.proposer.propose(
                source=source_observation["content"],
                api_observation=api_observation,
                database_observation=database_observation,
                log_observation=log_observation,
            )
            workspace = self.tools.propose_patch(
                relative_path=proposal.file_path,
                new_content=proposal.proposed_file_content,
            )
            test_result = self.tools.run_workspace_tests(workspace["workspace_id"])
        except Exception as exc:
            recovery_attempted = True
            recovery_notes.append(
                f"First proposal was rejected or could not be staged: {type(exc).__name__}: {exc}"
            )

        if test_result is not None and not test_result.get("passed", False):
            recovery_attempted = True
            recovery_notes.append(
                "First patch did not pass the isolated acceptance tests; one safe recovery attempt was started."
            )

        if recovery_attempted:
            try:
                fallback = DemoBugFixProposer().propose(
                    source=source_observation["content"],
                    api_observation=api_observation,
                    database_observation=database_observation,
                    log_observation=log_observation,
                )
                workspace = self.tools.propose_patch(
                    relative_path=fallback.file_path,
                    new_content=fallback.proposed_file_content,
                )
                test_result = self.tools.run_workspace_tests(workspace["workspace_id"])
                proposal = fallback
                recovery_notes.append(
                    "The bounded deterministic recovery proposal was staged in a fresh workspace."
                )
            except Exception as exc:
                recovery_notes.append(
                    f"Recovery attempt failed: {type(exc).__name__}: {exc}"
                )
                return BugInvestigationReport(
                    status="recovery_failed",
                    root_cause="The first proposal could not be safely validated and the bounded recovery attempt also failed.",
                    evidence=recovery_notes,
                    api_observation=api_observation,
                    database_observation=database_observation,
                    log_observation=log_observation,
                    source_path=source_observation["path"],
                    recovery_attempted=True,
                    recovery_succeeded=False,
                    recovery_notes=recovery_notes,
                    requires_human_review=True,
                    limitations=[
                        "No source file in the repository or original sandbox was modified.",
                        "The recovery mechanism is limited to the known seeded collection defect.",
                    ],
                ).model_dump()

        passed = bool(test_result and test_result.get("passed"))
        recovery_succeeded = recovery_attempted and passed
        if recovery_attempted and not recovery_succeeded:
            recovery_notes.append(
                "The recovery workspace still failed its acceptance tests and remains pending human investigation."
            )

        limitations = [
            "The patch exists only in an isolated workspace.",
            "The original source and repository working tree remain unchanged.",
            "Passing sandbox tests do not constitute production approval.",
            f"Investigation was triggered for issue {issue_state.get('issue_id', 'unknown')}.",
        ]
        if recovery_attempted:
            limitations.append(
                "Recovery was a single deterministic fallback for the seeded defect, not an open-ended retry loop."
            )

        return BugInvestigationReport(
            status="fix_proposed_tests_passed" if passed else "fix_proposed_tests_failed",
            root_cause=proposal.root_cause,
            evidence=proposal.evidence,
            api_observation=api_observation,
            database_observation=database_observation,
            log_observation=log_observation,
            source_path=source_observation["path"],
            proposed_patch={
                **workspace,
                "confidence": proposal.confidence,
                "review_required": True,
            },
            test_result=test_result,
            recovery_attempted=recovery_attempted,
            recovery_succeeded=recovery_succeeded,
            recovery_notes=recovery_notes,
            requires_human_review=True,
            limitations=limitations,
        ).model_dump()
