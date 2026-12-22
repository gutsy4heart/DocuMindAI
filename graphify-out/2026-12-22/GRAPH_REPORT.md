# Graph Report - DocuMindAI  (2026-12-22)

## Corpus Check
- Corpus is ~17,455 words - fits in a single context window. You may not need a graph.

## Summary
- 650 nodes · 1330 edges · 46 communities (30 shown, 16 thin omitted)
- Extraction: 92% EXTRACTED · 8% INFERRED · 0% AMBIGUOUS · INFERRED: 109 edges (avg confidence: 0.94)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- AI Retrieval Service
- React Workspace UI
- Parsing and Indexing
- Session and Membership
- Demo Policy Evidence
- Documents and Collections
- Frontend Dependencies
- Document Lifecycle
- Architecture Decisions
- Delivery Plan
- Answers and Feedback
- TypeScript Configuration
- User Registration
- Continuous Integration
- Database Migrations
- Compose Services
- Workspace Data Models
- Service Dependencies
- Health Endpoints
- Migration Dependencies
- Service Environment
- Health Checks
- Request Logging
- Demo Version Seeding
- Local File Downloads
- Frontend Dependencies on Services
- Environment Files
- PostgreSQL Configuration
- Object Storage Interface
- AI Container
- Backend Container
- Worker Container
- Demo Answer Screenshot
- React Entry Point
- Application Icon
- Project Metadata

## God Nodes (most connected - your core abstractions)
1. `Membership` - 31 edges
2. `Organization` - 28 edges
3. `DocumentVersion` - 28 edges
4. `process()` - 24 edges
5. `answer_question()` - 22 edges
6. `Document` - 20 edges
7. `upload()` - 19 edges
8. `api()` - 18 edges
9. `tenant()` - 17 edges
10. `User` - 16 edges

## Surprising Connections (you probably didn't know these)
- `test_duplicate_email_and_weak_password()` --uses--> `User`  [INFERRED]
  tests/test_auth.py → backend/core/models.py
- `test_organization_isolation()` --uses--> `Organization`  [INFERRED]
  tests/test_auth.py → backend/core/models.py
- `retrieve()` --uses--> `DocumentChunk`  [INFERRED]
  ai_service/rag.py → backend/core/models.py
- `verify_context()` --uses--> `Membership`  [INFERRED]
  ai_service/security.py → backend/core/models.py
- `owner()` --uses--> `User`  [INFERRED]
  tests/conftest.py → backend/core/models.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Asynchronous document ingestion and publication** — docs_architecture_django, docs_architecture_redis, docs_architecture_celery, docs_architecture_postgresql, docs_architecture_volume [EXTRACTED 1.00]

## Communities (46 total, 16 thin omitted)

### Community 0 - "AI Retrieval Service"
Cohesion: 0.06
Nodes (39): ask(), context(), health(), ready(), schema(), search(), answer_question(), citation() (+31 more)

### Community 1 - "React Workspace UI"
Cohesion: 0.12
Nodes (42): Answer, api(), bootstrap(), Citation, Config, Doc, message(), Org (+34 more)

### Community 2 - "Parsing and Indexing"
Cohesion: 0.10
Nodes (30): DocumentChunk, Meta, chunk(), normalize(), parse(), Passage, validate_bytes(), test_atomic_version_switch_and_failure() (+22 more)

### Community 3 - "Session and Membership"
Cohesion: 0.07
Nodes (21): Csrf, Logout, Me, MemberDetail, Members, OrganizationDetail, Organizations, organizations() (+13 more)

### Community 4 - "Demo Policy Evidence"
Cohesion: 0.06
Nodes (35): Employee Handbook, Full-time employees receive 24 days of annual leave each calendar year, Customers can return an unused item within 30 days of delivery, Returns Policy, Service Agreement v1, The renewal notice deadline is 14 September 2027, Service Agreement v2, The renewal notice deadline is 28 September 2027 (+27 more)

### Community 5 - "Documents and Collections"
Cohesion: 0.12
Nodes (15): collection_data(), CollectionDetail, CollectionInput, Collections, document_data(), DocumentDetail, Documents, Status (+7 more)

### Community 6 - "Frontend Dependencies"
Cohesion: 0.08
Nodes (29): dependencies, lucide-react@^0.468.0, react@^19.2.0, react-dom@^19.2.0, devDependencies, @playwright/test@^1.56.0, @types/react@^19.2.0, @types/react-dom@^19.2.0 (+21 more)

### Community 7 - "Document Lifecycle"
Cohesion: 0.14
Nodes (12): cleanup(), delete_document(), delete_organization(), dispatch(), upload(), Command, Organization, PendingObjectDeletion (+4 more)

### Community 8 - "Architecture Decisions"
Cohesion: 0.10
Nodes (29): ADR 001: Python 3.12, Django 5.2 LTS, PostgreSQL 17 and pgvector; lock resolved dependencies, ADR 002: local private volume storage behind an interface; no MinIO required for MVP, ADR 003: fixed 1536-dimensional vectors, provider fingerprint filtering, exact search first, ADR 004: Django is the public authorization boundary; signed short-lived internal context plus membership revalidation, Decision register, ADR 001 — A small service boundary and reproducible development, Celery, Django (+21 more)

### Community 9 - "Delivery Plan"
Cohesion: 0.07
Nodes (27): chore: establish reproducible project foundations and acceptance plan, Commit log, feat(auth): add tenant models and CSRF-protected session workflows, feat(ingestion): process private versioned documents with atomic publication, auth/tenancy, automated tests/evals, documents, foundation (+19 more)

### Community 10 - "Answers and Feedback"
Cohesion: 0.19
Nodes (11): Citation, Feedback, Meta, answer_data(), AnswerFeedback, Ask, Configuration, History (+3 more)

### Community 11 - "TypeScript Configuration"
Cohesion: 0.11
Nodes (17): compilerOptions, allowImportingTsExtensions, isolatedModules, jsx, lib, module, moduleResolution, noEmit (+9 more)

### Community 12 - "User Registration"
Cohesion: 0.14
Nodes (4): Auth, Credentials, User, Meta

### Community 13 - "Continuous Integration"
Cohesion: 0.12
Nodes (16): runs-on, steps, timeout-minutes, jobs, demo, name, on, permissions (+8 more)

### Community 14 - "Database Migrations"
Cohesion: 0.17
Nodes (3): Migration, Migration, Migration

### Community 15 - "Compose Services"
Cohesion: 0.17
Nodes (11): name, image, ports, services, redis, volumes, database, documents (+3 more)

### Community 17 - "Workspace Data Models"
Cohesion: 0.27
Nodes (7): Answer, Document, Meta, EvaluationRun, IngestionJob, Question, Meta

### Community 18 - "Service Dependencies"
Cohesion: 0.20
Nodes (11): condition, db, redis, build, command, depends_on, image, volumes (+3 more)

### Community 20 - "Migration Dependencies"
Cohesion: 0.20
Nodes (10): depends_on, migrate, condition, command, depends_on, image, pull_policy, volumes (+2 more)

### Community 21 - "Service Environment"
Cohesion: 0.53
Nodes (10): environment, environment, AI_SERVICE_URL, DATABASE_URL, MEDIA_ROOT, REDIS_URL, environment, environment (+2 more)

### Community 22 - "Health Checks"
Cohesion: 0.53
Nodes (10): healthcheck, healthcheck, healthcheck, healthcheck, interval, retries, test, timeout (+2 more)

### Community 24 - "Demo Version Seeding"
Cohesion: 0.28
Nodes (5): DocumentVersion, Meta, Status, test_seed_is_repeatable(), test_seed_requires_local_demo()

### Community 26 - "Frontend Dependencies on Services"
Cohesion: 0.25
Nodes (8): condition, condition, ai, backend, build, depends_on, ports, frontend

### Community 27 - "Environment Files"
Cohesion: 0.43
Nodes (8): env_file, env_file, path, required, env_file, env_file, env_file, env_file

### Community 28 - "PostgreSQL Configuration"
Cohesion: 0.25
Nodes (8): environment, image, ports, volumes, POSTGRES_DB, POSTGRES_PASSWORD, POSTGRES_USER, db

### Community 30 - "AI Container"
Cohesion: 0.40
Nodes (5): command, image, pull_policy, volumes, ai

### Community 31 - "Backend Container"
Cohesion: 0.40
Nodes (5): depends_on, image, pull_policy, volumes, backend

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
- **71 isolated node(s):** `documind-ai`, `chore: establish reproducible project foundations and acceptance plan`, `feat(auth): add tenant models and CSRF-protected session workflows`, `feat(ingestion): process private versioned documents with atomic publication`, `foundation` (+66 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 236 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **16 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Membership` connect `Session and Membership` to `AI Retrieval Service`, `Parsing and Indexing`, `Documents and Collections`, `Document Lifecycle`, `User Registration`, `Workspace Data Models`, `Request Logging`?**
  _High betweenness centrality (0.027) - this node is a cross-community bridge._
- **Are the 17 inferred relationships involving `Membership` (e.g. with `verify_context()` and `MemberDetail`) actually correct?**
  _`Membership` has 17 INFERRED edges - model-reasoned connections that need verification._
- **What connects `documind-ai`, `chore: establish reproducible project foundations and acceptance plan`, `feat(auth): add tenant models and CSRF-protected session workflows` to the rest of the system?**
  _71 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `AI Retrieval Service` be split into smaller, more focused modules?**
  _Cohesion score 0.05621621621621622 - nodes in this community are weakly interconnected._
- **Why does `Organization` connect `Document Lifecycle` to `AI Retrieval Service`, `Parsing and Indexing`, `Session and Membership`, `Documents and Collections`, `Answers and Feedback`, `User Registration`, `Workspace Data Models`, `Request Logging`?**
  _High betweenness centrality (0.021) - this node is a cross-community bridge._
- **Are the 16 inferred relationships involving `Organization` (e.g. with `MemberDetail` and `Members`) actually correct?**
  _`Organization` has 16 INFERRED edges - model-reasoned connections that need verification._
- **Should `React Workspace UI` be split into smaller, more focused modules?**
  _Cohesion score 0.1246376811594203 - nodes in this community are weakly interconnected._