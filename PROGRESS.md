# Progress

## 2026-11-11 — discovery

Empty directory; no inherited AGENTS.md or existing Git history. Docker Desktop and Compose work.
Python 3.12 is installed through uv; Node 24 is installed. Git identity configured locally with owner-supplied email.
No tests run yet. No external resources created and no paid API calls made.

Implementation and check results will be recorded at each checkpoint. Commit count comes from Git, not plan checkboxes.

## Auth, documents and ingestion checkpoint

PostgreSQL migrations applied. 30 regression tests passed in 5.60 seconds.
File validation, private storage, checksums, version publication and tenant roles implemented.
Ruff passes; fixed a missing provider type annotation before the checkpoint. Docker full application not built yet.

## RAG checkpoint

44 PostgreSQL/API/security tests passed in 5.20 seconds. Internal signed contexts reject missing, forged, expired and revoked memberships. Real Responses adapter is mocked in tests; no paid calls. Strict shared-package type checks pass.

## 2026-12-20 — local demo checkpoint

Built and started the Compose stack with Docker Desktop. The migration job exited successfully.
Seeded three synthetic documents including two agreement revisions. The full Python suite passed
(47 tests, one dependency deprecation warning). The frontend production build, Ruff, shared-package
mypy and migration drift check passed. Chromium signed into the demo, asked for the renewal
deadline and verified the downloaded version 2 source contained 28 September 2027
(1 Playwright test passed). The CI workflow has not run on GitHub.

## Document-scoped questions

Ask AI now accepts an explicit set of documents. Both search paths filter candidate chunks by
workspace and selected documents before ranking. The persistence step checks the selection again.
48 Python tests passed and the Compose browser scenario passed with a selected agreement.

## Core retrieval baseline

40/40 labeled synthetic demo cases passed against two workspaces with zero foreign citations.
The Python suite now has 49 passing tests. Statement coverage across packages, backend.core,
ai_service and worker was 90% (1040 statements, 106 missed). Added a screenshot from the
running Chromium demo and a repeatable report command. Enterprise A/B remains pending.

## Background ingestion authorization

Ingestion jobs now record the requesting user. The worker checks write membership before parsing
and locks and checks membership again before publishing chunks. A current editor can retry a
failed job with a new authorization. Regression tests cover role downgrade during embedding and
legacy jobs without a recorded requester. 51 Python tests passed.

## Library polling

Separated library reads from the upload throttle. A regression test polls the library 31 times
and then uploads a document. 52 Python tests passed. Combined statement coverage across packages,
backend.core, ai_service and worker was 91% (1065 statements, 96 missed). Ruff and shared-package
mypy passed. The seeded Compose browser test also passed after the ingestion migration.

## Compose backend recreation

Reproduced a 502 from the gateway after recreating the backend while leaving Nginx running.
Configured Nginx to resolve the backend service through Docker DNS as its address changes.
After rebuilding the gateway, nginx -t passed. Recreated the backend with the gateway running
and repeated the Chromium scenario successfully (1 passed in 2.2 seconds).

## Ingestion recovery and concurrent uploads

The worker records the attempt and PROCESSING state in one transaction. Database connection
errors leave the last committed state intact for recovery. The scheduler checks advisory locks
in one query and skips active workers without resetting their jobs' timestamps.

PostgreSQL tests cover simultaneous duplicate uploads, an injected database error during
publication, concurrent recovery sweeps and duplicate deliveries, and a batch containing both
a locked and an abandoned job. These tests use separate database connections and mock broker
dispatch. They do not terminate a running Celery process.

Verification passed with 61 Python tests, Ruff, shared-package mypy and two Playwright demo
scenarios covering versioned citations, named collections and streamed answers.

## Reindexing and worker termination

Implemented item 066. The management command refreshes embeddings on active ready versions
without replacing cited chunks. Tests cover scope, permissions, source changes, provider
failure, version races, rollback, preview and repeat runs. The demo preview with force selected
three active versions. Python verification passed with 69 tests. Ruff and package mypy passed.

The isolated Compose recovery check passed with real PostgreSQL, Redis and a solo Celery
worker killed by SIGKILL at 40% progress. The check backdates the job and calls the sweep
directly. The replacement worker published one chunk on attempt two. This verifies recovery
after process loss independently of the Beat timer and Redis visibility timeout.

## Redis redelivery and embedding migration

The isolated Compose check killed a prefork child while PostgreSQL blocked publication.
Redis redelivered before the original database session released its lock. The worker now
schedules a fresh check after five seconds in that case. The check observed the scheduled
task before releasing the row lock, then verified one published chunk on attempt two.
The solo worker recovery scenario also passed.

A second offline embedding provider exercised migration across two documents and an older
cited revision. Hybrid retrieval now retains cosine distance when a keyword match points
to the same chunk. The regression test failed before this fix and passed afterward.
No external provider was called. Verification passed with 72 Python tests, 40 of 40 demo
evaluation cases, two browser scenarios, Ruff and shared-package mypy.
