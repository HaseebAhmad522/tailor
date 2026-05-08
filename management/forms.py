from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError

from .models import Customer, Order


class CustomerForm(forms.ModelForm):
    class Meta:
        model = Customer
        fields = ["name", "phone", "address", "customer_date"]
        widgets = {
            "address": forms.Textarea(attrs={"rows": 3}),
            "customer_date": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control"


class OrderForm(forms.ModelForm):
    sk_chest = forms.FloatField(required=False)
    sk_shoulder = forms.FloatField(required=False)
    sk_sleeve_length = forms.FloatField(required=False)
    sk_kameez_length = forms.FloatField(required=False)
    sk_shalwar_length = forms.FloatField(required=False)

    pc_chest = forms.FloatField(required=False)
    pc_waist = forms.FloatField(required=False)
    pc_coat_length = forms.FloatField(required=False)
    pc_pant_length = forms.FloatField(required=False)

    dd_chest = forms.FloatField(required=False)
    dd_waist = forms.FloatField(required=False)
    dd_sherwani_length = forms.FloatField(required=False)

    class Meta:
        model = Order
        fields = [
            "customer",
            "category",
            "status",
            "total_amount",
            "paid_amount",
            "payment_method",
            "delivery_date",
        ]
        widgets = {"delivery_date": forms.DateInput(attrs={"type": "date"})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            css_class = "form-select" if field_name in {"customer", "category", "status", "payment_method"} else "form-control"
            field.widget.attrs["class"] = css_class

    def clean(self):
        cleaned_data = super().clean()
        category = cleaned_data.get("category")
        total_amount = cleaned_data.get("total_amount") or 0
        paid_amount = cleaned_data.get("paid_amount") or 0
        if paid_amount > total_amount:
            raise ValidationError("Paid amount cannot be greater than total amount.")

        requirements = {
            "shalwar_kameez": ["sk_chest", "sk_shoulder", "sk_sleeve_length", "sk_kameez_length", "sk_shalwar_length"],
            "pant_coat": ["pc_chest", "pc_waist", "pc_coat_length", "pc_pant_length"],
            "dulha_dress": ["dd_chest", "dd_waist", "dd_sherwani_length"],
        }
        for field in requirements.get(category, []):
            if not cleaned_data.get(field):
                self.add_error(field, "Required for selected category.")
        return cleaned_data


class SignUpForm(UserCreationForm):
    first_name = forms.CharField(max_length=150, required=False)
    last_name = forms.CharField(max_length=150, required=False)
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ["username", "first_name", "last_name", "email", "password1", "password2"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            field.widget.attrs["class"] = "form-control"
            if field_name == "username":
                field.widget.attrs["placeholder"] = "Choose a username"
