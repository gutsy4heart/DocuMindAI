"""Keep the shared development identity out of non-demo requests and jobs."""

from django.conf import settings
from django.contrib.auth.backends import ModelBackend

DEMO_USERNAME = "documind-demo-owner"
DEMO_EMAIL = "demo@documind.local"


def demo_enabled() -> bool:
    return settings.DEBUG and settings.AI_MODE == "demo"


def permitted_memberships(memberships):
    if demo_enabled():
        return memberships
    return memberships.exclude(user__username=DEMO_USERNAME)


class WorkspaceBackend(ModelBackend):
    def user_can_authenticate(self, user):
        return super().user_can_authenticate(user) and (
            user.username != DEMO_USERNAME or demo_enabled()
        )
