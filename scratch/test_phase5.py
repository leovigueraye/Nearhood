import os
import sys
import django
import json

# Add project root to path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(PROJECT_ROOT)
sys.stdout.reconfigure(encoding='utf-8')

os.environ['DJANGO_SETTINGS_MODULE'] = 'nearhood.settings'
django.setup()

from django.test import Client
from django.conf import settings
settings.ALLOWED_HOSTS = ['testserver', '127.0.0.1']

from django.contrib.auth.models import User
from django.contrib.gis.geos import Point
from stores.models import Store, Notification
from wishlists.models import Trip
from django.utils import timezone
from datetime import timedelta

def run_test():
    print("=== Testing Phase 5 Polish & PWA Notifications ===")

    # 0. Set up users and profiles
    helper_user = User.objects.get(username='testuser')
    buyer_user = User.objects.get(username='buyeruser')

    # Get test store
    store = Store.objects.get(id='f324c945-31e5-4d0d-a636-c567b0cd2eff')
    
    # Configure buyer profile coords near store (so they receive trip notification)
    buyer_profile = buyer_user.profile
    buyer_profile.home_location = Point(float(store.longitude), float(store.latitude), srid=4326)
    buyer_profile.save()
    
    # Clear existing notifications to isolate test
    Notification.objects.all().delete()
    Trip.objects.all().delete()

    print(f"Target Store: {store.name}")
    print(f"Buyer Coordinates: {buyer_profile.home_location.y}, {buyer_profile.home_location.x}")

    # 1. Helper creates a new trip
    print("\n--- Broadcasting a Trip (Triggers Notification) ---")
    client_helper = Client()
    client_helper.force_login(helper_user)

    departure_time = timezone.now() + timedelta(hours=3)
    trip_data = {
        'store': store.id,
        'departure_time': departure_time.isoformat(),
        'notes': 'Checking out new products.'
    }
    
    response = client_helper.post('/api/trips/', trip_data, HTTP_HX_REQUEST='true')
    assert response.status_code == 200 or response.status_code == 201

    # Assert notification was created for buyer
    notifications = Notification.objects.filter(user=buyer_user)
    print(f"Notifications created for buyer: {notifications.count()}")
    assert notifications.count() == 1, "Notification was not triggered for nearby user!"
    
    notification = notifications.first()
    print(f"Alert title: {notification.title}")
    print(f"Alert message: {notification.message}")
    assert notification.title == "🚗 New Trip Nearby"
    assert not notification.is_read

    # 2. Buyer fetches notifications dropdown HTML
    print("\n--- Fetching Notifications Dropdown ---")
    client_buyer = Client()
    client_buyer.force_login(buyer_user)

    response = client_buyer.get('/api/notifications/dropdown_html/', HTTP_HX_REQUEST='true')
    print(f"Dropdown response status: {response.status_code}")
    assert response.status_code == 200
    html_content = response.content.decode()
    assert "New Trip Nearby" in html_content
    assert "testuser is planning a trip to Grace and Favor Supermarket" in html_content
    print("Notification is present in dropdown feed HTML.")

    # 3. Buyer marks all notifications as read
    print("\n--- Marking Notifications as Read ---")
    response = client_buyer.post('/api/notifications/mark_all_read/', HTTP_HX_REQUEST='true')
    print(f"Mark all read response status: {response.status_code}")
    assert response.status_code == 200

    notification.refresh_from_db()
    print(f"Notification read status: is_read={notification.is_read}")
    assert notification.is_read

    print("\n=== All PWA & In-App Notification Trigger Tests Passed Successfully! ===")

if __name__ == '__main__':
    run_test()
