"""
Nominatim Geocoder — converts place names to lat/lng coordinates.
100% free, no API key needed. Uses OpenStreetMap data.
Docs: https://nominatim.org/release-docs/latest/api/Search/

IMPORTANT: Nominatim requires a valid User-Agent header and has a 1 req/sec limit.
"""
import requests
import time

_cache = {}
_last_call = 0

def geocode(place_name: str, city: str = None) -> tuple:
    """
    Returns (longitude, latitude) for a place name.
    Results are cached to avoid repeated calls.
    """
    global _last_call
    
    query = f"{place_name}, {city}" if city else place_name
    if query in _cache:
        return _cache[query]
    
    # Rate limit: 1 request per second
    elapsed = time.time() - _last_call
    if elapsed < 1.1:
        time.sleep(1.1 - elapsed)
    
    try:
        r = requests.get("https://nominatim.openstreetmap.org/search", params={
            "q": query,
            "format": "json",
            "limit": 1
        }, headers={"User-Agent": "TravelPlannerApp/1.0"}, timeout=10)
        _last_call = time.time()
        
        data = r.json()
        if data:
            lng = float(data[0]["lon"])
            lat = float(data[0]["lat"])
            _cache[query] = (lng, lat)
            return (lng, lat)
    except Exception as e:
        print(f"Geocode Error: {e}")
    
    return (0, 0)
