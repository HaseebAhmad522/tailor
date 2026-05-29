from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError

from .models import Customer, Order, ShirtKameez, ShalwarTrouser, Coat, Pant, WaistCoat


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
    sk_length = forms.FloatField(required=False, label="Length")
    sk_sleeves = forms.FloatField(required=False, label="Sleeves")
    sk_shoulder = forms.FloatField(required=False, label="Shoulder")
    sk_chest = forms.FloatField(required=False, label="Chest")
    sk_waist = forms.FloatField(required=False, label="Waist/Stomach")
    sk_hip = forms.FloatField(required=False, label="Hip")
    sk_collar = forms.FloatField(required=False, label="Collar")
    sk_cuff = forms.FloatField(required=False, label="Cuff")
    sk_front_plate = forms.FloatField(required=False, label="Front Plate")
    sk_stitching = forms.ChoiceField(required=False, choices=ShirtKameez.STITCHING_CHOICES, label="Stitching")
    sk_collar_style = forms.ChoiceField(required=False, choices=ShirtKameez.COLLAR_STYLE_CHOICES, label="Collar Style")
    sk_bottom_hem = forms.ChoiceField(required=False, choices=ShirtKameez.BOTTOM_HEM_CHOICES, label="Bottom Hem")
    sk_front_pocket = forms.ChoiceField(required=False, choices=ShirtKameez.FRONT_POCKET_CHOICES, label="Front Pocket")
    sk_side_pocket = forms.ChoiceField(required=False, choices=ShirtKameez.SIDE_POCKET_CHOICES, label="Side Pocket")
    sk_cuff_style = forms.ChoiceField(required=False, choices=ShirtKameez.CUFF_STYLE_CHOICES, label="Cuff Style")
    sk_front_plate_style = forms.ChoiceField(required=False, choices=ShirtKameez.FRONT_PLATE_STYLE_CHOICES, label="Front Plate Style")
    sk_buttons = forms.ChoiceField(required=False, choices=ShirtKameez.BUTTON_CHOICES, label="Buttons")
    sk_comment = forms.CharField(required=False, widget=forms.Textarea(attrs={"rows": 3}), label="Description / Comment")

    st_length = forms.FloatField(required=False, label="Length")
    st_bottom_size = forms.FloatField(required=False, label="Bottom Size")
    st_bottom_style = forms.ChoiceField(required=False, choices=ShalwarTrouser.BOTTOM_STYLE_CHOICES, label="Bottom Style")
    st_thigh = forms.FloatField(required=False, label="Thigh")
    st_hip = forms.FloatField(required=False, label="Hip")
    st_pocket = forms.ChoiceField(required=False, choices=ShalwarTrouser.POCKET_CHOICES, label="Shalwar Pocket")

    coat_length = forms.FloatField(required=False, label="Length")
    coat_shoulder = forms.FloatField(required=False, label="Shoulder")
    coat_sleeves = forms.FloatField(required=False, label="Sleeves")
    coat_chest = forms.FloatField(required=False, label="Chest")
    coat_waist = forms.FloatField(required=False, label="Waist/Stomach")
    coat_hip = forms.FloatField(required=False, label="Hip")
    coat_collar = forms.FloatField(required=False, label="Collar")
    coat_style = forms.ChoiceField(required=False, choices=Coat.COAT_STYLE_CHOICES, label="Coat Style")
    coat_lapel_style = forms.ChoiceField(required=False, choices=Coat.LAPEL_STYLE_CHOICES, label="Lapel Style")
    coat_vent = forms.ChoiceField(required=False, choices=Coat.COAT_VENT_CHOICES, label="Coat Vent")
    coat_front_buttons = forms.ChoiceField(required=False, choices=Coat.FRONT_BUTTONS_CHOICES, label="Front Buttons")
    coat_comment = forms.CharField(required=False, widget=forms.Textarea(attrs={"rows": 3}), label="Description / Comment")

    pant_length = forms.FloatField(required=False, label="Length")
    pant_waist = forms.FloatField(required=False, label="Waist")
    pant_hip = forms.FloatField(required=False, label="Hip")
    pant_thigh = forms.FloatField(required=False, label="Thigh")
    pant_bottom = forms.FloatField(required=False, label="Bottom")
    pant_fly = forms.FloatField(required=False, label="Fly")

    wc_length = forms.FloatField(required=False, label="Length")
    wc_shoulder = forms.FloatField(required=False, label="Shoulder")
    wc_chest = forms.FloatField(required=False, label="Chest")
    wc_waist = forms.FloatField(required=False, label="Waist/Stomach")
    wc_hip = forms.FloatField(required=False, label="Hip")
    wc_collar = forms.ChoiceField(required=False, choices=WaistCoat.COLLAR_CHOICES, label="Collar")
    wc_lapel_style = forms.ChoiceField(required=False, choices=WaistCoat.LAPEL_STYLE_CHOICES, label="Lapel Style")
    wc_coat_vent = forms.ChoiceField(required=False, choices=WaistCoat.COAT_VENT_CHOICES, label="Coat Vent")
    wc_comment = forms.CharField(required=False, widget=forms.Textarea(attrs={"rows": 3}), label="Description / Comment")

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
            "shalwar_kameez": [
                "sk_length",
                "sk_sleeves",
                "sk_shoulder",
                "sk_chest",
                "sk_waist",
                "sk_hip",
                "sk_collar",
                "sk_cuff",
                "sk_front_plate",
                "sk_stitching",
                "sk_collar_style",
                "sk_bottom_hem",
                "sk_front_pocket",
                "sk_side_pocket",
                "sk_cuff_style",
                "sk_front_plate_style",
                "sk_buttons",
                "st_length",
                "st_bottom_size",
                "st_bottom_style",
                "st_thigh",
                "st_hip",
                "st_pocket",
            ],
            "pant_coat": [
                "coat_length",
                "coat_shoulder",
                "coat_sleeves",
                "coat_chest",
                "coat_waist",
                "coat_hip",
                "coat_collar",
                "coat_style",
                "coat_lapel_style",
                "coat_vent",
                "coat_front_buttons",
                "pant_length",
                "pant_waist",
                "pant_hip",
                "pant_thigh",
                "pant_bottom",
                "pant_fly",
            ],
            "dulha_dress": [
                "wc_length",
                "wc_shoulder",
                "wc_chest",
                "wc_waist",
                "wc_hip",
                "wc_collar",
                "wc_lapel_style",
                "wc_coat_vent",
            ],
        }
        for field in requirements.get(category, []):
            if not cleaned_data.get(field):
                self.add_error(field, "Required for selected category.")
        return cleaned_data


class SignUpForm(UserCreationForm):
    first_name = forms.CharField(max_length=150, required=False)
    last_name = forms.CharField(max_length=150, required=False)
    role = forms.ChoiceField(
        required=False,
        choices=[("admin", "Admin"), ("staff", "Staff")],
        widget=forms.Select(attrs={"class": "form-select"}),
        label="Account Role",
        help_text="Choose Admin to create a full-access account, or Staff for restricted access.",
    )

    class Meta:
        model = User
        fields = ["first_name", "last_name", "username", "password1", "password2", "role"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            field.widget.attrs["class"] = "form-control"
            if field_name == "username":
                field.widget.attrs["placeholder"] = "Choose a username"
