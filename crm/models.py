"""
Модели CRM: каналы привлечения, этапы воронки, клиенты, обращения (лиды),
сделки, история взаимодействий, задачи, договоры, платежи и файлы клиента.
"""
from decimal import Decimal

from django.conf import settings
from django.db import models
from django.db.models import Sum
from django.urls import reverse
from django.utils import timezone

from catalog.models import Program


class Source(models.Model):
    """Канал привлечения клиента (сайт, звонок, выставка, рекомендация...)."""
    name = models.CharField("Канал", max_length=80, unique=True)
    code = models.SlugField("Код", max_length=40, unique=True)
    monthly_cost = models.DecimalField("Затраты в месяц, руб.", max_digits=10, decimal_places=2, default=0)
    is_active = models.BooleanField("Используется", default=True)

    class Meta:
        verbose_name = "Канал привлечения"
        verbose_name_plural = "Каналы привлечения"
        ordering = ["name"]

    def __str__(self):
        return self.name


class DealStage(models.Model):
    """Этап воронки продаж. Порядок задаёт положение колонки на канбан-доске."""
    name = models.CharField("Этап", max_length=60, unique=True)
    sort_order = models.PositiveSmallIntegerField("Порядок", default=0)
    probability = models.PositiveSmallIntegerField("Вероятность, %", default=10)
    is_final = models.BooleanField("Завершающий", default=False)
    is_success = models.BooleanField("Успешный", default=False)
    color = models.CharField("Цвет", max_length=7, default="#8a1538")

    class Meta:
        verbose_name = "Этап воронки"
        verbose_name_plural = "Этапы воронки"
        ordering = ["sort_order"]

    def __str__(self):
        return self.name


class Client(models.Model):
    """Клиент - физическое лицо или представитель организации-заказчика."""

    class Kind(models.TextChoices):
        PERSON = "person", "Физическое лицо"
        COMPANY = "company", "Организация"

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                related_name="client_card", verbose_name="Учётная запись")
    kind = models.CharField("Тип", max_length=10, choices=Kind.choices, default=Kind.PERSON)
    full_name = models.CharField("ФИО / контактное лицо", max_length=200)
    company = models.CharField("Организация", max_length=200, blank=True)
    phone = models.CharField("Телефон", max_length=20)
    email = models.EmailField("E-mail", blank=True)
    source = models.ForeignKey(Source, on_delete=models.SET_NULL, null=True, verbose_name="Канал")
    manager = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                related_name="clients", verbose_name="Ответственный")
    note = models.TextField("Примечание", blank=True)
    created_at = models.DateTimeField("Создан", default=timezone.now)

    class Meta:
        verbose_name = "Клиент"
        verbose_name_plural = "Клиенты"
        ordering = ["-created_at"]

    def get_absolute_url(self):
        return reverse("crm:client_detail", args=[self.pk])

    def total_paid(self):
        """Сумма всех подтверждённых оплат клиента."""
        res = Payment.objects.filter(contract__deal__client=self,
                                     status=Payment.Status.PAID).aggregate(s=Sum("amount"))
        return res["s"] or Decimal("0")

    def __str__(self):
        return self.full_name


class Lead(models.Model):
    """Первичное обращение (заявка с сайта, звонок). После квалификации превращается в сделку."""

    class Status(models.TextChoices):
        NEW = "new", "Новое"
        IN_WORK = "in_work", "В работе"
        CONVERTED = "converted", "Преобразовано в сделку"
        REJECTED = "rejected", "Отклонено"

    name = models.CharField("Имя", max_length=150)
    phone = models.CharField("Телефон", max_length=20)
    email = models.EmailField("E-mail", blank=True)
    program = models.ForeignKey(Program, on_delete=models.SET_NULL, null=True, blank=True,
                                verbose_name="Программа")
    source = models.ForeignKey(Source, on_delete=models.SET_NULL, null=True, verbose_name="Канал")
    comment = models.TextField("Комментарий", blank=True)
    status = models.CharField("Статус", max_length=12, choices=Status.choices, default=Status.NEW)
    manager = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                related_name="leads", verbose_name="Ответственный")
    client = models.ForeignKey(Client, on_delete=models.SET_NULL, null=True, blank=True, related_name="leads",
                               verbose_name="Клиент")
    created_at = models.DateTimeField("Поступило", default=timezone.now)
    first_contact_at = models.DateTimeField("Первый контакт", null=True, blank=True)

    class Meta:
        verbose_name = "Обращение"
        verbose_name_plural = "Обращения"
        ordering = ["-created_at"]

    def reaction_minutes(self):
        """Время реакции менеджера на обращение в минутах (ключевой показатель процесса)."""
        if not self.first_contact_at:
            return None
        return int((self.first_contact_at - self.created_at).total_seconds() // 60)

    def __str__(self):
        return f"{self.name} ({self.get_status_display()})"


class Deal(models.Model):
    """Сделка - продажа конкретной программы конкретному клиенту."""
    title = models.CharField("Название", max_length=200)
    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name="deals", verbose_name="Клиент")
    program = models.ForeignKey(Program, on_delete=models.PROTECT, related_name="deals", verbose_name="Программа")
    manager = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
                                related_name="deals", verbose_name="Менеджер")
    stage = models.ForeignKey(DealStage, on_delete=models.PROTECT, related_name="deals", verbose_name="Этап")
    lead = models.OneToOneField(Lead, on_delete=models.SET_NULL, null=True, blank=True, related_name="deal",
                                verbose_name="Исходное обращение")
    seats = models.PositiveSmallIntegerField("Количество слушателей", default=1)
    discount = models.PositiveSmallIntegerField("Скидка, %", default=0)
    amount = models.DecimalField("Сумма, руб.", max_digits=12, decimal_places=2, default=0)
    expected_close = models.DateField("Плановая дата закрытия", null=True, blank=True)
    lost_reason = models.CharField("Причина отказа", max_length=200, blank=True)
    created_at = models.DateTimeField("Создана", default=timezone.now)
    updated_at = models.DateTimeField("Изменена", auto_now=True)
    closed_at = models.DateTimeField("Закрыта", null=True, blank=True)

    class Meta:
        verbose_name = "Сделка"
        verbose_name_plural = "Сделки"
        ordering = ["-updated_at"]

    def calc_amount(self):
        """Расчёт суммы сделки: цена программы x число слушателей с учётом скидки."""
        base = self.program.price * self.seats
        return (base * (Decimal(100) - Decimal(self.discount)) / Decimal(100)).quantize(Decimal("0.01"))

    def save(self, *args, **kwargs):
        # сумма пересчитывается при каждом сохранении, чтобы не расходиться с ценой программы
        self.amount = self.calc_amount()
        if self.stage_id and self.stage.is_final and not self.closed_at:
            self.closed_at = timezone.now()
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("crm:deal_detail", args=[self.pk])

    def __str__(self):
        return self.title


class Activity(models.Model):
    """История взаимодействия с клиентом по сделке."""

    class Kind(models.TextChoices):
        CALL = "call", "Звонок"
        EMAIL = "email", "Письмо"
        MEETING = "meeting", "Встреча"
        NOTE = "note", "Заметка"
        STAGE = "stage", "Смена этапа"

    deal = models.ForeignKey(Deal, on_delete=models.CASCADE, related_name="activities", verbose_name="Сделка")
    kind = models.CharField("Тип", max_length=10, choices=Kind.choices, default=Kind.NOTE)
    text = models.TextField("Содержание")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
                               verbose_name="Автор")
    created_at = models.DateTimeField("Дата", default=timezone.now)

    class Meta:
        verbose_name = "Взаимодействие"
        verbose_name_plural = "Взаимодействия"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.get_kind_display()}: {self.text[:40]}"


class Task(models.Model):
    """Задача менеджера (перезвонить, отправить договор, напомнить об оплате)."""

    class Priority(models.TextChoices):
        HIGH = "high", "Высокий"
        NORMAL = "normal", "Обычный"
        LOW = "low", "Низкий"

    title = models.CharField("Задача", max_length=200)
    deal = models.ForeignKey(Deal, on_delete=models.CASCADE, null=True, blank=True, related_name="tasks",
                             verbose_name="Сделка")
    lead = models.ForeignKey(Lead, on_delete=models.CASCADE, null=True, blank=True, related_name="tasks",
                             verbose_name="Обращение")
    assignee = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="tasks",
                                 verbose_name="Исполнитель")
    priority = models.CharField("Приоритет", max_length=8, choices=Priority.choices, default=Priority.NORMAL)
    due_date = models.DateTimeField("Срок")
    is_done = models.BooleanField("Выполнена", default=False)
    created_at = models.DateTimeField("Создана", default=timezone.now)

    class Meta:
        verbose_name = "Задача"
        verbose_name_plural = "Задачи"
        ordering = ["is_done", "due_date"]

    @property
    def is_overdue(self):
        return not self.is_done and self.due_date < timezone.now()

    def __str__(self):
        return self.title


class Contract(models.Model):
    """Договор об оказании платных образовательных услуг."""

    class Status(models.TextChoices):
        DRAFT = "draft", "Проект"
        SENT = "sent", "Направлен клиенту"
        SIGNED = "signed", "Подписан"
        CANCELLED = "cancelled", "Расторгнут"

    deal = models.OneToOneField(Deal, on_delete=models.CASCADE, related_name="contract", verbose_name="Сделка")
    number = models.CharField("Номер", max_length=30, unique=True)
    date = models.DateField("Дата", default=timezone.localdate)
    amount = models.DecimalField("Сумма, руб.", max_digits=12, decimal_places=2)
    status = models.CharField("Статус", max_length=10, choices=Status.choices, default=Status.DRAFT)
    file = models.FileField("Скан договора", upload_to="contracts/%Y/%m/", blank=True)

    class Meta:
        verbose_name = "Договор"
        verbose_name_plural = "Договоры"
        ordering = ["-date"]

    def paid_sum(self):
        res = self.payments.filter(status=Payment.Status.PAID).aggregate(s=Sum("amount"))
        return res["s"] or Decimal("0")

    def debt(self):
        """Задолженность по договору."""
        return self.amount - self.paid_sum()

    def __str__(self):
        return f"Договор № {self.number}"


class Payment(models.Model):
    """Платёж по договору (возможна оплата частями)."""

    class Status(models.TextChoices):
        PLANNED = "planned", "Ожидается"
        PAID = "paid", "Оплачен"
        OVERDUE = "overdue", "Просрочен"

    class Method(models.TextChoices):
        CARD = "card", "Банковская карта"
        INVOICE = "invoice", "Счёт организации"
        SBP = "sbp", "СБП"

    contract = models.ForeignKey(Contract, on_delete=models.CASCADE, related_name="payments",
                                 verbose_name="Договор")
    amount = models.DecimalField("Сумма, руб.", max_digits=12, decimal_places=2)
    due_date = models.DateField("Срок оплаты")
    paid_date = models.DateField("Дата оплаты", null=True, blank=True)
    method = models.CharField("Способ", max_length=10, choices=Method.choices, default=Method.CARD)
    status = models.CharField("Статус", max_length=10, choices=Status.choices, default=Status.PLANNED)

    class Meta:
        verbose_name = "Платёж"
        verbose_name_plural = "Платежи"
        ordering = ["due_date"]

    def __str__(self):
        return f"{self.amount} руб. ({self.get_status_display()})"


class Attachment(models.Model):
    """Файл, приложенный к карточке клиента (заявление, копия диплома, скан договора)."""
    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name="attachments",
                               verbose_name="Клиент")
    title = models.CharField("Название", max_length=150)
    file = models.FileField("Файл", upload_to="clients/%Y/%m/")
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
                                    verbose_name="Загрузил")
    uploaded_at = models.DateTimeField("Загружен", default=timezone.now)

    class Meta:
        verbose_name = "Файл клиента"
        verbose_name_plural = "Файлы клиентов"
        ordering = ["-uploaded_at"]

    def __str__(self):
        return self.title
