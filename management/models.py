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


class ShalwarKameez(models.Model):
    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name="shalwar_kameez")
    chest = models.FloatField()
    shoulder = models.FloatField()
    sleeve_length = models.FloatField()
    kameez_length = models.FloatField()
    shalwar_length = models.FloatField()


class PantCoat(models.Model):
    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name="pant_coat")
    chest = models.FloatField()
    waist = models.FloatField()
    coat_length = models.FloatField()
    pant_length = models.FloatField()


class DulhaDress(models.Model):
    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name="dulha_dress")
    chest = models.FloatField()
    waist = models.FloatField()
    sherwani_length = models.FloatField()
