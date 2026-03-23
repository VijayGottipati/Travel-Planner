"""
Overpass API — queries real hotels, restaurants, and attractions from OpenStreetMap.
100% free, no API key needed.
Docs: https://wiki.openstreetmap.org/wiki/Overpass_API
"""
import requests

OVERPASS_URL = "https://overpass-api.de/api/interpreter"

def _query_overpass(query: str) -> list:
    """Execute an Overpass QL query and return elements."""
    try:
        r = requests.post(OVERPASS_URL, data={"data": query}, timeout=15)
        data = r.json()
        return data.get("elements", [])
    except Exception as e:
        print(f"Overpass Error: {e}")
        return []

def get_real_hotels(city: str, limit: int = 5) -> list:
    """Fetch real hotels in a city from OpenStreetMap."""
    query = f"""
    [out:json][timeout:10];
    area["name"="{city}"]->.searchArea;
    node["tourism"="hotel"](area.searchArea);
    out body {limit};
    """
    elements = _query_overpass(query)
    hotels = []
    for el in elements:
        tags = el.get("tags", {})
        name = tags.get("name", "Unknown Hotel")
        stars = int(tags.get("stars", 0)) if tags.get("stars", "").isdigit() else 3
        hotels.append({
            "name": name,
            "stars": stars,
            "lat": el.get("lat"),
            "lon": el.get("lon"),
            "phone": tags.get("phone", ""),
            "website": tags.get("website", ""),
            "address": tags.get("addr:street", "") + " " + tags.get("addr:housenumber", ""),
            "source": "OpenStreetMap"
        })
    return hotels

def get_real_restaurants(city: str, limit: int = 5) -> list:
    """Fetch real restaurants in a city from OpenStreetMap."""
    query = f"""
    [out:json][timeout:10];
    area["name"="{city}"]->.searchArea;
    node["amenity"="restaurant"](area.searchArea);
    out body {limit};
    """
    elements = _query_overpass(query)
    restaurants = []
    for el in elements:
        tags = el.get("tags", {})
        name = tags.get("name", "Unknown Restaurant")
        cuisine = tags.get("cuisine", "Local cuisine")
        restaurants.append({
            "name": name,
            "cuisine": cuisine,
            "lat": el.get("lat"),
            "lon": el.get("lon"),
            "phone": tags.get("phone", ""),
            "website": tags.get("website", ""),
            "opening_hours": tags.get("opening_hours", ""),
            "source": "OpenStreetMap"
        })
    return restaurants

def get_real_attractions(city: str, limit: int = 5) -> list:
    """Fetch real tourist attractions in a city from OpenStreetMap."""
    query = f"""
    [out:json][timeout:10];
    area["name"="{city}"]->.searchArea;
    node["tourism"="attraction"](area.searchArea);
    out body {limit};
    """
    elements = _query_overpass(query)
    attractions = []
    for el in elements:
        tags = el.get("tags", {})
        name = tags.get("name", "Unknown Attraction")
        attractions.append({
            "name": name,
            "lat": el.get("lat"),
            "lon": el.get("lon"),
            "description": tags.get("description", ""),
            "wikipedia": tags.get("wikipedia", ""),
            "source": "OpenStreetMap"
        })
    return attractions
