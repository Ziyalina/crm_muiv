"""Формы регистрации и редактирования профиля."""
from django import forms
from django.contrib.auth.forms import UserCreationForm

from accounts.models import User
from portal.forms import clean_phone_value


class RegisterForm(UserCreationForm):
    """Регистрация клиента. Роль «клиент» назначается автоматически."""
    first_name = forms.CharField(label="Имя", max_length=150)
    last_name = forms.CharField(label="Фамилия", max_length=150)
    email = forms.EmailField(label="E-mail")
    phone = forms.CharField(label="Телефон", max_length=20)

    class Meta:
        model = User
        fields = ["username", "last_name", "first_name", "email", "phone"]

    def clean_phone(self):
        return clean_phone_value(self.cleaned_data.get("phone"))

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Пользователь с таким e-mail уже зарегистрирован")
        return email


class ProfileForm(forms.ModelForm):
    """Редактирование собственного профиля в личном кабинете."""

    class Meta:
        model = User
        fields = ["last_name", "first_name", "patronymic", "email", "phone"]

    def clean_phone(self):
        return clean_phone_value(self.cleaned_data.get("phone"))


class UploadForm(forms.Form):
    """Загрузка документа клиентом (заявление, копия диплома и т.п.)."""
    title = forms.CharField(label="Название документа", max_length=150)
    file = forms.FileField(label="Файл (PDF, DOCX, JPG, PNG, до 10 МБ)")
