"""Geocoding and warehouse location utilities.

This module contains a small list of warehouses, mock geocoding helpers and
distance calculations. It is intentionally simple and used for local testing.
"""
import logging
import math
from geopy.geocoders import Nominatim

try:
    _GEOCODER = Nominatim(
        user_agent="warehouse_app/1.0 (wongsl33@yahoo.com)"
    )
    HAS_GEOPY = True
except Exception as e:
    _GEOCODER = None
    HAS_GEOPY = False
    print("geocoder import failed:", e)

logger = logging.getLogger(__name__)

# Minimal list of warehouses with coordinates
WAREHOUSES = [
    {"id": "wh_nyc", "name": "New York Warehouse", "city": "New York, NY", "lat": 40.7128, "lon": -74.0060},
    {"id": "wh_chi", "name": "Chicago Warehouse", "city": "Chicago, IL", "lat": 41.8781, "lon": -87.6298},
    {"id": "wh_dal", "name": "Dallas Warehouse", "city": "Dallas, TX", "lat": 32.7767, "lon": -96.7970},
    {"id": "wh_la",  "name": "Los Angeles Warehouse", "city": "Los Angeles, CA", "lat": 34.0522, "lon": -118.2437},
    {"id": "wh_mia", "name": "Miami Warehouse", "city": "Miami, FL", "lat": 25.7617, "lon": -80.1918},
]

def haversine_miles(lat1, lon1, lat2, lon2):
    """Return distance in miles between two lat/lon points using Haversine."""
    R = 3958.8  # Earth radius in miles
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)

    a = math.sin(dphi/2)**2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda/2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c


def geocode_address_real(address_str):
    """Try real geocoding via Nominatim (OpenStreetMap). Returns (lat, lon) or None."""
    if not HAS_GEOPY or not _GEOCODER or not address_str:
        return None
    try:
        location = _GEOCODER.geocode(address_str, timeout=5)
        if location:
            return (location.latitude, location.longitude)
    except Exception as e:
        logger.debug('Real geocoding failed for "%s": %s', address_str, e)
    return None


def geocode_mock(payload):
    """Mock geocoding with fallback to real geocoding.

    Accepts payloads similar to the demo API and returns (lat, lon) or None.
    """
    if not payload:
        return None

    # If lat/lon already provided, use them
    if 'latitude' in payload and 'longitude' in payload:
        try:
            return float(payload['latitude']), float(payload['longitude'])
        except Exception:
            return None

    # Address: try real geocoding via geocode_address_real
    addr = payload.get('address', '') or payload.get('zip') or payload.get('postal') or ''
    if addr:
        real_coords = geocode_address_real(addr)
        if real_coords:
            return real_coords

        lower = addr.lower()
        if 'new york' in lower or 'manhattan' in lower or 'ny' in lower or '350 5th' in lower:
            return WAREHOUSES[0]['lat'], WAREHOUSES[0]['lon']
        if 'chicago' in lower or 'il' in lower:
            return WAREHOUSES[1]['lat'], WAREHOUSES[1]['lon']
        if 'dallas' in lower or 'tx' in lower or 'austin' in lower:
            return WAREHOUSES[2]['lat'], WAREHOUSES[2]['lon']
        if 'los' in lower or 'la' in lower or 'calif' in lower:
            return WAREHOUSES[3]['lat'], WAREHOUSES[3]['lon']
        if 'miami' in lower or 'fl' in lower:
            return WAREHOUSES[4]['lat'], WAREHOUSES[4]['lon']

    return None


def find_nearest_warehouses(lat, lon, count=5):
    """Return the nearest warehouses sorted by distance given lat/lon.
    
    Args:
        lat: Latitude coordinate
        lon: Longitude coordinate
        count: Number of warehouses to return (default 5)
    
    Returns:
        List of tuples (warehouse_dict, distance_miles) sorted by distance
    """
    distances = []
    for w in WAREHOUSES:
        d = haversine_miles(lat, lon, w['lat'], w['lon'])
        distances.append((w, d))
    
    # Sort by distance and return top 'count' results
    distances.sort(key=lambda x: x[1])
    return distances[:count]