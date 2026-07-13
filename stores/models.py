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
