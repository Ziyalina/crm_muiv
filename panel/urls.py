"""Маршруты панели администратора."""
from django.urls import path

from panel import views

app_name = "panel"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("users/", views.users, name="users"),
    path("users/new/", views.user_edit, name="user_create"),
    path("users/<int:pk>/", views.user_edit, name="user_edit"),
    path("programs/", views.programs, name="programs"),
    path("programs/new/", views.program_edit, name="program_create"),
    path("programs/<int:pk>/", views.program_edit, name="program_edit"),
    path("directories/", views.directories, name="directories"),
    path("feedback/", views.feedback, name="feedback"),
    path("reports/", views.reports, name="reports"),
]
