from rest_framework import serializers
from django.contrib.auth.models import User
from stores.models import Store, StoreType, CommunityReport, Review, Notification

class NotificationSerializer(serializers.ModelSerializer):
    created_at_formatted = serializers.SerializerMethodField()

    def get_created_at_formatted(self, obj):
        from django.contrib.humanize.templatetags.humanize import naturaltime
        return naturaltime(obj.created_at)

    class Meta:
        model = Notification
        fields = ['id', 'title', 'message', 'is_read', 'created_at_formatted']

class StoreTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = StoreType
        fields = ['id', 'name']

class ReviewSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)
    created_at_formatted = serializers.SerializerMethodField()

    def get_created_at_formatted(self, obj):
        from django.contrib.humanize.templatetags.humanize import naturaltime
        return naturaltime(obj.created_at)

    class Meta:
        model = Review
        fields = ['id', 'username', 'rating', 'comment', 'created_at_formatted']

class CommunityReportSerializer(serializers.ModelSerializer):
    created_at_formatted = serializers.SerializerMethodField()
    freshness = serializers.SerializerMethodField()
    store_name = serializers.CharField(source='store.name', read_only=True)
    report_type_display = serializers.CharField(source='get_report_type_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    username = serializers.SerializerMethodField()

    def get_username(self, instance):
        return instance.user.username if instance.user else 'Anonymous'

    def get_created_at_formatted(self, obj):
        from django.contrib.humanize.templatetags.humanize import naturaltime
        return naturaltime(obj.created_at)

    def get_freshness(self, obj):
        from django.utils import timezone
        from datetime import timedelta
        diff = timezone.now() - obj.created_at
        if diff < timedelta(hours=2):
            return 'fresh'
        elif diff < timedelta(hours=12):
            return 'recent'
        elif diff < timedelta(hours=24):
            return 'stale'
        return 'expired'

    class Meta:
        model = CommunityReport
        fields = [
            'id', 'store', 'store_name', 'report_type', 'report_type_display', 
            'status', 'status_display', 'price', 'notes', 'created_at_formatted', 
            'freshness', 'username'
        ]

class StoreSerializer(serializers.ModelSerializer):
    store_type_display = serializers.CharField(source='get_store_type_display', read_only=True)
    added_by_username = serializers.SerializerMethodField()
    active_reports = serializers.SerializerMethodField()
    reviews = ReviewSerializer(many=True, read_only=True)

    def get_added_by_username(self, instance):
        return instance.added_by.username if instance.added_by else 'System'

    def get_active_reports(self, instance):
        return instance.active_reports

    class Meta:
        model = Store
        fields = [
            'id', 'name', 'rating', 'opening_hour', 'closing_hour', 'store_type',
            'store_type_display', 'address', 'latitude', 'longitude', 'city',
            'description', 'whatsapp', 'website', 'image', 'neighborhood',
            'source', 'added_by_username', 'is_verified', 'verification_count',
            'active_reports', 'reviews'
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
            'source', 'added_by_username', 'is_verified', 'verification_count',
            'active_reports', 'reviews'
        ]

class PlaceCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Store
        fields = [
            'name', 'store_type', 'address', 'latitude', 'longitude',
            'city', 'phone', 'whatsapp', 'description', 'image', 'neighborhood'
        ]
