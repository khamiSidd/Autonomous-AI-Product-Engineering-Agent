# Autonomous AI Product & Engineering Agent

An AI-native platform that turns natural-language business and operations requests into investigated, classified, tracked, and verifiable outcomes.

## Current milestone

**Milestone 2 — Requirement gathering and classification**

The backend currently supports:
- Creating an issue from a natural-language description.
- Maintaining a conversation thread for each issue.
- Extracting facts into a structured requirement profile.
- Asking a follow-up question when important context is missing.
- Classifying sufficiently clarified issues as a bug, new feature, enhancement, configuration/operational issue, or duplicate.
- Recording classification rationale, evidence, confidence, and whether human review is needed.
- Running with a deterministic demo analyzer or a configured LLM provider.

See [requirement-gathering documentation](docs/REQUIREMENT_GATHERING.md), [classification documentation](docs/CLASSIFICATION.md), and the [implementation plan](docs/IMPLEMENTATION_PLAN.md).

## Technology

- Python 3.11+
- FastAPI
- LangGraph
- LangChain structured model output
- Pydantic
- Pytest

## Local setup

Python 3.12 is recommended.

```bash
git clone https://github.com/khamiSidd/Autonomous-AI-Product-Engineering-Agent.git
cd Autonomous-AI-Product-Engineering-Agent
git checkout setup

python3.12 -m venv .venv
source .venv/bin/activate       # macOS / Linux
python -m pip install --upgrade pip
pip install -r requirements.txt

cp .env.example .env
uvicorn backend.app.main:app --reload
```

The API documentation is available at `http://127.0.0.1:8000/docs`.

## Model configuration

The default `APP_LLM_PROVIDER=mock` mode works without a model key and is used by automated tests. It provides a limited deterministic follow-up sequence and phrase-based classifier.

To use Gemini, install `requirements-gemini.txt`, set `APP_LLM_PROVIDER=google_genai`, set `APP_LLM_MODEL` to a model ID available to your account, and set `GOOGLE_API_KEY` in your local `.env`.

To use OpenAI, install `requirements-openai.txt`, set `APP_LLM_PROVIDER=openai`, set `APP_LLM_MODEL` to a model ID available to your account, and set `OPENAI_API_KEY` in your local `.env`.

Never commit real API keys or secrets.

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Health check |
| POST | `/api/v1/issues` | Create an issue and start requirement gathering |
| GET | `/api/v1/issues/{issue_id}` | Read the current issue and conversation |
| POST | `/api/v1/issues/{issue_id}/messages` | Add context and continue the conversation |

## Tests

```bash
python -m pytest -v
```

## Current limitations

- Conversation checkpoints are in memory and are lost when the backend process restarts.
- The demo analyzer and classifier are deterministic and limited; use a real LLM provider for contextual extraction and classification.
- Duplicate classification requires an existing issue candidate. Historical issue retrieval is not implemented yet.
- Authentication, role-based access control, and database persistence are not implemented yet.
- Human-review flags are recorded but approval UI and permissions come later.
- Confidence scores are not calibrated probabilities.

## Engineering principles

1. Each issue has an explicit workflow state and conversation history.
2. Agents share structured state rather than maintaining disconnected chat histories.
3. External actions are performed through bounded tools with explicit permissions.
4. Code changes are tested in a sandbox; production changes require human approval.
5. Decisions, evidence, and state transitions are auditable.
6. AI outputs remain proposals until validated.
