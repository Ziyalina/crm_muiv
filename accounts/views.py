"""Вход, регистрация и профиль пользователя. Личный кабинет клиента развивается на этапе ВКР."""
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from accounts.forms import ProfileForm, RegisterForm
from crm.models import Client, Source


def crumbs(*items):
    return [("Главная", "/"), ("Профиль", "/accounts/profile/")] + list(items)


def register(request):
    """Регистрация клиента: создаётся учётная запись и карточка клиента в CRM."""
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        Client.objects.get_or_create(
            phone=user.phone,
            defaults={"full_name": user.full_name(), "email": user.email, "user": user,
                      "source": Source.objects.filter(code="site").first()})
        Client.objects.filter(phone=user.phone, user__isnull=True).update(user=user)
        login(request, user)
        messages.success(request, "Регистрация завершена. Добро пожаловать в личный кабинет!")
        return redirect("accounts:profile")
    return render(request, "accounts/register.html",
                  {"form": form, "breadcrumbs": [("Главная", "/"), ("Регистрация", None)]})


@login_required
def after_login(request):
    """Перенаправление после входа в зависимости от роли."""
    user = request.user
    if user.is_admin_role:
        return redirect("crm:dashboard")
    if user.is_manager_role:
        return redirect("crm:dashboard")
    return redirect("accounts:profile")


@login_required
def profile(request):
    """Редактирование профиля (доступно всем ролям)."""
    form = ProfileForm(request.POST or None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Профиль сохранён")
        return redirect("accounts:profile")
    return render(request, "accounts/profile.html", {"form": form, "breadcrumbs": crumbs()})
