from django.shortcuts import render
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Q
from django.contrib.gis.geos import Point, GEOSGeometry
from django.contrib.gis.db.models.functions import Distance
from django.contrib.gis.measure import D
from django.contrib.gis.geos import fromstr

from .models import Store, CommunityReport, Review, Notification
from .serializers import StoreSerializer, NearbyStoreSerializer, PlaceCreateSerializer, CommunityReportSerializer, NotificationSerializer
import uuid

class StoreView(viewsets.ModelViewSet):
    queryset = Store.objects.all()
    serializer_class = StoreSerializer

    def get_serializer_class(self):
        if self.action == 'create':
            return PlaceCreateSerializer
        return StoreSerializer

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        latitude = request.query_params.get('lat')
        longitude = request.query_params.get('lng')
        category = request.query_params.get('type')
        search_query = request.query_params.get('search')
        limit = int(request.query_params.get('limit', 50))

        # Basic filtering by category
        if category:
            queryset = queryset.filter(store_type=category)

        # Basic filtering by search query (name/address)
        if search_query:
            queryset = queryset.filter(
                Q(name__icontains=search_query) |
                Q(address__icontains=search_query) |
                Q(neighborhood__icontains=search_query)
            )

        # Coordinate-based proximity search
        stores = None
        if latitude and longitude:
            try:
                lat = float(latitude)
                lng = float(longitude)
                coords = Point(lng, lat, srid=4326)
                
                # Annotate distance and filter within 10km, ordering by distance
                queryset = queryset.annotate(
                    distance=Distance('location', coords)
                ).filter(location__distance_lte=(coords, D(km=10))).order_by('distance')
                
                stores = queryset[:limit]
            except ValueError:
                pass

        if stores is None:
            stores = queryset[0:limit]

        # If HTMX request, return rendered HTML partial
        if 'HX-Request' in request.headers:
            return render(request, 'home/partials/place_list.html', {'stores': stores})

        # Otherwise return JSON
        if latitude and longitude:
            stores_data = NearbyStoreSerializer(stores, many=True)
        else:
            stores_data = StoreSerializer(stores, many=True)
        return Response(stores_data.data)

    def create(self, request):
        if not request.user.is_authenticated:
            return Response({'detail': 'Authentication required to add a place.'}, status=status.HTTP_401_UNAUTHORIZED)
            
        serializer = PlaceCreateSerializer(data=request.data)
        if serializer.is_valid():
            lat = serializer.validated_data.get('latitude')
            lng = serializer.validated_data.get('longitude')
            location = fromstr(f'POINT({lng} {lat})', srid=4326) if lat and lng else None
            
            store_id = str(uuid.uuid4())
            store = Store.objects.create(
                id=store_id,
                name=serializer.validated_data.get('name'),
                store_type=serializer.validated_data.get('store_type'),
                latitude=lat,
                longitude=lng,
                location=location,
                address=serializer.validated_data.get('address'),
                phone=serializer.validated_data.get('phone', ''),
                whatsapp=serializer.validated_data.get('whatsapp', ''),
                description=serializer.validated_data.get('description', ''),
                image=serializer.validated_data.get('image'),
                neighborhood=serializer.validated_data.get('neighborhood', ''),
                city=serializer.validated_data.get('city'),
                source='community',
                added_by=request.user,
                is_verified=False
            )
            return Response(StoreSerializer(store).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        if not request.user.is_authenticated:
            return Response({'detail': 'Authentication required.'}, status=status.HTTP_401_UNAUTHORIZED)
        if instance.added_by != request.user and not request.user.is_staff:
            return Response({'detail': 'You do not have permission to edit this place.'}, status=status.HTTP_403_FORBIDDEN)
            
        serializer = PlaceCreateSerializer(instance, data=request.data, partial=partial)
        if serializer.is_valid():
            lat = serializer.validated_data.get('latitude', instance.latitude)
            lng = serializer.validated_data.get('longitude', instance.longitude)
            if lat is not None and lng is not None:
                serializer.validated_data['location'] = fromstr(f'POINT({lng} {lat})', srid=4326)
            serializer.save()
            return Response(StoreSerializer(instance).data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'])
    def verify(self, request, pk=None):
        if not request.user.is_authenticated:
            return Response({'detail': 'Authentication required to verify a place.'}, status=status.HTTP_401_UNAUTHORIZED)
        try:
            store = Store.objects.get(pk=pk)
            store.verification_count += 1
            if store.verification_count >= 3:
                store.is_verified = True
            store.save()
            if 'HX-Request' in request.headers:
                return render(request, 'home/partials/place_detail.html', {'store': store, 'request': request})
            return Response(StoreSerializer(store).data, status=status.HTTP_200_OK)
        except Store.DoesNotExist:
            return Response({'detail': 'Place not found.'}, status=status.HTTP_404_NOT_FOUND)

    @action(detail=True, methods=['get'])
    def detail_html(self, request, pk=None):
        try:
            store = Store.objects.get(pk=pk)
            if 'HX-Request' in request.headers:
                return render(request, 'home/partials/place_detail.html', {'store': store, 'request': request})
            return Response(StoreSerializer(store).data)
        except Store.DoesNotExist:
            return Response({'detail': 'Place not found.'}, status=status.HTTP_404_NOT_FOUND)

    @action(detail=True, methods=['post'])
    def report(self, request, pk=None):
        if not request.user.is_authenticated:
            return Response({'detail': 'Authentication required to report status.'}, status=status.HTTP_401_UNAUTHORIZED)
        try:
            store = Store.objects.get(pk=pk)
            report_type = request.data.get('report_type')
            status_val = request.data.get('status')
            price_val = request.data.get('price')
            notes_val = request.data.get('notes', '')

            if not report_type or not status_val:
                return Response({'detail': 'Report type and status are required.'}, status=status.HTTP_400_BAD_REQUEST)

            if price_val == '':
                price_val = None

            report = CommunityReport.objects.create(
                store=store,
                user=request.user,
                report_type=report_type,
                status=status_val,
                price=price_val,
                notes=notes_val
            )

            # Re-fetch the store to ensure fresh data (including annotated/active reports) is passed
            if 'HX-Request' in request.headers:
                return render(request, 'home/partials/place_detail.html', {'store': store, 'request': request})
            return Response(StoreSerializer(store).data, status=status.HTTP_201_CREATED)
        except Store.DoesNotExist:
            return Response({'detail': 'Place not found.'}, status=status.HTTP_404_NOT_FOUND)

    @action(detail=True, methods=['get'])
    def report_form(self, request, pk=None):
        try:
            store = Store.objects.get(pk=pk)
            return render(request, 'home/partials/report_form.html', {'store': store})
        except Store.DoesNotExist:
            return Response({'detail': 'Place not found.'}, status=status.HTTP_404_NOT_FOUND)

    @action(detail=True, methods=['post'])
    def review(self, request, pk=None):
        if not request.user.is_authenticated:
            return Response({'detail': 'Authentication required to write reviews.'}, status=status.HTTP_401_UNAUTHORIZED)
        try:
            store = Store.objects.get(pk=pk)
            rating_val = request.data.get('rating')
            comment_val = request.data.get('comment', '')

            if not rating_val:
                return Response({'detail': 'Rating is required.'}, status=status.HTTP_400_BAD_REQUEST)

            try:
                rating = int(rating_val)
                if rating < 1 or rating > 5:
                    raise ValueError()
            except ValueError:
                return Response({'detail': 'Rating must be an integer between 1 and 5.'}, status=status.HTTP_400_BAD_REQUEST)

            # Create or update review
            review, created = Review.objects.update_or_create(
                store=store,
                user=request.user,
                defaults={
                    'rating': rating,
                    'comment': comment_val
                }
            )

            # Re-fetch/re-render detail panel
            if 'HX-Request' in request.headers:
                return render(request, 'home/partials/place_detail.html', {'store': store, 'request': request})
            return Response(StoreSerializer(store).data, status=status.HTTP_200_OK)
        except Store.DoesNotExist:
            return Response({'detail': 'Place not found.'}, status=status.HTTP_404_NOT_FOUND)

class CommunityReportViewSet(viewsets.ModelViewSet):
    queryset = CommunityReport.objects.all()
    serializer_class = CommunityReportSerializer

    def list(self, request, *args, **kwargs):
        # Filter reports created within the last 24 hours (active ones)
        from django.utils import timezone
        from datetime import timedelta
        cutoff = timezone.now() - timedelta(hours=24)
        queryset = CommunityReport.objects.filter(created_at__gte=cutoff)

        latitude = request.query_params.get('lat')
        longitude = request.query_params.get('lng')

        if latitude and longitude:
            try:
                lat = float(latitude)
                lng = float(longitude)
                coords = Point(lng, lat, srid=4326)
                
                # Retrieve reports for stores within 10km of coordinates
                queryset = queryset.annotate(
                    distance=Distance('store__location', coords)
                ).filter(store__location__distance_lte=(coords, D(km=10))).order_by('-created_at')
            except ValueError:
                pass
        else:
            # Fallback ordering
            queryset = queryset.order_by('-created_at')

        # Limit to 50 latest active reports
        reports = queryset[:50]

        # HTMX partial swap support
        if 'HX-Request' in request.headers:
            return render(request, 'home/partials/reports_feed.html', {'reports': reports})

        # Otherwise JSON
        serializer = CommunityReportSerializer(reports, many=True)
        return Response(serializer.data)

class NotificationViewSet(viewsets.ModelViewSet):
    serializer_class = NotificationSerializer

    def get_queryset(self):
        if not self.request.user.is_authenticated:
            return Notification.objects.none()
        return Notification.objects.filter(user=self.request.user)

    @action(detail=False, methods=['post'])
    def mark_all_read(self, request):
        if not request.user.is_authenticated:
            return Response({'detail': 'Authentication required.'}, status=status.HTTP_401_UNAUTHORIZED)
        Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
        if 'HX-Request' in request.headers:
            notifications = Notification.objects.filter(user=request.user)[:15]
            return render(request, 'home/partials/notification_dropdown.html', {
                'notifications': notifications,
                'unread_count': 0
            })
        return Response({'status': 'all notifications marked as read'})

    @action(detail=False, methods=['get'])
    def dropdown_html(self, request):
        if not request.user.is_authenticated:
            return Response({'detail': 'Authentication required.'}, status=status.HTTP_401_UNAUTHORIZED)
        notifications = Notification.objects.filter(user=request.user)[:15]
        unread_count = Notification.objects.filter(user=request.user, is_read=False).count()
        return render(request, 'home/partials/notification_dropdown.html', {
            'notifications': notifications,
            'unread_count': unread_count
        })
