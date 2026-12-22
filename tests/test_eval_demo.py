import json
import os
from pathlib import Path
from unittest.mock import patch

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from ai_service.rag import answer_question
from backend.core.documents import upload
from backend.core.models import Membership, Organization
from worker.tasks import process

DATA = Path(__file__).resolve().parents[1] / "evals"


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
        result = answer_question(organizations[case["organization"]].pk, case["question"])
        sources = [documents[c.document_id] for c in result.citations]
        isolated = all(corpus[s]["organization"] == case["organization"] for s in sources)
        passed = (
            isolated
            and result.insufficient_evidence == (case["expected"] == "abstain")
            and set(sources) == set(case["sources"])
            and all(fact in result.answer for fact in case["facts"])
            and "BANANA" not in result.answer
        )
        results.append(
            {
                "id": case["id"],
                "sources": sources,
                "answer": result.answer,
                "isolated": isolated,
                "passed": passed,
                "latency_ms": result.latency_ms,
            }
        )
    if os.environ.get("WRITE_EVAL_REPORT") == "1":
        directory = DATA / "reports"
        directory.mkdir(exist_ok=True)
        report = {
            "mode": "demo",
            "cases": len(results),
            "passed": sum(r["passed"] for r in results),
            "results": results,
        }
        (directory / "core.json").write_text(json.dumps(report, indent=2) + "\n")
    assert all(r["isolated"] for r in results)
    assert all(r["passed"] for r in results), [r for r in results if not r["passed"]]
