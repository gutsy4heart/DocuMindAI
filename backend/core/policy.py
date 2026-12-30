from django.db.models import Exists, OuterRef, Q
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import PermissionDenied

from .demo import permitted_memberships
from .models import Citation, Document, DocumentGrant, Membership, Organization, Question


def current_membership(request):
    organization_id = request.session.get("organization_id")
    membership = (
        Membership.objects.select_related("organization")
        .filter(user=request.user, organization_id=organization_id)
        .first()
    )
    if membership is None:
        raise PermissionDenied("Select an organization you belong to.")
    return membership


def tenant(request, roles=None):
    membership = current_membership(request)
    if roles and membership.role not in roles:
        raise PermissionDenied("Your role does not permit this action.")
    return membership.organization


def org_member(request, organization_id, owner=False):
    # Serialize owner mutations before checking the current role.
    organizations = Organization.objects.filter(memberships__user=request.user)
    if owner:
        organizations = organizations.select_for_update(of=("self",))
    organization = get_object_or_404(organizations, pk=organization_id)
    if (
        owner
        and not Membership.objects.filter(
            organization=organization, user=request.user, role="owner"
        ).exists()
    ):
        raise PermissionDenied("Only owners can manage this organization.")
    return organization


def accessible_documents(organization_id, user_id, *, write=False):
    """Intersect live workspace role with document grants before selecting rows."""
    members = permitted_memberships(Membership.objects).filter(
        organization_id=organization_id, user_id=user_id, user__is_active=True
    )
    if write:
        members = members.filter(role__in=["owner", "editor"])
    grants = DocumentGrant.objects.filter(document_id=OuterRef("pk"), membership__in=members)
    if write:
        grants = grants.filter(can_write=True)
    return Document.objects.filter(organization_id=organization_id).filter(
        Exists(members.filter(role="owner"))
        | (Q(restricted=False) & Exists(members))
        | Exists(grants)
    )


def request_documents(request, *, write=False):
    org = tenant(request, ["owner", "editor"] if write else None)
    return accessible_documents(org.pk, request.user.pk, write=write)


def visible_questions(org, user_id):
    # Even a single hidden citation can be paraphrased throughout the answer.
    hidden = Citation.objects.filter(answer__question_id=OuterRef("pk")).exclude(
        chunk__version__document__in=accessible_documents(org.pk, user_id)
    )
    context = Document.objects.filter(generated_answers__question_id=OuterRef("pk"))
    hidden_context = context.exclude(pk__in=accessible_documents(org.pk, user_id))
    citations = Citation.objects.filter(answer__question_id=OuterRef("pk"))
    return Question.objects.filter(organization=org).filter(
        ~Exists(hidden),
        ~Exists(hidden_context),
        Q(answer__isnull=True)
        | Q(answer__insufficient_evidence=True)
        | (Exists(citations) & Exists(context)),
    )
