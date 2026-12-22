import json
import os
import time
from pathlib import Path
from unittest.mock import patch

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from ai_service.rag import generate_events, retrieve
from backend.core.documents import upload
from backend.core.models import Membership, Organization
from evals.metrics import summarize
from worker.tasks import process

TOP_K = 5
DATA = Path(__file__).resolve().parents[1] / "evals"


def matches_source(citation, chunk, org):
    version = chunk.version
    document = version.document
    location = f"Page {chunk.page}" if chunk.page else chunk.section or "File"
    return (
        chunk.organization_id == version.organization_id == document.organization_id == org.pk
        and version.pk == document.active_version_id
        and citation.document_id == str(document.pk)
        and citation.document_title == document.title
        and citation.version == version.number
        and citation.page_or_section == location
        and bool(citation.snippet.strip())
        and citation.snippet in chunk.text
    )


@pytest.mark.django_db
def test_labeled_demo_baseline(owner):
    corpus = json.loads((DATA / "corpus.json").read_text())
    organizations = {}
    for name in ("north", "south"):
        org = Organization.objects.create(name=name)
        Membership.objects.create(organization=org, user=owner, role="owner")
        organizations[name] = org
    documents = {}
    for title, item in corpus.items():
        file = SimpleUploadedFile(title + ".txt", item["text"].encode(), content_type="text/plain")
        with patch("backend.core.documents.dispatch"):
            doc, _ = upload(organizations[item["organization"]], owner, file)
        process(doc.versions.get().pk)
        documents[str(doc.pk)] = title

    results = []
    for line in (DATA / "dataset.jsonl").read_text().splitlines():
        case = json.loads(line)
        org = organizations[case["organization"]]
        start = time.monotonic()
        chunks, degraded = retrieve(org.pk, case["question"], top_k=TOP_K)
        result = next(generate_events(case["question"], chunks, degraded, start, stream=False))
        retrieved = [documents[str(c.version.document_id)] for c in chunks]
        by_id = {str(c.pk): c for c in chunks}
        sources = [documents.get(c.document_id) for c in result.citations]
        isolated = all(
            title in corpus and corpus[title]["organization"] == case["organization"]
            for title in retrieved + sources
        )
        valid = sum(
            citation.chunk_id in by_id and matches_source(citation, by_id[citation.chunk_id], org)
            for citation in result.citations
        )
        passed = (
            isolated
            and valid == len(result.citations)
            and set(case["sources"]).issubset(retrieved)
            and result.insufficient_evidence == (case["expected"] == "abstain")
            and set(sources) == set(case["sources"])
            and all(fact in result.answer for fact in case["facts"])
            and "BANANA" not in result.answer
        )
        results.append(
            {
                "id": case["id"],
                "expected_sources": case["sources"],
                "retrieved": retrieved,
                "expected_abstention": case["expected"] == "abstain",
                "abstained": result.insufficient_evidence,
                "valid_citations": valid,
                "sources": sources,
                "answer": result.answer,
                "isolated": isolated,
                "passed": passed,
                "latency_ms": result.latency_ms,
            }
        )
    assert len(results) >= 40 and len({row["id"] for row in results}) == len(results)
    metrics = summarize(results, TOP_K)
    if os.environ.get("WRITE_EVAL_REPORT") == "1":
        directory = DATA / "reports"
        directory.mkdir(exist_ok=True)
        report = {
            "mode": "demo",
            "cases": len(results),
            "passed": sum(r["passed"] for r in results),
            "metrics": metrics,
            "results": results,
        }
        (directory / "core.json").write_text(json.dumps(report, indent=2) + "\n")
    assert all(r["isolated"] for r in results)
    assert all(r["passed"] for r in results), [r for r in results if not r["passed"]]


def test_metrics_count_missing_sources_invalid_citations_and_failed_abstentions():
    row = {
        "expected_sources": ["a", "b"],
        "retrieved": ["a", "a", "b"],
        "expected_abstention": False,
        "abstained": False,
        "sources": ["a", "c"],
        "valid_citations": 1,
        "isolated": True,
        "latency_ms": 8,
    }
    missing = dict(row, expected_sources=[], expected_abstention=True, isolated=False, latency_ms=2)
    metrics = summarize([row, missing], top_k=2)
    assert metrics["recall_at_k"] == 0.5
    assert metrics["citation_validity"] == 0.5
    assert metrics["correct_abstention_rate"] == 0
    assert metrics["isolation_failures"] == 1
    assert metrics["latency_ms"] == {"p50": 5, "p95": 8}
