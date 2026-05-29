from django.contrib import admin

from .models import Customer, Order, ShirtKameez, ShalwarTrouser, Coat, Pant, WaistCoat

admin.site.register(Customer)
admin.site.register(Order)
admin.site.register(ShirtKameez)
admin.site.register(ShalwarTrouser)
admin.site.register(Coat)
admin.site.register(Pant)
admin.site.register(WaistCoat)
