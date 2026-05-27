from django.urls import path

from api import views

urlpatterns = [
    path("auth/csrf/", views.CsrfView.as_view(), name="csrf"),
    path("auth/login/", views.LoginView.as_view(), name="login"),
    path("auth/logout/", views.LogoutView.as_view(), name="logout"),
    path("auth/me/", views.MeView.as_view(), name="me"),
    path("data-sources/", views.DataSourceListView.as_view(), name="data-sources"),
    path("ingestion-runs/", views.IngestionRunListView.as_view(), name="ingestion-runs"),
    path("upload/", views.UploadCSVView.as_view(), name="upload"),
    path("dashboard/", views.DashboardView.as_view(), name="dashboard"),
    path("activities/", views.ActivityListView.as_view(), name="activities"),
    path("activities/<int:pk>/", views.ActivityDetailView.as_view(), name="activity-detail"),
    path(
        "activities/<int:pk>/review/",
        views.ActivityReviewView.as_view(),
        name="activity-review",
    ),
    path(
        "activities/<int:pk>/audit/",
        views.ActivityAuditTrailView.as_view(),
        name="activity-audit",
    ),
]
