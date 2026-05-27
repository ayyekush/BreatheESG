from django.urls import path

from core import views

urlpatterns = [
    path("auth/csrf/", views.csrf),
    path("auth/login/", views.AuthLoginView.as_view()),
    path("auth/logout/", views.AuthLogoutView.as_view()),
    path("auth/me/", views.AuthMeView.as_view()),
    path("data-sources/", views.DataSourceListView.as_view()),
    path("ingestion/upload/", views.IngestionUploadView.as_view()),
    path("ingestion/runs/", views.IngestionRunListView.as_view()),
    path("dashboard/", views.DashboardView.as_view()),
    path("activities/", views.ActivityListView.as_view()),
    path("activities/<int:pk>/", views.ActivityDetailView.as_view()),
    path("activities/<int:pk>/review/", views.ActivityReviewView.as_view()),
]
