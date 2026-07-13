from rest_framework import serializers
from django.contrib.auth.models import User
from stores.models import Store, StoreType

class StoreTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = StoreType
        fields = ['id', 'name']

class StoreSerializer(serializers.ModelSerializer):
    store_type_display = serializers.CharField(source='get_store_type_display', read_only=True)
    added_by_username = serializers.SerializerMethodField()

    def get_added_by_username(self, instance):
        return instance.added_by.username if instance.added_by else 'System'

    class Meta:
        model = Store
        fields = [
            'id', 'name', 'rating', 'opening_hour', 'closing_hour', 'store_type',
            'store_type_display', 'address', 'latitude', 'longitude', 'city',
            'description', 'whatsapp', 'website', 'image', 'neighborhood',
            'source', 'added_by_username', 'is_verified', 'verification_count'
        ]

class NearbyStoreSerializer(StoreSerializer):
    distance = serializers.SerializerMethodField()

    def get_distance(self, instance):
        if hasattr(instance, 'distance') and instance.distance is not None:
            return instance.distance.km
        return 'N/A'

    class Meta:
        model = Store
        fields = [
            'id', 'name', 'rating', 'opening_hour', 'closing_hour', 'store_type',
            'store_type_display', 'address', 'latitude', 'longitude', 'distance',
            'description', 'whatsapp', 'website', 'image', 'neighborhood',
            'source', 'added_by_username', 'is_verified', 'verification_count'
        ]

class PlaceCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Store
        fields = [
            'name', 'store_type', 'address', 'latitude', 'longitude',
            'city', 'phone', 'whatsapp', 'description', 'image', 'neighborhood'
        ]
