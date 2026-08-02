# Implementation Plan: Phase 2 — Community Intelligence

This plan details the implementation of crowdsourced neighborhood intelligence for Nearhood, including resource availability reports (Fuel, Gas, Cash/POS, Water, Power), price tracking, freshness/decay classification, and a live alert feed.

---

## Proposed Changes

### 1. Backend: Data Models & Settings

#### [MODIFY] [settings.py](file:///c:/Users/Developer/Documents/leonard/kartpool/nearhood/settings.py)
- Add `'django.contrib.humanize'` to `INSTALLED_APPS` to enable natural-time formatting ("10 minutes ago", "3 hours ago").

#### [NEW] [models.py](file:///c:/Users/Developer/Documents/leonard/kartpool/stores/models.py) (Add `CommunityReport` Model)
Create a `CommunityReport` model representing resource status reports:
```python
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
```

---

### 2. Serialization & API Endpoints

#### [MODIFY] [serializers.py](file:///c:/Users/Developer/Documents/leonard/kartpool/stores/serializers.py)
- Create `CommunityReportSerializer` containing fields, formatted natural time, and freshness score ('fresh' < 2h, 'recent' < 12h, 'stale' < 24h).
- Add list of active reports (`active_reports`) to `StoreSerializer`.

#### [MODIFY] [views.py](file:///c:/Users/Developer/Documents/leonard/kartpool/stores/views.py)
- Add action `@action(detail=True, methods=['post'])` to submit availability/price reports on `StoreView`.
- Create `CommunityReportView` or endpoint `/api/reports/` that returns all active reports (within 24 hours and filtered by distance/coordinates).
- If request has `HX-Request`, render HTML feed list `reports_feed.html`.

---

### 3. Frontend: Templates & Forms

#### [NEW] [report_form.html](file:///c:/Users/Developer/Documents/leonard/kartpool/home/templates/home/partials/report_form.html)
- Dynamic modal/panel overlay form to report resource status (type, status, price, notes).

#### [NEW] [reports_feed.html](file:///c:/Users/Developer/Documents/leonard/kartpool/home/templates/home/partials/reports_feed.html)
- List of live reports sorted by time, showing place name, status badge, price, notes, user, and a **"📍 Go to map"** button.

#### [MODIFY] [place_detail.html](file:///c:/Users/Developer/Documents/leonard/kartpool/home/templates/home/partials/place_detail.html)
- Display active availability badges with colors matching their freshness:
  - Green for **Available** (fresh)
  - Orange/Yellow for **Scarce**
  - Red for **Unavailable**
- Add **"📢 Report Status"** button opening the reporting form.

---

### 4. Layout & Navigation Tabs

#### [MODIFY] [index.html](file:///c:/Users/Developer/Documents/leonard/kartpool/home/templates/home/index.html)
- Add a new middle tab to the mobile bottom navigation bar: **🔔 Alerts**.
- On desktop, add a toggle in the sidebar header to switch between "Nearby Places" and "Scarcity Alerts".
- Add the reports container element where HTMX swaps in the feed.

#### [MODIFY] [index.css](file:///c:/Users/Developer/Documents/leonard/kartpool/home/static/home/stylesheets/index.css)
- Add responsive grid styles for scarcity cards in the alerts feed.
- Style report badges (fuel, gas, cash etc.) with specific colors.

#### [MODIFY] [index.js](file:///c:/Users/Developer/Documents/leonard/kartpool/home/static/home/modules/index.js)
- Wire up tab-switching for the new **Alerts** tab.
- Fetch and swap the live alerts HTML feed from `/api/reports/?lat=X&lng=Y` when selected.
- Expose `window.openReportForm(storeId)` to prefill and pop up the report modal.

---

## Verification Plan

### Automated Tests
- Run `makemigrations` and `migrate`.
- Run Django test suite to verify no DB compilation errors.

### Manual Verification
1. Open a place detail panel -> click "Report Status".
2. Select "Fuel / Petrol", set "Available" at price "₦650.00", submit.
3. Check detail panel updates to display the new badge.
4. Click on the "Alerts" bottom nav tab -> verify the scarcity feed contains the new report.
5. Zoom/pan map or change search, check if feed/alerts adapt to current coordinates.
