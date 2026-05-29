from django.db import models
from django.utils import timezone


class Customer(models.Model):
    name = models.CharField(max_length=100)
    phone = models.CharField(max_length=20, unique=True)
    address = models.TextField()
    customer_date = models.DateField(default=timezone.localdate)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.name


class Order(models.Model):
    CATEGORY_CHOICES = [
        ("shalwar_kameez", "Shalwar Kameez"),
        ("pant_coat", "Pant Coat"),
        ("dulha_dress", "Dulha Dress"),
    ]
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("in_progress", "In Progress"),
        ("completed", "Completed"),
        ("delivered", "Delivered"),
    ]
    PAYMENT_CHOICES = [
        ("cash", "Cash"),
        ("online", "Online"),
    ]

    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name="orders")
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    total_amount = models.DecimalField(max_digits=12, decimal_places=2)
    paid_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    payment_method = models.CharField(max_length=10, choices=PAYMENT_CHOICES)
    order_date = models.DateTimeField(auto_now_add=True)
    delivery_date = models.DateField()

    class Meta:
        ordering = ["-order_date"]

    @property
    def remaining_amount(self):
        return self.total_amount - self.paid_amount

    def __str__(self):
        return f"{self.customer.name} - {self.get_category_display()}"


class ShirtKameez(models.Model):
    STITCHING_CHOICES = [
        ("normal", "Normal"),
        ("double", "Double"),
        ("invisible", "Invisible"),
    ]
    COLLAR_STYLE_CHOICES = [
        ("regular", "Regular"),
        ("sherwani", "Sherwani"),
        ("jewel", "Jewel"),
    ]
    BOTTOM_HEM_CHOICES = [
        ("round", "Round"),
        ("straight", "Straight"),
    ]
    FRONT_POCKET_CHOICES = [
        ("round", "Round"),
        ("straight", "Straight"),
        ("cross", "Cross"),
    ]
    SIDE_POCKET_CHOICES = [
        ("one", "One"),
        ("two", "Two"),
    ]
    CUFF_STYLE_CHOICES = [
        ("regular", "Regular"),
        ("round", "Round"),
        ("double", "Double"),
    ]
    FRONT_PLATE_STYLE_CHOICES = [
        ("regular", "Regular"),
        ("double", "Double"),
    ]
    BUTTON_CHOICES = [
        ("coloured", "Coloured"),
        ("metal", "Metal"),
        ("press", "Press"),
        ("fabric", "Fabric"),
    ]

    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name="shirt_kameez")
    length = models.FloatField(default=0.0)
    sleeves = models.FloatField(default=0.0)
    shoulder = models.FloatField(default=0.0)
    chest = models.FloatField(default=0.0)
    waist = models.FloatField(default=0.0)
    hip = models.FloatField(default=0.0)
    collar = models.FloatField(default=0.0)
    cuff = models.FloatField(default=0.0)
    front_plate = models.FloatField(default=0.0)
    stitching = models.CharField(max_length=12, choices=STITCHING_CHOICES, default="normal")
    collar_style = models.CharField(max_length=10, choices=COLLAR_STYLE_CHOICES, default="regular")
    bottom_hem = models.CharField(max_length=10, choices=BOTTOM_HEM_CHOICES, default="round")
    front_pocket = models.CharField(max_length=10, choices=FRONT_POCKET_CHOICES, default="round")
    side_pocket = models.CharField(max_length=5, choices=SIDE_POCKET_CHOICES, default="one")
    cuff_style = models.CharField(max_length=10, choices=CUFF_STYLE_CHOICES, default="regular")
    front_plate_style = models.CharField(max_length=10, choices=FRONT_PLATE_STYLE_CHOICES, default="regular")
    buttons = models.CharField(max_length=10, choices=BUTTON_CHOICES, default="coloured")
    comment = models.TextField(blank=True, default="")

    def __str__(self):
        return f"{self.order.customer.name} - Shirt/Kameez"


class ShalwarTrouser(models.Model):
    BOTTOM_STYLE_CHOICES = [
        ("simple", "Simple"),
        ("embroidery", "Embroidery"),
    ]
    POCKET_CHOICES = [
        ("yes", "Yes"),
        ("no", "No"),
    ]

    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name="shalwar_trouser")
    length = models.FloatField(default=0.0)
    bottom_size = models.FloatField(default=0.0)
    bottom_style = models.CharField(max_length=12, choices=BOTTOM_STYLE_CHOICES, default="simple")
    thigh = models.FloatField(default=0.0)
    hip = models.FloatField(default=0.0)
    pocket = models.CharField(max_length=3, choices=POCKET_CHOICES, default="yes")

    def __str__(self):
        return f"{self.order.customer.name} - Shalwar/Trouser"


class Coat(models.Model):
    COAT_STYLE_CHOICES = [
        ("single_breast", "Single Breast"),
        ("double_breast", "Double Breast"),
    ]
    LAPEL_STYLE_CHOICES = [
        ("peak", "Peak"),
        ("notch", "Notch"),
    ]
    COAT_VENT_CHOICES = [
        ("no", "No"),
        ("single", "Single"),
        ("double", "Double"),
    ]
    FRONT_BUTTONS_CHOICES = [
        ("one", "One"),
        ("two", "Two"),
        ("three", "Three"),
    ]

    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name="coat")
    length = models.FloatField(default=0.0)
    shoulder = models.FloatField(default=0.0)
    sleeves = models.FloatField(default=0.0)
    chest = models.FloatField(default=0.0)
    waist = models.FloatField(default=0.0)
    hip = models.FloatField(default=0.0)
    collar = models.FloatField(default=0.0)
    coat_style = models.CharField(max_length=15, choices=COAT_STYLE_CHOICES, default="single_breast")
    lapel_style = models.CharField(max_length=10, choices=LAPEL_STYLE_CHOICES, default="peak")
    coat_vent = models.CharField(max_length=10, choices=COAT_VENT_CHOICES, default="no")
    front_buttons = models.CharField(max_length=10, choices=FRONT_BUTTONS_CHOICES, default="one")
    comment = models.TextField(blank=True, default="")

    def __str__(self):
        return f"{self.order.customer.name} - Coat"


class Pant(models.Model):
    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name="pant")
    length = models.FloatField(default=0.0)
    waist = models.FloatField(default=0.0)
    hip = models.FloatField(default=0.0)
    thigh = models.FloatField(default=0.0)
    bottom = models.FloatField(default=0.0)
    fly = models.FloatField(default=0.0)

    def __str__(self):
        return f"{self.order.customer.name} - Pant"


class WaistCoat(models.Model):
    COLLAR_CHOICES = [
        ("sherwani", "Sherwani"),
        ("jewel", "Jewel"),
    ]
    LAPEL_STYLE_CHOICES = [
        ("u", "U"),
        ("v", "V"),
        ("peak", "Peak"),
        ("notch", "Notch"),
    ]
    COAT_VENT_CHOICES = [
        ("no", "No"),
        ("single", "Single"),
        ("double", "Double"),
    ]

    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name="waistcoat")
    length = models.FloatField(default=0.0)
    shoulder = models.FloatField(default=0.0)
    chest = models.FloatField(default=0.0)
    waist = models.FloatField(default=0.0)
    hip = models.FloatField(default=0.0)
    collar = models.CharField(max_length=10, choices=COLLAR_CHOICES, default="sherwani")
    lapel_style = models.CharField(max_length=10, choices=LAPEL_STYLE_CHOICES, default="u")
    coat_vent = models.CharField(max_length=10, choices=COAT_VENT_CHOICES, default="no")
    comment = models.TextField(blank=True, default="")

    def __str__(self):
        return f"{self.order.customer.name} - WaistCoat"
