# ADR 001 — A small service boundary and reproducible development

Accepted 2026-11-11. Use Python 3.12 and Django 5.2 LTS, supported together per the
[Django release notes](https://docs.djangoproject.com/en/5.2/releases/5.2/).
Resolve exact versions into uv.lock, with separate npm lockfile. Django owns identity,
tenant policy and persistence. FastAPI handles synchronous bounded retrieval/generation in
threadpool endpoints; Celery handles expensive parsing and embedding outside HTTP requests.
PostgreSQL 17 + pgvector perform exact vector distance queries before any index optimization.

Private local volume storage implements a small replaceable object-store interface. This is
explicitly permitted by the brief and avoids another service on a MacBook Air. Production
requires a durable shared store and backups. SQLite is not an integration-test substitute.

All vectors have 1536 dimensions. Demo hashing and OpenAI embeddings share the physical size
but NEVER share search candidates: provider/model/version fingerprints must match. Changing
provider requires reindexing; an explicit management command rebuilds from retained objects.

The internal service accepts a short-lived Django-signed user/organization token, verifies
membership again, and has no published host port. It cannot choose a tenant from user input.
Session state stores the active organization; every request rechecks membership.

Sources: [pgvector Python](https://github.com/pgvector/pgvector-python),
[Celery tasks](https://docs.celeryq.dev/en/stable/userguide/tasks.html),
[DRF permissions](https://www.django-rest-framework.org/api-guide/permissions/),
[FastAPI Docker](https://fastapi.tiangolo.com/deployment/docker/),
[OpenAI Responses](https://developers.openai.com/api/docs/guides/text).
