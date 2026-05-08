from django.contrib import admin

from .models import Customer, DulhaDress, Order, PantCoat, ShalwarKameez

admin.site.register(Customer)
admin.site.register(Order)
admin.site.register(ShalwarKameez)
admin.site.register(PantCoat)
admin.site.register(DulhaDress)
