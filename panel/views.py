"""Панель администратора: показатели, пользователи, программы, справочники, обращения с сайта, отчёты."""

from datetime import date, timedelta

from django import forms
from django.contrib import messages
from django.db.models import Count, Sum
from django.db.models.functions import TruncMonth
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.decorators import admin_required
from accounts.files import folder_usage
from accounts.models import User
from catalog.models import Program
from crm import documents, services
from crm.models import Deal, DealStage, Lead, Payment, Source
from portal.models import FeedbackMessage


def crumbs(*items):
    return [("Главная", "/"), ("Панель администратора", "/panel/")] + list(items)


class UserAdminForm(forms.ModelForm):
    """Создание и редактирование пользователя администратором (с назначением роли)."""

    password = forms.CharField(
        label="Новый пароль",
        required=False,
        widget=forms.PasswordInput,
        help_text="Оставьте пустым, чтобы не менять",
    )

    class Meta:
        model = User
        fields = [
            "username",
            "last_name",
            "first_name",
            "patronymic",
            "email",
            "phone",
            "position",
            "role",
            "is_active",
        ]

    def save(self, commit=True):
        user = super().save(commit=False)
        if self.cleaned_data.get("password"):
            user.set_password(self.cleaned_data["password"])
        if commit:
            user.save()
        return user


class ProgramForm(forms.ModelForm):
    class Meta:
        model = Program
        fields = [
            "category",
            "title",
            "slug",
            "short_description",
            "description",
            "study_format",
            "hours",
            "duration_weeks",
            "price",
            "start_date",
            "seats",
            "document",
            "is_active",
        ]
        widgets = {
            "start_date": forms.DateInput(attrs={"type": "date"}),
            "description": forms.Textarea(attrs={"rows": 5}),
        }


class SourceForm(forms.ModelForm):
    class Meta:
        model = Source
        fields = ["name", "code", "monthly_cost", "is_active"]


class StageForm(forms.ModelForm):
    class Meta:
        model = DealStage
        fields = [
            "name",
            "sort_order",
            "probability",
            "is_final",
            "is_success",
            "color",
        ]
        widgets = {"color": forms.TextInput(attrs={"type": "color"})}


@admin_required
def dashboard(request):
    """Сводные показатели продаж для руководства."""
    stats = services.funnel_stats()
    monthly = (
        Deal.objects.filter(stage__is_success=True, closed_at__isnull=False)
        .annotate(m=TruncMonth("closed_at"))
        .values("m")
        .annotate(total=Sum("amount"), n=Count("id"))
        .order_by("m")
    )
    ctx = {
        "stats": stats,
        "monthly": list(monthly),
        "leads_total": Lead.objects.count(),
        "leads_new": Lead.objects.filter(status=Lead.Status.NEW).count(),
        "debt": (
            Payment.objects.filter(status__in=["planned", "overdue"]).aggregate(
                s=Sum("amount")
            )["s"]
            or 0
        ),
        "feedback_new": FeedbackMessage.objects.filter(is_processed=False).count(),
        "managers": services.manager_stats(),
        "breadcrumbs": crumbs(("Показатели", None)),
    }
    return render(request, "panel/dashboard.html", ctx)


@admin_required
def users(request):
    role = request.GET.get("role", "")
    qs = User.objects.all()
    if role:
        qs = qs.filter(role=role)
    return render(
        request,
        "panel/users.html",
        {
            "users": qs,
            "role": role,
            "roles": User.Role.choices,
            "breadcrumbs": crumbs(("Пользователи", None)),
        },
    )


@admin_required
def user_edit(request, pk=None):
    obj = get_object_or_404(User, pk=pk) if pk else None
    form = UserAdminForm(request.POST or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Пользователь сохранён")
        return redirect("panel:users")
    return render(
        request,
        "panel/form.html",
        {
            "form": form,
            "title": "Пользователь",
            "breadcrumbs": crumbs(
                ("Пользователи", "/panel/users/"), ("Редактирование", None)
            ),
        },
    )


@admin_required
def programs(request):
    qs = Program.objects.select_related("category").annotate(n_deals=Count("deals"))
    return render(
        request,
        "panel/programs.html",
        {"programs": qs, "breadcrumbs": crumbs(("Программы", None))},
    )


@admin_required
def program_edit(request, pk=None):
    obj = get_object_or_404(Program, pk=pk) if pk else None
    form = ProgramForm(request.POST or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Программа сохранена")
        return redirect("panel:programs")
    return render(
        request,
        "panel/form.html",
        {
            "form": form,
            "title": "Программа",
            "breadcrumbs": crumbs(
                ("Программы", "/panel/programs/"), ("Редактирование", None)
            ),
        },
    )


@admin_required
def directories(request):
    """Справочники: каналы привлечения и этапы воронки (настройки системы)."""
    src_form = SourceForm(
        request.POST if "add_source" in request.POST else None, prefix="src"
    )
    st_form = StageForm(
        request.POST if "add_stage" in request.POST else None, prefix="st"
    )
    if request.method == "POST":
        for form in (src_form, st_form):
            if form.is_bound and form.is_valid():
                form.save()
                messages.success(request, "Запись добавлена")
                return redirect("panel:directories")
    return render(
        request,
        "panel/directories.html",
        {
            "sources": Source.objects.all(),
            "stages": DealStage.objects.all(),
            "src_form": src_form,
            "st_form": st_form,
            "media": folder_usage(),
            "breadcrumbs": crumbs(("Справочники", None)),
        },
    )


@admin_required
def feedback(request):
    if request.method == "POST":
        FeedbackMessage.objects.filter(pk=request.POST.get("msg")).update(
            is_processed=True
        )
        return redirect("panel:feedback")
    return render(
        request,
        "panel/feedback.html",
        {
            "items": FeedbackMessage.objects.all()[:100],
            "breadcrumbs": crumbs(("Обратная связь", None)),
        },
    )


def _period(request):
    """Период отчёта из параметров запроса, по умолчанию - последние 90 дней."""
    today = timezone.localdate()
    try:
        d1 = date.fromisoformat(request.GET.get("from", ""))
    except ValueError:
        d1 = today - timedelta(days=90)
    try:
        d2 = date.fromisoformat(request.GET.get("to", ""))
    except ValueError:
        d2 = today
    return d1, d2


@admin_required
def reports(request):
    """Отчёты: воронка, каналы, менеджеры, дебиторская задолженность; выгрузка в .xlsx и .docx."""
    d1, d2 = _period(request)
    funnel = services.funnel_stats(d1, d2)
    sources = services.source_stats()
    managers = services.manager_stats()
    kind, fmt = request.GET.get("kind"), request.GET.get("format")
    if kind and fmt in ("xlsx", "docx"):
        if kind == "funnel":
            title = f"Воронка продаж за {d1:%d.%m.%Y}-{d2:%d.%m.%Y}"
            headers = ["Этап", "Сделок", "Сумма, руб."]
            rows = [
                (r["stage"].name, r["count"], float(r["amount"]))
                for r in funnel["by_stage"]
            ]
        elif kind == "sources":
            title = "Эффективность каналов привлечения"
            headers = [
                "Канал",
                "Обращений",
                "Продаж",
                "Выручка, руб.",
                "Затраты на продажу, руб.",
            ]
            rows = [
                (
                    r["source"].name,
                    r["leads"],
                    r["won"],
                    float(r["revenue"]),
                    float(r["cost_per_sale"]) if r["cost_per_sale"] else "-",
                )
                for r in sources
            ]
        elif kind == "debts":
            title = "Ожидаемые и просроченные платежи"
            headers = ["Договор", "Клиент", "Срок", "Сумма, руб.", "Статус"]
            rows = [
                (
                    p.contract.number,
                    p.contract.deal.client.full_name,
                    p.due_date.strftime("%d.%m.%Y"),
                    float(p.amount),
                    p.get_status_display(),
                )
                for p in Payment.objects.exclude(status="paid").select_related(
                    "contract__deal__client"
                )
            ]
        else:
            title = "Результаты менеджеров"
            headers = [
                "Менеджер",
                "Сделок в работе",
                "Выиграно",
                "Выручка, руб.",
                "Реакция, мин",
                "Просрочено задач",
            ]
            rows = [
                (
                    str(r["manager"]),
                    r["open"],
                    r["won"],
                    float(r["revenue"]),
                    r["reaction"] or "-",
                    r["overdue"],
                )
                for r in managers
            ]
        filename = f"report_{kind}.{fmt}"
        if fmt == "xlsx":
            return documents.table_xlsx(title, headers, rows, filename)
        return documents.report_docx(title, headers, rows, filename)
    ctx = {
        "d1": d1,
        "d2": d2,
        "funnel": funnel,
        "sources": sources,
        "managers": managers,
        "breadcrumbs": crumbs(("Отчёты", None)),
    }
    return render(request, "panel/reports.html", ctx)
