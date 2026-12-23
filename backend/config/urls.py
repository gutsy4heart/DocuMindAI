from django.contrib import admin
from django.urls import include, path

from backend.core.views.health import health, ready

urlpatterns = [path("healthz", health), path("readyz", ready), path("admin/", admin.site.urls)]

urlpatterns += [path("api/v1/", include("backend.core.urls"))]
