from django.contrib import admin
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from stores import views as stores_views
from wishlists import views as wishlists_views
from home import views as home_views

router = DefaultRouter()
router.register(r'stores', stores_views.StoreView, basename='stores')
router.register(r'wishlists', wishlists_views.WishlistView, basename='wishlists')
router.register(r'reports', stores_views.CommunityReportViewSet, basename='reports')
router.register(r'trips', wishlists_views.TripViewSet, basename='trips')
router.register(r'notifications', stores_views.NotificationViewSet, basename='notifications')

urlpatterns = [
    path('', home_views.HomePage.as_view(), name='home'),
    path('accounts/', include('accounts.urls')),
    path('api/', include(router.urls)),
    path('admin/', admin.site.urls),
]
