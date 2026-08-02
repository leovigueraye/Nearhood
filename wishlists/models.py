import uuid
from django.db import models
from django.contrib.auth.models import User
from django.contrib.postgres.fields import ArrayField

WISHLIST_STATUSES = [
    ("PENDING", "Pending"),
    ("ACCEPTED", "Accepted"),
    ("PICKED_UP", "Picked Up"),
    ("FULFILLED", "Fulfilled"),
    ("CANCELLED", "Cancelled"),
]

class Trip(models.Model):
    STATUS_CHOICES = [
        ("PLANNED", "Planned"),
        ("ACTIVE", "Shopping / Active"),
        ("COMPLETED", "Completed"),
        ("CANCELLED", "Cancelled"),
    ]
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    helper = models.ForeignKey(User, on_delete=models.CASCADE, related_name='trips')
    store = models.ForeignKey('stores.Store', on_delete=models.CASCADE, related_name='trips')
    departure_time = models.DateTimeField()
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default="PLANNED")
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['departure_time']

    def __str__(self):
        return f"{self.helper.username} going to {self.store.name} at {self.departure_time}"

class Wishlist(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    buyer = models.CharField(max_length=100)
    wishmaster = models.CharField(max_length=100, blank=True, default='')
    items = ArrayField(models.CharField(max_length=100))
    status = models.CharField(
        choices=WISHLIST_STATUSES,
        default="PENDING",
        max_length=15
    )
    store = models.ForeignKey(
        "stores.Store",
        related_name="wishlists",
        on_delete=models.SET_NULL,
        null=True
    )
    trip = models.ForeignKey(
        Trip,
        related_name="errands",
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    def __str__(self):
        return f"Errand for {self.buyer} at {self.store.name if self.store else 'Unknown'}"
