# Implementation Plan: Phase 3 — Trip Pooling (Errands & Trip Broadcasts)

This phase implements neighborhood trip pooling and errand sharing. Neighbors going to a market or store can broadcast their trip ("I'm going to Prince Ebeano soon"), and other neighbors can request them to pick up specific items (errand requests), tracking the lifecycle from creation to delivery.

---

## User Review Required

> [!IMPORTANT]
> - **Errand Requests & Wishlists Integration**: Evolve the existing `Wishlist` model into a more descriptive `ErrandRequest` (or keep the name `Wishlist` but add `trip` ForeignKey and additional status choices like `PICKED_UP` to match request lifecycle).
> - **Navigation Layout**: The mobile bottom navigation bar will display five main sections: **Map | Places | Alerts | Errands | Profile**. The "Add Place" button on mobile will be accessible as a clean floating button or header action in the *Places* panel, rather than its own primary navigation tab, to maintain clean spacing.

---

## Proposed Changes

### 1. Database Models & Migrations

#### [MODIFY] [models.py](file:///c:/Users/Developer/Documents/leonard/kartpool/wishlists/models.py)
- Import `uuid` and `User`.
- Define `Trip` model:
  ```python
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
  ```
- Modify `Wishlist` model (and optionally rename or expand it):
  - Add `trip` ForeignKey linking to `Trip` (`null=True`, `blank=True`).
  - Expand status choices to: `PENDING`, `ACCEPTED`, `PICKED_UP`, `FULFILLED`, `CANCELLED`.
  - Migrate `buyer` and `wishmaster` to link to `User` models for proper profile integration and notification capabilities.

---

### 2. Serializers & Views

#### [MODIFY] [serializers.py](file:///c:/Users/Developer/Documents/leonard/kartpool/wishlists/serializers.py)
- Create `TripSerializer` exposing helper details, store details, and list of claimed errands.
- Update `WishlistSerializer` to include helper/buyer profile context and the linked `trip` details.

#### [MODIFY] [views.py](file:///c:/Users/Developer/Documents/leonard/kartpool/wishlists/views.py)
- Build a `TripViewSet` endpoint at `/api/trips/` supporting:
  - Coordinate radius filtering (finding trips heading to stores within 10km of user).
  - Custom detail action `@action(detail=True, methods=['post'])` to join/claim a pending errand.
- Update `WishlistViewSet` (`/api/wishlists/`) to:
  - Accept `trip` parameter to link new errand requests directly to trip broadcasts.
  - Implement `@action(detail=True, methods=['post'])` for helper state transitions: `accept`, `pickup`, `deliver`, `cancel`.
- Add HTMX detection to return partial HTML templates when requested.

---

### 3. Frontend Templates

#### [NEW] [errands_tab.html](file:///c:/Users/Developer/Documents/leonard/kartpool/home/templates/home/partials/errands_tab.html)
- Sidebar partial displaying:
  - **Broadcasted Trips Feed**: List of upcoming trips, displaying departure times and claimed errands.
  - **Errand Requests Feed**: List of pending/active errands nearby, with action buttons to "Claim", "Mark Picked Up", or "Mark Delivered".

#### [NEW] [trip_form.html](file:///c:/Users/Developer/Documents/leonard/kartpool/home/templates/home/partials/trip_form.html)
- Modal form to broadcast a trip (Select Store, Departure Time, optional Notes).

#### [NEW] [errand_form.html](file:///c:/Users/Developer/Documents/leonard/kartpool/home/templates/home/partials/errand_form.html)
- Modal form to post a new errand request (Select Store, Items list, linked Trip if any).

---

### 4. Layout & JS Integration

#### [MODIFY] [index.html](file:///c:/Users/Developer/Documents/leonard/kartpool/home/templates/home/index.html)
- Add "Errands & Trips" sub-tab to sidebar.
- Replace mobile "Add Place" bottom tab with "Errands" (bell or errand bag icon).
- Add overlay modals for trip broadcasts and errand creations.

#### [MODIFY] [index.js](file:///c:/Users/Developer/Documents/leonard/kartpool/home/static/home/modules/index.js)
- Wire up tab toggles for the Errands section.
- Handle fetching, modal prefilling, and submission logic for trips and errands.

---

## Verification Plan

### Automated Tests
- Create Python test client script simulating:
  1. Creating a trip broadcast.
  2. Submitting an errand request.
  3. Claiming the errand under the trip.
  4. Cycling statuses: Accepted -> Picked Up -> Delivered.

### Manual Verification
1. Open the Errands & Trips section.
2. Click "Broadcast Trip", fill form, and verify trip card appears.
3. Click "Request Errand" for a trip, submit items, and verify it attaches to the card.
4. Click "Claim", "Mark as Picked Up", and "Mark as Delivered" to verify status badges and feed update instantly.
