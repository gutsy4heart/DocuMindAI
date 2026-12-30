"""Bootstrap the restricted login in the dedicated local Compose database."""

import os

from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from psycopg import sql


class Command(BaseCommand):
    help = "Provision the local Compose runtime role after schema migrations."

    @transaction.atomic
    def handle(self, **options):
        password = os.environ.get("DEMO_DB_RUNTIME_PASSWORD")
        if not password:
            raise CommandError("Expected the local Compose migration environment.")
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1 FROM pg_roles WHERE rolname = 'documind_runtime'")
            if not cursor.fetchone():
                cursor.execute(
                    sql.SQL(
                        "CREATE ROLE documind_runtime LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE "
                        "NOINHERIT NOBYPASSRLS PASSWORD {}"
                    ).format(sql.Literal(password))
                )
            cursor.execute("""
                SELECT rolsuper OR rolbypassrls OR rolcreatedb OR rolcreaterole OR rolreplication
                    OR EXISTS (SELECT FROM pg_auth_members WHERE member = r.oid)
                FROM pg_roles r WHERE rolname = 'documind_runtime'
            """)
            if cursor.fetchone()[0]:
                raise CommandError("Refusing to use a privileged runtime role.")
            cursor.execute("""
                GRANT USAGE ON SCHEMA public TO documind_runtime;
                GRANT SELECT, INSERT, UPDATE, DELETE ON
                    django_session, core_user, core_organization, core_membership,
                    core_document, core_documentversion, core_documentchunk, core_ingestionjob,
                    core_documentgrant, core_documentcollection, core_documentcollection_documents,
                    core_question, core_answer, core_answer_sources, core_feedback, core_citation,
                    core_pendingobjectdeletion
                TO documind_runtime;
                GRANT SELECT, INSERT, DELETE ON core_auditevent TO documind_runtime;
                GRANT SELECT ON django_migrations, auth_permission, auth_group, auth_group_permissions,
                    core_user_groups, core_user_user_permissions, django_content_type
                TO documind_runtime;
                GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO documind_runtime;
                GRANT EXECUTE ON FUNCTION public.documind_version_org(uuid),
                    public.documind_stale_orgs(timestamptz) TO documind_runtime;
            """)
