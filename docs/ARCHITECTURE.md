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

The browser connects through loopback Nginx. Database and Redis ports are bound to loopback for host-side tests. The FastAPI port is internal to Compose. Database row-level security, external storage adapters and a general integration outbox are pending. The demo credentials and local database role are intended for a single-user development machine.
