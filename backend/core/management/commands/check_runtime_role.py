"""Deployment preflight for the connection used by an application process."""

from django.apps import apps
from django.core.management.base import BaseCommand, CommandError
from django.db import connection


def tenant_tables():
    # New workspace models, including implicit join tables, must opt into RLS.
    global_tables = {
        "core_user",
        "core_user_groups",
        "core_user_user_permissions",
        "core_evaluationrun",
        "core_pendingobjectdeletion",
    }
    return sorted(
        model._meta.db_table
        for model in apps.get_app_config("core").get_models(include_auto_created=True)
        if model._meta.db_table not in global_tables
    )


class Command(BaseCommand):
    help = "Reject PostgreSQL runtime roles that bypass row security or own application tables."

    def handle(self, **options):
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT rolsuper, rolbypassrls, rolcreaterole, rolcreatedb, rolreplication, EXISTS (
                    SELECT 1 FROM pg_class
                    WHERE relkind IN ('r', 'p') AND left(relname, 5) = 'core_'
                      AND pg_table_is_visible(oid)
                      AND pg_has_role(relowner, 'MEMBER')
                ), EXISTS (
                    SELECT 1 FROM unnest(%s::text[]) AS expected(name)
                    WHERE NOT coalesce(row_security_active(to_regclass('public.' || name)),false)
                )
                FROM pg_roles WHERE rolname = current_user
                """,
                [tenant_tables()],
            )
            role = cursor.fetchone()
        if not role or any(role):
            raise CommandError(
                "Unsafe database role or missing workspace RLS. Check migrations, "
                "role privileges, table ownership and row security."
            )
        self.stdout.write("Runtime role passed. Row security is active on all workspace tables.")
