from django.contrib import admin

# Register your models here.
from django.contrib.gis.admin import GISModelAdmin
from .models import Store

@admin.register(Store)
class StoreAdmin(GISModelAdmin):
    list_display = ('name', 'location')
