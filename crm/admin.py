"""Регистрация моделей в служебной админке Django (резервный доступ администратора БД)."""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from accounts.models import User
from catalog.models import Program, ProgramCategory
from crm.models import Activity, Attachment, Client, Contract, Deal, DealStage, Lead, Payment, Source, Task
from portal.models import Article, Faq, FeedbackMessage


@admin.register(User)
class CrmUserAdmin(UserAdmin):
    list_display = ("username", "last_name", "first_name", "role", "is_active")
    list_filter = ("role", "is_active")
    fieldsets = UserAdmin.fieldsets + (("CRM", {"fields": ("role", "phone", "position", "patronymic")}),)


@admin.register(Deal)
class DealAdmin(admin.ModelAdmin):
    list_display = ("title", "client", "stage", "manager", "amount", "updated_at")
    list_filter = ("stage", "manager")
    search_fields = ("title", "client__full_name")


@admin.register(Lead)
class LeadAdmin(admin.ModelAdmin):
    list_display = ("name", "phone", "program", "source", "status", "manager", "created_at")
    list_filter = ("status", "source")


for model in (ProgramCategory, Program, Source, DealStage, Client, Activity, Task, Contract, Payment, Attachment,
              Article, Faq, FeedbackMessage):
    admin.site.register(model)
