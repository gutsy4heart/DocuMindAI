# Next verification checkpoint

1. Check private file response headers and tenant access for PDF, DOCX and TXT downloads (item 103).
2. Exercise cleanup retries against a temporary storage failure and verify that the pending deletion survives a restart (item 106).
3. Run `make test-worker-recovery` for changes to ingestion, broker settings or recovery logic.
4. Run `make demo`, `make test` and `cd frontend && npm run test:e2e` after changes. The browser tests cover named collections, streaming and versioned citations.
5. Re-run the 40 labeled retrieval scenarios with `make eval-demo` after retrieval changes. Business and Enterprise acceptance remains pending.
