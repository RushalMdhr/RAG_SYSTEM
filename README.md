# Palm Mind AI Backend

A Python 3.11+ FastAPI foundation for the Palm Mind AI backend. It includes
configuration, an asynchronous PostgreSQL session setup, API router mounting,
and Docker Compose services for PostgreSQL, Qdrant, Redis, and Ollama. The
ingestion and conversation routers are intentionally empty; no RAG pipeline or
business logic is implemented yet.

## Local development

1. Create and activate a virtual environment:

   ```powershell
   py -3.11 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. Install dependencies and create local configuration:

   ```powershell
   python -m pip install -r requirements.txt
   Copy-Item .env.example .env
   ```

   `.env.example` uses a local-only sample password. Replace it for any
   non-local use, and keep `DATABASE_URL` credentials in sync with the
   PostgreSQL variables. Percent-encode reserved characters in URL credentials.

3. Start the four infrastructure services:

   ```powershell
   docker compose up -d
   ```

4. Start the API:

   ```powershell
   python -m uvicorn app.main:app --reload
   ```

   Check `http://localhost:8000/health` or open interactive docs at
   `http://localhost:8000/docs`.

Run the focused tests with `python -m pytest`.

## Docker services and networking

Compose starts exactly four infrastructure services. They share the
`palm-mind` bridge network and can address each other by service name:
`postgres:5432`, `qdrant:6333` (HTTP) / `qdrant:6334` (gRPC),
`redis:6379`, and `ollama:11434`. Ports are also published to the host for
local development. Named volumes retain each service's data across restarts.

The API is not a Compose service, so when running it on the host use the
`localhost` URLs in `.env`. If you later run the API in a container on the
same network, use the service-name hosts instead (for example,
`postgres` in `DATABASE_URL`, `http://qdrant:6333`, `redis://redis:6379/0`,
and `http://ollama:11434`).

Ollama starts without downloading a model. Pull one explicitly when needed,
for example `docker compose exec ollama ollama pull <model-name>`.

## Foundation notes

- `/health` is a liveness check only; it does not claim that dependent
  infrastructure is available.
- Swagger UI and ReDoc are available at `/docs` and `/redoc`.
- `DATABASE_URL` is required. Other service URLs can be overridden with
  environment variables as listed in `.env.example`.
- The Dockerfile builds the API image separately; Compose intentionally
  contains only the four requested infrastructure services.
