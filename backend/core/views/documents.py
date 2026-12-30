from django.db import IntegrityError, transaction
from django.db.models import Prefetch
from django.http import FileResponse
from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from packages.processing import DOCUMENT_TYPES

from ..documents import delete_document, dispatch, upload
from ..models import AuditEvent, DocumentCollection, DocumentGrant, DocumentVersion, Organization
from ..policy import accessible_documents, current_membership, request_documents, tenant
from ..storage import object_store
from ..tenancy import WorkspaceView


def version_data(v):
    return {
        "id": str(v.pk),
        "number": v.number,
        "filename": v.filename,
        "size": v.size,
        "checksum": v.checksum,
        "status": v.status,
        "error": v.error,
        "created_at": v.created_at,
        "progress": v.job.progress,
        "embedding_fingerprint": v.embedding_fingerprint,
    }


def library_documents(org, user_id):
    # Django applies the slice per document using a window over revision numbers.
    latest = (
        DocumentVersion.objects.filter(organization=org)
        .select_related("job")
        .order_by("-number")[:1]
    )
    return (
        accessible_documents(org.pk, user_id)
        .select_related("active_version")
        .prefetch_related(Prefetch("versions", queryset=latest, to_attr="latest_versions"))
    )


def document_data(doc, detail=False):
    if detail:
        versions = list(
            doc.versions.filter(organization_id=doc.organization_id).select_related("job")
        )
    else:
        versions = doc.latest_versions
    latest = versions[0] if versions else None
    data = {
        "id": str(doc.pk),
        "title": doc.title,
        "restricted": doc.restricted,
        "created_at": doc.created_at,
        "active_version": doc.active_version.number if doc.active_version else None,
        "latest_version": version_data(latest) if latest else None,
    }
    if detail:
        data["versions"] = [version_data(v) for v in versions]
    return data


class UploadAction(WorkspaceView):
    @property
    def throttle_scope(self):
        return "upload" if self.request.method == "POST" else None


class Documents(UploadAction):
    def get(self, request):
        org = tenant(request)
        docs = library_documents(org, request.user.pk)
        query = request.query_params.get("q", "")[:200]
        if query:
            docs = docs.filter(title__icontains=query)
        return Response([document_data(doc) for doc in docs[:100]])

    def post(self, request):
        org = tenant(request, ["owner", "editor"])
        if "file" not in request.FILES:
            raise ValidationError("Choose a file to upload.")
        restricted = serializers.BooleanField().run_validation(
            request.data.get("restricted", False)
        )
        if restricted:
            tenant(request, ["owner"])
        document, duplicate = upload(
            org, request.user, request.FILES["file"], restricted=restricted
        )
        return Response(
            {**document_data(document, True), "deduplicated": duplicate},
            status=200 if duplicate else 201,
        )


class DocumentDetail(WorkspaceView):
    def get(self, request, document_id):
        doc = get_object_or_404(request_documents(request), pk=document_id)
        can_write = (
            accessible_documents(doc.organization_id, request.user.pk, write=True)
            .filter(pk=doc.pk)
            .exists()
        )
        return Response({**document_data(doc, True), "can_write": can_write})

    @transaction.atomic
    def delete(self, request, document_id):
        org = tenant(request, ["owner", "editor"])
        Organization.objects.select_for_update().get(pk=org.pk)
        doc = get_object_or_404(
            accessible_documents(org.pk, request.user.pk, write=True).select_for_update(),
            pk=document_id,
        )
        delete_document(doc, actor=request.user)
        return Response(status=204)


class Versions(UploadAction):
    def post(self, request, document_id):
        org = tenant(request, ["owner", "editor"])
        doc = get_object_or_404(
            accessible_documents(org.pk, request.user.pk, write=True), pk=document_id
        )
        if "file" not in request.FILES:
            raise ValidationError("Choose a file to upload.")
        doc, duplicate = upload(org, request.user, request.FILES["file"], doc)
        return Response(
            {**document_data(doc, True), "deduplicated": duplicate},
            status=200 if duplicate else 201,
        )


class Status(UploadAction):
    def get(self, request, document_id):
        doc = get_object_or_404(request_documents(request), pk=document_id)
        return Response(document_data(doc, True))

    @transaction.atomic
    def post(self, request, document_id):
        org = tenant(request, ["owner", "editor"])
        Organization.objects.select_for_update().get(pk=org.pk)
        doc = get_object_or_404(
            accessible_documents(org.pk, request.user.pk, write=True).select_for_update(),
            pk=document_id,
        )
        with transaction.atomic():
            version = doc.versions.select_for_update().order_by("-number").first()
            if not version or version.status != "FAILED":
                raise ValidationError("Only a failed version can be retried.")
            version.status = "QUEUED"
            version.error = ""
            version.save(update_fields=["status", "error"])
            job = version.job
            job.requested_by = request.user
            job.attempts = 0
            job.progress = 0
            job.save()
            transaction.on_commit(lambda: dispatch(version.pk))
        return Response({"status": "QUEUED"})


class Download(WorkspaceView):
    def get(self, request, document_id, number):
        org = tenant(request)
        version = get_object_or_404(
            DocumentVersion,
            document_id=document_id,
            document__in=accessible_documents(org.pk, request.user.pk),
            organization=org,
            number=number,
        )
        suffix = version.filename.rsplit(".", 1)[-1].lower()
        try:
            stream = object_store().open(version.storage_key)
        except OSError:
            return Response(
                {
                    "error": "Source file unavailable. Please retry later.",
                    "request_id": request.request_id,
                },
                status=503,
                headers={"Cache-Control": "private, no-store"},
            )
        AuditEvent.objects.create(
            organization=org, actor=request.user, action="version.download", document_id=document_id
        )
        response = FileResponse(
            stream,
            content_type=DOCUMENT_TYPES.get(suffix, "application/octet-stream"),
            as_attachment=suffix != "pdf",
            filename=version.filename,
        )
        response["X-Content-Type-Options"] = "nosniff"
        response["Content-Security-Policy"] = "default-src 'none'; sandbox"
        response["Cache-Control"] = "private, no-store"
        return response


class CollectionInput(serializers.Serializer):
    name = serializers.CharField(max_length=80)
    document_ids = serializers.ListField(
        child=serializers.UUIDField(), min_length=1, max_length=100
    )


def collection_data(collection):
    return {
        "id": str(collection.pk),
        "name": collection.name,
        "document_ids": [str(doc.pk) for doc in collection.documents.all()],
    }


class Collections(WorkspaceView):
    def get(self, request):
        member = current_membership(request)
        documents = (
            accessible_documents(member.organization_id, member.user_id)
            .filter(active_version__isnull=False)
            .only("id")
        )
        collections = DocumentCollection.objects.filter(membership=member).prefetch_related(
            Prefetch("documents", queryset=documents)
        )
        return Response([collection_data(collection) for collection in collections])

    @transaction.atomic
    def post(self, request):
        member = current_membership(request)
        serializer = CollectionInput(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        ids = set(data["document_ids"])
        documents = list(
            accessible_documents(member.organization_id, member.user_id)
            .select_for_update()
            .filter(pk__in=ids, organization=member.organization, active_version__isnull=False)
            .order_by("pk")
        )
        if len(documents) != len(ids):
            raise ValidationError("Select indexed documents from this workspace.")
        try:
            collection = DocumentCollection.objects.create(membership=member, name=data["name"])
        except IntegrityError as exc:
            if exc.__cause__.diag.constraint_name != "unique_member_collection_name":
                raise
            raise ValidationError("You already have a collection with this name.") from exc
        collection.documents.add(*documents)
        return Response(collection_data(collection), status=201)


class CollectionDetail(WorkspaceView):
    def delete(self, request, collection_id):
        collection = get_object_or_404(
            DocumentCollection, membership=current_membership(request), pk=collection_id
        )
        collection.delete()
        return Response(status=204)


class GrantInput(serializers.Serializer):
    user_id = serializers.IntegerField(min_value=1)
    can_write = serializers.BooleanField()


class AccessInput(serializers.Serializer):
    restricted = serializers.BooleanField()
    grants = GrantInput(many=True, max_length=500)


class DocumentAccess(WorkspaceView):
    def get(self, request, document_id):
        org = tenant(request, ["owner"])
        doc = get_object_or_404(org.documents, pk=document_id)
        return Response(
            {
                "restricted": doc.restricted,
                "grants": [
                    {"user_id": grant.membership.user_id, "can_write": grant.can_write}
                    for grant in doc.grants.filter(membership__organization=org).select_related(
                        "membership"
                    )
                ],
            }
        )

    @transaction.atomic
    def put(self, request, document_id):
        org = tenant(request, ["owner"])
        Organization.objects.select_for_update().get(pk=org.pk)
        tenant(request, ["owner"])
        doc = get_object_or_404(org.documents.select_for_update(), pk=document_id)
        serializer = AccessInput(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        grants = data["grants"]
        members = {
            m.user_id: m for m in org.memberships.filter(user_id__in=[g["user_id"] for g in grants])
        }
        if (grants and not data["restricted"]) or len(members) != len(grants):
            raise ValidationError("Select distinct workspace members for restricted documents.")
        for grant in grants:
            role = members[grant["user_id"]].role
            if role == "owner" or (grant["can_write"] and role != "editor"):
                raise ValidationError("Access conflicts with the workspace role.")
        doc.restricted = data["restricted"]
        doc.save(update_fields=["restricted"])
        doc.grants.all().delete()
        DocumentGrant.objects.bulk_create(
            [
                DocumentGrant(
                    document=doc, membership=members[g["user_id"]], can_write=g["can_write"]
                )
                for g in grants
            ]
        )
        AuditEvent.objects.create(
            organization=org,
            actor=request.user,
            action="access.restrict" if doc.restricted else "access.share",
            document_id=doc.pk,
        )
        return Response(data)
