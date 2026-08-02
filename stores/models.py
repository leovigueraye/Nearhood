import uuid
from django.contrib.auth.models import User
from django.contrib.gis.db import models
from django.core.validators import MaxValueValidator, MinValueValidator

PLACE_CATEGORIES = [
    # Shopping
    ('supermarket', 'Supermarket'),
    ('mall', 'Shopping Mall'),
    ('market', 'Open Market'),
    ('convenience', 'Convenience Store'),
    ('grocery', 'Grocery Store'),
    # Food & Drink
    ('restaurant', 'Restaurant'),
    ('bakery', 'Bakery'),
    ('bukka', 'Bukka / Local Food'),
    ('suya_spot', 'Suya Spot'),
    ('bar', 'Bar / Lounge'),
    ('coffee', 'Coffee / Cafe'),
    # Essential Services
    ('pharmacy', 'Pharmacy'),
    ('fuel_station', 'Fuel Station'),
    ('cooking_gas', 'Cooking Gas Refill'),
    ('water_depot', 'Water Depot'),
    ('pos_agent', 'POS Agent'),
    # Services & Repairs
    ('mechanic', 'Mechanic'),
    ('vulcanizer', 'Vulcanizer'),
    ('electrician', 'Electrician'),
    ('plumber', 'Plumber'),
    ('tailor', 'Tailor'),
    ('barber', 'Barber / Salon'),
    ('generator_repair', 'Generator Repairer'),
    ('phone_repair', 'Phone Repair'),
    # Other
    ('bookshop', 'Bookshop'),
    ('electronics', 'Electronics'),
    ('furniture', 'Furniture'),
    ('alcohol', 'Wine & Spirits'),
    ('clothing', 'Clothing'),
    ('other', 'Other'),
]

OSM_CATEGORY_MAP = {
    'supermarket': 'supermarket',
    'mall': 'mall',
    'marketplace': 'market',
    'convenience': 'convenience',
    'greengrocer': 'grocery',
    'bakery': 'bakery',
    'coffee': 'coffee',
    'alcohol': 'alcohol',
    'butcher': 'grocery',
    'pharmacy': 'pharmacy',
    'fuel': 'fuel_station',
    'electronics': 'electronics',
    'furniture': 'furniture',
    'books': 'bookshop',
    'clothes': 'clothing',
    'hairdresser': 'barber',
    'beauty': 'barber',
    'department_store': 'mall',
    'houseware': 'furniture',
    'salon': 'barber',
    'toys': 'other',
    'sports': 'other',
    'frame': 'other',
    'candles': 'other',
    'bicycle': 'other',
}

class StoreType(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    name = models.CharField(unique=True, max_length=100)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ["created_at"]

class Store(models.Model):
    id = models.CharField(primary_key=True, max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)
    name = models.CharField(max_length=100)
    rating = models.FloatField(null=True, validators=[MinValueValidator(0.0), MaxValueValidator(5.0)])
    store_type = models.CharField(max_length=50, db_index=True, null=True, blank=True)
    opening_hour = models.TimeField(null=True, blank=True)
    closing_hour = models.TimeField(null=True, blank=True)
    city = models.CharField(max_length=50, db_index=True)
    latitude = models.FloatField(null=True)
    longitude = models.FloatField(null=True)
    location = models.PointField(null=True, srid=4326)
    address = models.CharField(max_length=200)
    phone = models.CharField(null=True, blank=True, max_length=100)

    # New fields
    description = models.TextField(blank=True, default='')
    whatsapp = models.CharField(max_length=20, blank=True, default='')
    website = models.URLField(blank=True, default='')
    image = models.ImageField(upload_to='places/', null=True, blank=True)
    neighborhood = models.CharField(max_length=100, blank=True, default='')

    # Data source tracking
    source = models.CharField(
        max_length=20,
        choices=[('osm', 'OpenStreetMap'), ('community', 'Community Added')],
        default='osm'
    )
    added_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL)
    is_verified = models.BooleanField(default=False)
    verification_count = models.IntegerField(default=0)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['city', 'store_type']),
        ]

    def __str__(self):
        return self.name

    @property
    def active_reports(self):
        from django.utils import timezone
        from datetime import timedelta
        cutoff = timezone.now() - timedelta(hours=24)
        reports_dict = {}
        for rtype in ['fuel', 'cooking_gas', 'cash_pos', 'water', 'electricity']:
            report = self.reports.filter(report_type=rtype, created_at__gte=cutoff).first()
            if report:
                from django.contrib.humanize.templatetags.humanize import naturaltime
                diff = timezone.now() - report.created_at
                freshness = 'expired'
                if diff < timedelta(hours=2):
                    freshness = 'fresh'
                elif diff < timedelta(hours=12):
                    freshness = 'recent'
                elif diff < timedelta(hours=24):
                    freshness = 'stale'
                
                reports_dict[rtype] = {
                    'id': report.id,
                    'status': report.status,
                    'status_display': report.get_status_display(),
                    'price': report.price,
                    'notes': report.notes,
                    'created_at_formatted': naturaltime(report.created_at),
                    'freshness': freshness,
                    'username': report.user.username if report.user else 'Anonymous'
                }
        return reports_dict

class CommunityReport(models.Model):
    REPORT_TYPES = [
        ('fuel', 'Fuel / Petrol'),
        ('cooking_gas', 'Cooking Gas'),
        ('cash_pos', 'POS Cash'),
        ('water', 'Water Depot'),
        ('electricity', 'Electricity / Grid Power'),
    ]
    STATUS_CHOICES = [
        ('available', 'Available'),
        ('scarce', 'Scarce / Long Queue'),
        ('unavailable', 'Out of Stock / Unavailable'),
    ]
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    store = models.ForeignKey(Store, on_delete=models.CASCADE, related_name='reports')
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    report_type = models.CharField(max_length=20, choices=REPORT_TYPES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    notes = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.get_report_type_display()}: {self.get_status_display()} at {self.store.name}"

class Review(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    store = models.ForeignKey(Store, on_delete=models.CASCADE, related_name='reviews')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reviews')
    rating = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    comment = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = ('store', 'user')

    def __str__(self):
        return f"{self.user.username}'s {self.rating}-star review for {self.store.name}"

    def update_store_rating(self):
        avg = self.store.reviews.aggregate(models.Avg('rating'))['rating__avg']
        self.store.rating = round(avg, 1) if avg is not None else 0.0
        self.store.save(update_fields=['rating'])

class Notification(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    title = models.CharField(max_length=255)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Notification for {self.user.username}: {self.title}"

# Signals for automated notification triggering
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from wishlists.models import Wishlist, Trip

@receiver(post_save, sender=Review)
@receiver(post_delete, sender=Review)
def update_store_rating_on_change(sender, instance, **kwargs):
    instance.update_store_rating()

@receiver(post_save, sender=Trip)
def create_trip_notifications(sender, instance, created, **kwargs):
    if created:
        store = instance.store
        helper = instance.helper
        from accounts.models import UserProfile
        from django.contrib.gis.measure import D
        
        nearby_profiles = UserProfile.objects.filter(
            home_location__distance_lte=(store.location, D(km=10))
        ).exclude(user=helper)
        
        for profile in nearby_profiles:
            Notification.objects.create(
                user=profile.user,
                title="🚗 New Trip Nearby",
                message=f"{helper.username} is planning a trip to {store.name}. If you need any errands, submit a request!"
            )

@receiver(post_save, sender=CommunityReport)
def create_report_notifications(sender, instance, created, **kwargs):
    if created and instance.status in ['scarce', 'unavailable']:
        store = instance.store
        from accounts.models import UserProfile
        from django.contrib.gis.measure import D
        
        queryset = UserProfile.objects.filter(
            home_location__distance_lte=(store.location, D(km=10))
        )
        if instance.user:
            queryset = queryset.exclude(user=instance.user)
            
        for profile in queryset:
            Notification.objects.create(
                user=profile.user,
                title="⚠️ Scarcity Alert",
                message=f"{instance.get_report_type_display()} is reported {instance.get_status_display()} at {store.name}."
            )

@receiver(post_save, sender=Wishlist)
def create_errand_notifications(sender, instance, created, **kwargs):
    if instance.status != 'PENDING':
        buyer_username = instance.buyer
        try:
            buyer_user = User.objects.get(username=buyer_username)
        except User.DoesNotExist:
            return
            
        status_msg_map = {
            'ACCEPTED': f"Your errand request for {instance.store.name} has been ACCEPTED by {instance.wishmaster}!",
            'PICKED_UP': f"Your items from {instance.store.name} have been PICKED UP by {instance.wishmaster}!",
            'FULFILLED': f"Your items from {instance.store.name} have been DELIVERED by {instance.wishmaster}!",
            'CANCELLED': f"Your errand request for {instance.store.name} was CANCELLED.",
        }
        
        msg = status_msg_map.get(instance.status)
        if msg:
            from django.utils import timezone
            from datetime import timedelta
            one_min_ago = timezone.now() - timedelta(minutes=1)
            last_notif = Notification.objects.filter(
                user=buyer_user, 
                title="📦 Errand Update", 
                message=msg,
                created_at__gte=one_min_ago
            ).exists()
            if not last_notif:
                Notification.objects.create(
                    user=buyer_user,
                    title="📦 Errand Update",
                    message=msg
                )
