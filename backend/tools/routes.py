"""
Real Routes & Distances via OSRM (Open Source Routing Machine).
100% free, no API key needed.
Docs: https://router.project-osrm.org
"""
import requests

OSRM_BASE = "https://router.project-osrm.org/route/v1/driving"

def get_route(origin_coords: tuple, dest_coords: tuple) -> dict:
    """
    Get real driving route between two lat/lng pairs.
    Returns distance (km), duration (minutes), and route summary.
    
    Args:
        origin_coords: (longitude, latitude) — NOTE: OSRM uses lng,lat order
        dest_coords: (longitude, latitude)
    """
    try:
        url = f"{OSRM_BASE}/{origin_coords[0]},{origin_coords[1]};{dest_coords[0]},{dest_coords[1]}"
        params = {"overview": "false", "steps": "false"}
        r = requests.get(url, params=params, timeout=10)
        data = r.json()
        
        if data.get("code") == "Ok" and data.get("routes"):
            route = data["routes"][0]
            distance_km = round(route["distance"] / 1000, 1)
            duration_min = round(route["duration"] / 60)
            
            # Determine transport method based on distance
            if distance_km < 3:
                method = "Walk"
            elif distance_km < 15:
                method = "Taxi/Rideshare"
            elif distance_km < 100:
                method = "Drive"
            else:
                method = "Long Drive / Consider Flight"
            
            return {
                "distance_km": distance_km,
                "duration_min": duration_min,
                "method": method,
                "detail": f"{distance_km}km, ~{duration_min} min by car"
            }
    except Exception as e:
        print(f"OSRM Error: {e}")
    
    return {"distance_km": 0, "duration_min": 0, "method": "Unknown", "detail": "Route unavailable"}
