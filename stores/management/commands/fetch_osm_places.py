import json
import time
import requests
from django.core.management.base import BaseCommand, CommandError
from django.contrib.gis.geos import fromstr
from django.contrib.gis.geos import Point
from stores.models import Store, OSM_CATEGORY_MAP, PLACE_CATEGORIES

class Command(BaseCommand):
    help = 'Automatically fetch and import store data from OpenStreetMap for a city using Nominatim and Overpass APIs'

    def add_arguments(self, parser):
        parser.add_argument(
            '--city',
            type=str,
            required=True,
            help='City name (e.g. "Abuja" or "Lagos")'
        )
        parser.add_argument(
            '--country',
            type=str,
            default='Nigeria',
            help='Country name'
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Preview tiles without making queries to Overpass API'
        )

    def _get_city_bbox(self, city, country):
        query = f"{city}, {country}"
        url = f"https://nominatim.openstreetmap.org/search?q={requests.utils.quote(query)}&format=json&limit=1"
        headers = {
            'User-Agent': 'NearhoodApp/1.0 (contact@nearhood.com)'
        }
        
        self.stdout.write(f"Geocoding '{query}' via Nominatim...")
        response = requests.get(url, headers=headers)
        if not response.ok:
            raise CommandError(f"Nominatim API error: {response.status_code} {response.reason}")
            
        data = response.json()
        if not data:
            raise CommandError(f"Could not find city '{query}' via Nominatim API.")
            
        bbox = data[0].get('boundingbox') # ['minlat', 'maxlat', 'minlon', 'maxlon']
        if not bbox or len(bbox) != 4:
            raise CommandError("Invalid bounding box returned from Nominatim.")
            
        return {
            'min_lat': float(bbox[0]),
            'max_lat': float(bbox[1]),
            'min_lon': float(bbox[2]),
            'max_lon': float(bbox[3])
        }

    def _get_coordinates_for_element(self, obj):
        obj_type = obj.get('type')
        if obj_type == 'node':
            lat = obj.get('lat')
            lon = obj.get('lon')
            if lat is not None and lon is not None:
                return (lat, lon)
            return None

        # Way / Relation type
        bounds = obj.get('bounds')
        if bounds:
            min_lat = bounds.get('minlat')
            max_lat = bounds.get('maxlat')
            min_lon = bounds.get('minlon')
            max_lon = bounds.get('maxlon')
            if all(v is not None for v in [min_lat, max_lat, min_lon, max_lon]):
                return ((min_lat + max_lat) / 2, (min_lon + max_lon) / 2)

        geometry = obj.get('geometry', [])
        if geometry:
            lats = [pt['lat'] for pt in geometry if 'lat' in pt]
            lons = [pt['lon'] for pt in geometry if 'lon' in pt]
            if lats and lons:
                return (sum(lats) / len(lats), sum(lons) / len(lons))

        return None

    def handle(self, *args, **options):
        city = options['city']
        country = options['country']
        dry_run = options['dry_run']

        bbox = self._get_city_bbox(city, country)
        self.stdout.write(self.style.SUCCESS(
            f"Found bounding box: Lat [{bbox['min_lat']:.4f} to {bbox['max_lat']:.4f}], Lon [{bbox['min_lon']:.4f} to {bbox['max_lon']:.4f}]"
        ))

        # Generate tiles
        # We tile the bbox with step sizes of ~0.02 degrees (approx 2.2 km)
        lat_step = 0.02
        lon_step = 0.02

        tiles = []
        lat = bbox['min_lat']
        while lat < bbox['max_lat']:
            lon = bbox['min_lon']
            while lon < bbox['max_lon']:
                tiles.append({
                    'min_lat': lat,
                    'max_lat': min(lat + lat_step, bbox['max_lat']),
                    'min_lon': lon,
                    'max_lon': min(lon + lon_step, bbox['max_lon'])
                })
                lon += lon_step
            lat += lat_step

        self.stdout.write(f"Divided bounding box into {len(tiles)} tiles.")

        if dry_run:
            self.stdout.write(self.style.NOTICE("[DRY RUN] Finished without querying Overpass API."))
            return

        # Fetch tiles from Overpass API
        overpass_url = "http://overpass-api.de/api/interpreter"
        headers = {
            'User-Agent': 'NearhoodApp/1.0 (contact@nearhood.com)'
        }

        imported_count = 0
        skipped_count = 0
        
        for idx, tile in enumerate(tiles):
            self.stdout.write(f"Querying tile {idx + 1}/{len(tiles)}...")
            
            query = f"""[out:json][timeout:30];
(
  node["shop"]({tile['min_lat']},{tile['min_lon']},{tile['max_lat']},{tile['max_lon']});
  way["shop"]({tile['min_lat']},{tile['min_lon']},{tile['max_lat']},{tile['max_lon']});
  node["amenity"~"pharmacy|fuel"]({tile['min_lat']},{tile['min_lon']},{tile['max_lat']},{tile['max_lon']});
  way["amenity"~"pharmacy|fuel"]({tile['min_lat']},{tile['min_lon']},{tile['max_lat']},{tile['max_lon']});
);
out body;
>;
out skel qt;"""

            try:
                response = requests.post(overpass_url, data={'data': query}, headers=headers)
                if not response.ok:
                    self.stdout.write(self.style.ERROR(f"Failed to query tile: {response.status_code}"))
                    time.sleep(2)
                    continue

                result = response.json()
                elements = result.get('elements', [])
                
                tile_imported = 0
                for obj in elements:
                    tags = obj.get('tags', {})
                    name = tags.get('name')
                    
                    if not name:
                        continue
                        
                    raw_type = tags.get('shop') or tags.get('amenity') or 'other'
                    if raw_type in ('no', 'yes') or not raw_type:
                        raw_type = 'other'
                        
                    shop_type = OSM_CATEGORY_MAP.get(raw_type, raw_type)
                    valid_types = [k for k, v in PLACE_CATEGORIES]
                    if shop_type not in valid_types:
                        shop_type = 'other'
                        
                    coords = self._get_coordinates_for_element(obj)
                    if coords is None:
                        continue
                        
                    latitude, longitude = coords
                    location = fromstr(f'POINT({longitude} {latitude})', srid=4326)

                    # Build address
                    housenumber = tags.get('addr:housenumber', 'N/A')
                    street = tags.get('addr:street', 'N/A')
                    postcode = tags.get('addr:postcode', 'N/A')
                    address = f'{housenumber},{street},{postcode}'

                    # Determine city
                    place_city = tags.get('addr:city', city)
                    
                    # Phone
                    phone = tags.get('phone') or tags.get('contact:phone') or 'N/A'
                    
                    # Website
                    website = tags.get('website') or tags.get('contact:website') or ''
                    
                    # Save
                    store_id = str(obj.get('id'))
                    Store.objects.update_or_create(
                        id=store_id,
                        defaults={
                            'name': name,
                            'latitude': latitude,
                            'longitude': longitude,
                            'location': location,
                            'store_type': shop_type,
                            'phone': phone[:100],
                            'address': address[:200],
                            'city': place_city,
                            'website': website[:200],
                            'source': 'osm'
                        }
                    )
                    tile_imported += 1
                    imported_count += 1
                
                self.stdout.write(f"Imported {tile_imported} places from tile.")
                
                # Sleep to respect Overpass API rate limits
                time.sleep(1.5)

            except Exception as e:
                self.stdout.write(self.style.ERROR(f"Error processing tile: {str(e)}"))
                time.sleep(2)

        self.stdout.write(self.style.SUCCESS(
            f"Completed fetch! Total places imported: {imported_count}"
        ))
