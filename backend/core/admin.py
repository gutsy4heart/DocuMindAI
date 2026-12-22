from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import (
    Answer,
    Document,
    DocumentVersion,
    EvaluationRun,
    IngestionJob,
    Membership,
    Organization,
    Question,
    User,
)

admin.site.register(User, UserAdmin)
for model in [
    Organization,
    Membership,
    Document,
    DocumentVersion,
    IngestionJob,
    Question,
    Answer,
    EvaluationRun,
]:
    admin.site.register(model)
