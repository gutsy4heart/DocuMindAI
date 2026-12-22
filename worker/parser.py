"""Run archive and PDF libraries outside the long-lived ingestion worker."""

import json
import subprocess
import sys
from dataclasses import asdict
from pathlib import Path

from packages.processing import DocumentError, Passage, parse


def parse_upload(data: bytes, suffix: str, max_chars: int) -> list[Passage]:
    if suffix == "txt":
        return parse(data, suffix, max_chars)
    try:
        result = subprocess.run(
            [sys.executable, "-m", "worker.parser", suffix, str(max_chars)],
            input=data,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            cwd=Path(__file__).resolve().parents[1],
            env={},
            timeout=30,
            check=True,
        )
    except subprocess.TimeoutExpired as exc:
        raise DocumentError("Document parsing exceeded the time limit.") from exc
    except subprocess.CalledProcessError as exc:
        raise DocumentError("Document parsing failed. Check the file and retry.") from exc
    payload = json.loads(result.stdout)
    if "error" in payload:
        raise DocumentError(payload["error"])
    return [Passage(**row) for row in payload["passages"]]


def main() -> None:
    if sys.platform == "linux":
        import resource

        memory = 512 * 1024 * 1024
        resource.setrlimit(resource.RLIMIT_AS, (memory, memory))
        resource.setrlimit(resource.RLIMIT_CPU, (20, 20))
    try:
        passages = parse(sys.stdin.buffer.read(), sys.argv[1], int(sys.argv[2]))
    except DocumentError as exc:
        print(json.dumps({"error": str(exc)}))
    else:
        print(json.dumps({"passages": [asdict(item) for item in passages]}))


if __name__ == "__main__":
    main()
