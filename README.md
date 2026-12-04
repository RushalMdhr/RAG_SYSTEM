# Palm Mind AI Backend

Document-based conversational RAG API with interview booking. FastAPI
coordinates document extraction and indexing, semantic retrieval, Ollama
answer generation, Redis conversation memory, and PostgreSQL metadata.

## Architecture

```text
PDF/TXT upload -> text extraction -> fixed/recursive chunking -> embeddings
              -> Qdrant vectors + PostgreSQL document metadata

Chat -> Redis history -> Qdrant retrieval -> Ollama grounded answer
Booking request -> Ollama field extraction -> Redis pending details
                -> PostgreSQL booking after all fields validate
```

The API constructs the retrieval and generation steps directly; it does not
use a RetrievalQA chain. Chat history and incomplete booking details expire
after 24 hours. Answers with no retrieved chunks use a clear no-context reply.

## Technology

- Python 3.11+, FastAPI, Pydantic
- PostgreSQL with SQLAlchemy async sessions
- Qdrant vector database and Sentence Transformers embeddings
- Redis conversation and pending-booking state
- Ollama for answer generation and booking-field extraction
- PyMuPDF for PDF text extraction
- Docker Compose for PostgreSQL, Qdrant, Redis, and optional Ollama

## Project structure

```text
app/
  api/          HTTP endpoints
  core/         settings and database session
  models/       PostgreSQL models
  services/     ingestion, embeddings, retrieval, generation, memory, booking
tests/          unit tests (external services are mocked)
```

## Prerequisites and setup

- Python 3.11+
- Docker Desktop with Docker Compose
- Ollama available locally, with the model named by `OLLAMA_MODEL` already
  installed
- The configured Sentence Transformers embedding model available to the
  runtime

Create a virtual environment and install dependencies:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
} else {
    Write-Host ".env already exists; leaving it unchanged."
}
```

Edit `.env` for your local setup. Keep it private; it is ignored by Git.
`DATABASE_URL` must use the same database, user, and password as the
`POSTGRES_*` settings. The checked-in `.env.example` contains placeholders,
not credentials.

## Start services and API

For local development with Ollama already running on the host, start the
database, vector store, and Redis only. This avoids starting a separate,
empty Ollama container or downloading any models:

```powershell
docker compose up -d postgres qdrant redis
ollama list
python -m uvicorn app.main:app --reload
```

Set `OLLAMA_MODEL` in `.env` to the exact name shown by `ollama list` and leave
`OLLAMA_BASE_URL=http://localhost:11434` for the local host service. Do not
pull a model unless one is actually missing and you choose to install it.

The optional Compose Ollama service has its own persistent model volume. If
you choose to use it instead of host Ollama, set the API's model URL to
`http://localhost:11434` and make sure the required model is present in that
container before making requests. Compose does not pull models automatically.

API health and interactive documentation:

- `GET http://localhost:8000/health`
- Swagger UI: `http://localhost:8000/docs`

## API endpoints

### Upload a document

`POST /api/v1/ingestion/documents/upload` accepts PDF or TXT multipart files.
Chunking options are `fixed` or `recursive`; defaults are recursive chunks of
1000 characters with 200 characters overlap.

```powershell
curl.exe -X POST http://localhost:8000/api/v1/ingestion/documents/upload `
  -F "file=@.\sample.pdf" `
  -F "strategy=recursive" `
  -F "chunk_size=1000" `
  -F "overlap=200"
```

### Ask a document question

`POST /api/v1/conversations/chat` returns an answer and source filenames,
document IDs, chunk indices, and similarity scores. Reuse the returned
`session_id` to continue a conversation.

```json
{
  "query": "Summarize the main points.",
  "session_id": "optional-existing-session-id",
  "document_id": "optional-document-id",
  "limit": 5
}
```

Omit `session_id` to start a new conversation. Clear stored chat and pending
booking details with `DELETE /api/v1/conversations/chat/{session_id}`.

### Book an interview in chat

Start with a request such as `"Please schedule an interview"`. The chat route
asks for missing name, email, date, and time one at a time. It validates the
email and a future date/time, then confirms only after PostgreSQL commits the
booking.

The single-message endpoint `POST /api/v1/bookings/book` is also available:

```json
{
  "message": "Book Ada Lovelace, ada@example.com, for 2099-12-31 at 12:00."
}
```

No calendar availability integration is configured, so a confirmation does
not mean calendar availability was checked. Repeated sequential submissions
for the same email and interview time return the existing booking rather than
creating another; concurrent requests would require a database uniqueness
constraint to guarantee idempotency.

## Tests

Run the test suite:

```powershell
python -m pytest -q
```

Unit tests mock Ollama, Qdrant, Redis, and embedding inference; they do not
need Docker services or model downloads. The embedding model and external
services are still required when exercising the live API.

## Docker services

Compose defines PostgreSQL, Qdrant, Redis, and optional Ollama. Data is stored
in named volumes, which persist across service restarts. Stop services without
deleting data with:

```powershell
docker compose down
```

Do not use `docker compose down -v` unless you intentionally want to delete
database and service data.
