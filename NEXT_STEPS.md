# Next verification checkpoint

1. Extend worker recovery coverage to the default prefork pool and Redis redelivery after a child process exits. The isolated solo worker check runs with `make test-worker-recovery`.
2. Verify a provider migration on a multi-document workspace with a second offline test provider and historical citations.
3. Run `make demo`, `make test` and `cd frontend && npm run test:e2e` after changes. The browser tests cover named collections, streaming and versioned citations.
4. Re-run the 40 labeled retrieval scenarios with `make eval-demo` after retrieval changes. Business and Enterprise acceptance remains pending.
