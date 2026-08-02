import os
import sys
import django
import json

# Add project root to path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(PROJECT_ROOT)

os.environ['DJANGO_SETTINGS_MODULE'] = 'nearhood.settings'
django.setup()

from django.conf import settings
settings.ALLOWED_HOSTS = ['testserver', '127.0.0.1']

from django.test import Client
from django.contrib.auth.models import User
from stores.models import Store, CommunityReport
from django.utils import timezone

def run_test():
    print("=== Testing Phase 2 Backend & Templates ===")
    
    # 1. Initialize test client and user
    client = Client()
    user = User.objects.get(username='testuser')
    client.force_login(user)
    print("Logged in successfully as testuser.")

    # 2. Get store info
    store = Store.objects.get(id='f324c945-31e5-4d0d-a636-c567b0cd2eff')
    print(f"Testing on store: {store.name} (ID: {store.id})")

    # 3. Submit availability report
    print("\n--- Submitting report via POST ---")
    data = {
        'report_type': 'cooking_gas',
        'status': 'scarce',
        'price': '1100.00',
        'notes': 'Long queue at the gate but moving.'
    }
    
    # Test POST with HTMX headers (expects HTML render of place_detail.html)
    response = client.post(
        f'/api/stores/{store.id}/report/', 
        data, 
        HTTP_HX_REQUEST='true'
    )
    
    print(f"POST status code: {response.status_code}")
    assert response.status_code == 200 or response.status_code == 201, f"Failed: {response.content}"
    
    # Check if place_detail template rendered active reports correctly
    html_content = response.content.decode('utf-8')
    print("Verifying detail panel rendering contains report:")
    print(f"Contains 'Live Status': {'Live Status' in html_content}")
    print(f"Contains 'Cooking Gas': {'Cooking Gas' in html_content}")
    print(f"Contains 'Scarce': {'Scarce' in html_content}")
    print(f"Contains '1,100': {'1,100' in html_content}")
    
    assert 'Live Status' in html_content, "Missing Live Status title in detail HTML"
    assert 'Cooking Gas' in html_content, "Missing Cooking Gas label"
    assert 'Scarce' in html_content, "Missing status text"
    
    # 4. Get active reports feed
    print("\n--- Fetching live reports feed via GET ---")
    # Test GET with coordinates and HTMX headers (expects HTML render of reports_feed.html)
    feed_response = client.get(
        f'/api/reports/?lat=9.05785&lng=7.49508', 
        HTTP_HX_REQUEST='true'
    )
    
    print(f"GET status code: {feed_response.status_code}")
    assert feed_response.status_code == 200, f"Failed: {feed_response.content}"
    
    feed_html = feed_response.content.decode('utf-8')
    print("Verifying reports feed rendering:")
    print(f"Contains 'Grace and Favor': {'Grace and Favor' in feed_html}")
    print(f"Contains 'Cooking Gas': {'Cooking Gas' in feed_html}")
    print(f"Contains '1,100': {'1,100' in feed_html}")
    print(f"Contains 'Show on Map': {'Show on Map' in feed_html}")
    
    assert 'Grace and Favor' in feed_html, "Missing store name in feed HTML"
    assert 'Cooking Gas' in feed_html, "Missing report type in feed HTML"
    assert 'Show on Map' in feed_html, "Missing Show on Map button in feed HTML"

    print("\n=== All Tests Passed Successfully! ===")

if __name__ == '__main__':
    run_test()
