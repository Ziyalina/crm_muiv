"""Маршруты рабочего места менеджера."""
from django.urls import path

from crm import views

app_name = "crm"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("leads/", views.lead_list, name="leads"),
    path("leads/new/", views.lead_create, name="lead_create"),
    path("leads/<int:pk>/", views.lead_detail, name="lead_detail"),
    path("deals/", views.deal_board, name="deals"),
    path("deals/new/", views.deal_create, name="deal_create"),
    path("deals/<int:pk>/", views.deal_detail, name="deal_detail"),
    path("deals/<int:pk>/move/", views.deal_move, name="deal_move"),
    path("clients/", views.client_list, name="clients"),
    path("clients/new/", views.client_edit, name="client_create"),
    path("clients/<int:pk>/", views.client_detail, name="client_detail"),
    path("clients/<int:pk>/edit/", views.client_edit, name="client_edit"),
    path("tasks/", views.task_list, name="tasks"),
    path("contracts/<int:pk>/docx/", views.contract_download, name="contract_docx"),
    path("payments/<int:pk>/paid/", views.payment_mark, name="payment_mark"),
    path("contracts/", views.contract_list, name="contracts"),
]
