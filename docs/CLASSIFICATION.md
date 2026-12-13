# Intelligent classification

## When classification runs

Classification is a conditional LangGraph node. It only runs after the requirement agent marks the request sufficiently complete. Until then, the issue remains in `collecting_requirements`.

## Categories

| Category | Meaning |
|---|---|
| `bug` | An existing capability is malfunctioning or behaving incorrectly. |
| `new_feature` | A capability is being requested that does not currently exist. |
| `enhancement` | An existing capability should be improved or extended. |
| `configuration_operational` | Settings, permissions, policies, schedules, or operational setup may explain the behaviour. |
| `duplicate` | An existing issue already represents the same underlying request. |

## Evidence and confidence

The classifier returns a rationale, evidence signals, a confidence score, and a `needs_human_review` flag. Confidence is a subjective model score, not a calibrated probability.

A time-based calling restriction, for example, is provisionally treated as a configuration/operational issue and requires human review. The system must verify the applicable policy rather than assume that the restriction is either correct or defective.

## Duplicate safety

The classifier can only return `duplicate` when an existing issue candidate is supplied and has the same normalised description in demo mode. The LLM prompt also requires a supplied candidate and its exact issue ID. Similarity search and historical retrieval are not implemented yet, so the current API does not discover duplicate candidates by itself.

## Provider modes

The same `APP_LLM_PROVIDER` setting selects the requirement analyzer and classifier:
- `mock`: deterministic rules for tests and local demos.
- `google_genai`: structured LLM output from Gemini.
- `openai`: structured LLM output from OpenAI.

## Current limitations

- Classification is not connected to a historical issue search yet.
- The deterministic demo classifier uses phrase rules and is intentionally limited.
- A human review flag is metadata only at this stage; approval UI and permissions come later.
- Classification is not a final resolution decision. Bug investigation and product workflows are later graph branches.
