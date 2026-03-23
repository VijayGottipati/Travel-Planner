from __future__ import annotations

import hashlib
import json
from functools import lru_cache
from typing import Any, Dict, List, Optional
from urllib.parse import quote

import requests

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
OSRM_BASE_URL = "https://router.project-osrm.org/route/v1"
OVERPASS_URL = "https://overpass-api.de/api/interpreter"
WIKIPEDIA_SUMMARY_URL = "https://en.wikipedia.org/api/rest_v1/page/summary"
WIKIPEDIA_SEARCH_URL = "https://en.wikipedia.org/w/api.php"

HEADERS = {
    "User-Agent": "TravelPlannerPhase6/1.0 (educational-demo)",
    "Accept": "application/json",
}


def _safe_get(url: str, params: Optional[Dict[str, Any]] = None, timeout: int = 12) -> Dict[str, Any]:
    try:
        response = requests.get(url, params=params, headers=HEADERS, timeout=timeout)
        response.raise_for_status()
        return response.json()
    except Exception:
        return {}


def _slugify(value: str) -> str:
    return "-".join(value.lower().strip().split())


def _base_place_payload(query: str, city: str, place_type: str) -> Dict[str, Any]:
    return {
        "id": hashlib.sha1(f"{query}-{city}-{place_type}".encode("utf-8")).hexdigest()[:12],
        "name": query,
        "city": city,
        "whatIsIt": place_type.title(),
        "famousFor": "Details unavailable from open data source.",
        "photoUrl": None,
        "placeInfo": "No detailed description available.",
        "lat": None,
        "lon": None,
        "mapLink": get_osm_link(city, query),
        "leafletLink": f"https://www.openstreetmap.org/search?query={quote(f'{query}, {city}')}",
    }


@lru_cache(maxsize=256)
def _search_nominatim(query: str, limit: int = 5) -> List[Dict[str, Any]]:
    params = {
        "q": query,
        "format": "jsonv2",
        "addressdetails": 1,
        "extratags": 1,
        "namedetails": 1,
        "limit": limit,
    }
    data = _safe_get(NOMINATIM_URL, params=params)
    return data if isinstance(data, list) else []


def get_osm_link(city: str, query: str) -> str:
    encoded_query = quote(f"{query}, {city}")
    return f"https://www.openstreetmap.org/search?query={encoded_query}"


def get_leaflet_coords(city: str, query: str) -> Dict[str, Optional[float]]:
    full_query = f"{query}, {city}"
    places = _search_nominatim(full_query, limit=1)
    if not places:
        return {"lat": None, "lon": None}
    return {"lat": float(places[0]["lat"]), "lon": float(places[0]["lon"])}


def _fetch_wikipedia_details(title: str) -> Dict[str, Optional[str]]:
    if not title:
        return {"extract": None, "photo": None}

    page = _safe_get(f"{WIKIPEDIA_SUMMARY_URL}/{quote(title)}")
    if page and "extract" in page:
        return {
            "extract": page.get("extract"),
            "photo": (page.get("thumbnail") or {}).get("source"),
        }

    search_payload = _safe_get(
        WIKIPEDIA_SEARCH_URL,
        params={
            "action": "opensearch",
            "search": title,
            "limit": 1,
            "namespace": 0,
            "format": "json",
        },
    )
    if isinstance(search_payload, list) and len(search_payload) >= 2 and search_payload[1]:
        candidate = search_payload[1][0]
        page = _safe_get(f"{WIKIPEDIA_SUMMARY_URL}/{quote(candidate)}")
        return {
            "extract": page.get("extract") if page else None,
            "photo": ((page.get("thumbnail") or {}).get("source") if page else None),
        }
    return {"extract": None, "photo": None}


def get_place_details(city: str, query: str, place_type: str) -> Dict[str, Any]:
    full_query = f"{query}, {city}"
    matches = _search_nominatim(full_query, limit=1)
    if not matches:
        return _base_place_payload(query, city, place_type)

    raw = matches[0]
    name = raw.get("display_name", query).split(",")[0].strip() or query
    lat = float(raw["lat"])
    lon = float(raw["lon"])
    wiki = _fetch_wikipedia_details(name)
    extratags = raw.get("extratags") or {}

    famous_for = (
        extratags.get("cuisine")
        or extratags.get("description")
        or (wiki.get("extract").split(".")[0] if wiki.get("extract") else None)
        or "Known local landmark."
    )

    return {
        "id": hashlib.sha1(f"{name}-{city}-{lat}-{lon}".encode("utf-8")).hexdigest()[:12],
        "slug": _slugify(name),
        "name": name,
        "city": city,
        "whatIsIt": place_type.title(),
        "famousFor": famous_for,
        "photoUrl": wiki.get("photo"),
        "placeInfo": wiki.get("extract") or raw.get("display_name"),
        "lat": lat,
        "lon": lon,
        "address": raw.get("display_name"),
        "mapLink": f"https://www.openstreetmap.org/?mlat={lat}&mlon={lon}#map=16/{lat}/{lon}",
        "leafletLink": f"https://www.openstreetmap.org/?mlat={lat}&mlon={lon}#map=15/{lat}/{lon}",
        "osmType": raw.get("osm_type"),
        "osmId": raw.get("osm_id"),
    }


def search_places(city: str, place_type: str, limit: int = 5) -> List[Dict[str, Any]]:
    query = f"{place_type} in {city}"
    raw_places = _search_nominatim(query, limit=limit)
    results: List[Dict[str, Any]] = []
    for raw in raw_places:
        name = raw.get("display_name", "").split(",")[0].strip()
        if not name:
            continue
        results.append(get_place_details(city, name, place_type))
    return results


def _route_for_profile(from_coords: Dict[str, float], to_coords: Dict[str, float], profile: str) -> Optional[Dict[str, Any]]:
    if from_coords.get("lat") is None or to_coords.get("lat") is None:
        return None
    coords = f"{from_coords['lon']},{from_coords['lat']};{to_coords['lon']},{to_coords['lat']}"
    url = f"{OSRM_BASE_URL}/{profile}/{coords}"
    payload = _safe_get(url, params={"overview": "false", "alternatives": "false", "steps": "false"})
    routes = payload.get("routes") if isinstance(payload, dict) else None
    if not routes:
        return None
    route = routes[0]
    return {
        "distanceKm": round(route.get("distance", 0) / 1000, 2),
        "durationMin": round(route.get("duration", 0) / 60),
    }


def _nearby_transport_modes(lat: Optional[float], lon: Optional[float]) -> List[str]:
    if lat is None or lon is None:
        return []
    query = f"""
    [out:json][timeout:15];
    (
      node(around:1200,{lat},{lon})[highway=bus_stop];
      node(around:1200,{lat},{lon})[railway=station];
      node(around:1200,{lat},{lon})[railway=tram_stop];
      node(around:1200,{lat},{lon})[railway=subway_entrance];
    );
    out tags;
    """
    try:
        response = requests.get(OVERPASS_URL, params={"data": query}, headers=HEADERS, timeout=18)
        response.raise_for_status()
        data = response.json()
    except Exception:
        return []

    modes = set()
    for item in data.get("elements", []):
        tags = item.get("tags", {})
        if tags.get("highway") == "bus_stop":
            modes.add("Bus")
        if tags.get("railway") == "station":
            modes.add("Train")
        if tags.get("railway") == "tram_stop":
            modes.add("Tram")
        if tags.get("railway") == "subway_entrance":
            modes.add("Metro")
    return sorted(modes)


def get_distance_routes_and_transport(origin: Dict[str, Any], destination: Dict[str, Any], city: str) -> Dict[str, Any]:
    from_coords = {"lat": origin.get("lat"), "lon": origin.get("lon")}
    to_coords = {"lat": destination.get("lat"), "lon": destination.get("lon")}
    profiles = {
        "driving": ("car", "Taxi"),
        "walking": ("foot", "Walk"),
        "cycling": ("bike", "Bicycle"),
    }

    routes: List[Dict[str, Any]] = []
    for profile, (osrm_profile, label) in profiles.items():
        data = _route_for_profile(from_coords, to_coords, osrm_profile)
        if not data:
            continue
        routes.append(
            {
                "profile": profile,
                "method": label,
                "distanceKm": data["distanceKm"],
                "durationMin": data["durationMin"],
                "routeEngine": "OSRM",
            }
        )

    public_transport = sorted(
        set(_nearby_transport_modes(origin.get("lat"), origin.get("lon")))
        | set(_nearby_transport_modes(destination.get("lat"), destination.get("lon")))
    )

    recommended = min(routes, key=lambda r: r["durationMin"]) if routes else None
    if recommended and public_transport and recommended["method"] == "Walk":
        recommended = next((r for r in routes if r["method"] != "Walk"), recommended)

    return {
        "from": origin.get("name"),
        "to": destination.get("name"),
        "city": city,
        "availableRoutes": routes,
        "publicTransportNearby": public_transport,
        "recommended": recommended,
    }
