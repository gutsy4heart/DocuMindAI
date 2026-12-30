# Local architecture

```mermaid
flowchart LR
  Browser --> Nginx
  Nginx --> Django
  Django --> PostgreSQL
  Django --> Volume
  Django --> Redis
  Django --> FastAPI
  Redis --> Celery
  Celery --> Volume
  Celery --> PostgreSQL
  FastAPI --> PostgreSQL
```

## Upload and publication

```mermaid
sequenceDiagram
    participant B as Browser
    participant D as Django
    participant P as PostgreSQL
    participant W as Worker
    B->>D: File and CSRF token
    D->>P: Verify membership, lock organization
    D->>D: Validate and store bytes under a random key
    D->>P: Commit version and queued ingestion job
    D-->>W: Publish version ID via Redis
    W->>P: Claim advisory lock and verify requester
    W->>W: Parse, chunk and embed
    W->>P: Lock document and verify requester again
    W->>P: Commit chunks, READY status and active revision
```

A broker outage after commit leaves a durable queued job. Celery Beat scans stale rows for redispatch. The advisory lock prevents concurrent ingestion of the same version. The previous active version remains searchable if parsing fails. Jobs created before the requester migration need an authorized retry if they still require processing. Existing indexed documents keep their active revision.

## Asking a question

Django authenticates the session, loads the active membership and signs a short-lived service context. FastAPI verifies its age and signature and checks membership in the database. Keyword and vector queries share the same workspace, live document permissions, document selection, active version and embedding fingerprint filters. The demo responder quotes evidence. In real mode the OpenAI adapter receives the selected evidence. Django checks membership and returned chunk references before persisting the answer. Source downloads perform a fresh document access check.

## Boundaries of this profile

The browser connects through loopback Nginx. Database and Redis ports are bound to loopback for host-side tests. The FastAPI port is internal to Compose. External storage adapters and a general integration outbox are pending. The demo credentials and local database role are intended for a single-user development machine.

## Workspace row security

The migration service owns the schema. Django, FastAPI, Celery and the scheduler use the unprivileged Compose login. Migrations 0008 and 0009 enable PostgreSQL row policies for workspace data, including the collection and answer join tables. Child rows are scoped through their parents. The policies cover reads and writes. The application additionally checks current membership and grants.

- `tenant_atomic` sets the workspace UUID with transaction-local scope. A nested savepoint restores its parent scope and cannot switch workspaces. Empty scope returns no workspace rows.
- Before selecting a workspace, login and the organization list set a directory user ID. Only that user's membership rows and corresponding organizations are readable. Workspace creation reserves a UUID before inserting the organization and first owner.
- Django uses the session workspace for document requests. Organization management uses the URL workspace and verifies membership before taking action. AI requests and streams open short transactions for retrieval, draft checks and final persistence. A provider call or stream yield does not hold the workspace transaction open.
- A Celery message carries only a version UUID. The owner function `documind_version_org` resolves its workspace. Recovery uses `documind_stale_orgs` and claims stale jobs per workspace with the existing 100-job limit. Both functions have a fixed search path and public execution is revoked. The worker checks current write permission before processing and again before publication.

User accounts, Django sessions and global operational tables are outside workspace RLS. These include pending file deletions that must survive the removal of a workspace. See [the security boundary](../SECURITY.md).
