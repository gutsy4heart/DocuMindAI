# Next verification checkpoint

1. Run `make demo` and `make test` from the repository root.
2. Run `cd frontend && npm ci && npx playwright install chromium && npm run test:e2e` with the seeded stack running.
3. Add named collections for reusable document selections and implement streaming. Extend worker crash recovery and concurrent request tests.
4. Re-run the 40 labeled retrieval scenarios with make eval-demo after retrieval changes. Business and Enterprise acceptance remains pending.
