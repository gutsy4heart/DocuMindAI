"""Limit workspace discovery to the signed-in user's own memberships."""

from django.db import migrations

TENANT = "NULLIF(current_setting('documind.tenant', true), '')::uuid"
ACTOR = "NULLIF(current_setting('documind.directory_user', true), '')::bigint"


class Migration(migrations.Migration):
    dependencies = [("core", "0008_tenant_rls")]
    operations = [
        migrations.RunSQL(
            f"""
            ALTER TABLE public.core_membership ENABLE ROW LEVEL SECURITY;
            CREATE POLICY workspace ON public.core_membership
                USING (organization_id = {TENANT}) WITH CHECK (organization_id = {TENANT});
            CREATE POLICY directory ON public.core_membership FOR SELECT
                USING ({TENANT} IS NULL AND user_id = {ACTOR});
            ALTER TABLE public.core_organization ENABLE ROW LEVEL SECURITY;
            CREATE POLICY workspace ON public.core_organization
                USING (id = {TENANT}) WITH CHECK (id = {TENANT});
            CREATE POLICY directory ON public.core_organization FOR SELECT
                USING ({TENANT} IS NULL AND id IN (
                    SELECT organization_id FROM public.core_membership WHERE user_id = {ACTOR}
                ));
            """,
            """
            DROP POLICY directory ON public.core_organization;
            DROP POLICY workspace ON public.core_organization;
            ALTER TABLE public.core_organization DISABLE ROW LEVEL SECURITY;
            DROP POLICY directory ON public.core_membership;
            DROP POLICY workspace ON public.core_membership;
            ALTER TABLE public.core_membership DISABLE ROW LEVEL SECURITY;
            """,
        )
    ]
