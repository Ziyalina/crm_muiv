"""Собственные страницы ошибок 403 и 404 в оформлении сайта."""
from django.shortcuts import render


def forbidden(request, exception=None):
    return render(request, "portal/error.html", {"code": 403, "text": "Недостаточно прав для просмотра страницы."},
                  status=403)


def not_found(request, exception=None):
    return render(request, "portal/error.html", {"code": 404, "text": "Страница не найдена."}, status=404)
