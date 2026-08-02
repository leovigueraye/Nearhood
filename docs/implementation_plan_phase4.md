# Implementation Plan: Phase 4 — Trust & Discovery

This phase introduces trust and discovery features for the Nearhood community, featuring a fully interactive ratings & reviews system for places, deep WhatsApp errand sharing templates, and user profile location scoping.

---

## User Review Required

> [!IMPORTANT]
> - **Recalculating Average Ratings**: Average ratings for a store will be automatically computed and cached on the `Store.rating` field whenever a new review is submitted.
> - **WhatsApp Errand Sharing**: Adds pre-filled text templates that format errand requests and trip broadcasts to easily share them inside local neighborhood WhatsApp groups.

---

## Proposed Changes

### 1. Database Models & Migrations

#### [NEW] [models.py](file:///c:/Users/Developer/Documents/leonard/kartpool/stores/models.py) (Add `Review` Model)
Create a `Review` model linking text feedback and numeric ratings to places:
```python
class Review(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    store = models.ForeignKey(Store, on_delete=models.CASCADE, related_name='reviews')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    rating = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    comment = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = ('store', 'user') # One review per user per place
```

#### [MODIFY] [models.py](file:///c:/Users/Developer/Documents/leonard/kartpool/stores/models.py)
- Define a save/delete post-save hook on the `Review` model to automatically compute the average of all linked reviews and update the `Store.rating` value.

---

### 2. Serializers & Views

#### [NEW] [serializers.py](file:///c:/Users/Developer/Documents/leonard/kartpool/stores/serializers.py) (Add `ReviewSerializer`)
- Serialize review ID, username, rating, comment, and formatted created time.

#### [MODIFY] [serializers.py](file:///c:/Users/Developer/Documents/leonard/kartpool/stores/serializers.py)
- Expose the list of place reviews (`reviews`) inside `StoreSerializer`.

#### [MODIFY] [views.py](file:///c:/Users/Developer/Documents/leonard/kartpool/stores/views.py)
- Add a `@action(detail=True, methods=['post'])` to the `StoreView` viewset to handle submitting reviews. If HTMX header is present, re-render `place_detail.html` (which now shows the new review).

#### [MODIFY] [views.py](file:///c:/Users/Developer/Documents/leonard/kartpool/accounts/views.py)
- Support a POST profile update endpoint to update home coordinates, neighborhood, and city fields.

---

### 3. Frontend Templates

#### [MODIFY] [place_detail.html](file:///c:/Users/Developer/Documents/leonard/kartpool/home/templates/home/partials/place_detail.html)
- Display average rating as stars (e.g. ⭐⭐⭐⭐☆).
- Display a scrollable list of reviews below the info list.
- Add a "Write a Review" form for logged-in users who haven't reviewed this place yet.

#### [MODIFY] [errands_tab.html](file:///c:/Users/Developer/Documents/leonard/kartpool/home/templates/home/partials/errands_tab.html)
- Add a **"🟢 Share on WhatsApp"** link on trip broadcast cards and errand cards, which opens a pre-filled `wa.me` message with sharing text.

---

### 4. Layout & JS Integration

#### [MODIFY] [profile.html](file:///c:/Users/Developer/Documents/leonard/kartpool/accounts/templates/accounts/profile.html)
- Redesign user profile page with a map pin selector allowing users to set or update their home coordinates, neighborhood, and city.

#### [MODIFY] [index.js](file:///c:/Users/Developer/Documents/leonard/kartpool/home/static/home/modules/index.js)
- Update default geolocation zoom to focus on the authenticated user's profile home coordinates on initial load.

---

## Verification Plan

### Automated Tests
- Create Python test client script simulating:
  1. User logs in.
  2. User posts reviews (ratings: 5 and 3) for a store.
  3. Assert `Store.rating` recalculates to `4.0`.

### Manual Verification
1. Open a place details page -> verify reviews list and star indicators.
2. Submit a 4-star review -> check list reloads showing your comment.
3. Click "Share on WhatsApp" on a trip card -> check link format.
4. Update profile location -> reload home page -> verify map centers on new home location.
