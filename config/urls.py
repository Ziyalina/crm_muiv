"""Корневые маршруты веб-сервиса."""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("django-admin/", admin.site.urls),          # служебная админка Django (резерв)
    path("accounts/", include("accounts.urls")),       # вход, регистрация, профиль
    path("crm/", include("crm.urls")),                 # рабочее место менеджера
    path("panel/", include("panel.urls")),             # панель администратора
    path("", include("portal.urls")),                  # публичная часть
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

handler403 = "portal.errors.forbidden"
handler404 = "portal.errors.not_found"
