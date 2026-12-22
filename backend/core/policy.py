from django.shortcuts import get_object_or_404
from rest_framework.exceptions import PermissionDenied

from .models import Membership, Organization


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
    organization = get_object_or_404(
        Organization, pk=organization_id, memberships__user=request.user
    )
    if (
        owner
        and not Membership.objects.filter(
            organization=organization, user=request.user, role="owner"
        ).exists()
    ):
        raise PermissionDenied("Only owners can manage this organization.")
    return organization
