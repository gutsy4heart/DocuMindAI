# Graph Report - DocuMindAI  (2026-12-22)

## Corpus Check
- 66 files · ~18,332 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 11 file(s) not represented in the graph (top: (none) 7, .example 1, .jsonl 1)

## Summary
- 673 nodes · 1400 edges · 42 communities (27 shown, 15 thin omitted)
- Extraction: 92% EXTRACTED · 8% INFERRED · 0% AMBIGUOUS · INFERRED: 117 edges (avg confidence: 0.94)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `75136bfe`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- AI Retrieval Service
- React Workspace UI
- test_documents.py
- Membership
- Demo Policy Evidence
- tenant
- Frontend Dependencies
- document_views.py
- Architecture Decisions
- Delivery Plan
- org_member
- TypeScript Configuration
- auth_views.py
- Continuous Integration
- Database Migrations
- services
- rag_views.py
- Service Dependencies
- Health Endpoints
- backend
- Service Environment
- interval
- Request Logging
- migrate
- Local File Downloads
- Environment Files
- Object Storage Interface
- AI Container
- Worker Container
- Demo Answer Screenshot
- React Entry Point
- Application Icon
- Project Metadata

## God Nodes (most connected - your core abstractions)
1. `Membership` - 31 edges
2. `DocumentVersion` - 30 edges
3. `Organization` - 28 edges
4. `Document` - 20 edges
5. `upload()` - 19 edges
6. `tenant()` - 19 edges
7. `upload_txt()` - 18 edges
8. `api()` - 17 edges
9. `answer_question()` - 16 edges
10. `User` - 16 edges

## Surprising Connections (you probably didn't know these)
- `test_organization_isolation()` --uses--> `Organization`  [INFERRED]
  tests/test_auth.py → backend/core/models.py
- `retrieve()` --uses--> `DocumentChunk`  [INFERRED]
  ai_service/rag.py → backend/core/models.py
- `verify_context()` --uses--> `Membership`  [INFERRED]
  ai_service/security.py → backend/core/models.py
- `test_duplicate_email_and_weak_password()` --uses--> `User`  [INFERRED]
  tests/test_auth.py → backend/core/models.py
- `test_seed_requires_local_demo()` --uses--> `User`  [INFERRED]
  tests/test_seed.py → backend/core/models.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Asynchronous document ingestion and publication** — docs_architecture_django, docs_architecture_redis, docs_architecture_celery, docs_architecture_postgresql, docs_architecture_volume [EXTRACTED 1.00]

## Communities (42 total, 15 thin omitted)

### Community 0 - "AI Retrieval Service"
Cohesion: 0.05
Nodes (41): ask(), context(), health(), ready(), schema(), search(), stream_ask(), answer_events() (+33 more)

### Community 1 - "React Workspace UI"
Cohesion: 0.12
Nodes (44): Answer, api(), ask(), bootstrap(), Citation, Config, Doc, message() (+36 more)

### Community 2 - "test_documents.py"
Cohesion: 0.06
Nodes (58): cleanup(), delete_document(), delete_organization(), dispatch(), upload(), Document, Meta, DocumentChunk (+50 more)

### Community 3 - "Membership"
Cohesion: 0.12
Nodes (14): Command, Membership, Meta, Role, User, Meta, client(), isolated_settings() (+6 more)

### Community 4 - "Demo Policy Evidence"
Cohesion: 0.06
Nodes (35): Employee Handbook, Full-time employees receive 24 days of annual leave each calendar year, Customers can return an unused item within 30 days of delivery, Returns Policy, Service Agreement v1, The renewal notice deadline is 14 September 2027, Service Agreement v2, The renewal notice deadline is 28 September 2027 (+27 more)

### Community 5 - "tenant"
Cohesion: 0.10
Nodes (15): document_data(), DocumentDetail, Documents, Status, version_data(), Citation, tenant(), answer_data() (+7 more)

### Community 6 - "Frontend Dependencies"
Cohesion: 0.08
Nodes (29): dependencies, lucide-react@^0.468.0, react@^19.2.0, react-dom@^19.2.0, devDependencies, @playwright/test@^1.56.0, @types/react@^19.2.0, @types/react-dom@^19.2.0 (+21 more)

### Community 7 - "document_views.py"
Cohesion: 0.18
Nodes (8): collection_data(), CollectionDetail, CollectionInput, Collections, Versions, DocumentCollection, Meta, current_membership()

### Community 8 - "Architecture Decisions"
Cohesion: 0.10
Nodes (29): ADR 001: Python 3.12, Django 5.2 LTS, PostgreSQL 17 and pgvector; lock resolved dependencies, ADR 002: local private volume storage behind an interface; no MinIO required for MVP, ADR 003: fixed 1536-dimensional vectors, provider fingerprint filtering, exact search first, ADR 004: Django is the public authorization boundary; signed short-lived internal context plus membership revalidation, Decision register, ADR 001 — A small service boundary and reproducible development, Celery, Django (+21 more)

### Community 9 - "Delivery Plan"
Cohesion: 0.07
Nodes (27): chore: establish reproducible project foundations and acceptance plan, Commit log, feat(auth): add tenant models and CSRF-protected session workflows, feat(ingestion): process private versioned documents with atomic publication, auth/tenancy, automated tests/evals, documents, foundation (+19 more)

### Community 10 - "org_member"
Cohesion: 0.36
Nodes (3): Members, OrganizationDetail, org_member()

### Community 11 - "TypeScript Configuration"
Cohesion: 0.11
Nodes (17): compilerOptions, allowImportingTsExtensions, isolatedModules, jsx, lib, module, moduleResolution, noEmit (+9 more)

### Community 12 - "auth_views.py"
Cohesion: 0.12
Nodes (9): Auth, Credentials, Csrf, Logout, Me, MemberDetail, Organizations, organizations() (+1 more)

### Community 13 - "Continuous Integration"
Cohesion: 0.12
Nodes (16): runs-on, steps, timeout-minutes, jobs, demo, name, on, permissions (+8 more)

### Community 14 - "Database Migrations"
Cohesion: 0.15
Nodes (3): Migration, Migration, Migration

### Community 15 - "services"
Cohesion: 0.18
Nodes (10): name, command, image, pull_policy, volumes, services, scheduler, volumes (+2 more)

### Community 17 - "rag_views.py"
Cohesion: 0.22
Nodes (8): Answer, EvaluationRun, Feedback, Meta, Organization, Question, Meta, AnswerFeedback

### Community 18 - "Service Dependencies"
Cohesion: 0.25
Nodes (9): condition, db, redis, depends_on, condition, x-app, depends_on, image (+1 more)

### Community 20 - "backend"
Cohesion: 0.20
Nodes (10): depends_on, depends_on, image, pull_policy, volumes, migrate, condition, depends_on (+2 more)

### Community 21 - "Service Environment"
Cohesion: 0.53
Nodes (10): environment, environment, AI_SERVICE_URL, DATABASE_URL, MEDIA_ROOT, REDIS_URL, environment, environment (+2 more)

### Community 22 - "interval"
Cohesion: 0.11
Nodes (29): condition, healthcheck, condition, healthcheck, environment, healthcheck, image, ports (+21 more)

### Community 24 - "migrate"
Cohesion: 0.40
Nodes (5): build, command, image, volumes, migrate

### Community 27 - "Environment Files"
Cohesion: 0.43
Nodes (8): env_file, env_file, path, required, env_file, env_file, env_file, env_file

### Community 30 - "AI Container"
Cohesion: 0.40
Nodes (5): command, image, pull_policy, volumes, ai

### Community 32 - "Worker Container"
Cohesion: 0.40
Nodes (5): worker, command, image, pull_policy, volumes

### Community 33 - "Demo Answer Screenshot"
Cohesion: 0.67
Nodes (3): Northstar Demo Ask AI, Renewal notice deadline — 28 September 2027, Service Agreement v1 · Section 1 · Version 2

### Community 34 - "React Entry Point"
Cohesion: 0.67
Nodes (3): DocuMind favicon, DocuMind web client, React application root

## Knowledge Gaps
- **71 isolated node(s):** `documind-ai`, `Service Agreement v1 · Section 1 · Version 2`, `Northstar Demo Ask AI`, `DocuMind favicon`, `React application root` (+66 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 241 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **15 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Membership` connect `Membership` to `AI Retrieval Service`, `test_documents.py`, `document_views.py`, `org_member`, `auth_views.py`, `Database Migrations`, `rag_views.py`?**
  _High betweenness centrality (0.028) - this node is a cross-community bridge._
- **Are the 17 inferred relationships involving `Membership` (e.g. with `verify_context()` and `MemberDetail`) actually correct?**
  _`Membership` has 17 INFERRED edges - model-reasoned connections that need verification._
- **What connects `documind-ai`, `Service Agreement v1 · Section 1 · Version 2`, `Northstar Demo Ask AI` to the rest of the system?**
  _71 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `AI Retrieval Service` be split into smaller, more focused modules?**
  _Cohesion score 0.05348101265822785 - nodes in this community are weakly interconnected._
- **Why does `Organization` connect `rag_views.py` to `AI Retrieval Service`, `test_documents.py`, `Membership`, `tenant`, `org_member`, `auth_views.py`, `Database Migrations`?**
  _High betweenness centrality (0.023) - this node is a cross-community bridge._
- **Are the 19 inferred relationships involving `DocumentVersion` (e.g. with `Download` and `delete_organization()`) actually correct?**
  _`DocumentVersion` has 19 INFERRED edges - model-reasoned connections that need verification._
- **Should `React Workspace UI` be split into smaller, more focused modules?**
  _Cohesion score 0.12056737588652482 - nodes in this community are weakly interconnected._