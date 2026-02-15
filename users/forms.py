from django import forms
from django.contrib.auth.forms import UserChangeForm, UserCreationForm

from users.models import User


class StyleFormMixin:
    """Mixin to add bootstrap classes to form fields"""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            if isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs["class"] = "form-check-input"
            else:
                field.widget.attrs["class"] = "form-control"


class UserRegisterForm(StyleFormMixin, UserCreationForm):
    class Meta:
        model = User
        fields = ["email", "password1", "password2", "first_name", "last_name", "phone", "country", "avatar"]


class UserProfileForm(StyleFormMixin, UserChangeForm):
    password = None

    class Meta:
        model = User
        fields = ["email", "first_name", "last_name", "phone", "country", "avatar"]
