# NearbyNG — Implementation Plan

> Evolving Kartpool into a neighborhood intelligence & community errand platform for Nigeria.
> 
> *"Google Maps tells you where. Chowdeck brings you food. NearbyNG tells you what's available, what it costs, and your neighbor can bring it to you."*

---

## Current Codebase Inventory

| Component | File(s) | What Exists | Status |
|---|---|---|---|
| **Django Config** | [settings.py](file:///c:/Users/Developer/Documents/leonard/kartpool/kartpool/settings.py), [urls.py](file:///c:/Users/Developer/Documents/leonard/kartpool/kartpool/urls.py) | Django 3.0.6, PostGIS, DRF | Working ✅ |
| **Store Model** | [models.py](file:///c:/Users/Developer/Documents/leonard/kartpool/stores/models.py) | Store + StoreType with PointField, lat/lon, address, phone | Working ✅ |
| **Store API** | [views.py](file:///c:/Users/Developer/Documents/leonard/kartpool/stores/views.py), [services.py](file:///c:/Users/Developer/Documents/leonard/kartpool/stores/services.py) | Proximity query via PostGIS | Working ✅ |
| **Wishlist Model** | [models.py](file:///c:/Users/Developer/Documents/leonard/kartpool/wishlists/models.py) | Wishlist with buyer, items[], status, wishmaster | Working ✅ |
| **Wishlist API** | [views.py](file:///c:/Users/Developer/Documents/leonard/kartpool/wishlists/views.py), [services.py](file:///c:/Users/Developer/Documents/leonard/kartpool/wishlists/services.py) | CRUD + proximity filtering | Working ✅ |
| **Frontend** | [index.html](file:///c:/Users/Developer/Documents/leonard/kartpool/home/templates/home/index.html), [JS modules](file:///c:/Users/Developer/Documents/leonard/kartpool/home/static/home/modules), [CSS](file:///c:/Users/Developer/Documents/leonard/kartpool/home/static/home/stylesheets/index.css) | Mapbox GL v1.12, vanilla JS, CSS flexbox | Working ✅ |
| **Data Import** | [import_stores.py](file:///c:/Users/Developer/Documents/leonard/kartpool/stores/management/commands/import_stores.py) | OSM JSON import with node + way support | Working ✅ |
| **Auth** | None | Username passed as query param `?username=john` | ⚠️ No real auth |

---

## Architecture Overview

```mermaid
graph TB
    subgraph "Phase 1 - Foundation"        
        A1["Add proper authentication"]
        A2["Expand Store model with categories"]
        A3["Redesign UI - mobile-first"]
        A4["User profiles with location"]
    end

    subgraph "Phase 2 - Community Intelligence"
        B1["Availability Reports model"]
        B2["Price tracking per store"]
        B3["Scarcity alerts system"]
        B4["Report freshness & decay"]
        B5["Category-based search + filter"]
    end

    subgraph "Phase 3 - Trip Pooling"
        C1["'I'm Going' trip broadcasts"]
        C2["Errand requests on trips"]
        C3["Request lifecycle tracking"]
        C4["Trip route optimization"]
    end

    subgraph "Phase 4 - Trust & Discovery"
        D1["Rating & review system"]
        D2["Community vendor registry"]
        D3["WhatsApp integration"]
        D4["Neighborhood scoping"]
    end

    subgraph "Phase 5 - Polish"
        E1["PWA support"]
        E2["Push notifications"]
        E3["Performance + caching"]
    end

    A1 --> A2 --> A3 --> A4 --> A5
    A5 --> B1 --> B2 --> B3 --> B4 --> B5
    B5 --> C1 --> C2 --> C3 --> C4
    C4 --> D1 --> D2 --> D3 --> D4
    D4 --> E1 --> E2 --> E3
```

---

## Phase 1: Foundation (Build on existing Kartpool)

> **Goal:** Modernize the stack, add real authentication, expand the store/place model, and redesign the UI for mobile-first usage.

### 1.1 Upgrade Django & Dependencies

#### [MODIFY] [requirements.txt](file:///c:/Users/Developer/Documents/leonard/kartpool/requirements.txt)

Upgrade core dependencies to current stable versions:

```
Django>=5.1,<5.2
psycopg2-binary>=2.9
djangorestframework>=3.15
django-environ>=0.11
django-cors-headers>=4.4        # For API access from mobile/PWA
django-filter>=24.3              # Advanced filtering on API endpoints  
Pillow>=10.4                     # Image uploads for places/profiles
gunicorn>=22.0
```

> [!IMPORTANT]
> Django 3.0 is EOL. Upgrading to 5.x gives us async views, improved ORM, better security defaults, and a supported platform. The codebase is small enough that migration should be straightforward — main changes are `DEFAULT_AUTO_FIELD` setting and any deprecated URL patterns.

#### [MODIFY] [settings.py](file:///c:/Users/Developer/Documents/leonard/kartpool/kartpool/settings.py)

- Add `DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'`
- Add `corsheaders` to `INSTALLED_APPS` and middleware
- Add `django_filters` to `INSTALLED_APPS`
- Configure DRF defaults (pagination, auth, filtering)
- Add media file settings for image uploads

---

### 1.2 Add Proper Authentication

#### [NEW] `accounts` app

Create a new Django app for user management:

```
accounts/
├── __init__.py
├── models.py          # UserProfile with location, neighborhood
├── serializers.py     # Registration, login, profile serializers
├── views.py           # Registration, login, profile API views
├── urls.py            # Auth URL routes
├── admin.py
└── migrations/
```

#### [NEW] [accounts/models.py]

```python
class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    phone = models.CharField(max_length=20)               # Nigerian phone number
    neighborhood = models.CharField(max_length=100)        # e.g., "Wuse 2", "Garki", "Lekki Phase 1"
    city = models.CharField(max_length=50)                 # e.g., "Abuja", "Lagos"
    home_location = models.PointField(null=True)           # Home/default location
    latitude = models.FloatField(null=True)
    longitude = models.FloatField(null=True)
    is_verified = models.BooleanField(default=False)       # Phone verification
    reputation_score = models.FloatField(default=0.0)      # Built from ratings
    trips_completed = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
```

**Auth approach:** Django's built-in auth with session-based login for the web UI. Token auth (DRF `TokenAuthentication`) for future mobile app/API access.

#### [MODIFY] [home/templates/home/index.html](file:///c:/Users/Developer/Documents/leonard/kartpool/home/templates/home/index.html)

- Replace `?username=john` query param with proper Django `{% if user.is_authenticated %}` template logic
- Add login/register links in header

#### [NEW] `accounts/templates/accounts/login.html`, `register.html`

Simple, mobile-friendly login and registration forms.

---

### 1.3 Expand Store → Place Model (Nigeria-Aware Categories)

#### [MODIFY] [stores/models.py](file:///c:/Users/Developer/Documents/leonard/kartpool/stores/models.py)

Rename concept from "Store" to "Place" and add Nigeria-relevant categories. We'll keep the existing `Store` model name for backwards compatibility but expand its fields:

```python
PLACE_CATEGORIES = [
    # Shopping
    ('supermarket', 'Supermarket'),
    ('mall', 'Shopping Mall'),
    ('market', 'Open Market'),
    ('convenience', 'Convenience Store'),
    
    # Food & Drink
    ('restaurant', 'Restaurant'),
    ('bakery', 'Bakery'),
    ('bukka', 'Bukka / Local Food'),
    ('suya_spot', 'Suya Spot'),
    ('bar', 'Bar / Lounge'),
    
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
    ('other', 'Other'),
]

class Store(models.Model):
    # Existing fields (kept for compatibility)
    id = models.CharField(primary_key=True, max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)
    name = models.CharField(max_length=100)
    store_type = models.CharField(choices=PLACE_CATEGORIES, max_length=50)
    location = models.PointField(null=True)
    latitude = models.FloatField(null=True)
    longitude = models.FloatField(null=True)
    address = models.CharField(max_length=200)
    phone = models.CharField(null=True, max_length=100)
    city = models.CharField(max_length=50)
    
    # New fields
    description = models.TextField(blank=True, default='')
    image = models.ImageField(upload_to='places/', null=True, blank=True)
    whatsapp = models.CharField(max_length=20, blank=True, default='')
    is_community_added = models.BooleanField(default=False)    # vs OSM import
    added_by = models.ForeignKey(User, null=True, on_delete=models.SET_NULL)
    is_verified = models.BooleanField(default=False)
    opening_hour = models.TimeField(null=True)
    closing_hour = models.TimeField(null=True)
    rating = models.FloatField(null=True, validators=[...])
    rating_count = models.IntegerField(default=0)
```

#### [MODIFY] [stores/serializers.py](file:///c:/Users/Developer/Documents/leonard/kartpool/stores/serializers.py)

Update serializers to include new fields and add a `PlaceDetailSerializer` with full info.

#### [MODIFY] [stores/views.py](file:///c:/Users/Developer/Documents/leonard/kartpool/stores/views.py)

- Add filtering by `store_type` (category) to the list endpoint
- Add search by name
- Add a "create place" endpoint (community-contributed)
- Handle `lat`/`lng` as optional (return all if not provided, for listing views)

---

### 1.4 Redesign Frontend (Mobile-First)

#### [MODIFY] [home/templates/home/index.html](file:///c:/Users/Developer/Documents/leonard/kartpool/home/templates/home/index.html)

Complete redesign with:
- **Mobile-first responsive layout** (most Nigerian users are on phones)
- **Bottom navigation bar** with tabs: Map, Nearby, Trips, Profile
- **Category filter bar** at the top of the map (pills: All, Fuel, Pharmacy, Food, POS, etc.)
- **Search bar** for finding places by name
- **Proper store/place cards** with image, category icon, distance, rating

#### [MODIFY] [home/static/home/stylesheets/index.css](file:///c:/Users/Developer/Documents/leonard/kartpool/home/static/home/stylesheets/index.css)

Complete CSS rewrite:
- Modern design system with CSS custom properties
- Dark/light mode support
- Mobile-first breakpoints
- Card-based UI components
- Smooth transitions and micro-animations
- Nigeria-themed accent colors (green/white)

#### [MODIFY] JS Modules ([api.js](file:///c:/Users/Developer/Documents/leonard/kartpool/home/static/home/modules/api.js), [map.js](file:///c:/Users/Developer/Documents/leonard/kartpool/home/static/home/modules/map.js), [stores.js](file:///c:/Users/Developer/Documents/leonard/kartpool/home/static/home/modules/stores.js), etc.)

- Update API calls to use auth tokens
- Add category filtering to store fetching
- Upgrade Mapbox GL JS from v1.12 to v3.x (free tier now available without tokens for many use cases, or keep Mapbox with updated SDK)
- Add custom map markers per category (different icons for fuel, pharmacy, food, etc.)
- Improve map popup UIs with action buttons (WhatsApp, report availability, etc.)
- Add auto-geolocation on page load (no more manual geocoder search as the only entry point)

---

## Phase 2: Community Intelligence

> **Goal:** The features that make this NOT Google Maps — crowd-sourced availability, price intelligence, and scarcity alerts.

### 2.1 Availability Reports

#### [NEW] `reports` app

```
reports/
├── __init__.py
├── models.py
├── serializers.py
├── views.py
├── services.py
├── urls.py
└── migrations/
```

#### [NEW] [reports/models.py]

```python
AVAILABILITY_CHOICES = [
    ('available', 'Available'),
    ('limited', 'Limited / Running Low'),
    ('unavailable', 'Not Available'),
    ('long_queue', 'Available but Long Queue'),
]

class AvailabilityReport(models.Model):
    """Crowd-sourced report: 'This place has/doesn't have X right now'"""
    store = models.ForeignKey('stores.Store', on_delete=models.CASCADE, related_name='reports')
    reporter = models.ForeignKey(User, on_delete=models.CASCADE)
    item_name = models.CharField(max_length=100)          # "PMS", "Cooking Gas 12.5kg", "Paracetamol"
    status = models.CharField(choices=AVAILABILITY_CHOICES, max_length=20)
    price = models.DecimalField(max_digits=10, decimal_places=2, null=True)   # ₦ price
    queue_time_minutes = models.IntegerField(null=True)    # Estimated queue time
    note = models.TextField(blank=True, default='')        # "Only selling to those with jerrycans"
    created_at = models.DateTimeField(auto_now_add=True)
    upvotes = models.IntegerField(default=0)
    downvotes = models.IntegerField(default=0)
    
    @property
    def freshness_hours(self):
        """How old is this report?"""
        delta = timezone.now() - self.created_at
        return delta.total_seconds() / 3600
    
    @property
    def is_stale(self):
        """Reports older than 4 hours are considered stale"""
        return self.freshness_hours > 4

class ReportVote(models.Model):
    """Track who voted on a report to prevent duplicates"""
    report = models.ForeignKey(AvailabilityReport, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    is_upvote = models.BooleanField()
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('report', 'user')
```

#### [NEW] [reports/views.py]

API endpoints:
- `POST /reports/` — Submit a new availability report
- `GET /reports/?lat=X&lng=Y&item=fuel` — Get recent reports near a location, optionally filtered by item
- `POST /reports/{id}/vote/` — Upvote or downvote a report
- `GET /reports/trending/?lat=X&lng=Y` — Most-reported items nearby (indicates what people are looking for)

### 2.2 Price Tracking

#### [NEW] [reports/models.py] (within reports app)

```python
class PriceReport(models.Model):
    """Track prices at specific stores over time"""
    store = models.ForeignKey('stores.Store', on_delete=models.CASCADE)
    reporter = models.ForeignKey(User, on_delete=models.CASCADE)
    item_name = models.CharField(max_length=100)       # "Rice 50kg", "PMS per litre"
    price = models.DecimalField(max_digits=10, decimal_places=2)
    unit = models.CharField(max_length=20, default='each')  # "per litre", "per kg", "each"
    created_at = models.DateTimeField(auto_now_add=True)
```

API endpoints:
- `GET /prices/?item=rice&lat=X&lng=Y` — Compare prices for an item across nearby stores
- `POST /prices/` — Report a price

### 2.3 Scarcity Alerts

#### [NEW] [reports/models.py] (within reports app)

```python
class ScarcityAlert(models.Model):
    """User subscribes: 'Alert me when fuel is available within 5km'"""
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    item_name = models.CharField(max_length=100)
    radius_km = models.FloatField(default=5.0)
    location = models.PointField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
```

When a new `AvailabilityReport` is created with status `available`, check if any active `ScarcityAlert` within range matches — if so, notify the user (Phase 5 adds push notifications; initially can be in-app notification).

### 2.4 Frontend — Report UI

#### [MODIFY] Map popups and store detail cards

When a user clicks a store on the map, the detail popup now shows:
- Store info (name, category, address, phone, WhatsApp link)
- **Latest reports** — "PMS Available — ₦617/L — 1 hour ago (👍 12 👎 2)"
- **Report button** — "I was just here" → opens report form
- **Price history** — simple inline chart or list

#### [NEW] Report submission modal

Quick-submit form:
- Select item (auto-suggest from common items for that store type)
- Available / Limited / Not Available / Long Queue
- Price (optional)
- Note (optional)

---

## Phase 3: Trip Pooling (The Core Differentiator)

> **Goal:** The "I'm Going" broadcast and community errand system — what makes this NOT Chowdeck.

### 3.1 Trip Model (Replaces/Extends Wishlist)

#### [MODIFY] [wishlists/models.py](file:///c:/Users/Developer/Documents/leonard/kartpool/wishlists/models.py)

Evolve the Wishlist model into a proper Trip + ErrandRequest system:

```python
TRIP_STATUSES = [
    ('announced', 'Announced'),        # "I'm heading to Shoprite at 2pm"
    ('in_progress', 'In Progress'),    # Currently at the store
    ('completed', 'Completed'),        # Done, items delivered
    ('cancelled', 'Cancelled'),
]

class Trip(models.Model):
    """Someone announces: 'I'm going to [store/area]'"""
    runner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='trips')
    destination = models.ForeignKey('stores.Store', on_delete=models.SET_NULL, null=True)
    destination_name = models.CharField(max_length=100)    # Fallback if not a listed store
    departure_time = models.DateTimeField()                # When they plan to go
    status = models.CharField(choices=TRIP_STATUSES, max_length=20, default='announced')
    max_errands = models.IntegerField(default=5)           # How many requests they'll accept
    note = models.TextField(blank=True, default='')        # "Going with my car, can carry heavy items"
    runner_location = models.PointField(null=True)         # For proximity matching
    created_at = models.DateTimeField(auto_now_add=True)

ERRAND_STATUSES = [
    ('pending', 'Pending'),            # Waiting for runner to accept
    ('accepted', 'Accepted'),          # Runner accepted, will pick up
    ('picked_up', 'Picked Up'),        # Items purchased
    ('delivered', 'Delivered'),         # Items delivered to requester
    ('cancelled', 'Cancelled'),
]

class ErrandRequest(models.Model):
    """Someone asks: 'Can you get me X while you're there?'"""
    trip = models.ForeignKey(Trip, on_delete=models.CASCADE, related_name='errands')
    requester = models.ForeignKey(User, on_delete=models.CASCADE, related_name='errand_requests')
    items = ArrayField(models.CharField(max_length=200))    # ["2 loaves of bread", "1 pack butter"]
    estimated_cost = models.DecimalField(max_digits=10, decimal_places=2, null=True)
    tip_amount = models.DecimalField(max_digits=10, decimal_places=2, null=True)
    status = models.CharField(choices=ERRAND_STATUSES, max_length=20, default='pending')
    delivery_address = models.CharField(max_length=200, blank=True)
    delivery_location = models.PointField(null=True)
    note = models.TextField(blank=True, default='')        # "Please check expiry date"
    created_at = models.DateTimeField(auto_now_add=True)
```

> [!NOTE]
> The existing `Wishlist` model (buyer, items[], wishmaster, status) maps cleanly onto the new `ErrandRequest` model. We'll migrate the data rather than lose it.

### 3.2 Trip API

#### [NEW/MODIFY] Trip views

- `POST /trips/` — Announce a trip: "I'm going to Shoprite at 2pm"
- `GET /trips/?lat=X&lng=Y` — See announced trips near you
- `POST /trips/{id}/errands/` — Request an errand on someone's trip
- `PATCH /trips/{id}/` — Update trip status
- `PATCH /errands/{id}/` — Accept/update errand status
- `GET /my/trips/` — My announced trips
- `GET /my/errands/` — My errand requests

### 3.3 Frontend — Trip UI

Replace the current Wishlists panel with a richer Trip-based UI:

**"Nearby Trips" tab** — Shows announced trips near your location:
```
┌──────────────────────────────────────────┐
│ 🏃 Ada is heading to Shoprite Wuse       │
│ 📅 Today at 2:00 PM · 1.2km away         │
│ 📦 Accepting 3 more errands              │
│ [Request an errand]                       │
└──────────────────────────────────────────┘
```

**"I'm Going" button** (prominent, primary action):
- Select destination (from nearby places or type custom)
- Set departure time
- Set max errands
- Add note

**"My Errands" tab** — Track errand requests you've made:
- Status timeline: Pending → Accepted → Picked Up → Delivered

---

## Phase 4: Trust & Discovery

> **Goal:** Build the trust layer that makes strangers comfortable helping each other, and the discovery features for informal businesses.

### 4.1 Rating & Review System

#### [NEW] `reviews` app or add to `accounts`

```python
class Review(models.Model):
    """Rate a user after a completed trip/errand"""
    reviewer = models.ForeignKey(User, related_name='reviews_given', on_delete=models.CASCADE)
    reviewed_user = models.ForeignKey(User, related_name='reviews_received', on_delete=models.CASCADE)
    errand = models.ForeignKey(ErrandRequest, on_delete=models.CASCADE)
    rating = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
class PlaceReview(models.Model):
    """Review a store/place"""
    reviewer = models.ForeignKey(User, on_delete=models.CASCADE)
    store = models.ForeignKey('stores.Store', on_delete=models.CASCADE, related_name='reviews')
    rating = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
```

### 4.2 Community Vendor Registry ("Add a Place")

Allow users to add places that don't exist on OSM:
- Simple form: name, category, location (tap on map), phone, WhatsApp, photo
- Marked as `is_community_added = True`
- Other users can verify ("I confirm this place exists") — threshold of 3 verifications → `is_verified = True`
- Especially valuable for: POS agents, roadside mechanics, vulcanizers, local food spots

### 4.3 WhatsApp Integration

Nigeria's primary communication channel. For each store/place:
- "Chat on WhatsApp" button → `https://wa.me/234XXXXXXXXXX`
- For trips: "Contact runner on WhatsApp" button
- No in-app chat needed initially — WhatsApp handles it

### 4.4 Neighborhood Scoping

- Users set their neighborhood during registration
- Trip broadcasts are shown to users in the same or adjacent neighborhoods first
- Availability reports weighted higher from users in the same neighborhood
- Future: neighborhood-level leaderboards and community stats

---

## Phase 5: Polish & Progressive Web App

### 5.1 PWA Support

- Service worker for offline caching
- `manifest.json` for "Add to Home Screen"
- Critical for Nigeria: app-like experience without Play Store download, works on low-end devices, saves data

### 5.2 Push Notifications (via Web Push API)

- Scarcity alert triggered: "PMS now available at NNPC Wuse — 1.3km from you"
- New trip near you: "Ada is heading to your area, need anything?"
- Errand status update: "Your items have been picked up!"

### 5.3 Performance & Caching

- Redis caching for frequently-hit proximity queries
- Database query optimization (proper indexes on location fields)
- API response pagination
- Static file CDN

---

## Open Questions

> [!IMPORTANT]
> **1. Rebranding:** Do you want to rename the project from "Kartpool" to "NearbyNG" or keep the Kartpool name? This affects templates, URLs, repo name, etc.

> [!IMPORTANT]
> **2. Phase 1 scope:** Should we tackle all of Phase 1 in one go, or break it into sub-phases? Specifically:
> - **1A:** Django upgrade + auth only (get the foundation solid)
> - **1B:** Store model expansion + category system
> - **1C:** Frontend redesign
> 
> I'd recommend 1A → 1B → 1C sequentially.

> [!IMPORTANT]
> **3. Frontend approach:** The current frontend is vanilla JS + Django templates. For the redesign, options:
> - **Keep vanilla JS + Django templates** — Simpler, no build step, works now. Limit is it gets harder to maintain as UI complexity grows.
> - **Move to a JS framework (React/Vue) as a SPA** — Better for complex interactive UIs, but requires a build pipeline and changes the project structure significantly.
> - **Use HTMX + Django templates** — Middle ground. Dynamic interactions without a JS framework. Very Django-friendly, minimal JS, great for progressive enhancement.
> 
> I'd recommend **HTMX + Django templates** for this project — it keeps the Django-centric architecture, adds interactivity where needed, and is much simpler than a full SPA.

> [!NOTE]
> **4. Mapbox token:** The current code has a Mapbox access token hardcoded in [map.js](file:///c:/Users/Developer/Documents/leonard/kartpool/home/static/home/modules/map.js#L5). For a real product, this should be moved to a server-side config or use an alternative like **Leaflet.js + OpenStreetMap tiles** (completely free, no token needed). Which do you prefer?

---

## Verification Plan

### Phase 1 Verification
- Django 5.x migrations run cleanly
- User can register, login, logout
- Existing store data preserved after model expansion
- New category filter works on API: `GET /stores/?lat=X&lng=Y&type=pharmacy`
- Frontend renders on mobile viewport (375px width)
- All existing functionality (map, store popups, wishlists) still works

### Phase 2 Verification
- User can submit an availability report for a store
- Reports appear in store detail popups with freshness indicator
- Reports older than 4 hours show as "stale"
- Price comparison query returns sorted results
- Scarcity alert created and triggered when matching report arrives

### Phase 3 Verification
- User can announce a trip with destination + time
- Nearby users see the trip in their feed
- User can request an errand on a trip
- Status updates flow: Pending → Accepted → Picked Up → Delivered
- Existing wishlist data migrated to new model

### Phase 4 Verification
- User can rate another user after a completed errand
- User can add a new place via the map UI
- WhatsApp links open correctly on mobile
- Place verification counter increments correctly

### Phase 5 Verification
- PWA installable from Chrome/Safari on mobile
- Push notifications delivered for scarcity alerts
- Page load time under 3 seconds on 3G connection
