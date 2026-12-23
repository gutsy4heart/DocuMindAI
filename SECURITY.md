# Security and retention

## Local demo boundary

Run the demo on a trusted development machine with synthetic documents only. The shared demo login is public, and users of that login can read and delete each other's uploads. The Compose profile binds the web gateway to localhost on port 8080, PostgreSQL to port 55432 and Redis to port 56379. Keep these development credentials and ports off public networks.

The seeded login only works when both debug mode and demo mode are enabled. The same check applies to internal AI requests and indexing jobs for that identity. The switch to the workspace authentication backend requires existing users to sign in again. Use separate storage and databases for development and deployment. Changing modes does not erase demo records or remove other users.

## Access and trust

- Django authenticates sessions and checks workspace membership. Owners manage members. Owners and editors can write documents. Viewers can read sources and ask questions. A workspace shares its question history, while saved document selections belong to an individual membership.
- The internal AI service checks a signed user and workspace context with a 60-second lifetime and rechecks active membership. The internal network and secrets must be protected. A captured context can be replayed during its lifetime.
- Retrieval filters the workspace, active ready revision and embedding fingerprint before ranking. Django checks selected documents and current passages again before saving an answer. A matching citation cannot establish that every generated claim is true. Treat draft text as unverified.
- File uploads are untrusted. The application checks format, size and signatures and stores bytes under random keys. The worker checks the checksum and indexing permission. The worker parses PDF and DOCX in a subprocess with a 30-second timeout. Linux also limits it to 20 CPU seconds and 512 MiB of address space. These limits do not isolate the filesystem or network. PDF page content streams are checked after decoding (10 MiB per page, 40 MiB cumulative). DOCX archive metadata is limited to 1,000 entries and 40 MiB expanded. Indexing rejects documents above 2,048 chunks before calling the embedding provider. Scanned pages require external OCR.
- In real mode the configured provider receives passages and questions. The Responses adapter requests `store=False`. Review provider retention and costs before enabling real mode. Keep keys in local environment configuration and out of logs and source control.

## Deletion and retention

PostgreSQL retains versions, embeddings, questions, answers and feedback until deleted through the relevant cascade. Uploading a revision keeps older source files and historical citations. Removing membership revokes workspace access and deletes the member's saved collections.

Document deletion removes versions, jobs, chunks and linked citation rows. **Answer text and questions can still contain excerpts after a document is deleted.** Organization deletion also removes its questions, answers, feedback and memberships. User accounts remain. There is no automatic expiry policy or backup purge mechanism.

Django records pending file deletions in the database transaction and attempts removal after commit. If storage fails, the file can remain on disk. Celery Beat schedules cleanup every minute in batches of up to 100. Failed keys become eligible again after one minute. Monitor pending rows if a volume is unavailable. Stopping Compose preserves persistent volumes.

## Before deployment

Provide distinct strong application and internal signing secrets, disable debug mode, restrict allowed hosts and trusted origins, and terminate HTTPS at a trusted proxy. Replace the development database credentials and restrict database and broker access. Review tenant isolation, retention, backup restoration, document scanning and operational alerts before handling sensitive files. This profile has no database row-level security or per-document access lists.

With `DOCUMIND_DEBUG=false`, set distinct random `SECRET_KEY` and `INTERNAL_SECRET` values (at least 50 and 32 characters respectively). Set `ALLOWED_HOSTS` to a comma-separated list of explicit hostnames. Leave `CSRF_TRUSTED_ORIGINS` empty for same-origin traffic or provide explicit HTTPS origins. Only a trusted gateway should set X-Forwarded-Proto. The local HTTP Compose proxy and development database credentials are unsuitable for deployment. Review HSTS subdomains and preload separately for the deployment domain.

Report suspected exposure privately to the maintainer. Include a request ID and a reproduction using synthetic data. Omit passwords, cookies, service tokens and actual document contents.
