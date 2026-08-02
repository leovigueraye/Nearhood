from rest_framework import serializers
from .models import Wishlist, Trip

class WishlistSerializer(serializers.ModelSerializer):
    store_name = serializers.CharField(source='store.name', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    created_at_formatted = serializers.SerializerMethodField()

    def get_created_at_formatted(self, obj):
        from django.contrib.humanize.templatetags.humanize import naturaltime
        return naturaltime(obj.created_at)

    class Meta:
        model = Wishlist
        fields = [
            'id', 'created_at', 'created_at_formatted', 'buyer', 'wishmaster', 
            'items', 'status', 'status_display', 'store', 'store_name', 'trip'
        ]

class TripSerializer(serializers.ModelSerializer):
    helper_username = serializers.CharField(source='helper.username', read_only=True)
    store_name = serializers.CharField(source='store.name', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    departure_time_formatted = serializers.SerializerMethodField()
    errands = WishlistSerializer(many=True, read_only=True)

    def get_departure_time_formatted(self, obj):
        from django.contrib.humanize.templatetags.humanize import naturaltime
        return naturaltime(obj.departure_time)

    class Meta:
        model = Trip
        fields = [
            'id', 'helper', 'helper_username', 'store', 'store_name', 
            'departure_time', 'departure_time_formatted', 'status', 
            'status_display', 'notes', 'created_at', 'errands'
        ]
