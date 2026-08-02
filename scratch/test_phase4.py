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
from stores.models import Store, Review

def run_test():
    print("=== Testing Phase 4 Trust & Discovery ===")

    # 0. Set up users
    user1 = User.objects.get(username='testuser')
    user2, created = User.objects.get_or_create(username='testuser2')
    if created:
        user2.set_password('Password123')
        user2.save()
        print("Created testuser2.")

    # Clean up existing reviews for test store to avoid contamination
    store = Store.objects.get(id='f324c945-31e5-4d0d-a636-c567b0cd2eff')
    Review.objects.filter(store=store).delete()
    store.rating = 0.0
    store.save()

    print(f"Target Store: {store.name} (Initial Rating: {store.rating})")

    # 1. User 1 submits a 5-star review
    print("\n--- Submitting User 1 Review (5 Stars) ---")
    client1 = Client()
    client1.force_login(user1)
    
    review_data = {
        'rating': 5,
        'comment': 'Amazing customer service, always fully stocked!'
    }
    
    response = client1.post(f'/api/stores/{store.id}/review/', review_data, HTTP_HX_REQUEST='true')
    print(f"Response Status: {response.status_code}")
    assert response.status_code == 200, f"Review failed: {response.content}"
    
    store.refresh_from_db()
    print(f"Store Rating after User 1 Review: {store.rating}")
    assert store.rating == 5.0, f"Rating mismatch: {store.rating}"

    # 2. User 2 submits a 3-star review
    print("\n--- Submitting User 2 Review (3 Stars) ---")
    client2 = Client()
    client2.force_login(user2)
    
    review_data2 = {
        'rating': 3,
        'comment': 'Good place but queues are slightly long.'
    }
    
    response2 = client2.post(f'/api/stores/{store.id}/review/', review_data2, HTTP_HX_REQUEST='true')
    print(f"Response Status: {response2.status_code}")
    assert response2.status_code == 200, f"Review failed: {response2.content}"
    
    store.refresh_from_db()
    print(f"Store Rating after User 2 Review: {store.rating}")
    # (5 + 3) / 2 = 4.0
    assert store.rating == 4.0, f"Rating mismatch: {store.rating}"

    # 3. Delete User 2's review to test delete rating recalculation trigger
    print("\n--- Deleting User 2 Review ---")
    Review.objects.filter(store=store, user=user2).delete()
    
    store.refresh_from_db()
    print(f"Store Rating after User 2 Review deletion: {store.rating}")
    # Falls back to User 1's 5.0 rating
    assert store.rating == 5.0, f"Rating mismatch after delete: {store.rating}"

    print("\n=== All Trust & Discovery Caching Tests Passed Successfully! ===")

if __name__ == '__main__':
    run_test()
