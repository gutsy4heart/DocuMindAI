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

The default is `AI_MODE=demo`. To enable the OpenAI adapter intentionally, copy `.env.example` to `.env`, set `AI_MODE=real`, configure `OPENAI_API_KEY` locally and recreate services. Real mode sends document text to the configured provider for embeddings and selected evidence for generation. Use a fresh workspace and upload files in that mode. Retrieval requires the same embedding fingerprint as ingestion.

## Validation and release status

Run `make test` with uv and Python 3.12 available. Run `npm ci && npm run build` inside `frontend/` to type-check and build the UI. See PROGRESS.md for measured results. Core is under development. Version comparison, deadline reminders, billing, enterprise evaluations and database row-level security are outstanding.

![Demo answer with a source link to the second agreement revision](docs/screenshots/demo-answer.png)

Use the source selector in Ask AI to narrow a question to specific indexed documents. Run `make eval-demo` for the 40-case offline retrieval check. See [evaluation methodology](docs/AI_EVALUATION.md).
