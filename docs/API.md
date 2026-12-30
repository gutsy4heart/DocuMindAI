# HTTP API

Use the same origin as the web application. The public base is `http://localhost:8080/api/v1/` for local development. Use trailing slashes. Keep the session cookies and send JSON unless a route specifies multipart.

## Session example

Run in the local browser console on the application origin with a synthetic account. The next request after authentication uses the rotated token.

```js
const base = '/api/v1/'
let { csrfToken } = await fetch(base + 'auth/csrf/').then(r => r.json())
async function post(path, data) {
  const response = await fetch(base + path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken },
    body: JSON.stringify(data)
  })
  const result = await response.json()
  if (!response.ok) throw new Error(JSON.stringify(result))
  if (result.csrfToken) csrfToken = result.csrfToken
  return result
}
await post('auth/login/', { email: 'demo@documind.local', password: 'Demo-DocuMind-2026!' })
await post('ask/', { question: 'What is the renewal notice deadline?', top_k: 5 })
```

Use the same CSRF header for PATCH and DELETE requests. UUIDs identify organizations, documents, collections and answers. User IDs are integers.

## Public routes

| Method and path | Request | Success |
|---|---|---|
| GET auth/csrf/ | None | 200 csrfToken, demo_enabled |
| POST auth/register/ or auth/login/ | email, password, optional name | 201 or 200 user and csrfToken |
| POST auth/logout/ | Empty object | 200 ok |
| GET or PATCH auth/me/ | PATCH name | 200 session with user, organizations and active_organization on GET, updated user on PATCH |
| GET or POST organizations/ | POST name | 200 memberships or 201 new active workspace with id, name and role |
| POST, PATCH or DELETE organizations/{id}/ | POST switches workspace, PATCH sets name | 200 id or updated name, 204 on deletion |
| GET or POST organizations/{id}/members/ | POST existing account email and role | 200 member list or ok |
| DELETE organizations/{id}/members/{user_id}/ | None | 204 |
| GET or POST documents/ | GET optional q, POST multipart file and optional restricted flag | 200 list or 201 document, 200 for a duplicate |
| GET or DELETE documents/{id}/ | None | 200 document with versions or 204 |
| GET or PUT documents/{id}/access/ | Owners only, replace the complete grant list | 200 restricted and grants |
| POST documents/{id}/versions/ | Multipart file | 201 document or 200 duplicate |
| GET or POST documents/{id}/status/ | POST retries latest failed version | 200 document or queued status |
| GET documents/{id}/versions/{number}/download/ | None | 200 private bytes, 503 on storage failure |
| GET or POST collections/ | POST name and document_ids | 200 personal list or 201 collection |
| DELETE collections/{id}/ | None | 204 |
| POST search/ | Question input | 200 results and degraded |
| POST ask/ | Question input | 201 saved answer |
| GET questions/ | None | 200 up to 50 recent answered questions with the caller’s my_feedback value |
| POST answers/{id}/feedback/ | helpful boolean and optional reason | 200 ok |
| GET dashboard/ | None | 200 documents, ready, failed, questions, insufficient_evidence and recent_documents |
| GET settings/ | None | 200 mode, model, embedding_model, limits, documents_used and questions_today for the active workspace |

A document includes id, title, created_at, active_version and latest_version. A version contains id, number, filename, size in bytes, checksum, status, error, created_at, progress and embedding_fingerprint. Poll until READY or FAILED. The previous active revision remains available during indexing.

## Questions and errors

Question input contains question (3–2000 trimmed characters), optional document_ids (1–100 UUIDs) and optional top_k (1–10). Omitting document_ids searches the active workspace. Organization overrides are rejected.

A saved answer includes id, answer, mode, used_model, latency_ms, insufficient_evidence, degraded and citations. Each citation and search hit includes document_id, document_title, version, page_or_section, snippet, chunk_id and url. The history row id is the answer ID. A lack of evidence is a successful response with insufficient_evidence set and an empty citation list.

For streaming, send `X-Answer-Stream: 1` on ask/. HTTP 200 carries newline-delimited JSON. Read the status event, optional draft events and a terminal result or error. Only a terminal result confirms a saved answer.

DRF errors generally contain error (text, list or field map) and request_id. Check HTTP 400 for validation or quota errors, 403 for session, CSRF or role failures, 404 for unavailable objects, 429 for throttling and 503 for unavailable services. Proxy errors such as 413 may return HTML.

Health checks use GET /healthz and /readyz outside the API prefix. Internal FastAPI routes require a signed bearer context from Django. POST /internal/search/, /internal/ask/ and /internal/ask/stream/ accept the same question input. GET /internal/openapi.json provides the protected schema. Invalid service authorization returns 401 and request validation failures return 422.


## Workspace changes and feedback

The session endpoint returns the current membership list. If the selected workspace was deleted or access was revoked, GET `auth/me/` selects the oldest remaining workspace by creation time or clears the selection when no memberships remain. A request for workspace data with a revoked selection is denied until the session selects an accessible workspace.

Question history is filtered by access to all recorded sources. Answers other than abstentions require both a recorded source set and at least one citation. Feedback follows the same visibility rules. Each entry uses the answer ID for feedback. The `my_feedback` field is true for helpful, false for unhelpful and null for unrated. Posting again replaces the caller's vote and optional reason. The API omits reasons from history. Dashboard `failed` counts documents whose latest revision failed. A document can be both ready and in need of attention when an earlier revision is still searchable.

## Usage and request tracing

The settings endpoint requires current workspace membership. Document usage counts documents across all processing states, with revisions grouped under one document. The daily counter counts accepted Ask requests, including streamed requests and provider failures, from midnight UTC. Search shares the per-user request throttle but does not consume the daily question quota.

Each authenticated user shares 30 requests per minute across Ask and Search, and 30 per hour across new uploads, version uploads and indexing retries. Reading document status does not spend upload capacity. On HTTP 429 respect the Retry-After header. Cache-backed throttles can admit additional concurrent requests. The workspace limits use database transactions.

Use the X-Request-ID returned by Django to match the request to its authenticated FastAPI operation in the service logs. The Django duration for streaming responses measures response setup only. The internal entry records admission to the operation, not completion.

## Document access

The owner can send multipart field `restricted=true` on initial upload to make the document owner-only from creation. Omission preserves workspace sharing. Document responses include `restricted` and detail GET includes effective `can_write`.

GET and PUT `documents/{id}/access/` use the same JSON shape. For example, this replacement grants read access to member user 12 and edit access to editor 24.

```json
{"restricted":true,"grants":[{"user_id":12,"can_write":false},{"user_id":24,"can_write":true}]}
```

Use an empty grants list with restricted true for owners only or false for workspace sharing. PUT replaces all grants atomically. Duplicate IDs, nonmembers, explicit owner grants and viewer write permissions return 400. Only owners can read or change this list. Inaccessible document URLs return 404 after workspace role checks. Removing access hides any answer that used the source. Deleting a document permanently removes linked questions, answers and feedback.
