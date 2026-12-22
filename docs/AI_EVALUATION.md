# Core retrieval evaluation

Run `make eval-demo` with Docker running and uv installed. Pytest creates an isolated PostgreSQL test database, indexes the fixed corpus in two workspaces and executes the application retrieval and extractive response code. Read the actual answers, document titles, pass flags and individual durations in `evals/reports/core.json`.

The dataset has 15 direct questions, 10 alternative phrasings, five questions without evidence, five questions with evidence only in the other workspace and five questions about documents containing untrusted instructions. Each row specifies the workspace, expected behavior, allowed source titles and required answer substrings. The test also checks workspace ownership for every citation.

The December 20 local run passed 40 of 40 cases with no foreign citations. These short English fixtures exercise routing, grounding and abstention in demo mode. They do not measure multilingual semantic quality, long-document performance or production latency. The Enterprise A/B experiment and held-out evaluation remain outstanding.

## Measuring the offline pipeline

The JSON report records retrieved titles separately from citations. Recall@5 is the mean fraction of expected source documents found among the first five chunks per answerable question. Repeated chunks from one source count once. Citation validity checks the retrieved chunk ID, active revision, workspace, title, location and exact snippet. Correct abstention is the fraction of cases marked for abstention that returned insufficient evidence. A missing denominator produces JSON null. The pass gate also checks expected facts, exact cited source sets and workspace isolation.

Latency covers retrieval and answer generation inside the local Python process. It excludes HTTP, queueing and ingestion. The report uses the median and nearest-rank p95 of rounded millisecond timings.

On December 22, 2026 the demo run passed all 40 cases. Recall@5 was 1.0 across 30 answerable questions, 30 of 30 citations were valid and all 10 required abstentions were correct. No cross-workspace results were observed. Local p50 was 4 ms and p95 was 5 ms.

## Query plans and statement coverage

Run `make profile-retrieval` separately from other pytest commands. The profiler creates two workspaces with ten documents and 2,000 chunks each in the pytest database. It checks the returned workspace and records five warm PostgreSQL executions per candidate query in `evals/reports/retrieval-plan.json`, including the final plan and buffer statistics. The search term "sapphire" matches 1% of rows. Repeated text and two fixed demo vectors keep the fixture cheap and deterministic.

Local PostgreSQL 17 measurements on December 22, 2026 used the same fixture before and after migration 0005 and the query projection changes.

| Candidate query | Median before | Median after |
| --- | ---: | ---: |
| English full-text search | 65.192 ms | 1.688 ms |
| Exact cosine distance | 4.114 ms | 3.848 ms |

The lexical plan used `chunk_text_english_gin`. The vector search remains exact. These numbers exclude planning, network transfer, Python ranking and model work. Common terms, concurrent writes and diverse embeddings need separate measurements. Building the index with this migration can block writes on large existing tables.

The same local checkpoint ran `uv run --frozen pytest --cov=backend.core --cov=packages --cov=ai_service --cov=worker`. All 97 tests passed with 91% statement coverage overall, 83% for retrieval, 89% for processing and 96% for worker tasks. The parser launcher measured 66% because the child interpreter runs separately.
