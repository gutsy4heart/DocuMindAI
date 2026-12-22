# Core retrieval evaluation

Run `make eval-demo` with Docker running and uv installed. Pytest creates an isolated PostgreSQL test database, indexes the fixed corpus in two workspaces and executes the application retrieval and extractive response code. Read the actual answers, document titles, pass flags and individual durations in `evals/reports/core.json`.

The dataset has 15 direct questions, 10 alternative phrasings, five questions without evidence, five questions with evidence only in the other workspace and five questions about documents containing untrusted instructions. Each row specifies the workspace, expected behavior, allowed source titles and required answer substrings. The test also checks workspace ownership for every citation.

The December 20 local run passed 40 of 40 cases with no foreign citations. These short English fixtures exercise routing, grounding and abstention in demo mode. They do not measure multilingual semantic quality, long-document performance or production latency. The Enterprise A/B experiment and held-out evaluation remain outstanding.
