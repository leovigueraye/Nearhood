import os
import sys
import django
import json

# Add project root to path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(PROJECT_ROOT)

os.environ['DJANGO_SETTINGS_MODULE'] = 'nearhood.settings'
django.setup()

from django.test import Client
from django.conf import settings
settings.ALLOWED_HOSTS = ['testserver', '127.0.0.1']

from django.contrib.auth.models import User
from stores.models import Store
from wishlists.models import Wishlist, Trip
from django.utils import timezone
from datetime import timedelta

def run_test():
    print("=== Testing Phase 3 Trip Pooling & Errands ===")

    # 0. Set up users
    helper_user = User.objects.get(username='testuser')
    buyer_user, created = User.objects.get_or_create(username='buyeruser')
    if created:
        buyer_user.set_password('Password123')
        buyer_user.save()
        print("Created buyeruser for testing.")
    
    # Clean up any existing test trips or wishlists to prevent contamination
    Trip.objects.all().delete()
    Wishlist.objects.all().delete()

    # 1. Initialize Client and log in helper
    client_helper = Client()
    client_helper.force_login(helper_user)
    print("Logged in helper user.")

    # Get test store
    store = Store.objects.get(id='f324c945-31e5-4d0d-a636-c567b0cd2eff')
    print(f"Target Store: {store.name}")

    # 2. Helper broadcasts a trip
    print("\n--- Broadcasting a Trip ---")
    departure_time = timezone.now() + timedelta(hours=2)
    trip_data = {
        'store': store.id,
        'departure_time': departure_time.isoformat(),
        'notes': 'Going by car, happy to carry heavy items.'
    }
    
    response = client_helper.post('/api/trips/', trip_data, HTTP_HX_REQUEST='true')
    print(f"Broadcast Trip Response Status: {response.status_code}")
    assert response.status_code == 201 or response.status_code == 200, f"Trip creation failed: {response.content}"
    
    trip = Trip.objects.latest('created_at')
    print(f"Trip created successfully: helper={trip.helper.username}, status={trip.status}")
    assert trip.helper == helper_user
    assert trip.status == "PLANNED"

    # 3. Buyer posts a standalone errand request
    print("\n--- Posting a Standalone Errand Request ---")
    client_buyer = Client()
    client_buyer.force_login(buyer_user)
    
    errand_data = {
        'store': store.id,
        'items': json.dumps(['1 loaf of bread', '2 tins of peak milk']),
    }
    
    response = client_buyer.post('/api/wishlists/', errand_data, HTTP_HX_REQUEST='true')
    print(f"Post Errand Response Status: {response.status_code}")
    assert response.status_code == 201 or response.status_code == 200, f"Errand request failed: {response.content}"
    
    errand = Wishlist.objects.latest('created_at')
    print(f"Errand created successfully: buyer={errand.buyer}, status={errand.status}")
    assert errand.buyer == buyer_user.username
    assert errand.status == "PENDING"

    # 4. Helper claims the errand request
    print("\n--- Helper Claims the Errand ---")
    claim_data = {
        'trip': str(trip.id)
    }
    response = client_helper.post(f'/api/wishlists/{errand.id}/claim/', claim_data, HTTP_HX_REQUEST='true')
    print(f"Claim Errand Response Status: {response.status_code}")
    assert response.status_code == 200, f"Errand claim failed: {response.content}"
    
    errand.refresh_from_db()
    print(f"Errand claimed successfully: helper={errand.wishmaster}, status={errand.status}")
    assert errand.wishmaster == helper_user.username
    assert errand.status == "ACCEPTED"
    assert errand.trip == trip

    # 5. Helper marks items as picked up
    print("\n--- Helper Marks Errand as Picked Up ---")
    response = client_helper.post(f'/api/wishlists/{errand.id}/pickup/', {}, HTTP_HX_REQUEST='true')
    print(f"Pickup Errand Response Status: {response.status_code}")
    assert response.status_code == 200, f"Errand pickup failed: {response.content}"
    
    errand.refresh_from_db()
    print(f"Errand status updated: status={errand.status}")
    assert errand.status == "PICKED_UP"

    # 6. Helper marks items as delivered
    print("\n--- Helper Marks Errand as Delivered ---")
    response = client_helper.post(f'/api/wishlists/{errand.id}/deliver/', {}, HTTP_HX_REQUEST='true')
    print(f"Deliver Errand Response Status: {response.status_code}")
    assert response.status_code == 200, f"Errand delivery failed: {response.content}"
    
    errand.refresh_from_db()
    print(f"Errand status updated: status={errand.status}")
    assert errand.status == "FULFILLED"

    print("\n=== All Errand Lifecycle Tests Passed Successfully! ===")

if __name__ == '__main__':
    run_test()
