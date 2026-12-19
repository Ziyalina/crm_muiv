"""Декораторы разграничения доступа по ролям пользователей."""
from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied


def role_required(*roles):
    """Пропускает пользователя, только если его роль входит в перечень roles.

    Суперпользователь Django приравнивается к администратору.
    Неавторизованный пользователь перенаправляется на страницу входа.
    """

    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            user = request.user
            if not user.is_authenticated:
                return redirect_to_login(request.get_full_path())
            if user.is_superuser or user.role in roles:
                return view_func(request, *args, **kwargs)
            # роль не подходит - доступ запрещён (страница 403)
            raise PermissionDenied("Недостаточно прав для просмотра страницы")

        return wrapper

    return decorator


# Готовые сочетания ролей для частых случаев
admin_required = role_required("admin")
staff_required = role_required("admin", "manager")
client_required = role_required("client")
