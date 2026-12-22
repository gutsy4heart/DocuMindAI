import json
import logging
import time
import uuid

logger = logging.getLogger("documind.requests")


class RequestLogMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.request_id = str(uuid.uuid4())
        start = time.monotonic()
        response = self.get_response(request)
        response["X-Request-ID"] = request.request_id
        logger.info(
            json.dumps(
                {
                    "request_id": request.request_id,
                    "organization_id": getattr(request, "session", {}).get("organization_id"),
                    "method": request.method,
                    "status": response.status_code,
                    "latency_ms": round((time.monotonic() - start) * 1000),
                }
            )
        )
        return response
