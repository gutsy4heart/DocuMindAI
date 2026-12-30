# DocuMind AI development roadmap

The dates and checks in [the baseline](docs/BASELINE.md) refer to local runs. Milestones below are targets. [COMMIT_PLAN.md](COMMIT_PLAN.md) records earlier work.

| Stage | Target | Deliverable and exit check |
| --- | --- | --- |
| 0 · Reproducibility | 0.2 | Verified the baseline and seeded demo from a clean local clone on 2026-12-30 |
| 1 · Access | 0.3 | Exercise revocation through Django, FastAPI, worker and PostgreSQL under a restricted runtime role |
| 2 · Recovery | 0.3 | Restore PostgreSQL and private object storage together, test broker loss, terminal failures, retry and staging rollback |
| 3 · Contract review | 0.4 | Compare two authorized revisions, cite changes and require approval before scheduling a reminder |
| 4 · Retrieval | 0.5 | Compare retrieval and embedding configurations on held-out data with citation, isolation, latency and cost measurements |
| 5 · Scans and privacy | 0.6 | Extract scanned pages and tables, retain page references and verify redaction before provider calls |
| 6 · Research | 0.7 | Recheck source access on each turn, bound tool calls and test cancellation and unsupported claims |
| 7 · Document intelligence | 0.8 | Review structured risks and graph relationships with source-backed evidence and permission-aware export |
| 8 · Integrations | 0.9 | Sync Drive, OneDrive and SharePoint with revocation, deletion and retry tests. Publish SDK contract tests |
| 9 · Operations | 1.0 | Verify traces, cost limits, alerts, load, rollback and a synthetic public demo |

## Access milestone

- [x] Add workspace and document access rules, owner controls and restricted uploads.
- [x] Scope library, downloads, duplicate handling, versions, collections, indexing, retrieval, history and votes.
- [x] Record access changes, uploads, downloads, deletion and AI requests. Purge linked answers on document deletion.
- [x] Scan dependencies and secrets in CI.
- [x] Separate PostgreSQL migration and application roles. Implement transaction-local tenant scope for Django, FastAPI, streaming and workers. Test missing context, connection reuse, forged identifiers and direct SQL across organizations.
- [x] Count legacy answers missing context and hide them without deleting records.
- [ ] Set audit and backup retention periods and rehearse restores with deletion records.
- [ ] Require independent review of tenant isolation before handling private data. Keep the public demo synthetic.

## Delivery

Use a short-lived branch per change and review the diff against master. Run the checks in [development](docs/DEVELOPMENT.md) and record the source revision, environment and results. Test schema changes against empty and populated databases. Document rollback and obtain explicit approval for destructive data changes.

Keep changes under Unreleased in [the changelog](CHANGELOG.md) until the milestone passes CI and its exit checks. Use semantic versions, patch for compatible fixes, minor for features and major for breaking changes after 1.0. Tag the verified commit and publish migration notes with the release.
