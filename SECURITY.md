# Security and retention

## Local demo boundary

Run the demo on a trusted development machine with synthetic documents only. The shared demo login is public, and users of that login can read and delete each other's uploads. The Compose profile binds the web gateway to localhost on port 8080, PostgreSQL to port 55432 and Redis to port 56379. Keep these development credentials and ports off public networks.

The seeded login only works when both debug mode and demo mode are enabled. The same check applies to internal AI requests and indexing jobs for that identity. The switch to the workspace authentication backend requires existing users to sign in again. Use separate storage and databases for development and deployment. Changing modes does not erase demo records or remove other users.

## Access and trust

- Django authenticates sessions and checks workspace membership. Owners manage members. Owners and editors can write documents. Viewers can read sources and ask questions. History is filtered by source access. Saved selections belong to an individual membership.
- The internal AI service checks a signed user and workspace context with a 60-second lifetime and rechecks active membership. The internal network and secrets must be protected. A captured context can be replayed during its lifetime.
- Retrieval filters the workspace, active ready revision and embedding fingerprint before ranking. Django checks selected documents and current passages again before saving an answer. A matching citation cannot establish that every generated claim is true. Treat draft text as unverified.
- File uploads are untrusted. The application checks format, size and signatures and stores bytes under random keys. The worker checks the checksum and indexing permission. The worker parses PDF and DOCX in a subprocess with a 30-second timeout. Linux also limits it to 20 CPU seconds and 512 MiB of address space. These limits do not isolate the filesystem or network. PDF page content streams are checked after decoding (10 MiB per page, 40 MiB cumulative). DOCX archive metadata is limited to 1,000 entries and 40 MiB expanded. Indexing rejects documents above 2,048 chunks before calling the embedding provider. Scanned pages require external OCR.
- In real mode the configured provider receives passages and questions. The Responses adapter requests `store=False`. Review provider retention and costs before enabling real mode. Keep keys in local environment configuration and out of logs and source control.

## Document access

| Workspace role | Shared document | Restricted document |
| --- | --- | --- |
| Owner | Read, edit and manage access | Read, edit and manage access |
| Editor | Read and edit | No access by default. Explicit read or edit grant required |
| Viewer | Read | Explicit read grant required. Write grants have no effect |

Edit includes version upload, retry and deletion. All versions follow the same rules. An uploader has no permanent override. Removing membership cascades to grants. A downgrade caps effective access, but a later promotion can reactivate an existing write grant. All users of the shared demo login are the same owner.

The application records actor, organization, action, timestamp and optional document UUID for access updates, uploads, downloads, deletion and AI calls. Records remain until workspace deletion. Access changes affect future checks. Previously downloaded bytes, external provider copies and text already displayed cannot be recalled. Workspace quota limits and duplicate rejection can still reveal that data exists.

## Deletion and retention

PostgreSQL retains versions, embeddings, questions, answers and feedback until deleted through the relevant cascade. Uploading a revision keeps older source files and historical citations. Removing membership revokes workspace access and deletes the member's saved collections.

Document deletion through the API removes versions, jobs, chunks and entire questions, answers and votes linked through citations or recorded generation context. History and feedback hide non-abstaining answers if their source list or citations are missing. A surviving citation alone cannot reconstruct older generation context. Unlinked user-entered text and earlier backups can still contain excerpts. Organization deletion also removes its questions, answers, feedback and memberships. User accounts remain. There is no automatic expiry policy or backup purge mechanism.

Django records pending file deletions in the database transaction and attempts removal after commit. If storage fails, the file can remain on disk. Celery Beat schedules cleanup every minute in batches of up to 100. Failed keys become eligible again after one minute. Monitor pending rows if a volume is unavailable. Stopping Compose preserves persistent volumes.

## Before deployment

Provide distinct strong application and internal signing secrets, disable debug mode, restrict allowed hosts and trusted origins, and terminate HTTPS at a trusted proxy. Replace the development database credentials and restrict database and broker access. Review tenant isolation, retention, backup restoration, document scanning and operational alerts before handling sensitive files. PostgreSQL policies provide workspace isolation. The application enforces individual document grants.

With `DOCUMIND_DEBUG=false`, set distinct random `SECRET_KEY` and `INTERNAL_SECRET` values (at least 50 and 32 characters respectively). Set `ALLOWED_HOSTS` to a comma-separated list of explicit hostnames. Leave `CSRF_TRUSTED_ORIGINS` empty for same-origin traffic or provide explicit HTTPS origins. Only a trusted gateway should set X-Forwarded-Proto. The local HTTP Compose proxy and development database credentials are unsuitable for deployment. Review HSTS subdomains and preload separately for the deployment domain.

Report suspected exposure privately to the maintainer. Include a request ID and a reproduction using synthetic data. Omit passwords, cookies, service tokens and actual document contents.

### Database deployment check

Run `uv run --frozen python backend/manage.py check_runtime_role` with each service's actual database credentials after migrations. Treat a failure as a deployment blocker. The check rejects elevated privileges, membership in a core table owner role and missing or inactive row security on workspace models. It cannot verify policy semantics. Run `make test-workspace` for direct SQL and browser checks. Never reuse the local demo credentials for a hosted instance.

Run `sh scripts/scan.sh` with Docker to reproduce the CI scan for high and critical findings in locked application dependencies and secrets in the working tree. It needs network access to download the scanner image and vulnerability database. The scan does not cover Git history, local learning material or generated graphs.

### Database trust boundary and upgrades

The runtime login can set transaction-local workspace identifiers. RLS protects against an omitted workspace predicate in a trusted service. A compromised application or someone holding its database credentials could select another workspace. Keep credentials private and restrict SQL access. Document ACLs, owner actions and identity verification remain application responsibilities. The local demo shares an owner identity.

For local upgrades use `make demo`. The migration service creates the local role if absent and grants access after applying migrations. In a hosted installation supply distinct migration and runtime credentials, provision grants independently and run the deployment check before enabling traffic. Only the schema owner should execute migrations. Stop traffic and workers before rolling back policies. Reversing 0009 and 0008 disables directory and content isolation. Restore compatible code and policies before reopening traffic.

To review legacy records, run the following command with a workspace UUID and authorized database access.

```sh
docker compose exec -T backend python backend/manage.py audit_answer_sources --organization "$WORKSPACE_ID"
```

The output counts missing source lists, missing citations and the union of both groups. It excludes abstentions. The command does not print questions or answer text and makes no changes. Review retention requirements before deleting records. Existing backup copies have no automatic expiry or deletion replay.
