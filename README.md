# DocuMind AI

DocuMind indexes private PDF, DOCX and TXT files for a shared workspace. Ask a question, inspect the cited passage and open the version that supplied it. Local demo mode retrieves passages and quotes them without calling an AI service outside your machine.

## Run the local demo

Start Docker Desktop with Compose v2 on macOS or Docker Engine with Compose on Linux. From the repository root run:

```sh
make demo
```

On systems without Make, run `docker compose up -d --build --wait` and then `docker compose exec -T backend python backend/manage.py seed_demo`. The migration container exits after applying the database schema. PostgreSQL, uploaded files and user accounts persist across restarts. Stop the stack with `docker compose stop`.

Open [the local workspace](http://localhost:8080) and choose **Explore demo workspace**. Use synthetic files only in this shared local login. Open **Documents** to see the handbook, returns policy and service agreement. Wait for **Ready**. In **Ask AI**, ask “What is the renewal notice deadline?” Check the cited agreement version and open the original. For a separate workspace, register a new account and create an organization.

Upload a PDF, DOCX or TXT file through Documents. To add a revision, open the document and select **Upload new version**. The last successfully indexed version remains searchable while the worker processes the new upload.

## Services and configuration

The React client accesses Django through Nginx. Django owns memberships, sessions, file versions and questions. Celery indexes files into PostgreSQL with pgvector. The internal FastAPI service retrieves evidence using signed workspace context. The local profile uses Redis and a Docker volume for files.

The default is `AI_MODE=demo`. To enable the OpenAI adapter intentionally, copy `.env.example` to `.env`, set `AI_MODE=real`, configure `OPENAI_API_KEY` locally and recreate services. Real mode sends document text to the configured provider for embeddings and selected evidence for generation. Retrieval requires the same embedding fingerprint as ingestion.

## Refresh embeddings after a provider or model change

Run this from a trusted operator shell with the UUID of the organization and the numeric ID of an active owner or editor. The command checks the specified account's membership. Shell access is privileged.

```sh
docker compose exec -T backend python backend/manage.py reindex \
  --organization "$ORG_UUID" --user-id "$USER_ID" --dry-run
```

The preview lists active ready versions whose embedding fingerprint differs from the configured provider. Add `--document "$DOCUMENT_UUID"` to limit the selection or `--force` to include matching fingerprints. Remove `--dry-run` to run synchronously. In real mode this sends passage text to the embedding provider and can incur charges.

Each version commits independently. The command checks the retained file checksum and passage boundaries, then updates vectors in place to preserve citation links. It stops on the first failure. Resolve the error and rerun to skip completed versions. A change in chunk boundaries requires a separate migration.

## Local verification

With PostgreSQL and Redis running, use the locked Python dependencies for the backend checks.

```sh
uv sync --frozen
uv run --frozen ruff check .
uv run --frozen mypy
uv run --frozen python backend/manage.py makemigrations --check --dry-run
uv run --frozen pytest --cov=backend.core --cov=ai_service --cov=worker --cov=packages
```

## Validation and release status

Run `make test` with uv and Python 3.12 available. Run `npm ci && npm run build` inside `frontend/` to type-check and build the UI. With the seeded demo running, run `npx playwright install chromium` once and then `npm run test:e2e` inside `frontend/` to check upload, indexing, versioned citations, saved collections, streaming and deletion.

The December 22, 2026 local checkpoint passed 89 Python tests, three Playwright scenarios and all 40 offline retrieval cases. Statement coverage was 91% across `backend.core`, `ai_service`, `worker` and `packages` (1,341 statements, 115 missed). Both worker recovery scenarios passed. The provider migration test used an offline provider.

See the [HTTP API and examples](docs/API.md), [security and retention](SECURITY.md), [delivery checklist](COMMIT_PLAN.md), [service architecture](docs/ARCHITECTURE.md) and [design decisions](docs/adr/001-architecture.md). Version comparison, deadline reminders, billing, enterprise evaluations and database row-level security are outstanding.

Run `make test-workspace` from the project root after installing the frontend dependencies and Chromium. This launches an isolated Compose project on a temporary loopback port and uses two browser sessions to check registration, login, workspace switching, feedback privacy, dashboard counts and role changes. The script removes its temporary containers and volumes on exit. Compose must support `!reset` and `!override`.

Run `make test-worker-recovery` with Docker Compose supporting `!reset`. The check creates a separate project with disposable volumes, kills a solo Celery worker before publication, advances the job age and invokes the recovery sweep. It also kills a child of a two-process prefork worker while publication is blocked, leaving the parent and Redis running. A redelivered task that finds the old session lock schedules a fresh check after five seconds. The periodic sweep remains available if the lock persists. Both scenarios verify that the second attempt publishes exactly one chunk before removing the test project.

![Demo answer with a source link to the second agreement revision](docs/screenshots/demo-answer.png)

Use the source selector in Ask AI to narrow a question to specific indexed documents. Run `make eval-demo` for the 40-case offline retrieval check. See [evaluation methodology](docs/AI_EVALUATION.md).
