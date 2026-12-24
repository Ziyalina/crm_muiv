"""Рабочее место менеджера по продажам: обращения, сделки (канбан), клиенты, задачи."""

from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db.models import Q, Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.decorators import role_required, staff_required
from accounts.files import validate_upload
from accounts.forms import UploadForm
from crm import documents, services
from crm.forms import (
    ActivityForm,
    ClientForm,
    DealForm,
    LeadForm,
    LostReasonForm,
    TaskForm,
)
from crm.models import (
    Attachment,
    Client,
    Contract,
    Deal,
    DealStage,
    Lead,
    Payment,
    Task,
)


def crumbs(*items):
    return [("Главная", "/"), ("CRM", "/crm/")] + list(items)


def own(qs, user, field="manager"):
    """Менеджер видит только свои записи, администратор - все."""
    return qs if user.is_admin_role else qs.filter(**{field: user})


def check_owner(obj, user, field="manager"):
    if not user.is_admin_role and getattr(obj, f"{field}_id") != user.id:
        raise PermissionDenied


@staff_required
def dashboard(request):
    """Рабочий стол менеджера: новые обращения, задачи на сегодня, сделки и план."""
    user = request.user
    today = timezone.localdate()
    deals = own(Deal.objects.all(), user)
    ctx = {
        "new_leads": own(Lead.objects.filter(status=Lead.Status.NEW), user)[:8],
        "tasks": own(
            Task.objects.filter(is_done=False), user, "assignee"
        ).select_related("deal", "lead")[:10],
        "open_deals": deals.filter(stage__is_final=False).count(),
        "open_sum": deals.filter(stage__is_final=False).aggregate(s=Sum("amount"))["s"]
        or 0,
        "won_month": deals.filter(
            stage__is_success=True,
            closed_at__month=today.month,
            closed_at__year=today.year,
        ).aggregate(s=Sum("amount"))["s"]
        or 0,
        "overdue": own(
            Task.objects.filter(is_done=False, due_date__lt=timezone.now()),
            user,
            "assignee",
        ).count(),
        "stats": services.funnel_stats(manager=None if user.is_admin_role else user),
        "breadcrumbs": crumbs(("Рабочий стол", None)),
    }
    return render(request, "crm/dashboard.html", ctx)


# ---------- Обращения ----------


@staff_required
def lead_list(request):
    qs = own(Lead.objects.select_related("program", "source", "manager"), request.user)
    status = request.GET.get("status", "")
    q = request.GET.get("q", "").strip()
    if status:
        qs = qs.filter(status=status)
    if q:
        qs = qs.filter(
            Q(name__icontains=q) | Q(phone__icontains=q) | Q(email__icontains=q)
        )
    page = Paginator(qs, 15).get_page(request.GET.get("page"))
    return render(
        request,
        "crm/lead_list.html",
        {
            "page": page,
            "status": status,
            "q": q,
            "statuses": Lead.Status.choices,
            "breadcrumbs": crumbs(("Обращения", None)),
        },
    )


@staff_required
def lead_create(request):
    form = LeadForm(request.POST or None, initial={"manager": request.user})
    if request.method == "POST" and form.is_valid():
        lead = form.save()
        messages.success(request, f"Обращение «{lead.name}» зарегистрировано")
        return redirect("crm:lead_detail", pk=lead.pk)
    return render(
        request,
        "crm/form.html",
        {
            "form": form,
            "title": "Новое обращение",
            "breadcrumbs": crumbs(("Обращения", "/crm/leads/"), ("Новое", None)),
        },
    )


@staff_required
def lead_detail(request, pk):
    lead = get_object_or_404(Lead, pk=pk)
    check_owner(lead, request.user)
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "contact":
            # фиксация первого контакта - от неё считается время реакции
            lead.first_contact_at = lead.first_contact_at or timezone.now()
            lead.status = Lead.Status.IN_WORK
            lead.save()
            messages.info(
                request,
                f"Контакт зафиксирован. Время реакции: {lead.reaction_minutes()} мин.",
            )
        elif action == "convert" and lead.program:
            deal = services.convert_lead(lead, request.user)
            messages.success(request, "Создана сделка")
            return redirect(deal.get_absolute_url())
        elif action == "reject":
            lead.status = Lead.Status.REJECTED
            lead.save()
        return redirect("crm:lead_detail", pk=pk)
    return render(
        request,
        "crm/lead_detail.html",
        {
            "lead": lead,
            "breadcrumbs": crumbs(("Обращения", "/crm/leads/"), (lead.name, None)),
        },
    )


# ---------- Сделки ----------


@staff_required
def deal_board(request):
    """Канбан-доска: сделки сгруппированы по этапам воронки."""
    deals = own(Deal.objects.select_related("client", "program", "stage"), request.user)
    columns = [
        {"stage": s, "deals": [d for d in deals if d.stage_id == s.id]}
        for s in DealStage.objects.all()
    ]
    for col in columns:
        col["sum"] = sum(d.amount for d in col["deals"])
    return render(
        request,
        "crm/deal_board.html",
        {
            "columns": columns,
            "lost_form": LostReasonForm(),
            "breadcrumbs": crumbs(("Сделки", None)),
        },
    )


@staff_required
def deal_create(request):
    form = DealForm(
        request.POST or None,
        initial={"manager": request.user, "stage": DealStage.objects.first()},
    )
    if request.method == "POST" and form.is_valid():
        deal = form.save()
        messages.success(request, "Сделка создана")
        return redirect(deal.get_absolute_url())
    return render(
        request,
        "crm/form.html",
        {
            "form": form,
            "title": "Новая сделка",
            "breadcrumbs": crumbs(("Сделки", "/crm/deals/"), ("Новая", None)),
        },
    )


@staff_required
def deal_detail(request, pk):
    """Карточка сделки: история, задачи, договор, смена этапа."""
    deal = get_object_or_404(
        Deal.objects.select_related("client", "program", "stage", "manager"), pk=pk
    )
    check_owner(deal, request.user)
    act_form = ActivityForm(request.POST if "add_activity" in request.POST else None)
    task_form = TaskForm(request.POST if "add_task" in request.POST else None)
    if request.method == "POST":
        if "add_activity" in request.POST and act_form.is_valid():
            act = act_form.save(commit=False)
            act.deal, act.author = deal, request.user
            act.save()
            return redirect(deal.get_absolute_url())
        if "add_task" in request.POST and task_form.is_valid():
            task = task_form.save(commit=False)
            task.deal, task.assignee = deal, deal.manager or request.user
            task.save()
            return redirect(deal.get_absolute_url())
        if "make_contract" in request.POST:
            # договор и график из 1-6 платежей
            parts = int(request.POST.get("parts", 1) or 1)
            services.create_contract(deal, parts=max(1, min(parts, 6)))
            messages.success(request, "Договор и график платежей сформированы")
            return redirect(deal.get_absolute_url())
    ctx = {
        "deal": deal,
        "act_form": act_form,
        "task_form": task_form,
        "stages": DealStage.objects.all(),
        "lost_form": LostReasonForm(),
        "contract": getattr(deal, "contract", None),
        "breadcrumbs": crumbs(("Сделки", "/crm/deals/"), (deal.title, None)),
    }
    return render(request, "crm/deal_detail.html", ctx)


@staff_required
@require_POST
def deal_move(request, pk):
    """Смена этапа (кнопка в карточке или перетаскивание на канбан-доске, AJAX)."""
    deal = get_object_or_404(Deal, pk=pk)
    check_owner(deal, request.user)
    stage = get_object_or_404(DealStage, pk=request.POST.get("stage"))
    reason = request.POST.get("reason", "")
    if stage.is_final and not stage.is_success and not reason:
        return JsonResponse({"ok": False, "need_reason": True}, status=400)
    services.move_deal(deal, stage, request.user, reason)
    if request.headers.get("x-requested-with") == "XMLHttpRequest":
        return JsonResponse({"ok": True, "stage": stage.name})
    return redirect(deal.get_absolute_url())


# ---------- Клиенты ----------


@staff_required
def client_list(request):
    qs = own(Client.objects.select_related("source", "manager"), request.user)
    q = request.GET.get("q", "").strip()
    if q:
        qs = qs.filter(
            Q(full_name__icontains=q) | Q(phone__icontains=q) | Q(company__icontains=q)
        )
    page = Paginator(qs, 15).get_page(request.GET.get("page"))
    return render(
        request,
        "crm/client_list.html",
        {"page": page, "q": q, "breadcrumbs": crumbs(("Клиенты", None))},
    )


@staff_required
def client_edit(request, pk=None):
    client = get_object_or_404(Client, pk=pk) if pk else None
    form = ClientForm(
        request.POST or None, instance=client, initial={"manager": request.user}
    )
    if request.method == "POST" and form.is_valid():
        client = form.save()
        return redirect(client.get_absolute_url())
    return render(
        request,
        "crm/form.html",
        {
            "form": form,
            "title": "Карточка клиента",
            "breadcrumbs": crumbs(
                ("Клиенты", "/crm/clients/"), ("Редактирование", None)
            ),
        },
    )


@staff_required
def client_detail(request, pk):
    client = get_object_or_404(Client, pk=pk)
    check_owner(client, request.user)
    form = UploadForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        try:
            validate_upload(form.cleaned_data["file"])
            Attachment.objects.create(
                client=client,
                title=form.cleaned_data["title"],
                file=form.cleaned_data["file"],
                uploaded_by=request.user,
            )
            return redirect(client.get_absolute_url())
        except ValidationError as err:
            form.add_error("file", err)
    return render(
        request,
        "crm/client_detail.html",
        {
            "client": client,
            "form": form,
            "breadcrumbs": crumbs(
                ("Клиенты", "/crm/clients/"), (client.full_name, None)
            ),
        },
    )


# ---------- Задачи ----------


@staff_required
def task_list(request):
    tasks = own(Task.objects.select_related("deal", "lead"), request.user, "assignee")
    if request.method == "POST":
        task = get_object_or_404(tasks, pk=request.POST.get("task"))
        task.is_done = True
        task.save()
        return redirect("crm:tasks")
    return render(
        request,
        "crm/task_list.html",
        {"tasks": tasks[:50], "breadcrumbs": crumbs(("Задачи", None))},
    )


# ---------- Договоры ----------


@role_required("admin", "manager", "client")
def contract_download(request, pk):
    """Скачивание договора .docx. Клиент может скачать только свой договор."""
    contract = get_object_or_404(
        Contract.objects.select_related("deal__client", "deal__program"), pk=pk
    )
    user = request.user
    if user.is_client_role and contract.deal.client.user_id != user.id:
        raise PermissionDenied
    if user.is_manager_role and contract.deal.manager_id != user.id:
        raise PermissionDenied
    return documents.contract_docx(contract)


@staff_required
@require_POST
def payment_mark(request, pk):
    """Отметка поступления оплаты."""
    payment = get_object_or_404(Payment, pk=pk)
    payment.status, payment.paid_date = Payment.Status.PAID, timezone.localdate()
    payment.save()
    messages.success(request, "Оплата отмечена")
    return redirect(payment.contract.deal.get_absolute_url())


@staff_required
def contract_list(request):
    contracts = own(
        Contract.objects.select_related("deal__client", "deal__program"),
        request.user,
        "deal__manager",
    )
    return render(
        request,
        "crm/contract_list.html",
        {"contracts": contracts, "breadcrumbs": crumbs(("Договоры", None))},
    )
