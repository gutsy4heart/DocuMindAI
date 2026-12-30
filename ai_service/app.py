# ruff: noqa: E402
import json
import logging
import os
from typing import Annotated
from uuid import UUID, uuid4

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "backend.config.settings")
django.setup()

from django.db import close_old_connections, connection
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import StreamingResponse

from ai_service.rag import answer_events, answer_question, citation, retrieve
from ai_service.security import verify_membership
from backend.core.evidence import active_chunks
from backend.core.models import Membership
from backend.core.tenancy import tenant_atomic
from packages.contracts import AnswerData, AskRequest

app = FastAPI(
    title="DocuMind internal intelligence API",
    version="1.0.0",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)


logger = logging.getLogger("documind.intelligence")


def context(
    request: Request,
    authorization: Annotated[str | None, Header()] = None,
    x_request_id: Annotated[UUID | None, Header()] = None,
):
    close_old_connections()
    try:
        member = verify_membership(authorization)
        logger.info(
            json.dumps(
                {
                    "request_id": str(x_request_id or uuid4()),
                    "organization_id": str(member.organization_id),
                    "operation": request.scope["route"].name,
                }
            )
        )
        return member
    finally:
        connection.close()


def still_permitted(member, body, ids):
    if not ids:
        return True
    allowed = active_chunks(member.organization_id, body.document_ids, user_id=member.user_id)
    with tenant_atomic(member.organization_id):
        return allowed.filter(pk__in=ids).count() == len(set(ids))


def checked_lines(member, body, events):
    for event in events:
        ids = event.context_ids if isinstance(event, AnswerData) else event.chunk_ids
        try:
            if not still_permitted(member, body, ids):
                return
        finally:
            connection.close()
        yield event.model_dump_json() + "\n"


@app.get("/healthz")
def health():
    return {"status": "ok"}


@app.get("/readyz")
def ready():
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except Exception as exc:
        raise HTTPException(503, "Database unavailable") from exc
    finally:
        connection.close()
    return {"status": "ready"}


@app.post("/internal/ask/", response_model=AnswerData)
def ask(body: AskRequest, member: Annotated[Membership, Depends(context)]):
    try:
        result = answer_question(
            member.organization_id,
            body.question,
            body.top_k,
            body.document_ids,
            user_id=member.user_id,
        )
        if not still_permitted(member, body, result.context_ids):
            raise HTTPException(403, "Source access changed")
        return result
    finally:
        connection.close()


@app.post("/internal/search/")
def search(body: AskRequest, member: Annotated[Membership, Depends(context)]):
    try:
        chunks, degraded = retrieve(
            member.organization_id,
            body.question,
            body.top_k,
            body.document_ids,
            user_id=member.user_id,
        )
        if not still_permitted(member, body, [c.pk for c in chunks]):
            raise HTTPException(403, "Source access changed")
        return {"results": [citation(c).model_dump() for c in chunks], "degraded": degraded}
    finally:
        connection.close()


@app.get("/internal/openapi.json")
def schema(member: Annotated[Membership, Depends(context)]):
    return app.openapi()


@app.post("/internal/ask/stream/")
def stream_ask(body: AskRequest, member: Annotated[Membership, Depends(context)]):
    try:
        events = answer_events(
            member.organization_id,
            body.question,
            body.top_k,
            body.document_ids,
            user_id=member.user_id,
        )
    finally:
        connection.close()
    return StreamingResponse(
        checked_lines(member, body, events),
        media_type="application/x-ndjson",
    )
