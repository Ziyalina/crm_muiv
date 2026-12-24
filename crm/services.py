"""
Бизнес-логика CRM, вынесенная из представлений:
распределение обращений, преобразование лида в сделку, смена этапа,
формирование договора и расчёт показателей воронки.
"""

from datetime import timedelta
from decimal import Decimal

from django.db import transaction
from django.db.models import Count, Q, Sum
from django.utils import timezone

from accounts.models import User
from crm.models import (
    Activity,
    Client,
    Contract,
    Deal,
    DealStage,
    Lead,
    Payment,
    Source,
    Task,
)


def pick_manager():
    """Выбирает менеджера с наименьшим числом открытых обращений."""
    managers = (
        User.objects.filter(role=User.Role.MANAGER, is_active=True)
        .annotate(
            open_leads=Count(
                "leads",
                filter=Q(leads__status__in=[Lead.Status.NEW, Lead.Status.IN_WORK]),
            )
        )
        .order_by("open_leads", "id")
    )
    return managers.first()


@transaction.atomic
def register_lead(name, phone, email, program, comment, source_code="site"):
    """Регистрирует заявку: создаёт лид, менеджера и задачу «связаться за 15 мин»."""
    source = Source.objects.filter(code=source_code).first()
    manager = pick_manager()
    lead = Lead.objects.create(
        name=name,
        phone=phone,
        email=email,
        program=program,
        comment=comment,
        source=source,
        manager=manager,
    )
    if manager:
        Task.objects.create(
            title=f"Связаться с {name} по заявке с сайта",
            lead=lead,
            assignee=manager,
            priority=Task.Priority.HIGH,
            due_date=timezone.now() + timedelta(minutes=15),
        )
    return lead


@transaction.atomic
def convert_lead(lead, user):
    """Преобразует обращение в клиента и сделку на первом этапе воронки."""
    client = lead.client or Client.objects.filter(phone=lead.phone).first()
    if client is None:
        client = Client.objects.create(
            full_name=lead.name,
            phone=lead.phone,
            email=lead.email,
            source=lead.source,
            manager=lead.manager or user,
        )
    first_stage = DealStage.objects.order_by("sort_order").first()
    deal = Deal.objects.create(
        title=f"{lead.program or 'Обучение'} - {client.full_name}",
        client=client,
        program=lead.program,
        manager=lead.manager or user,
        stage=first_stage,
        lead=lead,
        expected_close=timezone.localdate() + timedelta(days=14),
    )
    lead.client = client
    lead.status = Lead.Status.CONVERTED
    if not lead.first_contact_at:
        lead.first_contact_at = timezone.now()
    lead.save()
    Activity.objects.create(
        deal=deal,
        kind=Activity.Kind.NOTE,
        author=user,
        text=f"Сделка создана из обращения от {lead.created_at:%d.%m.%Y %H:%M}",
    )
    return deal


@transaction.atomic
def move_deal(deal, stage, user, reason=""):
    """Переводит сделку на другой этап и фиксирует событие в истории."""
    old = deal.stage
    deal.stage = stage
    if stage.is_final and not stage.is_success:
        deal.lost_reason = reason or deal.lost_reason
    deal.save()
    Activity.objects.create(
        deal=deal,
        kind=Activity.Kind.STAGE,
        author=user,
        text=f"Этап изменён: «{old}» -> «{stage}»",
    )
    return deal


def next_contract_number():
    """Номер договора вида ДПО-2026-0001 со сквозной нумерацией внутри года."""
    year = timezone.localdate().year
    count = Contract.objects.filter(number__startswith=f"ДПО-{year}-").count() + 1
    return f"ДПО-{year}-{count:04d}"


@transaction.atomic
def create_contract(deal, parts=1):
    """Создаёт договор по сделке и график платежей (оплата одной суммой или частями)."""
    contract, created = Contract.objects.get_or_create(
        deal=deal, defaults={"number": next_contract_number(), "amount": deal.amount}
    )
    if created:
        part = (deal.amount / parts).quantize(Decimal("0.01"))
        for i in range(parts):
            Payment.objects.create(
                contract=contract,
                amount=part,
                due_date=timezone.localdate() + timedelta(days=30 * i + 5),
            )
    return contract


def funnel_stats(date_from=None, date_to=None, manager=None):
    """Показатели воронки: число сделок и сумма по этапам, конверсия, средний чек."""
    deals = Deal.objects.all()
    if date_from:
        deals = deals.filter(created_at__date__gte=date_from)
    if date_to:
        deals = deals.filter(created_at__date__lte=date_to)
    if manager:
        deals = deals.filter(manager=manager)
    by_stage = []
    for stage in DealStage.objects.all():
        qs = deals.filter(stage=stage)
        by_stage.append(
            {
                "stage": stage,
                "count": qs.count(),
                "amount": qs.aggregate(s=Sum("amount"))["s"] or Decimal("0"),
            }
        )
    total = deals.count()
    won = deals.filter(stage__is_success=True)
    won_sum = won.aggregate(s=Sum("amount"))["s"] or Decimal("0")
    return {
        "by_stage": by_stage,
        "total": total,
        "won": won.count(),
        "won_sum": won_sum,
        "conversion": round(won.count() * 100 / total, 1) if total else 0,
        "avg_check": (
            (won_sum / won.count()).quantize(Decimal("1")) if won.count() else 0
        ),
    }


def source_stats():
    """Эффективность каналов: обращения, продажи, выручка и стоимость одной продажи."""
    rows = []
    for src in Source.objects.all():
        leads = Lead.objects.filter(source=src).count()
        won = Deal.objects.filter(lead__source=src, stage__is_success=True)
        revenue = won.aggregate(s=Sum("amount"))["s"] or Decimal("0")
        rows.append(
            {
                "source": src,
                "leads": leads,
                "won": won.count(),
                "revenue": revenue,
                "cost_per_sale": (
                    (src.monthly_cost / won.count()).quantize(Decimal("1"))
                    if won.count()
                    else None
                ),
            }
        )
    return rows


def manager_stats():
    """Результаты менеджеров: сделки в работе, выигранные сделки, выручка, среднее время реакции."""
    rows = []
    for m in User.objects.filter(role=User.Role.MANAGER):
        leads = Lead.objects.filter(manager=m, first_contact_at__isnull=False)
        reactions = [l.reaction_minutes() for l in leads]
        won = Deal.objects.filter(manager=m, stage__is_success=True)
        rows.append(
            {
                "manager": m,
                "open": Deal.objects.filter(manager=m, stage__is_final=False).count(),
                "won": won.count(),
                "revenue": won.aggregate(s=Sum("amount"))["s"] or Decimal("0"),
                "reaction": (
                    round(sum(reactions) / len(reactions)) if reactions else None
                ),
                "overdue": Task.objects.filter(
                    assignee=m, is_done=False, due_date__lt=timezone.now()
                ).count(),
            }
        )
    return rows
