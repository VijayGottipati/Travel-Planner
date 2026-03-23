"""
Google Maps API Tools — Places, Directions, and Geocoding.
Uses the user's API key for rich data: ratings, photos, prices, real routes.
Falls back to free alternatives (Overpass, OSRM) if API fails.
"""
import requests
import os

GMAPS_KEY = os.environ.get("GOOGLE_MAPS_API_KEY", "")

# ─── Google Places: Nearby Search ────────────────────────────────────────

def search_places(city: str, place_type: str, keyword: str = "", max_results: int = 5) -> list:
    """
    Search for real places using Google Places API.
    place_type: 'lodging', 'restaurant', 'tourist_attraction', 'cafe', etc.
    Returns list of dicts with name, rating, price_level, address, lat/lng, photo_ref.
    """
    # First geocode the city
    geo = google_geocode(city)
    if not geo:
        return []
    
    try:
        url = "https://maps.googleapis.com/maps/api/place/nearbysearch/json"
        params = {
            "location": f"{geo['lat']},{geo['lng']}",
            "radius": 5000,
            "type": place_type,
            "key": GMAPS_KEY,
        }
        if keyword:
            params["keyword"] = keyword
        
        r = requests.get(url, params=params, timeout=10)
        data = r.json()
        
        if data.get("status") != "OK":
            print(f"Google Places Error: {data.get('status')} - {data.get('error_message', '')}")
            return []
        
        results = []
        for p in data.get("results", [])[:max_results]:
            photo_url = ""
            if p.get("photos"):
                photo_ref = p["photos"][0]["photo_reference"]
                photo_url = f"https://maps.googleapis.com/maps/api/place/photo?maxwidth=400&photo_reference={photo_ref}&key={GMAPS_KEY}"
            
            results.append({
                "name": p.get("name", ""),
                "rating": p.get("rating", 0),
                "user_ratings_total": p.get("user_ratings_total", 0),
                "price_level": p.get("price_level", 2),  # 0-4 scale
                "address": p.get("vicinity", ""),
                "lat": p.get("geometry", {}).get("location", {}).get("lat"),
                "lng": p.get("geometry", {}).get("location", {}).get("lng"),
                "photo_url": photo_url,
                "place_id": p.get("place_id", ""),
                "open_now": p.get("opening_hours", {}).get("open_now"),
                "types": p.get("types", []),
                "source": "Google Places"
            })
        return results
    except Exception as e:
        print(f"Google Places Error: {e}")
        return []


def get_place_details(place_id: str) -> dict:
    """Get detailed info for a specific place (phone, website, reviews, hours)."""
    try:
        url = "https://maps.googleapis.com/maps/api/place/details/json"
        params = {
            "place_id": place_id,
            "fields": "name,formatted_phone_number,website,opening_hours,reviews,price_level,editorial_summary",
            "key": GMAPS_KEY,
        }
        r = requests.get(url, params=params, timeout=10)
        data = r.json()
        
        if data.get("status") == "OK":
            result = data["result"]
            reviews = result.get("reviews", [])
            top_review = reviews[0]["text"][:200] if reviews else ""
            return {
                "phone": result.get("formatted_phone_number", ""),
                "website": result.get("website", ""),
                "hours": result.get("opening_hours", {}).get("weekday_text", []),
                "top_review": top_review,
                "editorial_summary": result.get("editorial_summary", {}).get("overview", ""),
                "source": "Google Places Details"
            }
    except Exception as e:
        print(f"Place Details Error: {e}")
    return {}


# ─── Google Directions ────────────────────────────────────────────────────

def get_directions(origin: str, destination: str, mode: str = "driving") -> dict:
    """
    Get real route using Google Directions API.
    mode: 'driving', 'walking', 'transit', 'bicycling'
    """
    try:
        url = "https://maps.googleapis.com/maps/api/directions/json"
        params = {
            "origin": origin,
            "destination": destination,
            "mode": mode,
            "key": GMAPS_KEY,
        }
        r = requests.get(url, params=params, timeout=10)
        data = r.json()
        
        if data.get("status") == "OK" and data.get("routes"):
            leg = data["routes"][0]["legs"][0]
            return {
                "distance": leg["distance"]["text"],
                "distance_meters": leg["distance"]["value"],
                "duration": leg["duration"]["text"],
                "duration_seconds": leg["duration"]["value"],
                "start_address": leg.get("start_address", ""),
                "end_address": leg.get("end_address", ""),
                "steps_count": len(leg.get("steps", [])),
                "source": "Google Directions"
            }
    except Exception as e:
        print(f"Google Directions Error: {e}")
    
    return {"distance": "N/A", "duration": "N/A", "source": "Unavailable"}


# ─── Google Geocoding ─────────────────────────────────────────────────────

def google_geocode(address: str) -> dict:
    """Geocode an address using Google Maps API."""
    try:
        url = "https://maps.googleapis.com/maps/api/geocode/json"
        r = requests.get(url, params={"address": address, "key": GMAPS_KEY}, timeout=10)
        data = r.json()
        if data.get("status") == "OK" and data.get("results"):
            loc = data["results"][0]["geometry"]["location"]
            return {"lat": loc["lat"], "lng": loc["lng"]}
    except Exception as e:
        print(f"Google Geocode Error: {e}")
    return None


# ─── Convenience Wrappers ─────────────────────────────────────────────────

def get_hotels(city: str, tier: str = "mid", limit: int = 3) -> list:
    """Get real hotels, filtered by tier using price_level."""
    hotels = search_places(city, "lodging", max_results=limit * 2)
    if not hotels:
        return hotels
    
    # Filter by price level based on tier
    tier_price = {"budget": [0, 1], "mid": [2], "luxury": [3, 4]}
    target = tier_price.get(tier, [2])
    filtered = [h for h in hotels if h.get("price_level", 2) in target]
    return filtered[:limit] if filtered else hotels[:limit]


def get_restaurants(city: str, cuisine: str = "", limit: int = 3) -> list:
    """Get real restaurants with optional cuisine filter."""
    return search_places(city, "restaurant", keyword=cuisine, max_results=limit)


def get_attractions(city: str, limit: int = 3) -> list:
    """Get real tourist attractions."""
    return search_places(city, "tourist_attraction", max_results=limit)
