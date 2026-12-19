"""Каталог платных образовательных программ, которые продаёт университет."""
from django.db import models
from django.urls import reverse


class ProgramCategory(models.Model):
    """Направление обучения (повышение квалификации, переподготовка и т.д.)."""
    name = models.CharField("Название", max_length=120, unique=True)
    slug = models.SlugField("Адрес", max_length=120, unique=True)
    description = models.TextField("Описание", blank=True)
    sort_order = models.PositiveSmallIntegerField("Порядок", default=0)

    class Meta:
        verbose_name = "Направление"
        verbose_name_plural = "Направления"
        ordering = ["sort_order", "name"]

    def __str__(self):
        return self.name


class Program(models.Model):
    """Образовательная программа - основной «товар» в процессе продаж."""

    class Format(models.TextChoices):
        ONLINE = "online", "Дистанционно"
        OFFLINE = "offline", "Очно"
        MIXED = "mixed", "Смешанный формат"

    category = models.ForeignKey(ProgramCategory, on_delete=models.PROTECT, related_name="programs",
                                 verbose_name="Направление")
    title = models.CharField("Название", max_length=200)
    slug = models.SlugField("Адрес", max_length=200, unique=True)
    short_description = models.CharField("Кратко", max_length=300)
    description = models.TextField("Описание")
    study_format = models.CharField("Формат", max_length=10, choices=Format.choices, default=Format.ONLINE)
    hours = models.PositiveIntegerField("Объём, ак. ч")
    duration_weeks = models.PositiveSmallIntegerField("Длительность, недель")
    price = models.DecimalField("Стоимость, руб.", max_digits=10, decimal_places=2)
    start_date = models.DateField("Ближайший старт", null=True, blank=True)
    seats = models.PositiveSmallIntegerField("Мест в группе", default=25)
    document = models.CharField("Выдаваемый документ", max_length=150,
                                default="Удостоверение о повышении квалификации")
    is_active = models.BooleanField("Набор открыт", default=True)

    class Meta:
        verbose_name = "Программа"
        verbose_name_plural = "Программы"
        ordering = ["category", "title"]

    def get_absolute_url(self):
        return reverse("portal:program_detail", args=[self.slug])

    def __str__(self):
        return self.title
