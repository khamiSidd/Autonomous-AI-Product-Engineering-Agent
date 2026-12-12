# Persistence and organisational knowledge

## Database-backed issue lifecycle

SQLAlchemy persists the issue snapshot and also stores the conversation and audit trail as ordered rows:

- `issues`: current state snapshot, status, description, created/updated timestamps.
- `issue_messages`: ordered user and assistant messages.
- `issue_events`: ordered workflow and decision events.
- `knowledge_documents`: source-aware product documentation, business rules, PRDs, and historical issue records.

The LangGraph graph is now stateless between invocations. Each API call loads the latest complete issue snapshot from the database, applies the new message, invokes the graph, and persists the resulting snapshot. This makes the conversation independent of a process-local checkpointer.

The prototype creates tables with SQLAlchemy `metadata.create_all`. Use Alembic migrations before evolving this into a production service.

## Local database

The application can use SQLite for a quick local smoke test:

```env
APP_DATABASE_URL=sqlite:///./data/agent.db
```

PostgreSQL is recommended for realistic development:

```bash
docker compose up -d db
```

Set the following in `.env`:

```env
APP_DATABASE_URL=postgresql+psycopg://agent:agent@localhost:5432/agentdb
```

The Docker Compose credentials are development-only. Change them before any shared or deployed environment.

## Knowledge ingestion

`POST /api/v1/knowledge/documents` stores a document with:
- source type (product document, historical issue, PRD, or business rule),
- source ID,
- source update date,
- version,
- optional superseded record,
- source metadata.

When a record supersedes another, the older record is marked inactive and excluded from retrieval. A missing source update date remains unknown; it is not assumed to be current.

New issues are automatically added to the historical-issue knowledge collection and updated as the issue evolves.

## Retrieval and RAG

`GET /api/v1/knowledge/search?q=...` searches active knowledge records using embeddings and cosine similarity. Retrieved records include source metadata, source update date, ingestion date, version, similarity score, and stale/conflict indicators.

The top relevant records are supplied to the requirement and classification LLM prompts. Historical issue records are separately supplied as duplicate candidates.

Embedding modes:
- `mock`: deterministic hashed-token vectors for offline tests and demonstrations. These are a lexical baseline, not semantic embeddings.
- `google_genai`: Google Generative AI embeddings using `langchain-google-genai`.
- `openai`: OpenAI embeddings using `langchain-openai`.

Set `APP_EMBEDDING_PROVIDER` and optionally `APP_EMBEDDING_MODEL`. If the provider is omitted, it follows `APP_LLM_PROVIDER`.

Example Gemini configuration:

```env
APP_LLM_PROVIDER=google_genai
APP_LLM_MODEL=your-supported-chat-model
APP_EMBEDDING_PROVIDER=google_genai
APP_EMBEDDING_MODEL=gemini-embedding-2-preview
GOOGLE_API_KEY=your-key
```

## Freshness and conflicts

- `is_stale` is calculated from `source_updated_at` and `APP_KNOWLEDGE_STALE_DAYS`.
- If the source update date is unknown, `is_stale` is null.
- Records with a shared `metadata.entity_key` or identical title among the retrieved active results are flagged as a possible conflict.
- Superseded records are excluded from active retrieval.
- Retrieved context is advisory. The LLM prompts instruct agents not to silently override current user statements or unresolved conflicts.

## Scaling limitation

This assignment prototype loads active embeddings and ranks them in Python. It is appropriate for a small demonstration corpus, not a large knowledge base. Move similarity ranking into PostgreSQL with pgvector or a dedicated vector database before scaling.

## Security limitation

The knowledge-ingestion endpoint is currently unauthenticated. It is intended for a local assignment prototype only. Add authentication, role-based permissions, document validation, and audit controls before exposing it to users.
