from django.urls import path

from .views import auth, documents, rag

urlpatterns = [
    path("auth/csrf/", auth.Csrf.as_view()),
    path("auth/register/", auth.Auth.as_view(action="register")),
    path("auth/login/", auth.Auth.as_view()),
    path("auth/logout/", auth.Logout.as_view()),
    path("auth/me/", auth.Me.as_view()),
    path("organizations/", auth.Organizations.as_view()),
    path("organizations/<uuid:organization_id>/", auth.OrganizationDetail.as_view()),
    path("organizations/<uuid:organization_id>/members/", auth.Members.as_view()),
    path(
        "organizations/<uuid:organization_id>/members/<int:user_id>/", auth.MemberDetail.as_view()
    ),
]


urlpatterns += [
    path("collections/", documents.Collections.as_view()),
    path("collections/<uuid:collection_id>/", documents.CollectionDetail.as_view()),
    path("documents/<uuid:document_id>/access/", documents.DocumentAccess.as_view()),
    path("documents/", documents.Documents.as_view()),
    path("documents/<uuid:document_id>/", documents.DocumentDetail.as_view()),
    path("documents/<uuid:document_id>/versions/", documents.Versions.as_view()),
    path("documents/<uuid:document_id>/status/", documents.Status.as_view()),
    path(
        "documents/<uuid:document_id>/versions/<int:number>/download/", documents.Download.as_view()
    ),
]

urlpatterns += [
    path("ask/", rag.Ask.as_view()),
    path("search/", rag.Search.as_view()),
    path("questions/", rag.History.as_view()),
    path("answers/<uuid:answer_id>/feedback/", rag.AnswerFeedback.as_view()),
    path("dashboard/", rag.Dashboard.as_view()),
    path("settings/", rag.Configuration.as_view()),
]
