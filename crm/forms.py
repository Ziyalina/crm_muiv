"""Формы рабочего места менеджера."""
from django import forms

from accounts.models import User
from crm.models import Activity, Client, Deal, Lead, Task
from portal.forms import clean_phone_value


class DateTimeInput(forms.DateTimeInput):
    input_type = "datetime-local"


class LeadForm(forms.ModelForm):
    """Ручная регистрация обращения (звонок, письмо, визит)."""

    class Meta:
        model = Lead
        fields = ["name", "phone", "email", "program", "source", "comment", "manager"]
        widgets = {"comment": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["manager"].queryset = User.objects.filter(role=User.Role.MANAGER)

    def clean_phone(self):
        return clean_phone_value(self.cleaned_data.get("phone"))


class ClientForm(forms.ModelForm):
    class Meta:
        model = Client
        fields = ["kind", "full_name", "company", "phone", "email", "source", "manager", "note"]
        widgets = {"note": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["manager"].queryset = User.objects.filter(role=User.Role.MANAGER)

    def clean_phone(self):
        return clean_phone_value(self.cleaned_data.get("phone"))


class DealForm(forms.ModelForm):
    class Meta:
        model = Deal
        fields = ["title", "client", "program", "stage", "seats", "discount", "expected_close", "manager"]
        widgets = {"expected_close": forms.DateInput(attrs={"type": "date"})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["manager"].queryset = User.objects.filter(role=User.Role.MANAGER)

    def clean_discount(self):
        value = self.cleaned_data["discount"]
        if value > 30:
            raise forms.ValidationError("Скидка более 30% согласуется с руководителем и вводится администратором")
        return value


class ActivityForm(forms.ModelForm):
    class Meta:
        model = Activity
        fields = ["kind", "text"]
        widgets = {"text": forms.Textarea(attrs={"rows": 2, "placeholder": "Итог звонка, договорённости..."})}


class TaskForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = ["title", "priority", "due_date"]
        widgets = {"due_date": DateTimeInput()}


class LostReasonForm(forms.Form):
    """Диалоговое окно: причина отказа при закрытии сделки как проигранной."""
    REASONS = [("Высокая цена", "Высокая цена"), ("Выбрал другую организацию", "Выбрал другую организацию"),
               ("Не подошли сроки", "Не подошли сроки"), ("Нет ответа", "Нет ответа"), ("Другое", "Другое")]
    reason = forms.ChoiceField(label="Причина отказа", choices=REASONS)
    comment = forms.CharField(label="Комментарий", required=False)
