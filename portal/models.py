"""Модели публичной части: статьи, вопросы-ответы и сообщения обратной связи."""
from django.db import models
from django.urls import reverse
from django.utils import timezone


class Article(models.Model):
    """Статья или новость центра (материал для неавторизованных посетителей)."""
    title = models.CharField("Заголовок", max_length=200)
    slug = models.SlugField("Адрес", max_length=200, unique=True)
    lead = models.CharField("Анонс", max_length=300)
    text = models.TextField("Текст")
    published_at = models.DateTimeField("Опубликовано", default=timezone.now)
    is_published = models.BooleanField("Опубликовано на сайте", default=True)

    class Meta:
        verbose_name = "Статья"
        verbose_name_plural = "Статьи"
        ordering = ["-published_at"]

    def get_absolute_url(self):
        return reverse("portal:article_detail", args=[self.slug])

    def __str__(self):
        return self.title


class Faq(models.Model):
    """Частый вопрос абитуриента."""
    question = models.CharField("Вопрос", max_length=250)
    answer = models.TextField("Ответ")
    sort_order = models.PositiveSmallIntegerField("Порядок", default=0)

    class Meta:
        verbose_name = "Вопрос-ответ"
        verbose_name_plural = "Вопросы-ответы"
        ordering = ["sort_order"]

    def __str__(self):
        return self.question


class FeedbackMessage(models.Model):
    """Сообщение из формы обратной связи."""

    class Topic(models.TextChoices):
        QUESTION = "question", "Вопрос по программе"
        CONTRACT = "contract", "Договор и оплата"
        COMPLAINT = "complaint", "Жалоба или предложение"
        OTHER = "other", "Другое"

    name = models.CharField("Имя", max_length=120)
    email = models.EmailField("E-mail")
    phone = models.CharField("Телефон", max_length=20, blank=True)
    topic = models.CharField("Тема", max_length=10, choices=Topic.choices, default=Topic.QUESTION)
    text = models.TextField("Сообщение")
    created_at = models.DateTimeField("Получено", default=timezone.now)
    is_processed = models.BooleanField("Обработано", default=False)

    class Meta:
        verbose_name = "Сообщение обратной связи"
        verbose_name_plural = "Сообщения обратной связи"
        ordering = ["is_processed", "-created_at"]

    def __str__(self):
        return f"{self.name}: {self.get_topic_display()}"
