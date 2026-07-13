# Nearhood — Implementation Plan (Final)

> Neighborhood intelligence & community errand platform.
> *"Find what's available, what it costs, and your neighbor can bring it to you."*

---

## Decisions Locked In

| Decision | Choice |
|---|---|
| **Name** | Nearhood |
| **Python** | 3.13 |
| **Django** | 6.0.7 |
| **Frontend** | HTMX + Django templates |
| **Map** | Leaflet.js + OpenStreetMap tiles (free, no API key) |
| **Phase 1 approach** | All at once (auth + places + UI + data pipeline) |
| **Data pipeline** | Overpass API automated tiling + Community-contributed |
| **Initial data** | Abuja |
| **"Add a Place"** | Moved to Phase 1 |

---

## Phase 1: Complete Scope (What We're Building Now)

### Execution Order

```mermaid
graph LR
    S1["1.1 Rebrand +\nDependencies"] --> S2["1.2 Accounts app\n+ Auth"]
    S2 --> S3["1.3 Place model\nexpansion"]
    S3 --> S4["1.4 Data pipeline\n(Overpass API)"]
    S4 --> S5["1.5 Frontend redesign\n(HTMX + Leaflet)"]
    S5 --> S6["1.6 Add a Place\nfeature"]
    S6 --> S7["1.7 Verification\n+ Testing"]
```

---

### 1.1 Rebrand + Update Dependencies

#### [MODIFY] [requirements.txt](file:///c:/Users/Developer/Documents/leonard/kartpool/requirements.txt)

```
Django==6.0.7
psycopg2-binary==2.9.10
djangorestframework==3.17.1
django-environ==0.14.0
django-htmx==1.21.0
django-filter==25.1
django-cors-headers==4.7.0
Pillow==11.2.1
gunicorn==23.0.0
requests==2.32.3
```

Key additions:
- `django-htmx` — middleware + helpers for HTMX integration
- `django-filter` — API filtering by category, city, etc.
- `django-cors-headers` — future API access from mobile
- `Pillow` — image uploads for places
- `requests` — for Overpass API and Nominatim calls

#### [MODIFY] [kartpool/settings.py](file:///c:/Users/Developer/Documents/leonard/kartpool/kartpool/settings.py) → rename to `nearhood/settings.py`

Rename the `kartpool` config directory to `nearhood`:
- `kartpool/settings.py` → `nearhood/settings.py`
- `kartpool/urls.py` → `nearhood/urls.py`
- `kartpool/wsgi.py` → `nearhood/wsgi.py`
- `kartpool/asgi.py` → `nearhood/asgi.py`
- Update `manage.py` to reference `nearhood.settings`
- Update `wsgi.py` / `asgi.py` references

Settings changes:
```python
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.postgres',
    'django.contrib.gis',
    # Third party
    'rest_framework',
    'django_htmx',
    'django_filters',
    'corsheaders',
    # Local apps
    'accounts',
    'stores',
    'wishlists',
    'home',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django_htmx.middleware.HtmxMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

# Auth
LOGIN_URL = '/accounts/login/'
LOGIN_REDIRECT_URL = '/'
LOGOUT_REDIRECT_URL = '/'

# Media files (user uploads)
MEDIA_URL = '/media/'
MEDIA_ROOT = os.path.join(BASE_DIR, 'media')

# DRF defaults
REST_FRAMEWORK = {
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 50,
    'DEFAULT_FILTER_BACKENDS': ['django_filters.rest_framework.DjangoFilterBackend'],
}
```

#### [MODIFY] [manage.py](file:///c:/Users/Developer/Documents/leonard/kartpool/manage.py)

Update `DJANGO_SETTINGS_MODULE` from `kartpool.settings` to `nearhood.settings`.

---

### 1.2 Accounts App (Authentication)

#### [NEW] `accounts/` app

```
accounts/
├── __init__.py
├── models.py
├── forms.py
├── views.py
├── urls.py
├── admin.py
├── templates/
│   └── accounts/
│       ├── login.html
│       ├── register.html
│       └── profile.html
└── migrations/
```

#### [NEW] accounts/models.py

```python
class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    phone = models.CharField(max_length=20, blank=True)
    neighborhood = models.CharField(max_length=100, blank=True)
    city = models.CharField(max_length=50, default='Abuja')
    home_location = models.PointField(null=True, blank=True, srid=4326)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    reputation_score = models.FloatField(default=0.0)
    trips_completed = models.IntegerField(default=0)
    places_added = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
```

- Auto-create profile on user registration via `post_save` signal
- Profile page to set neighborhood + home location (click on map)

#### [NEW] accounts/forms.py

- `RegistrationForm` — username, email, password, phone, neighborhood, city
- `LoginForm` — username/email + password
- `ProfileForm` — edit phone, neighborhood, city, location

#### [NEW] accounts/views.py

- `RegisterView` — registration with auto-login
- `LoginView` — Django's `LoginView` with custom template
- `LogoutView` — Django's `LogoutView`
- `ProfileView` — View/edit profile, set home location on map

#### [NEW] accounts/urls.py

```python
urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('login/', LoginView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('profile/', ProfileView.as_view(), name='profile'),
]
```

#### [MODIFY] [nearhood/urls.py](file:///c:/Users/Developer/Documents/leonard/kartpool/kartpool/urls.py)

```python
urlpatterns = [
    path('', home_views.HomePage.as_view(), name='home'),
    path('accounts/', include('accounts.urls')),
    path('api/', include(router.urls)),           # Move API under /api/
    path('admin/', admin.site.urls),
]
```

> [!NOTE]
> API endpoints move from `/stores/`, `/wishlists/` to `/api/stores/`, `/api/wishlists/` for clean separation between page routes and API routes.

#### [MODIFY] [home/views.py](file:///c:/Users/Developer/Documents/leonard/kartpool/home/views.py)

- Replace `?username=` query param with `request.user`
- Add `@login_required` or handle anonymous users gracefully (can browse map, must login to create wishlists/add places)

#### [MODIFY] [home/templates/home/index.html](file:///c:/Users/Developer/Documents/leonard/kartpool/home/templates/home/index.html)

- Replace `{{ username }}` with `{{ request.user.username }}`
- Add login/register links for anonymous users
- Add logout + profile links for authenticated users

---

### 1.3 Place Model Expansion

#### [MODIFY] [stores/models.py](file:///c:/Users/Developer/Documents/leonard/kartpool/stores/models.py)

Expand `Store` model with Nigeria-aware categories and community features:

```python
from django.contrib.auth.models import User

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

# Map OSM shop tags → our categories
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
    # ... extend as needed
}

class Store(models.Model):
    # Keep existing fields
    id = models.CharField(primary_key=True, max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)
    name = models.CharField(max_length=100)
    store_type = models.CharField(max_length=50, db_index=True)
    location = models.PointField(null=True, srid=4326)
    latitude = models.FloatField(null=True)
    longitude = models.FloatField(null=True)
    address = models.CharField(max_length=200)
    phone = models.CharField(null=True, blank=True, max_length=100)
    city = models.CharField(max_length=50, db_index=True)
    opening_hour = models.TimeField(null=True, blank=True)
    closing_hour = models.TimeField(null=True, blank=True)
    rating = models.FloatField(null=True, validators=[MinValueValidator(0.0), MaxValueValidator(5.0)])
    rating_count = models.IntegerField(default=0)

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
```

#### [MODIFY] [stores/serializers.py](file:///c:/Users/Developer/Documents/leonard/kartpool/stores/serializers.py)

- Add `PlaceDetailSerializer` with all fields
- Update `NearbyStoreSerializer` to include new fields (description, whatsapp, category display name)
- Add `PlaceCreateSerializer` for community-contributed places

#### [MODIFY] [stores/views.py](file:///c:/Users/Developer/Documents/leonard/kartpool/stores/views.py)

- Add category filtering: `GET /api/stores/?lat=X&lng=Y&type=pharmacy`
- Add name search: `GET /api/stores/?lat=X&lng=Y&search=shoprite`
- Add community place creation endpoint: `POST /api/stores/`
- Add place verification endpoint: `POST /api/stores/{id}/verify/`
- Handle missing `lat`/`lng` gracefully (return error message instead of crash)

---

### 1.4 Automated Data Pipeline

#### [MODIFY] [stores/management/commands/import_stores.py](file:///c:/Users/Developer/Documents/leonard/kartpool/stores/management/commands/import_stores.py)

Update to use the `OSM_CATEGORY_MAP` for normalizing store types during import.

#### [NEW] stores/management/commands/fetch_osm_places.py

Automated Overpass API fetcher that:

1. Takes a `--city` argument (e.g., "Abuja")
2. Uses **Nominatim API** to geocode the city name → bounding box
3. Divides the bounding box into small **tiles** (~0.02° ≈ 2km squares)
4. For each tile, queries the **Overpass API** for `shop=*` and `amenity=pharmacy|fuel` nodes + ways
5. Rate-limits requests (1 per second, respecting OSM policy)
6. Saves raw JSON to `data/` directory
7. Imports into DB using the same logic as `import_stores`

```bash
# Fetch all shops/places in Abuja
python manage.py fetch_osm_places --city "Abuja, Nigeria"

# Fetch with custom radius from city center (default 15km)
python manage.py fetch_osm_places --city "Abuja, Nigeria" --radius 20

# Dry run — show tile count and estimated time
python manage.py fetch_osm_places --city "Abuja, Nigeria" --dry-run

# Fetch specific types only
python manage.py fetch_osm_places --city "Abuja, Nigeria" --types "supermarket,pharmacy,fuel"
```

**Overpass query template** (per tile):
```
[out:json][timeout:30];
(
  node["shop"]({{bbox}});
  way["shop"]({{bbox}});
  node["amenity"~"pharmacy|fuel"]({{bbox}});
  way["amenity"~"pharmacy|fuel"]({{bbox}});
);
out body;
>;
out skel qt;
```

> [!NOTE]
> **Why tiling works:** Your Overpass Turbo timeout happened because "shop in Chicago" (or Nigeria) queries a massive area. By splitting into 2km tiles, each query is tiny and returns in <2 seconds. For Abuja (≈30km across), that's ~225 tiles — about 4 minutes total with rate limiting.

---

### 1.5 Frontend Redesign (HTMX + Leaflet.js)

This is the largest part of Phase 1. Complete rewrite of the frontend.

#### Technology Changes

| Current | New |
|---|---|
| Mapbox GL JS v1.12 (requires token) | Leaflet.js v1.9 + OpenStreetMap tiles (free) |
| Vanilla JS `fetch()` for API calls | HTMX for most interactions, JS for map only |
| Mapbox Geocoder plugin | Leaflet-based geocoder (Nominatim, free) |
| Single page with query-param routing | Django template pages with HTMX partials |

#### Page Structure

```
/ (home)                    → Map + nearby places + trip feed
/accounts/login/            → Login page
/accounts/register/         → Registration page
/accounts/profile/          → User profile + location setting
/places/<id>/               → Place detail page (full info + reports)
/places/add/                → Add a Place form (HTMX modal or page)
```

#### [MODIFY] [home/templates/home/index.html](file:///c:/Users/Developer/Documents/leonard/kartpool/home/templates/home/index.html)

Complete rewrite. New layout:

```
┌──────────────────────────────────────────────────────┐
│  🏠 Nearhood          [Search...]     👤 Profile/Login│  ← Header
├──────────────────────────────────────────────────────┤
│ [All] [🛒 Shops] [⛽ Fuel] [💊 Pharmacy] [📱 POS]...│  ← Category pills
├─────────────────┬────────────────────────────────────┤
│                 │                                    │
│   NEARBY        │         MAP (Leaflet.js)           │
│   PLACES        │                                    │
│                 │    📍 User location                 │
│  ┌───────────┐  │    🛒 🛒 ⛽ 💊                     │
│  │ Shoprite  │  │         🛒  📱                     │
│  │ 0.5km ⭐4.2│  │                                    │
│  │ Supermarket│  │                                    │
│  └───────────┘  │                                    │
│  ┌───────────┐  │                                    │
│  │ CSS Books │  │                                    │
│  │ 1.2km     │  │                                    │
│  │ Bookshop  │  │                                    │
│  └───────────┘  │                                    │
│                 │                                    │
│  [+ Add Place]  │                                    │
│                 │                                    │
├─────────────────┴────────────────────────────────────┤
│  📍 Map    🏪 Nearby    🏃 Trips    👤 Profile       │  ← Bottom nav (mobile)
└──────────────────────────────────────────────────────┘
```

#### HTMX Integration Points

| Interaction | HTMX Pattern |
|---|---|
| Category filter click | `hx-get="/api/places/?type=pharmacy&lat=X&lng=Y"` → swaps place list partial |
| Search bar | `hx-get="/api/places/?search=..."` with `hx-trigger="keyup changed delay:300ms"` |
| Place card click | `hx-get="/places/{id}/detail-partial/"` → slides in detail panel |
| Add a Place submit | `hx-post="/api/stores/"` → returns new place card |
| Login form | `hx-post="/accounts/login/"` → swaps header partial |
| Verify a place | `hx-post="/api/stores/{id}/verify/"` → updates verification badge |

#### [NEW] Template Partials (for HTMX swap targets)

```
home/templates/home/
├── index.html                      # Main page shell
├── partials/
│   ├── place_list.html             # List of place cards (swapped by category/search)
│   ├── place_card.html             # Single place card component
│   ├── place_detail.html           # Place detail panel
│   ├── header.html                 # Header with auth state
│   ├── category_pills.html         # Category filter bar
│   └── add_place_form.html         # Add a Place form
```

#### [MODIFY] JS Modules

Significantly simplified since HTMX handles most interactions:

| File | Role |
|---|---|
| `map.js` | Initialize Leaflet map, plot markers, handle marker clicks, auto-geolocation |
| `index.js` | Coordinate map with HTMX (when map moves or marker clicked, trigger HTMX requests) |

Removed/replaced:
- `api.js` — API calls now handled by HTMX attributes in HTML
- `helpers.js` — DOM manipulation now handled by HTMX partial swaps
- `wishlists.js` — Will be reimplemented in Phase 3 (Trips)
- `stores.js` — Logic moves into `map.js` and HTMX

#### [MODIFY] [home/static/home/stylesheets/index.css](file:///c:/Users/Developer/Documents/leonard/kartpool/home/static/home/stylesheets/index.css)

Complete rewrite with:
- CSS custom properties for theming (green/white Nearhood brand)
- Mobile-first responsive design (breakpoints at 768px, 1024px)
- Card-based place components
- Category pill bar with horizontal scroll on mobile
- Bottom navigation bar for mobile
- Map container that fills available space
- Smooth transitions for HTMX swaps
- Dark-friendly color palette
- Modern typography (Inter or system fonts for performance)

---

### 1.6 Add a Place (Community-Contributed)

#### Frontend Flow

1. User clicks **"+ Add a Place"** button (or long-press on map)
2. HTMX loads the add-place form as a modal/slide-in panel
3. Form fields:
   - **Name** (required)
   - **Category** dropdown (from `PLACE_CATEGORIES`)
   - **Location** — click on map to set pin, or auto-fill from current position
   - **Address** (optional, auto-filled via reverse geocoding)
   - **Phone** (optional)
   - **WhatsApp** (optional)
   - **Description** (optional, e.g., "Behind Access Bank, gate is blue")
   - **Photo** (optional, image upload)
4. Submit → place created with `source='community'`, `added_by=request.user`, `is_verified=False`
5. Place appears on map immediately with an "unverified" badge

#### Verification Flow

Other users see unverified places with a "Confirm this place exists" button.
- `POST /api/stores/{id}/verify/` increments `verification_count`
- At 3 verifications → `is_verified = True`, badge changes to ✅

#### [NEW] stores/views.py — `CreatePlaceView`

HTMX-compatible view that:
- Renders the add-place form partial on GET
- Creates the place on POST
- Returns the new place card partial (for HTMX swap into the list)

---

### 1.7 Verification & Testing

#### Automated Checks
```bash
# Run migrations
python manage.py makemigrations
python manage.py migrate

# Verify model changes
python manage.py shell -c "from stores.models import Store; print(Store._meta.get_fields())"

# Fetch Abuja data (automated)
python manage.py fetch_osm_places --city "Abuja, Nigeria" --dry-run
python manage.py fetch_osm_places --city "Abuja, Nigeria"

# Run the dev server
python manage.py runserver
```

#### Manual Verification Checklist
- [ ] Can register a new user
- [ ] Can login / logout
- [ ] Map loads with Leaflet + OSM tiles (no Mapbox token)
- [ ] Auto-geolocation works (browser prompts for location)
- [ ] Abuja stores appear as markers on the map
- [ ] Clicking a category pill filters the place list
- [ ] Clicking a place card flies to it on the map
- [ ] Can add a new place via the form
- [ ] Community-added place appears on the map
- [ ] Can verify someone else's place
- [ ] Search by name returns results
- [ ] Mobile layout is usable (375px viewport)
- [ ] No references to "Kartpool" remain in the UI

---

## File Change Summary — Phase 1

### New Files
| File | Purpose |
|---|---|
| `nearhood/__init__.py` | Renamed config package |
| `nearhood/settings.py` | Updated settings |
| `nearhood/urls.py` | Updated URL config |
| `nearhood/wsgi.py` | Updated WSGI config |
| `nearhood/asgi.py` | Updated ASGI config |
| `accounts/__init__.py` | Accounts app |
| `accounts/models.py` | UserProfile model |
| `accounts/forms.py` | Registration, login, profile forms |
| `accounts/views.py` | Auth views |
| `accounts/urls.py` | Auth URL routes |
| `accounts/admin.py` | Admin registration |
| `accounts/templates/accounts/login.html` | Login page |
| `accounts/templates/accounts/register.html` | Registration page |
| `accounts/templates/accounts/profile.html` | Profile page |
| `stores/management/commands/fetch_osm_places.py` | Automated Overpass API fetcher |
| `home/templates/home/partials/*.html` | HTMX partial templates |

### Modified Files
| File | Changes |
|---|---|
| `manage.py` | Update settings module reference |
| `requirements.txt` | Add new dependencies |
| `stores/models.py` | Expand Store with categories, community fields |
| `stores/serializers.py` | New serializers for expanded model |
| `stores/views.py` | Category filter, search, create, verify endpoints |
| `stores/management/commands/import_stores.py` | Use OSM_CATEGORY_MAP |
| `home/views.py` | Use request.user instead of query param |
| `home/templates/home/index.html` | Complete rewrite (HTMX + Leaflet) |
| `home/static/home/stylesheets/index.css` | Complete rewrite (mobile-first) |
| `home/static/home/modules/map.js` | Rewrite for Leaflet |
| `home/static/home/modules/index.js` | Simplify (HTMX handles most logic) |

### Deleted Files
| File | Reason |
|---|---|
| `kartpool/` directory | Renamed to `nearhood/` |
| `home/static/home/modules/api.js` | Replaced by HTMX |
| `home/static/home/modules/helpers.js` | Replaced by HTMX partials |
| `home/static/home/modules/wishlists.js` | Deferred to Phase 3 (Trips) |
| `home/static/home/modules/stores.js` | Logic moved to map.js |

---

## Phases 2–5 (Roadmap — Unchanged)

### Phase 2: Community Intelligence
- Availability reports (crowd-sourced "this place has fuel")
- Price tracking per store
- Scarcity alerts ("alert me when fuel is available within 5km")
- Report freshness & decay
- Category-based search + filter (already partially in Phase 1)

### Phase 3: Trip Pooling
- "I'm Going" trip broadcasts
- Errand requests on trips (evolves from wishlists)
- Request lifecycle tracking (pending → accepted → picked up → delivered)

### Phase 4: Trust & Discovery
- Rating & review system (for users and places)
- Neighborhood scoping
- WhatsApp deep integration

### Phase 5: Polish
- PWA support (manifest.json, service worker)
- Push notifications for alerts
- Performance optimization + caching
