# Implementation Plan: Phase 5 — Polish & PWA

This phase focuses on performance optimization, Progressive Web App (PWA) support for mobile installation, and a live in-app Notification center to keep neighbors informed of nearby trips, errands, and scarcity alerts.

---

## User Review Required

> [!IMPORTANT]
> - **In-App Notification Center**: A Notification bell icon will be added to the header. Clicking it will display a dropdown of recent alerts.
> - **Automated Alert Triggers**: Notifications are generated automatically:
>   - When a neighbor broadcasts a trip within 10km of a user.
>   - When a neighbor posts a scarcity alert within 10km.
>   - When a user's errand status transitions (Accepted, Picked Up, Delivered).
> - **Offline PWA Support**: Implements `manifest.json` and a service worker to cache static assets, ensuring fast loading under weak network connections.

---

## Proposed Changes

### 1. Database Models & Migrations

#### [NEW] [models.py](file:///c:/Users/Developer/Documents/leonard/kartpool/stores/models.py) (Add `Notification` Model)
Create a `Notification` model to store in-app alerts for users:
```python
class Notification(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    title = models.CharField(max_length=255)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
```

#### [MODIFY] [models.py](file:///c:/Users/Developer/Documents/leonard/kartpool/stores/models.py)
- Attach post-save receivers to `Trip`, `CommunityReport`, and `Wishlist` to automatically create notifications for relevant nearby neighbors or target buyers.

---

### 2. Views & Serializers

#### [NEW] [serializers.py](file:///c:/Users/Developer/Documents/leonard/kartpool/stores/serializers.py) (Add `NotificationSerializer`)
- Serialize notification fields and read status.

#### [MODIFY] [views.py](file:///c:/Users/Developer/Documents/leonard/kartpool/stores/views.py)
- Create `NotificationViewSet` enabling users to fetch their notifications and mark them as read.
- Add an action to render notification items as an HTML dropdown feed.

---

### 3. Frontend Templates

#### [MODIFY] [index.html](file:///c:/Users/Developer/Documents/leonard/kartpool/home/templates/home/index.html)
- Add a Notification bell icon in the main header (visible for authenticated users) showing a red count badge.
- Add the notification list dropdown HTML block.
- Add meta links for `manifest.json`.

#### [NEW] [manifest.json](file:///c:/Users/Developer/Documents/leonard/kartpool/home/static/home/manifest.json)
- Add PWA install manifest (icons, themes, standalone display, start URL).

#### [NEW] [service-worker.js](file:///c:/Users/Developer/Documents/leonard/kartpool/home/static/home/service-worker.js)
- Register offline caching for static stylesheets, scripts, and fonts.

---

### 4. Layout & JS Integration

#### [MODIFY] [index.js](file:///c:/Users/Developer/Documents/leonard/kartpool/home/static/home/modules/index.js)
- Register `service-worker.js` on load.
- Implement click handlers to toggle the notification dropdown and fetch notifications.

---

## Verification Plan

### Automated Tests
- Create Python test client script verifying:
  1. Creating a new trip near user generates a Notification.
  2. Marking notifications as read works.
  3. JSON metadata of manifest returns successfully.

### Manual Verification
1. Open home page -> confirm notification bell icon exists in the header.
2. Trigger notification (e.g. claim an errand) -> check that the badge updates and notification is listed in the bell dropdown.
3. Verify PWA manifest is served at `/static/home/manifest.json`.
