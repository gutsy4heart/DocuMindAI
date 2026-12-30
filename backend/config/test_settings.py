"""Only pytest needs credentials capable of creating the disposable test database."""

import os

import dj_database_url

from .settings import *  # noqa: F403

DATABASES = {
    "default": dj_database_url.parse(
        os.getenv(
            "TEST_DATABASE_URL", "postgresql://documind:dev-password@localhost:55432/documind"
        )
    )
}
