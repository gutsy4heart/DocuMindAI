"""Profile the real retrieval SQL against a disposable pytest database."""

import json
from pathlib import Path
from statistics import median

import pytest
from django.db import connection

from ai_service.rag import retrieve
from backend.core.models import Document, DocumentVersion, Organization
from packages.providers import DemoEmbedding


def seed_workspace(name):
    organization = Organization.objects.create(name=name)
    provider = DemoEmbedding()
    ordinary, rare = provider.embed(["ordinary handbook", "sapphire"])
    for number in range(10):
        document = Document.objects.create(organization=organization, title=f"Handbook {number}")
        version = DocumentVersion.objects.create(
            organization=organization,
            document=document,
            number=1,
            size=10000,
            filename="handbook.txt",
            content_type="text/plain",
            storage_key=f"{name}/{number}",
            checksum=f"{number:064x}",
            status=DocumentVersion.Status.READY,
            embedding_fingerprint=provider.fingerprint,
        )
        document.active_version = version
        document.save(update_fields=["active_version"])
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO core_documentchunk
                  (id, version_id, organization_id, chunk_index, text, section,
                   embedding, embedding_fingerprint)
                SELECT gen_random_uuid(), %s, %s, i,
                       repeat('ordinary handbook ', 40) ||
                       CASE WHEN mod(i,100)=0 THEN 'sapphire' ELSE '' END,
                       'Body', CASE WHEN mod(i,100)=0 THEN %s::vector ELSE %s::vector END, %s
                FROM generate_series(0,199) AS i
                """,
                [version.pk, organization.pk, str(rare), str(ordinary), provider.fingerprint],
            )
    return organization


def profile(sql, params):
    runs = []
    with connection.cursor() as cursor:
        for _ in range(5):
            cursor.execute("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + sql, params)
            plan = cursor.fetchone()[0][0]
            runs.append(plan["Execution Time"])
    return {"median_ms": median(runs), "samples_ms": runs, "last_plan": plan}


@pytest.mark.django_db
def test_profile_retrieval(settings):
    settings.AI_MODE = "demo"
    organization = seed_workspace("first")
    seed_workspace("second")
    with connection.cursor() as cursor:
        cursor.execute("ANALYZE core_documentchunk, core_documentversion, core_document")

    queries = {}

    def capture(execute, sql, params, many, context):
        if "ts_rank" in sql:
            queries["lexical"] = (sql, params)
        elif "<=>" in sql:
            queries["semantic"] = (sql, params)
        return execute(sql, params, many, context)

    with connection.execute_wrapper(capture):
        results, degraded = retrieve(organization.pk, "sapphire")
    assert not degraded and len(results) == 5
    assert all(row.organization_id == organization.pk and "sapphire" in row.text for row in results)
    assert queries.keys() == {"lexical", "semantic"}
    report = {name: profile(*query) for name, query in queries.items()}
    path = Path(__file__).parent / "reports" / "retrieval-plan.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(report, indent=2))
    for name, result in report.items():
        print(name, result["median_ms"], "ms")
