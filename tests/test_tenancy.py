from uuid import uuid4

import pytest
from django.db import connection, transaction

from backend.core.tenancy import tenant_atomic

pytestmark = pytest.mark.django_db(transaction=True)


def current_scope():
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT current_setting('documind.tenant', true), "
            "current_setting('documind.directory_user', true)"
        )
        return tuple(value or "" for value in cursor.fetchone())


def test_savepoint_restores_scope_and_rejects_switch():
    org = uuid4()
    with transaction.atomic():
        with tenant_atomic(org):
            with pytest.raises(ValueError), tenant_atomic(uuid4()):
                pytest.fail("workspace switch was accepted")
            with tenant_atomic(org):
                assert current_scope() == (str(org), "")
            assert current_scope() == (str(org), "")
        assert current_scope() == ("", "")
        with tenant_atomic(None, directory_user=12):
            assert current_scope() == ("", "12")
            with pytest.raises(ValueError), tenant_atomic(None, directory_user=13):
                pytest.fail("directory switch was accepted")
        assert current_scope() == ("", "")
    assert current_scope() == ("", "")


def test_context_after_exception_and_connection_reuse():
    with pytest.raises(RuntimeError), tenant_atomic(uuid4()):
        raise RuntimeError("aborted request")
    assert current_scope() == ("", "")
    with pytest.raises(ValueError), tenant_atomic(uuid4(), directory_user=12):
        pytest.fail("combined scope was accepted")
    with tenant_atomic(None):
        assert current_scope() == ("", "")
