"""Deployment preflight for the connection used by an application process."""

from django.core.management.base import BaseCommand, CommandError
from django.db import connection


class Command(BaseCommand):
    help = "Reject PostgreSQL runtime roles that bypass row security or own application tables."

    def handle(self, **options):
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT rolsuper, rolbypassrls, EXISTS (
                    SELECT 1 FROM pg_class
                    WHERE relkind IN ('r', 'p') AND left(relname, 5) = 'core_'
                      AND pg_table_is_visible(oid)
                      AND pg_has_role(relowner, 'USAGE')
                )
                FROM pg_roles WHERE rolname = current_user
                """
            )
            role = cursor.fetchone()
        if not role or any(role):
            raise CommandError(
                "Unsafe database role. Use a separate runtime role without superuser, "
                "BYPASSRLS or application table ownership."
            )
        self.stdout.write(
            "Runtime role passed the privilege check. Verify RLS policies separately."
        )
