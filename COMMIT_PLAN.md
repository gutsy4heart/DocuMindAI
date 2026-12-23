# Delivery checklist

The 120 items below track acceptance criteria. A single commit can cover several items.
Use `git log --oneline` for the current history. Local commits are allowed.
Publishing and paid provider calls require explicit authorization.

## Next verification checkpoint

1. Hosted run 51342666555 passed for 2a2ebe9. Check subsequent hosted runs after publication.
2. Profile common search terms and concurrent writes before increasing upload capacity. Use make profile-retrieval for the selective-query baseline.
3. Run `make test-worker-recovery` for changes to ingestion, broker settings or recovery logic.
4. Run `make demo`, `make test` and `cd frontend && npm run test:e2e` after changes. The browser tests cover named collections, streaming, versioned citations, workspace limits, mobile navigation and keyboard focus.
5. Run `make test-workspace` for registration, role changes and personal feedback in a shared workspace.
6. Re-run the 40 labeled retrieval scenarios with `make eval-demo` after retrieval changes. Business and Enterprise acceptance remains pending.

## foundation

- [x] 001. Record product acceptance criteria — accepted when implemented and verified in the foundation checkpoint.
- [x] 002. Initialize ignore rules and safe environment defaults — accepted when implemented and verified in the foundation checkpoint.
- [x] 003. Lock Python dependencies — accepted when implemented and verified in the foundation checkpoint.
- [x] 004. Lock frontend dependencies — accepted when implemented and verified in the foundation checkpoint.
- [x] 005. Define service boundaries ADR — accepted when implemented and verified in the foundation checkpoint.
- [x] 006. Configure PostgreSQL pgvector service — accepted when implemented and verified in the foundation checkpoint.
- [x] 007. Configure Redis and worker services — accepted when implemented and verified in the foundation checkpoint.
- [x] 008. Add API health and readiness checks — accepted when implemented and verified in the foundation checkpoint.
- [x] 009. Containerize Python services — accepted when implemented and verified in the foundation checkpoint.
- [x] 010. Containerize frontend reverse proxy — accepted when implemented and verified in the foundation checkpoint.
- [x] 011. Add developer Make targets — accepted when implemented and verified in the foundation checkpoint.
- [x] 012. Add CI quality gates — accepted when implemented and verified in the foundation checkpoint.

## auth/tenancy

- [x] 013. Create custom user migration — accepted when implemented and verified in the auth/tenancy checkpoint.
- [x] 014. Model organizations and membership constraints — accepted when implemented and verified in the auth/tenancy checkpoint.
- [x] 015. Implement CSRF bootstrap — accepted when implemented and verified in the auth/tenancy checkpoint.
- [x] 016. Implement validated registration — accepted when implemented and verified in the auth/tenancy checkpoint.
- [x] 017. Implement session login — accepted when implemented and verified in the auth/tenancy checkpoint.
- [x] 018. Implement session logout — accepted when implemented and verified in the auth/tenancy checkpoint.
- [x] 019. Expose current profile — accepted when implemented and verified in the auth/tenancy checkpoint.
- [x] 020. Implement profile name changes — accepted when implemented and verified in the auth/tenancy checkpoint.
- [x] 021. Create organizations with owner membership — accepted when implemented and verified in the auth/tenancy checkpoint.
- [x] 022. List authorized organizations — accepted when implemented and verified in the auth/tenancy checkpoint.
- [x] 023. Switch session organization — accepted when implemented and verified in the auth/tenancy checkpoint.
- [x] 024. Centralize tenant policy — accepted when implemented and verified in the auth/tenancy checkpoint.
- [x] 025. List organization members — accepted when implemented and verified in the auth/tenancy checkpoint.
- [x] 026. Add existing members — accepted when implemented and verified in the auth/tenancy checkpoint.
- [x] 027. Change and remove member roles safely — accepted when implemented and verified in the auth/tenancy checkpoint.
- [x] 028. Test cross-tenant and owner invariants — accepted when implemented and verified in the auth/tenancy checkpoint.

## documents

- [x] 029. Model document metadata — accepted when implemented and verified in the documents checkpoint.
- [x] 030. Model immutable versions — accepted when implemented and verified in the documents checkpoint.
- [x] 031. Validate supported extensions — accepted when implemented and verified in the documents checkpoint.
- [x] 032. Validate MIME and file signatures — accepted when implemented and verified in the documents checkpoint.
- [x] 033. Enforce payload and empty-file limits — accepted when implemented and verified in the documents checkpoint.
- [x] 034. Implement private UUID object storage — accepted when implemented and verified in the documents checkpoint.
- [x] 035. Persist uploads transactionally — accepted when implemented and verified in the documents checkpoint.
- [x] 036. Deduplicate organization checksums — accepted when implemented and verified in the documents checkpoint.
- [x] 037. Implement bounded document listing — accepted when implemented and verified in the documents checkpoint.
- [x] 038. Expose document detail — accepted when implemented and verified in the documents checkpoint.
- [x] 039. Expose ingestion status — accepted when implemented and verified in the documents checkpoint.
- [x] 040. Implement version uploads — accepted when implemented and verified in the documents checkpoint.
- [x] 041. Download authorized document versions — accepted when implemented and verified in the documents checkpoint.
- [x] 042. Delete documents with object cleanup — accepted when implemented and verified in the documents checkpoint.
- [x] 043. Delete organizations with object cleanup — accepted when implemented and verified in the documents checkpoint.
- [x] 044. Create synthetic TXT fixtures — accepted when implemented and verified in the documents checkpoint.
- [x] 045. Create synthetic PDF and DOCX fixtures — accepted when implemented and verified in the documents checkpoint.
- [x] 046. Add upload and version regression tests — accepted when implemented and verified in the documents checkpoint.

## ingestion

- [x] 047. Model jobs and transition fields — accepted when implemented and verified in the ingestion checkpoint.
- [x] 048. Configure Celery discovery — accepted when implemented and verified in the ingestion checkpoint.
- [x] 049. Dispatch tasks after transaction commit — accepted when implemented and verified in the ingestion checkpoint.
- [x] 050. Recover failed broker dispatch — accepted when implemented and verified in the ingestion checkpoint.
- [x] 051. Extract text from TXT — accepted when implemented and verified in the ingestion checkpoint.
- [x] 052. Extract DOCX sections — accepted when implemented and verified in the ingestion checkpoint.
- [x] 053. Extract PDF page metadata — accepted when implemented and verified in the ingestion checkpoint.
- [x] 054. Reject corrupt and encrypted files — accepted when implemented and verified in the ingestion checkpoint.
- [x] 055. Normalize extracted text — accepted when implemented and verified in the ingestion checkpoint.
- [x] 056. Implement configurable overlapping chunks — accepted when implemented and verified in the ingestion checkpoint.
- [x] 057. Define embedding provider interface — accepted when implemented and verified in the ingestion checkpoint.
- [x] 058. Implement deterministic embeddings — accepted when implemented and verified in the ingestion checkpoint.
- [x] 059. Persist fixed-dimensional vectors — accepted when implemented and verified in the ingestion checkpoint.
- [x] 060. Store embedding fingerprints — accepted when implemented and verified in the ingestion checkpoint.
- [x] 061. Serialize concurrent tasks — accepted when implemented and verified in the ingestion checkpoint.
- [x] 062. Atomically publish completed versions — accepted when implemented and verified in the ingestion checkpoint.
- [x] 063. Handle transient failures with backoff — accepted when implemented and verified in the ingestion checkpoint.
- [x] 064. Record terminal failures safely — accepted when implemented and verified in the ingestion checkpoint.
- [x] 065. Recover stale jobs after worker loss — accepted when implemented and verified in the ingestion checkpoint.
- [x] 066. Add reindex management command — accepted when implemented and verified in the ingestion checkpoint.

## RAG

- [x] 067. Define bounded request contracts — accepted when implemented and verified in the RAG checkpoint.
- [x] 068. Sign internal tenant context — accepted when implemented and verified in the RAG checkpoint.
- [x] 069. Revalidate internal membership — accepted when implemented and verified in the RAG checkpoint.
- [x] 070. Filter active tenant chunks — accepted when implemented and verified in the RAG checkpoint.
- [x] 071. Implement exact vector ranking — accepted when implemented and verified in the RAG checkpoint.
- [x] 072. Implement lexical candidate fallback — accepted when implemented and verified in the RAG checkpoint.
- [x] 073. Fuse and cap retrieval evidence — accepted when implemented and verified in the RAG checkpoint.
- [x] 074. Define citation contract — accepted when implemented and verified in the RAG checkpoint.
- [x] 075. Build exact citation snippets — accepted when implemented and verified in the RAG checkpoint.
- [x] 076. Implement extractive demo responder — accepted when implemented and verified in the RAG checkpoint.
- [x] 077. Abstain when evidence is absent — accepted when implemented and verified in the RAG checkpoint.
- [x] 078. Implement Responses API adapter — accepted when implemented and verified in the RAG checkpoint.
- [x] 079. Bound provider time and output — accepted when implemented and verified in the RAG checkpoint.
- [x] 080. Add circuit-breaker degradation — accepted when implemented and verified in the RAG checkpoint.
- [x] 081. Expose public search endpoint — accepted when implemented and verified in the RAG checkpoint.
- [x] 082. Persist questions and answers — accepted when implemented and verified in the RAG checkpoint.
- [x] 083. Expose scoped history and feedback — accepted when implemented and verified in the RAG checkpoint.
- [x] 084. Test injection and citation mapping — accepted when implemented and verified in the RAG checkpoint.

## frontend

- [x] 085. Build application shell and navigation — accepted when implemented and verified in the frontend checkpoint.
- [x] 086. Implement sign-up and login forms — accepted when implemented and verified in the frontend checkpoint.
- [x] 087. Implement organization switcher — accepted when implemented and verified in the frontend checkpoint.
- [x] 088. Connect dashboard statistics — accepted when implemented and verified in the frontend checkpoint.
- [x] 089. Implement upload dropzone — accepted when implemented and verified in the frontend checkpoint.
- [x] 090. Implement filtered document table — accepted when implemented and verified in the frontend checkpoint.
- [x] 091. Implement document details and version upload — accepted when implemented and verified in the frontend checkpoint.
- [x] 092. Poll ingestion progress — accepted when implemented and verified in the frontend checkpoint.
- [x] 093. Implement Ask AI composer — accepted when implemented and verified in the frontend checkpoint.
- [x] 094. Render clickable evidence citations — accepted when implemented and verified in the frontend checkpoint.
- [x] 095. Implement question history and feedback — accepted when implemented and verified in the frontend checkpoint.
- [x] 096. Implement member administration — accepted when implemented and verified in the frontend checkpoint.
- [x] 097. Implement profile and settings pages — accepted when implemented and verified in the frontend checkpoint.
- [x] 098. Refine responsive and accessible states — accepted when implemented and verified in the frontend checkpoint.

## security/reliability

- [x] 099. Apply authenticated action throttles — accepted when implemented and verified in the security/reliability checkpoint.
- [x] 100. Enforce demo usage quotas — accepted when implemented and verified in the security/reliability checkpoint.
- [x] 101. Validate production security settings — accepted when implemented and verified in the security/reliability checkpoint.
- [x] 102. Add request correlation logs — accepted when implemented and verified in the security/reliability checkpoint.
- [x] 103. Protect private download headers — accepted when implemented and verified in the security/reliability checkpoint.
- [x] 104. Bound decompression and parser work — accepted when implemented and verified in the security/reliability checkpoint.
- [x] 105. Protect last owner and membership races — accepted when implemented and verified in the security/reliability checkpoint.
- [x] 106. Implement persistent storage cleanup retries — accepted when implemented and verified in the security/reliability checkpoint.
- [x] 107. Document threats and retention — accepted when implemented and verified in the security/reliability checkpoint.
- [x] 108. Audit all public tenant routes — accepted when implemented and verified in the security/reliability checkpoint.

## automated tests/evals

- [x] 109. Add PostgreSQL constraint integration tests — accepted when implemented and verified in the automated tests/evals checkpoint.
- [x] 110. Add ingestion retry and concurrency tests — accepted when implemented and verified in the automated tests/evals checkpoint.
- [x] 111. Add FastAPI authorization tests — accepted when implemented and verified in the automated tests/evals checkpoint.
- [x] 112. Add browser workflow smoke test — accepted when implemented and verified in the automated tests/evals checkpoint.
- [x] 113. Create forty synthetic evaluation cases — accepted when implemented and verified in the automated tests/evals checkpoint.
- [x] 114. Measure offline retrieval and abstention baseline — accepted when implemented and verified in the automated tests/evals checkpoint.
- [x] 115. Measure domain coverage and query plans — accepted when implemented and verified in the automated tests/evals checkpoint.

## release/docs

- [x] 116. Write architecture and trust boundaries — accepted when implemented and verified in the release/docs checkpoint.
- [x] 117. Write API request and error documentation — accepted when implemented and verified in the release/docs checkpoint.
- [x] 118. Write verified setup and demo guide — accepted when implemented and verified in the release/docs checkpoint.
- [x] 119. Capture actual application screenshots — accepted when implemented and verified in the release/docs checkpoint.
- [x] 120. Publish local verification and limitations report — accepted when implemented and verified in the release/docs checkpoint.
