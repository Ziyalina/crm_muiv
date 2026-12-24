"""Маршруты панели администратора."""
from django.urls import path

from panel import views

app_name = "panel"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
]
