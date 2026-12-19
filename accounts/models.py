"""Модели пользователей веб-сервиса: собственная модель с ролью доступа."""
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Пользователь системы. Роль определяет доступные разделы."""

    class Role(models.TextChoices):
        ADMIN = "admin", "Администратор"
        MANAGER = "manager", "Менеджер по продажам"
        CLIENT = "client", "Клиент (слушатель)"

    role = models.CharField("Роль", max_length=16, choices=Role.choices, default=Role.CLIENT)
    phone = models.CharField("Телефон", max_length=20, blank=True)
    position = models.CharField("Должность", max_length=120, blank=True)
    patronymic = models.CharField("Отчество", max_length=60, blank=True)

    class Meta:
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"
        ordering = ["last_name", "first_name"]

    # Удобные признаки роли для шаблонов и проверок доступа
    @property
    def is_admin_role(self):
        return self.role == self.Role.ADMIN or self.is_superuser

    @property
    def is_manager_role(self):
        return self.role == self.Role.MANAGER

    @property
    def is_client_role(self):
        return self.role == self.Role.CLIENT

    def full_name(self):
        """ФИО в формате «Фамилия Имя Отчество»."""
        parts = [self.last_name, self.first_name, self.patronymic]
        return " ".join(p for p in parts if p) or self.username

    def __str__(self):
        return self.full_name()
