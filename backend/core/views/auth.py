import uuid

from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from django.middleware.csrf import get_token
from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.authentication import SessionAuthentication
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from ..demo import DEMO_EMAIL, demo_enabled
from ..models import Membership, Organization, User
from ..policy import org_member
from ..tenancy import WorkspaceView, tenant_atomic


class Credentials(serializers.Serializer):
    email = serializers.EmailField(max_length=254)
    password = serializers.CharField(max_length=128, trim_whitespace=False)
    name = serializers.CharField(max_length=150, required=False, default="")


def profile(user):
    return {"id": user.pk, "email": user.email, "name": user.first_name}


def organizations(user):
    with tenant_atomic(None, directory_user=user.pk):
        return [
            {"id": str(m.organization_id), "name": m.organization.name, "role": m.role}
            for m in user.memberships.select_related("organization").order_by(
                "organization__created_at"
            )
        ]


class Csrf(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({"csrfToken": get_token(request), "demo_enabled": demo_enabled()})


class Auth(APIView):
    permission_classes = [AllowAny]
    throttle_scope = "auth"
    action = "login"

    def post(self, request):
        # DRF skips CSRF for anonymous sessions; login/register must enforce it explicitly.
        SessionAuthentication().enforce_csrf(request)
        serializer = Credentials(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        email = data["email"].lower()
        if self.action == "register":
            if email == DEMO_EMAIL:
                raise ValidationError("This email address is reserved.")
            user = User(email=email, username=uuid.uuid4().hex, first_name=data["name"])
            try:
                validate_password(data["password"], user)
            except DjangoValidationError as exc:
                raise ValidationError({"password": exc.messages}) from exc
            try:
                with transaction.atomic():
                    user.set_password(data["password"])
                    user.save()
            except IntegrityError as exc:
                raise ValidationError("An account with this email already exists.") from exc
        else:
            candidate = User.objects.filter(email__iexact=email).first()
            user = authenticate(
                request,
                username=candidate.username if candidate else "__missing__",
                password=data["password"],
            )
            if user is None:
                raise ValidationError("Invalid email or password.")
        login(request, user)
        with tenant_atomic(None, directory_user=user.pk):
            membership = user.memberships.order_by("pk").first()
        if membership:
            request.session["organization_id"] = str(membership.organization_id)
        return Response(
            {"user": profile(user), "csrfToken": get_token(request)},
            status=201 if self.action == "register" else 200,
        )


class Logout(APIView):
    def post(self, request):
        logout(request)
        return Response({"ok": True})


class Me(APIView):
    def get(self, request):
        memberships = organizations(request.user)
        active = request.session.get("organization_id")
        if active not in {item["id"] for item in memberships}:
            active = memberships[0]["id"] if memberships else None
            if active:
                request.session["organization_id"] = active
            else:
                request.session.pop("organization_id", None)
        return Response(
            {
                "user": profile(request.user),
                "organizations": memberships,
                "active_organization": active,
            }
        )

    def patch(self, request):
        class Name(serializers.Serializer):
            name = serializers.CharField(max_length=150)

        data = Name(data=request.data)
        data.is_valid(raise_exception=True)
        request.user.first_name = data.validated_data["name"]
        request.user.save(update_fields=["first_name"])
        return Response(profile(request.user))


class Organizations(APIView):
    def get(self, request):
        return Response(organizations(request.user))

    def post(self, request):
        class Name(serializers.Serializer):
            name = serializers.CharField(max_length=120)

        data = Name(data=request.data)
        data.is_valid(raise_exception=True)
        org_id = uuid.uuid4()
        with tenant_atomic(org_id):
            org = Organization.objects.create(id=org_id, name=data.validated_data["name"])
            Membership.objects.create(organization=org, user=request.user, role="owner")
        request.session["organization_id"] = str(org.pk)
        return Response({"id": str(org.pk), "name": org.name, "role": "owner"}, status=201)


class OrganizationDetail(WorkspaceView):
    def post(self, request, organization_id):
        org = org_member(request, organization_id)
        request.session["organization_id"] = str(org.pk)
        return Response({"id": str(org.pk)})

    @transaction.atomic
    def patch(self, request, organization_id):
        org = org_member(request, organization_id, owner=True)
        name = serializers.CharField(max_length=120).run_validation(request.data.get("name"))
        org.name = name
        org.save(update_fields=["name"])
        return Response({"id": str(org.pk), "name": org.name})

    @transaction.atomic
    def delete(self, request, organization_id):
        from ..documents import delete_organization

        org = org_member(request, organization_id, owner=True)
        delete_organization(org)
        if request.session.get("organization_id") == str(organization_id):
            request.session.pop("organization_id", None)
        return Response(status=204)


class Members(WorkspaceView):
    def get(self, request, organization_id):
        org = org_member(request, organization_id)
        return Response(
            [
                {"id": m.user_id, "name": m.user.first_name, "email": m.user.email, "role": m.role}
                for m in org.memberships.select_related("user")
            ]
        )

    def post(self, request, organization_id):
        class MemberInput(serializers.Serializer):
            email = serializers.EmailField()
            role = serializers.ChoiceField(choices=["owner", "editor", "viewer"])

        data = MemberInput(data=request.data)
        data.is_valid(raise_exception=True)
        with transaction.atomic():
            org = org_member(request, organization_id, owner=True)
            user = get_object_or_404(User, email__iexact=data.validated_data["email"])
            membership = Membership.objects.filter(organization=org, user=user).first()
            if (
                membership
                and membership.role == "owner"
                and data.validated_data["role"] != "owner"
                and org.memberships.filter(role="owner").count() == 1
            ):
                raise ValidationError("An organization must retain at least one owner.")
            Membership.objects.update_or_create(
                organization=org, user=user, defaults={"role": data.validated_data["role"]}
            )
        return Response({"ok": True})


class MemberDetail(WorkspaceView):
    def delete(self, request, organization_id, user_id):
        with transaction.atomic():
            org = org_member(request, organization_id, owner=True)
            membership = get_object_or_404(Membership, organization=org, user_id=user_id)
            if membership.role == "owner" and org.memberships.filter(role="owner").count() == 1:
                raise ValidationError("An organization must retain at least one owner.")
            membership.delete()
        return Response(status=204)
