# Local verification on 2026-12-30

The starting branch was `master` at `2ff4667d2bc44086177fc55f55132c9e442319242799e1765a76326fee8734cb` with a clean working tree. The second column of results covers the local changes based on that commit. No release tag was created.

The host ran macOS 15.6, Python 3.12.16, Node 24.15.0 and Docker Compose 5.7.0. Both runs used demo mode with synthetic files, PostgreSQL 17 with pgvector and Redis. Docker Desktop was started before running the stack.

| Check | Starting commit | Local changes |
| --- | --- | --- |
| `docker compose config -q`, `make demo` | Seeded | Seeded, existing volume migrated through core 0007 |
| `make test` or equivalent pytest command below | 131 passed | 140 passed, 92% statement coverage |
| `make eval-demo` | 40/40 | 40/40 |
| `npm ci`, `npm run build`, `npm run test:e2e` in frontend | 7 passed | 8 passed |
| `make test-workspace` | 1 passed | 1 passed |
| `make test-worker-recovery` | Passed | Passed |

The first Chromium attempts started before the gateway and seed were ready. The table uses complete runs after seeding. The suite checks upload, indexing, the renewal date and a link to revision 2. The new browser scenario changes a restricted document to workspace sharing. Disposable stacks exercise fresh migrations and worker recovery. The evaluation produced 30 valid citations, 10 expected abstentions and zero measured isolation failures in the synthetic corpus. No paid model or production traffic was tested.

## Reproduce the checks

Run `make demo` first. Use a disposable development database. Run `npx playwright install chromium` in frontend when Chromium is missing. The updated Python checks ran as follows.

```sh
uv run --frozen ruff check .
uv run --frozen mypy
uv run --frozen python backend/manage.py check
uv run --frozen python backend/manage.py makemigrations --check --dry-run
uv run --frozen pytest --cov=backend.core --cov=packages --cov=ai_service --cov=worker
```

The test client emits a Starlette deprecation warning about httpx. The initial Trivy scan reported five high and one critical finding across Django, Django REST Framework and pypdf. After updating these packages, `sh scripts/scan.sh` reported zero high or critical findings for uv.lock and frontend/package-lock.json and no matching secrets. This is a local result. Hosted CI has not run for this working tree.

The deployment preflight `uv run --frozen python backend/manage.py check_runtime_role` rejected the local account. The backend connection has both PostgreSQL superuser and BYPASSRLS privileges. Separate runtime roles and database row policies remain open.

## Clean checkout

A separate `git clone --local` of the starting commit passed `make demo`, `npm ci` and all seven original Chromium scenarios. A Compose override isolated the project, image names and volumes, removed published database and Redis ports and allocated a random loopback gateway port. A temporary copy of the Playwright suite used that gateway URL. The disposable stack and volumes were removed after the run.

## Workspace isolation verification on 2026-12-30

Local working tree based on `1c569d269957c7f9b4f128d10f0e09bc7bda0d3fe83c2d2426e6b76ba60d2eac`, using the same host and synthetic demo setup. This run supersedes the privilege check above. Migrations 0008 and 0009 applied to the existing volume and to fresh disposable databases.

| Command | Local result |
| --- | --- |
| Coverage command above | 147 tests passed, 92% statement coverage, one Starlette deprecation warning |
| `make demo` | Existing data migrated and demo seeded |
| `docker compose exec -T SERVICE python backend/manage.py check_runtime_role` | Passed for backend, ai, worker and scheduler |
| `make test-workspace` | Runtime SQL checks across 15 tables and one two-user Chromium scenario passed |
| `make test-worker-recovery` | Solo and prefork workers recovered under the runtime login |
| `npm run test:e2e` in frontend | Eight scenarios passed |
| `make eval-demo` | 40/40 cases passed, 30 valid citations, 10 correct abstentions and zero measured isolation failures |

The pytest account can create and own a temporary database. The separate SQL checks used the restricted backend login. They tested absent scope, directory visibility, foreign writes, mismatched parents, workspace deletion and connection reuse after commit and rollback. The demo evidence audit counted 53 non-abstaining answers without recorded context, including 11 without surviving citations. The application hides these records and the audit did not delete them.
