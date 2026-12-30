# Changelog

## Unreleased

- Owners can restrict uploads and manage read or edit access across every revision. Existing documents remain shared after migration.
- Retrieval, ingestion and reindexing check document permissions. Revocation hides answers with inaccessible sources.
- Deleting a document now also deletes linked questions, answers and votes. New answers record the documents used during generation.
- Added activity records and a dependency and secret scan. Updated Django, Django REST Framework and pypdf.

Apply core migrations 0006 and 0007 and deploy the web service, AI service and workers together. Older binaries ignore restrictions. Keep traffic and workers stopped during a rollback until access controls have been restored.
