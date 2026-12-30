# Developing DocuMind AI

[English quick start](../README.md) · [Запуск на русском](../README.ru.md)

## Project layout

| Directory | Responsibility |
| --- | --- |
| `backend/config/` | Django settings and service entry points |
| `backend/core/` | Models, permissions, storage, migrations and management commands |
| `backend/core/views/` | HTTP handlers for accounts, documents, questions and service checks |
| `ai_service/` | FastAPI, retrieval and evidence-based answers |
| `worker/` | Celery jobs and parser subprocesses |
| `packages/` | Shared data contracts, parsing and provider adapters |
| `frontend/src/` | React app shell, pages, components, shared utilities and styles |
| `tests/` and `frontend/e2e/` | Python integration tests and browser workflows |
| `demo_data/` and `evals/` | Synthetic files and offline retrieval evaluations |
| `scripts/` and `docs/` | Disposable test environments and technical documentation |

Use `make clean` to remove local Python caches, coverage output, browser test output and frontend builds. Dependencies, environment settings, stored documents and evaluation reports remain in place. Graphify output stays local under `graphify-out/`.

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

### Local verification on December 23, 2026

A clean export of the tracked source installed dependencies from both lockfiles. Ruff, mypy, Django checks, migration consistency and the frontend production build passed. PostgreSQL and Redis were available locally for pytest. The multi-user workflow and worker recovery checks each created fresh databases in disposable Compose projects.

| Check | Result |
| --- | --- |
| Python tests | 126 passed with one Starlette test-client deprecation warning |
| Statement coverage | 92% across backend.core, ai_service, worker and packages (1,456 statements, 112 missed) |
| Chromium | 7 seeded scenarios and 1 isolated two-user scenario passed |
| Offline retrieval | 40 of 40 passed, 30 valid citations, 10 correct abstentions, zero workspace isolation failures |
| Local retrieval and response time | Median 3 ms and p95 6 ms on the synthetic corpus, excluding HTTP and ingestion |
| Worker recovery | Solo and prefork redelivery checks passed |
| Service probes | Django and FastAPI health and readiness returned HTTP 200, as did the Nginx health endpoint |

These results cover local demo mode. Paid provider calls, production load and deployment-specific TLS settings remain unverified. The [previous hosted CI run](https://github.com/gutsy4heart/DocuMindAI/actions/runs/51342666555) covered commit `2a2ebe9`.

See the [HTTP API and examples](API.md), [security and retention](../SECURITY.md), [delivery checklist](../COMMIT_PLAN.md), [service architecture](ARCHITECTURE.md) and [design decisions](adr/001-architecture.md). Version comparison, deadline reminders, billing and enterprise evaluations are outstanding.

The Compose migration service applies schema migrations and provisions the local application role. For a new installation run `make demo` before running host commands against the application. The host runtime defaults to `documind_runtime`. The pytest configuration uses `TEST_DATABASE_URL` with a local database creator default. Keep test credentials separate from `DATABASE_URL`.

Run `make test-workspace` from the project root after installing the frontend dependencies and Chromium. This launches an isolated Compose project on a temporary loopback port, runs `scripts/check_rls.py` with the backend login, then uses two browser sessions to check registration, login, workspace switching, feedback privacy, dashboard counts and role changes. The script removes its temporary containers and volumes on exit. Compose must support `!reset` and `!override`.

Run `make test-worker-recovery` with Docker Compose supporting `!reset`. The check creates a separate project with disposable volumes, kills a solo Celery worker before publication, advances the job age and invokes the recovery sweep. It also kills a child of a two-process prefork worker while publication is blocked, leaving the parent and Redis running. A redelivered task that finds the old session lock schedules a fresh check after five seconds. The periodic sweep remains available if the lock persists. Both scenarios verify that the second attempt publishes exactly one chunk before removing the test project.

Run `make eval-demo` for the 40-case offline retrieval check. See [evaluation methodology](AI_EVALUATION.md).
