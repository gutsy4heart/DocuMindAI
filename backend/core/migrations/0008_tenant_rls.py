"""Tenant isolation for content tables. Identity and routing are separate."""

from django.db import migrations

TENANT = "NULLIF(current_setting('documind.tenant', true), '')::uuid"
DIRECT = f"organization_id = {TENANT}"


def parent(column, table, *, directory=False):
    # Parent policies are applied transitively. Always qualify the outer column
    # if the parent could introduce a column with the same name.
    where = f" WHERE organization_id = {TENANT}" if directory else ""
    return f"{column} IN (SELECT id FROM public.core_{table}{where})"


membership = parent("membership_id", "membership", directory=True)
document = parent("document_id", "document")
version = parent("version_id", "documentversion")
answer = parent("answer_id", "answer")
POLICIES = {
    "document": DIRECT,
    "auditevent": DIRECT,
    "question": DIRECT,
    "documentgrant": f"{document} AND {membership}",
    "documentcollection": membership,
    "documentcollection_documents": f"{parent('documentcollection_id', 'documentcollection')} AND {document}",
    "documentversion": f"{DIRECT} AND {document}",
    "documentchunk": f"{DIRECT} AND {version}",
    "ingestionjob": version,
    "answer": parent("question_id", "question"),
    "answer_sources": f"{answer} AND {document}",
    "citation": f"{answer} AND {parent('chunk_id', 'documentchunk')}",
    "feedback": answer,
}

# The worker receives only a version UUID. These owner functions expose routing
# identifiers, never filenames, storage keys, document content or user data.
ROUTING = """
CREATE FUNCTION public.documind_version_org(uuid) RETURNS uuid
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog
AS $$ SELECT organization_id FROM public.core_documentversion WHERE id = $1 $$;
REVOKE ALL ON FUNCTION public.documind_version_org(uuid) FROM PUBLIC;

CREATE FUNCTION public.documind_stale_orgs(timestamptz) RETURNS SETOF uuid
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog
AS $$
    SELECT v.organization_id
    FROM public.core_ingestionjob j JOIN public.core_documentversion v ON v.id = j.version_id
    WHERE j.updated_at < $1 AND v.status IN ('QUEUED', 'UPLOADED', 'PROCESSING')
    GROUP BY v.organization_id ORDER BY min(j.updated_at)
$$;
REVOKE ALL ON FUNCTION public.documind_stale_orgs(timestamptz) FROM PUBLIC;
"""


class Migration(migrations.Migration):
    dependencies = [("core", "0007_answer_sources")]
    operations = [
        migrations.RunSQL(
            ROUTING,
            "DROP FUNCTION public.documind_version_org(uuid), public.documind_stale_orgs(timestamptz);",
        ),
        *[
            migrations.RunSQL(
                f"ALTER TABLE public.core_{table} ENABLE ROW LEVEL SECURITY;"
                f"CREATE POLICY workspace ON public.core_{table} "
                f"USING ({expression}) WITH CHECK ({expression});",
                f"DROP POLICY workspace ON public.core_{table};"
                f"ALTER TABLE public.core_{table} DISABLE ROW LEVEL SECURITY;",
            )
            for table, expression in POLICIES.items()
        ],
    ]
