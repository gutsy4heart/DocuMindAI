from django.conf import settings
from django.core import signing
from fastapi import HTTPException

from backend.core.demo import permitted_memberships
from backend.core.models import Membership
from backend.core.tenancy import tenant_atomic

SALT = "documind-internal-v1"


def issue_context(user_id, organization_id):
    return signing.dumps(
        {"user_id": user_id, "organization_id": str(organization_id)},
        key=settings.INTERNAL_SECRET,
        salt=SALT,
    )


def verify_membership(authorization):
    try:
        if not authorization or not authorization.startswith("Bearer "):
            raise ValueError("Missing context")
        data = signing.loads(authorization[7:], key=settings.INTERNAL_SECRET, salt=SALT, max_age=60)
        with tenant_atomic(data["organization_id"]):
            membership = (
                permitted_memberships(Membership.objects)
                .filter(
                    user_id=data["user_id"],
                    organization_id=data["organization_id"],
                    user__is_active=True,
                )
                .first()
            )
        if membership is None:
            raise ValueError("Membership revoked")
        return membership
    except (signing.BadSignature, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(status_code=401, detail="Invalid or expired service context") from exc


def verify_context(authorization):
    return str(verify_membership(authorization).organization_id)
