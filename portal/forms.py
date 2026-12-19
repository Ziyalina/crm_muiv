"""Формы публичной части: обратная связь и заявка на обучение."""
import re

from django import forms

from catalog.models import Program
from portal.models import FeedbackMessage

PHONE_RE = re.compile(r"^\+?[0-9\s\-()]{10,18}$")


def clean_phone_value(value):
    """Проверка телефона: допускаются цифры, пробелы, скобки и дефисы, не меньше 10 цифр."""
    value = (value or "").strip()
    if value and (not PHONE_RE.match(value) or len(re.sub(r"\D", "", value)) < 10):
        raise forms.ValidationError("Укажите телефон в формате +7 (999) 123-45-67")
    return value


class FeedbackForm(forms.ModelForm):
    """Форма обратной связи на странице «Обратная связь»."""
    agree = forms.BooleanField(label="Согласен(на) на обработку персональных данных", required=True)

    class Meta:
        model = FeedbackMessage
        fields = ["name", "email", "phone", "topic", "text"]
        widgets = {"text": forms.Textarea(attrs={"rows": 5})}

    def clean_phone(self):
        return clean_phone_value(self.cleaned_data.get("phone"))


class ApplicationForm(forms.Form):
    """Заявка на обучение с карточки программы. Создаёт обращение (лид) в CRM."""
    name = forms.CharField(label="Ваше имя", max_length=150)
    phone = forms.CharField(label="Телефон", max_length=20)
    email = forms.EmailField(label="E-mail", required=False)
    program = forms.ModelChoiceField(label="Программа", queryset=Program.objects.filter(is_active=True))
    comment = forms.CharField(label="Комментарий", required=False, widget=forms.Textarea(attrs={"rows": 3}))
    agree = forms.BooleanField(label="Согласен(на) на обработку персональных данных", required=True)

    def clean_phone(self):
        return clean_phone_value(self.cleaned_data.get("phone"))
