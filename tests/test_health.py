from unittest.mock import patch

import pytest
from django.test import Client


def test_liveness_does_not_need_dependencies():
    response = Client().get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.django_db
def test_readiness_checks_database_and_redis():
    response = Client().get("/readyz")
    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


@pytest.mark.django_db
@pytest.mark.parametrize("dependency", ["connection.cursor", "Redis.from_url"])
def test_readiness_failure_keeps_details_private(dependency):
    with patch(f"backend.core.views.health.{dependency}", side_effect=OSError("private detail")):
        response = Client().get("/readyz")
    assert response.status_code == 503
    assert response.json() == {"status": "unavailable"}
