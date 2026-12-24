"""Вход, регистрация и личный кабинет клиента (6 страниц для роли «клиент»)."""

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.shortcuts import redirect, render

from accounts.decorators import client_required
from accounts.files import validate_upload
from accounts.forms import ProfileForm, RegisterForm, UploadForm
from crm.models import Attachment, Client, Contract, Deal, Payment, Source


def crumbs(*items):
    return [("Главная", "/"), ("Личный кабинет", "/accounts/cabinet/")] + list(items)


def register(request):
    """Регистрация клиента: создаётся учётная запись и карточка клиента в CRM."""
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        Client.objects.get_or_create(
            phone=user.phone,
            defaults={
                "full_name": user.full_name(),
                "email": user.email,
                "user": user,
                "source": Source.objects.filter(code="site").first(),
            },
        )
        Client.objects.filter(phone=user.phone, user__isnull=True).update(user=user)
        login(request, user)
        messages.success(
            request, "Регистрация завершена. Добро пожаловать в личный кабинет!"
        )
        return redirect("accounts:cabinet")
    return render(
        request,
        "accounts/register.html",
        {"form": form, "breadcrumbs": [("Главная", "/"), ("Регистрация", None)]},
    )


@login_required
def after_login(request):
    """Перенаправление после входа в зависимости от роли."""
    user = request.user
    if user.is_admin_role:
        return redirect("panel:dashboard")
    if user.is_manager_role:
        return redirect("crm:dashboard")
    return redirect("accounts:cabinet")


@login_required
def profile(request):
    """Редактирование профиля (доступно всем ролям)."""
    form = ProfileForm(request.POST or None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Профиль сохранён")
        return redirect("accounts:profile")
    return render(
        request,
        "cabinet/profile.html",
        {"form": form, "breadcrumbs": crumbs(("Профиль", None))},
    )


def _client(request):
    """Карточка клиента, связанная с текущим пользователем."""
    return Client.objects.filter(user=request.user).first()


@client_required
def cabinet(request):
    """Главная страница кабинета: сводка по заявкам, договорам и платежам."""
    client = _client(request)
    deals = (
        Deal.objects.filter(client=client).select_related("program", "stage")
        if client
        else []
    )
    ctx = {
        "client": client,
        "deals": deals,
        "next_payment": (
            Payment.objects.filter(
                contract__deal__client=client, status__in=["planned", "overdue"]
            ).first()
            if client
            else None
        ),
        "breadcrumbs": crumbs(),
    }
    return render(request, "cabinet/index.html", ctx)


@client_required
def my_deals(request):
    """Мои заявки на обучение и их статус."""
    client = _client(request)
    deals = (
        Deal.objects.filter(client=client).select_related("program", "stage", "manager")
        if client
        else []
    )
    return render(
        request,
        "cabinet/deals.html",
        {"deals": deals, "breadcrumbs": crumbs(("Мои заявки", None))},
    )


@client_required
def my_contracts(request):
    """Мои договоры с возможностью скачать договор в формате .docx."""
    client = _client(request)
    contracts = (
        Contract.objects.filter(deal__client=client).select_related("deal__program")
        if client
        else []
    )
    return render(
        request,
        "cabinet/contracts.html",
        {"contracts": contracts, "breadcrumbs": crumbs(("Мои договоры", None))},
    )


@client_required
def my_payments(request):
    """График и история платежей."""
    client = _client(request)
    payments = (
        Payment.objects.filter(contract__deal__client=client).select_related("contract")
        if client
        else []
    )
    return render(
        request,
        "cabinet/payments.html",
        {"payments": payments, "breadcrumbs": crumbs(("Платежи", None))},
    )


@client_required
def my_documents(request):
    """Загрузка документов клиентом (доступ к файловой системе сервера)."""
    client = _client(request)
    form = UploadForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid() and client:
        try:
            validate_upload(form.cleaned_data["file"])
        except ValidationError as err:
            form.add_error("file", err)
        else:
            Attachment.objects.create(
                client=client,
                title=form.cleaned_data["title"],
                file=form.cleaned_data["file"],
                uploaded_by=request.user,
            )
            messages.success(request, "Документ загружен")
            return redirect("accounts:documents")
    docs = Attachment.objects.filter(client=client) if client else []
    return render(
        request,
        "cabinet/documents.html",
        {"form": form, "docs": docs, "breadcrumbs": crumbs(("Документы", None))},
    )
