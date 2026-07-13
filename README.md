# Nearhood Implementation Plan Phase 1 Completion

> Developing Nearhood a neighborhood intelligence & community errand platform for Nigeria.
> 
> *"Google Maps tells you where. Chowdeck brings you food. NearbyNG tells you what's available, what it costs, and your neighbor can bring it to you."*

successfully rebranded and rebuilt the codebase from into **Nearhood**, a hyperlocal neighborhood intelligence and community errand platform optimized for the local context.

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

## Phase 1: Complete Scope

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

summary of the accomplishments and visual verifications.

---

## 1. Accomplished Changes

### 1.1 Rebrand & Dependencies

- Upgraded the project to **Django 6.0.7**, matching your Python 3.13 environment.
- Renamed the core configuration package from `kartpool` to `nearhood`.
- Updated all settings, `manage.py`, `wsgi.py`, and `asgi.py` references.
- Installed `django-htmx`, `django-filter`, `django-cors-headers`, `Pillow`, and `requests`.

### 1.2 User Accounts & Authentication

- Created the `accounts` Django app to manage users and user profiles.
- Implemented `UserProfile` model which links home location coordinates, neighborhood, city, and statistics.
- Built registration, login, logout, and profile templates with modern designs.
- Linked user signals to automatically create profiles on registration.

### 1.3 Place Model Expansion (Categories & Community Fields)

- Replaced the simple `Store` model with an expanded structure that supports description, WhatsApp link, website, image, neighborhood, and community fields.
- Normalizes raw OpenStreetMap category tags (using `OSM_CATEGORY_MAP`) to 30+ custom categories (supermarkets, local bukkas, POS agents, vulcanizers, etc.).
- Integrated a verification counter so places added by the community can be verified/vouched for by neighbors.

### 1.4 Automated Overpass Data Pipeline

- Built `fetch_osm_places` management command.
- It geocodes city names using Nominatim, tiles the bounding box into smaller 2km grids to avoid Overpass server timeouts, and automatically fetches, normalizes, and saves places to the DB.
- Tested and verified by successfully importing Wuse, Abuja data.

### 1.5 Frontend Redesign (HTMX + Leaflet.js)

- Replaced Mapbox GL JS (required API tokens) with **Leaflet.js + OpenStreetMap tiles** (completely free, zero cost).
- Rewrote frontend logic to use **HTMX + Django template partials**. Most dynamic interactions (category filtering, searching, place card clicks, verification) now happen without writing custom client-side fetch requests or heavy JavaScript, making it very performant.
- Stylized the app with green and slate colors, scrollable category pill selection, card layouts, and mobile-responsive panels.

---

## 2. Visual Verification

Here is the recorded video and screenshots demonstrating the registration, login flow, Leaflet maps, and profile setups.

### Flow Demonstration Video

![Nearhood flow verification](nearhood_flow_verification_1783681717944.webp)

---

### Step-by-Step Screenshots

````carousel
![Homepage loaded initially](homepage_loaded_1783681789831.png)
<!-- slide -->
![Registration form filled](registration_form_filled_1783681853588.png)
<!-- slide -->
![Logged in homepage with +Add Place button](logged_in_homepage_1783681893608.png)
<!-- slide -->
![Profile page with Leaflet click-to-pin map](profile_page_scrolled_1783681949272.png)
````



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

## Instructions to install

1. **Install PostgreSQL and PostGIS**

    - [Download](https://www.postgresql.org/download/) the official PostgreSQL installer for your system.
    - [Install](https://postgis.net/install/) the PostGIS extension

2. **Install `python` and `pip`**

3. **Install [GDAL](https://gdal.org/) (Required for Django to interface with PostGIS)**
    - `sudo apt-get install libpq-dev python-dev`
    - `sudo apt-get install binutils libproj-dev gdal-bin`

4. **Create a python virtual environment using `venv`**


5. **Activate virtual environment**

6. **Install Django and other dependencies**
    `pip install -r requirements.text`

## Instructions to run

1. **Start Django web server (Make sure the virtual environment is activated)**
    `python manage.py runserver`


