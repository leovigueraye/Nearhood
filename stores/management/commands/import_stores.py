"""
Management command to import store data from an Overpass Turbo JSON export.

Handles both OSM 'node' elements (with direct lat/lon) and 'way' elements
(polygons — uses centroid of bounding box or geometry).

Usage:
    # Import from a JSON file (defaults to city name from addr:city tags, or 'Unknown')
    python manage.py import_stores data/data.json

    # Import with explicit city name
    python manage.py import_stores data/data.json --city "Abuja"

    # Clear all existing stores first, then import
    python manage.py import_stores data/data.json --city "Abuja" --clear

    # Clear only stores in a specific city
    python manage.py import_stores data/data.json --city "Abuja" --clear --clear-city "Chicago"

    # Dry run — show what would be imported without saving
    python manage.py import_stores data/data.json --dry-run
"""

import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.contrib.gis.geos import fromstr

from stores.models import Store, OSM_CATEGORY_MAP, PLACE_CATEGORIES


class Command(BaseCommand):
    help = 'Import store data from an Overpass Turbo JSON export file'

    def add_arguments(self, parser):
        parser.add_argument(
            'json_file',
            type=str,
            help='Path to the Overpass Turbo JSON export file (relative to project root or absolute)',
        )
        parser.add_argument(
            '--city',
            type=str,
            default=None,
            help='City name for stores that lack an addr:city tag. If omitted, uses addr:city from data or "Unknown".',
        )
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Clear existing stores before importing. Use with --clear-city to target a specific city.',
        )
        parser.add_argument(
            '--clear-city',
            type=str,
            default=None,
            help='When used with --clear, only deletes stores in this city (e.g. --clear-city "Chicago").',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be imported without actually saving to the database.',
        )

    def _get_coordinates_for_element(self, obj):
        """
        Extract a single (latitude, longitude) pair from an OSM element.
        
        - For 'node' elements: uses the direct lat/lon fields.
        - For 'way'/'relation' elements: computes the centroid from the 
          'bounds' field (if available) or the 'geometry' array.
        
        Returns (latitude, longitude) or None if coordinates can't be determined.
        """
        obj_type = obj.get('type')

        if obj_type == 'node':
            lat = obj.get('lat')
            lon = obj.get('lon')
            if lat is not None and lon is not None:
                return (lat, lon)
            return None

        # For 'way' and 'relation' types, compute centroid
        # Try bounds first (simplest and most reliable)
        bounds = obj.get('bounds')
        if bounds:
            min_lat = bounds.get('minlat')
            max_lat = bounds.get('maxlat')
            min_lon = bounds.get('minlon')
            max_lon = bounds.get('maxlon')
            if all(v is not None for v in [min_lat, max_lat, min_lon, max_lon]):
                return ((min_lat + max_lat) / 2, (min_lon + max_lon) / 2)

        # Fallback: compute centroid from geometry array
        geometry = obj.get('geometry', [])
        if geometry:
            lats = [pt['lat'] for pt in geometry if 'lat' in pt]
            lons = [pt['lon'] for pt in geometry if 'lon' in pt]
            if lats and lons:
                return (sum(lats) / len(lats), sum(lons) / len(lons))

        return None

    def handle(self, *args, **options):
        json_file_path = options['json_file']
        city_override = options['city']
        clear = options['clear']
        clear_city = options['clear_city']
        dry_run = options['dry_run']

        # Resolve file path
        file_path = Path(json_file_path)
        if not file_path.is_absolute():
            # Relative to project root (where manage.py lives)
            from django.conf import settings
            project_root = Path(settings.BASE_DIR)
            file_path = project_root / file_path

        if not file_path.exists():
            raise CommandError(f'File not found: {file_path}')

        # Clear existing stores if requested
        if clear and not dry_run:
            if clear_city:
                count = Store.objects.filter(city=clear_city).count()
                Store.objects.filter(city=clear_city).delete()
                self.stdout.write(self.style.WARNING(
                    f'Deleted {count} existing stores in city "{clear_city}"'
                ))
            else:
                count = Store.objects.count()
                Store.objects.all().delete()
                self.stdout.write(self.style.WARNING(
                    f'Deleted all {count} existing stores'
                ))

        # Load and parse JSON
        with open(str(file_path), encoding='utf-8') as f:
            data = json.load(f)

        elements = data.get('elements', [])
        if not elements:
            raise CommandError('No elements found in the JSON file')

        imported = 0
        skipped = 0
        skipped_reasons = []

        for obj in elements:
            try:
                tags = obj.get('tags', {})
                name = tags.get('name')

                # Skip elements without a name
                if not name:
                    skipped += 1
                    skipped_reasons.append(f'  - ID {obj.get("id")}: no name tag')
                    continue

                # Normalize OSM category type (shop/amenity)
                raw_type = tags.get('shop') or tags.get('amenity') or 'other'
                if raw_type in ('no', 'yes') or not raw_type:
                    raw_type = 'other'
                
                shop_type = OSM_CATEGORY_MAP.get(raw_type, raw_type)
                valid_types = [k for k, v in PLACE_CATEGORIES]
                if shop_type not in valid_types:
                    shop_type = 'other'

                # Get coordinates
                coords = self._get_coordinates_for_element(obj)
                if coords is None:
                    skipped += 1
                    skipped_reasons.append(f'  - {name} (ID {obj.get("id")}): no coordinates')
                    continue

                latitude, longitude = coords
                location = fromstr(f'POINT({longitude} {latitude})', srid=4326)

                # Build address
                housenumber = tags.get('addr:housenumber', 'N/A')
                street = tags.get('addr:street', 'N/A')
                postcode = tags.get('addr:postcode', 'N/A')
                address = f'{housenumber},{street},{postcode}'

                # Determine city
                city = city_override or tags.get('addr:city', 'Unknown')

                # Get phone (handle contact:phone too)
                phone = tags.get('phone') or tags.get('contact:phone') or 'N/A'

                # Use OSM element ID as the store primary key
                store_id = str(obj.get('id', ''))
                if not store_id:
                    skipped += 1
                    skipped_reasons.append(f'  - {name}: no OSM id')
                    continue

                if dry_run:
                    self.stdout.write(
                        f'  [DRY RUN] Would import: {name} ({shop_type}) '
                        f'at ({latitude:.6f}, {longitude:.6f}) in {city}'
                    )
                else:
                    Store.objects.update_or_create(
                        id=store_id,
                        defaults={
                            'name': name,
                            'latitude': latitude,
                            'longitude': longitude,
                            'location': location,
                            'store_type': shop_type,
                            'phone': phone[:100],
                            'address': address[:100],
                            'city': city,
                            'source': 'osm',
                        }
                    )

                imported += 1

            except Exception as e:
                skipped += 1
                skipped_reasons.append(
                    f'  - ID {obj.get("id", "?")}: Error - {str(e)}'
                )

        # Summary
        self.stdout.write('')
        if dry_run:
            self.stdout.write(self.style.SUCCESS(
                f'[DRY RUN] Would import {imported} stores, skipped {skipped}'
            ))
        else:
            self.stdout.write(self.style.SUCCESS(
                f'Successfully imported {imported} stores, skipped {skipped}'
            ))

        if skipped_reasons:
            self.stdout.write(self.style.NOTICE('\nSkipped elements:'))
            for reason in skipped_reasons:
                self.stdout.write(reason)
