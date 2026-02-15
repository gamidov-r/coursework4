from django import forms

from .models import Client, Mailing, Message


class StyleFormMixin:
    """Mixin to add bootstrap classes to form fields"""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            if isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs["class"] = "form-check-input"
            elif isinstance(field.widget, forms.Select):
                field.widget.attrs["class"] = "form-select"
            else:
                field.widget.attrs["class"] = "form-control"


class ClientForm(StyleFormMixin, forms.ModelForm):
    class Meta:
        model = Client
        fields = ["email", "full_name", "comment"]
        labels = {
            "email": "Email",
            "full_name": "Ф.И.О.",
            "comment": "Комментарий",
        }


class MessageForm(StyleFormMixin, forms.ModelForm):
    class Meta:
        model = Message
        fields = ["subject", "body"]
        labels = {
            "subject": "Тема письма",
            "body": "Тело письма",
        }


class MailingForm(StyleFormMixin, forms.ModelForm):
    def __init__(self, *args, **kwargs):
        user = kwargs.pop("user", None)
        super().__init__(*args, **kwargs)
        if user:
            self.fields["recipients"].queryset = Client.objects.filter(owner=user)
            self.fields["message"].queryset = Message.objects.filter(owner=user)

    class Meta:
        model = Mailing
        fields = ["start_time", "end_time", "message", "recipients"]
        widgets = {
            "start_time": forms.DateTimeInput(attrs={"type": "datetime-local"}),
            "end_time": forms.DateTimeInput(attrs={"type": "datetime-local"}),
        }
        labels = {
            "start_time": "Дата и время начала",
            "end_time": "Дата и время окончания",
            "message": "Сообщение",
            "recipients": "Получатели",
        }


class MailingManagerForm(StyleFormMixin, forms.ModelForm):
    """Form for managers to disable mailings"""

    class Meta:
        model = Mailing
        fields = ["is_active"]
        labels = {
            "is_active": "Активна",
        }
