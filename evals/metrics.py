"""Aggregate document-level retrieval and answer quality for the offline corpus."""

from math import ceil
from statistics import mean, median


def summarize(results: list[dict], top_k: int) -> dict:
    if not results:
        raise ValueError("The evaluation dataset is empty.")
    recall = []
    abstentions = []
    for row in results:
        expected = set(row["expected_sources"])
        if expected:
            found = set(row["retrieved"][:top_k])
            recall.append(len(found & expected) / len(expected))
        if row["expected_abstention"]:
            abstentions.append(row["abstained"])

    total = sum(len(row["sources"]) for row in results)
    valid = sum(row["valid_citations"] for row in results)
    times = sorted(row["latency_ms"] for row in results)
    return {
        "top_k": top_k,
        "recall_at_k": mean(recall) if recall else None,
        "answerable_cases": len(recall),
        "citation_validity": valid / total if total else None,
        "valid_citations": valid,
        "total_citations": total,
        "correct_abstention_rate": mean(abstentions) if abstentions else None,
        "correct_abstentions": sum(abstentions),
        "expected_abstentions": len(abstentions),
        "isolation_failures": sum(not row["isolated"] for row in results),
        "latency_ms": {"p50": median(times), "p95": times[ceil(len(times) * 0.95) - 1]},
    }
