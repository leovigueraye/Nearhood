from django.contrib import admin
from django.contrib.gis.admin import GISModelAdmin
from .models import UserProfile

@admin.register(UserProfile)
class UserProfileAdmin(GISModelAdmin):
    list_display = ('user', 'phone', 'neighborhood', 'city', 'home_location')
