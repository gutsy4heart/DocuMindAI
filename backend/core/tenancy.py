"""PostgreSQL scope for one unit of database work."""

from contextlib import contextmanager
from uuid import UUID

from django.db import connection, transaction
from rest_framework.views import APIView


@contextmanager
def tenant_atomic(organization_id, *, directory_user=None):
    tenant = str(UUID(str(organization_id))) if organization_id else ""
    nested = connection.in_atomic_block
    with transaction.atomic():
        directory = str(int(directory_user)) if directory_user is not None else ""
        if tenant and directory:
            raise ValueError("Directory access cannot be combined with a workspace")
        with connection.cursor() as cursor:
            if nested:
                cursor.execute(
                    "SELECT current_setting('documind.tenant', true), current_setting('documind.directory_user', true)"
                )
                previous, actor = [value or "" for value in cursor.fetchone()]
                if (previous and previous != tenant) or (actor and actor != directory):
                    raise ValueError("Cannot change workspace within a transaction")
            cursor.execute(
                "SELECT set_config('documind.tenant', %s, true), set_config('documind.directory_user', %s, true)",
                [tenant, directory],
            )
        yield
        # A released savepoint does not undo SET LOCAL. Restore the parent
        # explicitly on success. Rollback handles exceptions and failed writes.
        if nested and not connection.needs_rollback:
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT set_config('documind.tenant', %s, true), set_config('documind.directory_user', %s, true)",
                    [previous, actor],
                )


def version_organization(version_id):
    with connection.cursor() as cursor:
        cursor.execute("SELECT public.documind_version_org(%s)", [version_id])
        return cursor.fetchone()[0]


class WorkspaceView(APIView):
    """For non-streaming views using the URL or session workspace."""

    def dispatch(self, request, *args, **kwargs):
        organization = kwargs.get("organization_id", request.session.get("organization_id"))
        with tenant_atomic(organization):
            response = super().dispatch(request, *args, **kwargs)
            if response.status_code >= 400:
                transaction.set_rollback(True)
            return response
