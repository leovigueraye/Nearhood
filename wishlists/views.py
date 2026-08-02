import json
from django.shortcuts import render
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Wishlist, Trip
from .serializers import WishlistSerializer, TripSerializer
from stores.models import Store
from django.contrib.auth.models import User

# Context helper for HTMX rendering
def get_errands_tab_context(request):
    latitude = request.query_params.get('lat')
    longitude = request.query_params.get('lng')
    
    if not latitude or not longitude or latitude == '' or longitude == '':
        if request.user.is_authenticated and hasattr(request.user, 'profile') and request.user.profile.latitude:
            latitude = request.user.profile.latitude
            longitude = request.user.profile.longitude
        else:
            latitude = 9.05785
            longitude = 7.49508

    from stores.services import get_nearby_stores_within
    try:
        lat = float(latitude)
        lng = float(longitude)
        nearby_stores = get_nearby_stores_within(latitude=lat, longitude=lng, km=10, limit=100)
    except ValueError:
        nearby_stores = []

    trips = Trip.objects.filter(
        store__in=nearby_stores,
        status__in=["PLANNED", "ACTIVE"]
    ).order_by('departure_time')

    errands = Wishlist.objects.filter(
        store__in=nearby_stores
    ).exclude(status="FULFILLED").exclude(status="CANCELLED").order_by('-created_at')

    return {
        'trips': trips,
        'errands': errands,
        'request': request,
        'lat': latitude,
        'lng': longitude
    }

class TripViewSet(viewsets.ModelViewSet):
    queryset = Trip.objects.all()
    serializer_class = TripSerializer

    def list(self, request, *args, **kwargs):
        context = get_errands_tab_context(request)
        if 'HX-Request' in request.headers:
            return render(request, 'home/partials/errands_tab.html', context)
        
        serializer = TripSerializer(context['trips'], many=True)
        return Response(serializer.data)

    def create(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return Response({'detail': 'Authentication required.'}, status=status.HTTP_401_UNAUTHORIZED)
        
        store_id = request.data.get('store')
        departure_time = request.data.get('departure_time')
        notes = request.data.get('notes', '')

        if not store_id or not departure_time:
            return Response({'detail': 'Store and departure time are required.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            store = Store.objects.get(pk=store_id)
            trip = Trip.objects.create(
                helper=request.user,
                store=store,
                departure_time=departure_time,
                notes=notes
            )
            
            if 'HX-Request' in request.headers:
                return render(request, 'home/partials/errands_tab.html', get_errands_tab_context(request))
            return Response(TripSerializer(trip).data, status=status.HTTP_201_CREATED)
        except Store.DoesNotExist:
            return Response({'detail': 'Store not found.'}, status=status.HTTP_404_NOT_FOUND)

    @action(detail=False, methods=['get'])
    def trip_form(self, request):
        latitude = request.query_params.get('lat')
        longitude = request.query_params.get('lng')
        
        if not latitude or not longitude or latitude == '' or longitude == '':
            if request.user.is_authenticated and hasattr(request.user, 'profile') and request.user.profile.latitude:
                latitude = request.user.profile.latitude
                longitude = request.user.profile.longitude
            else:
                latitude = 9.05785
                longitude = 7.49508

        from stores.services import get_nearby_stores_within
        try:
            lat = float(latitude)
            lng = float(longitude)
            stores = get_nearby_stores_within(latitude=lat, longitude=lng, km=10, limit=100)
        except ValueError:
            stores = []

        return render(request, 'home/partials/trip_form.html', {'stores': stores, 'lat': latitude, 'lng': longitude})

class WishlistView(viewsets.ModelViewSet):
    queryset = Wishlist.objects.all()
    serializer_class = WishlistSerializer

    def list(self, request, *args, **kwargs):
        context = get_errands_tab_context(request)
        if 'HX-Request' in request.headers:
            return render(request, 'home/partials/errands_tab.html', context)
            
        serializer = WishlistSerializer(context['errands'], many=True)
        return Response(serializer.data)

    def create(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return Response({'detail': 'Authentication required.'}, status=status.HTTP_401_UNAUTHORIZED)

        buyer = request.user.username
        items_raw = request.data.get('items')
        store_id = request.data.get('store')
        trip_id = request.data.get('trip')

        if not items_raw:
            return Response({'detail': 'Items list is required.'}, status=status.HTTP_400_BAD_REQUEST)

        if isinstance(items_raw, str):
            try:
                items = json.loads(items_raw)
            except ValueError:
                items = [item.strip() for item in items_raw.split(',') if item.strip()]
        else:
            items = items_raw

        trip = None
        store = None
        
        if trip_id:
            try:
                trip = Trip.objects.get(pk=trip_id)
                store = trip.store
            except Trip.DoesNotExist:
                return Response({'detail': 'Trip not found.'}, status=status.HTTP_404_NOT_FOUND)
        elif store_id:
            try:
                store = Store.objects.get(pk=store_id)
            except Store.DoesNotExist:
                return Response({'detail': 'Store not found.'}, status=status.HTTP_404_NOT_FOUND)
        else:
            return Response({'detail': 'Either store or trip must be specified.'}, status=status.HTTP_400_BAD_REQUEST)

        wishlist = Wishlist.objects.create(
            buyer=buyer,
            items=items,
            store=store,
            trip=trip,
            status="ACCEPTED" if trip else "PENDING",
            wishmaster=trip.helper.username if trip else ""
        )

        if 'HX-Request' in request.headers:
            return render(request, 'home/partials/errands_tab.html', get_errands_tab_context(request))
        return Response(WishlistSerializer(wishlist).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def claim(self, request, pk=None):
        if not request.user.is_authenticated:
            return Response({'detail': 'Authentication required.'}, status=status.HTTP_401_UNAUTHORIZED)
        try:
            wishlist = Wishlist.objects.get(pk=pk)
            trip_id = request.data.get('trip')
            if not trip_id:
                return Response({'detail': 'Trip ID is required to claim an errand.'}, status=status.HTTP_400_BAD_REQUEST)
                
            trip = Trip.objects.get(pk=trip_id)
            wishlist.trip = trip
            wishlist.status = "ACCEPTED"
            wishlist.wishmaster = request.user.username
            wishlist.save()
            
            if 'HX-Request' in request.headers:
                return render(request, 'home/partials/errands_tab.html', get_errands_tab_context(request))
            return Response(WishlistSerializer(wishlist).data)
        except (Wishlist.DoesNotExist, Trip.DoesNotExist):
            return Response({'detail': 'Errand or Trip not found.'}, status=status.HTTP_404_NOT_FOUND)

    @action(detail=True, methods=['post'])
    def pickup(self, request, pk=None):
        if not request.user.is_authenticated:
            return Response({'detail': 'Authentication required.'}, status=status.HTTP_401_UNAUTHORIZED)
        try:
            wishlist = Wishlist.objects.get(pk=pk)
            if wishlist.wishmaster != request.user.username and not request.user.is_staff:
                return Response({'detail': 'Only the assigned helper can update this errand.'}, status=status.HTTP_403_FORBIDDEN)
            
            wishlist.status = "PICKED_UP"
            wishlist.save()
            
            if 'HX-Request' in request.headers:
                return render(request, 'home/partials/errands_tab.html', get_errands_tab_context(request))
            return Response(WishlistSerializer(wishlist).data)
        except Wishlist.DoesNotExist:
            return Response({'detail': 'Errand not found.'}, status=status.HTTP_404_NOT_FOUND)

    @action(detail=True, methods=['post'])
    def deliver(self, request, pk=None):
        if not request.user.is_authenticated:
            return Response({'detail': 'Authentication required.'}, status=status.HTTP_401_UNAUTHORIZED)
        try:
            wishlist = Wishlist.objects.get(pk=pk)
            if wishlist.wishmaster != request.user.username and not request.user.is_staff:
                return Response({'detail': 'Only the assigned helper can update this errand.'}, status=status.HTTP_403_FORBIDDEN)
            
            wishlist.status = "FULFILLED"
            wishlist.save()
            
            if 'HX-Request' in request.headers:
                return render(request, 'home/partials/errands_tab.html', get_errands_tab_context(request))
            return Response(WishlistSerializer(wishlist).data)
        except Wishlist.DoesNotExist:
            return Response({'detail': 'Errand not found.'}, status=status.HTTP_404_NOT_FOUND)

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        if not request.user.is_authenticated:
            return Response({'detail': 'Authentication required.'}, status=status.HTTP_401_UNAUTHORIZED)
        try:
            wishlist = Wishlist.objects.get(pk=pk)
            if wishlist.buyer != request.user.username and wishlist.wishmaster != request.user.username and not request.user.is_staff:
                return Response({'detail': 'Permission denied.'}, status=status.HTTP_403_FORBIDDEN)
            
            wishlist.status = "CANCELLED"
            wishlist.save()
            
            if 'HX-Request' in request.headers:
                return render(request, 'home/partials/errands_tab.html', get_errands_tab_context(request))
            return Response(WishlistSerializer(wishlist).data)
        except Wishlist.DoesNotExist:
            return Response({'detail': 'Errand not found.'}, status=status.HTTP_404_NOT_FOUND)

    @action(detail=False, methods=['get'])
    def errand_form(self, request):
        latitude = request.query_params.get('lat')
        longitude = request.query_params.get('lng')
        trip_id = request.query_params.get('trip')
        
        if not latitude or not longitude or latitude == '' or longitude == '':
            if request.user.is_authenticated and hasattr(request.user, 'profile') and request.user.profile.latitude:
                latitude = request.user.profile.latitude
                longitude = request.user.profile.longitude
            else:
                latitude = 9.05785
                longitude = 7.49508

        from stores.services import get_nearby_stores_within
        try:
            lat = float(latitude)
            lng = float(longitude)
            stores = get_nearby_stores_within(latitude=lat, longitude=lng, km=10, limit=100)
        except ValueError:
            stores = []

        trip = None
        if trip_id:
            try:
                trip = Trip.objects.get(pk=trip_id)
            except Trip.DoesNotExist:
                pass

        return render(request, 'home/partials/errand_form.html', {
            'stores': stores, 
            'trip': trip, 
            'lat': latitude, 
            'lng': longitude
        })
