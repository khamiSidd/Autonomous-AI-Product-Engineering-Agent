# Requirement gathering

## What this stage does

A new issue starts a conversation. The requirement agent reads the initial description and the conversation so far, updates a structured requirement profile, and either asks one follow-up question or marks the request ready for downstream classification.

It does not classify the request or decide on a technical solution.

## API

### Create an issue

`POST /api/v1/issues`

Request:

```json
{
  "description": "The collection dashboard shows incorrect numbers."
}
```

The response includes an issue ID, the current conversation, the structured requirement profile, missing information, and the next question.

### Add context

`POST /api/v1/issues/{issue_id}/messages`

Request:

```json
{
  "message": "It is the daily collections dashboard."
}
```

The same LangGraph thread resumes. The agent extracts facts from the conversation and asks its next contextual question.

### Read the current issue

`GET /api/v1/issues/{issue_id}`

Returns the latest checkpointed issue state.

## Model modes

### Demo mode

The default `APP_LLM_PROVIDER=mock` mode uses a deterministic analyzer. It is useful for local development and automated tests without an API key. Its follow-up sequence is intentionally limited and is not the final dynamic reasoning behaviour.

### Google Gemini

1. Install `pip install -r requirements-gemini.txt`.
2. Set `APP_LLM_PROVIDER=google_genai`.
3. Set `APP_LLM_MODEL` to a model ID supported by your Google account.
4. Set `GOOGLE_API_KEY` in your local `.env`.

### OpenAI

1. Install `pip install -r requirements-openai.txt`.
2. Set `APP_LLM_PROVIDER=openai`.
3. Set `APP_LLM_MODEL` to a model ID available to your account.
4. Set `OPENAI_API_KEY` in your local `.env`.

The two real providers use LangChain's common chat-model factory and structured-output interface. The rest of the application does not depend on a provider-specific model class.

## Current limitations

- LangGraph uses an in-memory checkpointer. Conversations survive multiple requests while the backend process is running, but are lost when the process restarts.
- The default demo analyzer uses a limited rule-based sequence. Enable a real provider for contextual extraction and question selection.
- Authentication and issue ownership checks are not implemented yet. Do not expose this prototype as a public production service.
- The confidence score is model/demo self-assessment, not a calibrated probability.
