from django.shortcuts import render
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Q
from django.contrib.gis.geos import Point, GEOSGeometry
from django.contrib.gis.db.models.functions import Distance
from django.contrib.gis.measure import D
from django.contrib.gis.geos import fromstr

from .models import Store
from .serializers import StoreSerializer, NearbyStoreSerializer, PlaceCreateSerializer
import uuid

class StoreView(viewsets.ModelViewSet):
    queryset = Store.objects.all()
    serializer_class = StoreSerializer

    def get_serializer_class(self):
        if self.action == 'create':
            return PlaceCreateSerializer
        return StoreSerializer

    def list(self, request):
        latitude = self.request.query_params.get('lat')
        longitude = self.request.query_params.get('lng')
        store_type = self.request.query_params.get('type')
        search_query = self.request.query_params.get('search')
        
        radius = 10 # in kilometres
        limit = 100

        queryset = Store.objects.all()

        if store_type:
            queryset = queryset.filter(store_type=store_type)
        if search_query:
            queryset = queryset.filter(
                Q(name__icontains=search_query) | 
                Q(address__icontains=search_query) |
                Q(neighborhood__icontains=search_query)
            )

        stores = None
        if latitude and longitude:
            try:
                lat_val = float(latitude)
                lng_val = float(longitude)
                coordinates = Point(lng_val, lat_val, srid=4326)
                point = GEOSGeometry(coordinates, srid=4326)
                
                stores = queryset.annotate(
                    distance=Distance("location", coordinates)
                ).filter(
                    location__distance_lte=(point, D(km=radius))
                ).order_by('distance')[0:limit]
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
                address=serializer.validated_data.get('address'),
                latitude=lat,
                longitude=lng,
                location=location,
                phone=serializer.validated_data.get('phone', 'N/A'),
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
