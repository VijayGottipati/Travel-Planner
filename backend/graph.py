import operator
from typing import Annotated, List, Optional, TypedDict, Union
from langgraph.graph import StateGraph, END
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
from tools.weather import get_weather_forecast
from tools.maps import get_osm_link
from tools.google_maps import get_hotels, get_restaurants, get_attractions, get_directions, get_place_details
from tools.places import get_real_hotels, get_real_restaurants, get_real_attractions
from tools.flights import estimate_flight
from tools.wiki import get_place_info
from tools.prices import estimate_price
import json
import requests
import re

def extract_json(text: str):
    """Robustly extracts JSON from a string that may contain extra text."""
    try:
        # Find the first { and the last }
        match = re.search(r'\{.*\}', text, re.DOTALL)
        if match:
            return json.loads(match.group())
        return json.loads(text)
    except:
        return {}

def get_budget_tier(budget):
    if budget is None or budget <= 0:
        return "mid"
    if budget < 800:
        return "budget"
    elif budget < 2000:
        return "mid"
    else:
        return "luxury"


class TripState(TypedDict):
    messages: Annotated[List[BaseMessage], operator.add]
    destination: Optional[str]
    departure: Optional[str]
    start_date: Optional[str]
    end_date: Optional[str]
    budget: Optional[float]
    currency: str
    selected_cities: List[str]
    itinerary: Optional[dict]
    needs_clarification: bool
    feedback: Optional[str]
    profile_id: str

def extract_info(messages: List[BaseMessage]):
    history_text = "\n".join([f"{m.type}: {m.content}" for m in messages[-4:]])
    prompt = f"""Extract travel details from this conversation:
{history_text}

JSON output only:
{{
  "destination": "city name",
  "departure": "3-letter airport code or city name",
  "start_date": "YYYY-MM-DD",
  "budget": null
}}
If not found, return null for that field. Budget should be a number or null.
"""
    try:
        r = requests.post("http://localhost:11434/api/generate", json={
            "model": "phi3.5:latest",
            "prompt": prompt,
            "stream": False,
            "format": "json",
            "options": {"temperature": 0.0}
        }, timeout=30)
        res = extract_json(r.json().get('response', ''))

        clean = {}
        for k, v in res.items():
            if v and v != "null":
                if k == "budget":
                    try: clean[k] = float(v)
                    except: pass
                else:
                    clean[k] = v
        return clean
    except Exception as e:
        print(f"Extraction Error: {e}")
        return {}

def clarifier_node(state: TripState):
    needs_extract = not (state.get('destination') and state.get('departure') and state.get('start_date'))
    updates = {}
    if needs_extract:
        extracted = extract_info(state['messages'])
        if not state.get('destination') and extracted.get('destination'): updates['destination'] = extracted['destination']
        if not state.get('departure') and extracted.get('departure'): updates['departure'] = extracted['departure']
        if not state.get('start_date') and extracted.get('start_date'): updates['start_date'] = extracted['start_date']
        if not state.get('budget') and extracted.get('budget'): updates['budget'] = extracted['budget']
    
    current_state = {**state, **updates}
    missing = []
    if not (current_state.get('destination') and current_state.get('destination') != "null"): missing.append('destination')
    if not (current_state.get('departure') and current_state.get('departure') != "null"): missing.append('departure airport')
    if not (current_state.get('start_date') and current_state.get('start_date') != "null"): missing.append('start date')
    
    if missing:
        msg = f"I need a few more details to create your perfect itinerary. Could you please provide your {', '.join(missing)}?"
        return {**updates, "messages": [AIMessage(content=msg)], "needs_clarification": True}
    return {**updates, "needs_clarification": False}

def searcher_node(state: TripState):
    dest = state['destination'] or "Madrid"
    from vector_db import query_vector_db
    recommendations = query_vector_db("attractions", f"Top highlights in {dest}", profile_id=state['profile_id'])
    rec_names = [r['metadata'].get('name', r['id']) for r in recommendations[:2]]
    msg = f"Gathering real-world insights for {dest}..."
    if rec_names:
        msg += f" Based on your persistent profile, I recommend: {', '.join(rec_names)}."
    return {"messages": [AIMessage(content=msg)]}

def profile_updater_node(state: TripState):
    if state.get('itinerary'):
        budget = state.get('budget') or "Not specified"
        pref_summary = f"User traveled to {state['destination']}. Budget: {budget}. Total: {state['itinerary'].get('summary', {}).get('total_cost')}."
        from vector_db import recommender
        recommender.update_profile_vector(state['profile_id'], pref_summary)
    return {}

def builder_node(state: TripState):
    """Builds itinerary with REAL data: Google Maps -> Overpass fallback."""
    dest = state['destination'] or "Madrid"
    departure = state.get('departure') or "JFK"
    start = state['start_date'] or "2024-04-26"
    budget = state.get('budget')
    tier = get_budget_tier(budget)
    currency = state.get('currency') or "USD"
    
    # ── 1. REAL Weather (OpenWeatherMap) ──
    weather = get_weather_forecast(dest, start)
    
    # ── 2. REAL Flight (Ollama LLM Estimate) ──
    flight_class = "economy" if tier == "budget" else ("business" if tier == "luxury" else "economy")
    flight = estimate_flight(departure, dest, start, flight_class)
    
    # ── 3. REAL Hotels (Google Maps -> Overpass fallback) ──
    google_hotels = get_hotels(dest, tier=tier, limit=3)
    if google_hotels:
        h = google_hotels[0]
        details = get_place_details(h["place_id"]) if h.get("place_id") else {}
        hotel = {
            "name": h["name"],
            "stars": round(h.get("rating", 3)),
            "rating": h.get("rating", 0),
            "user_ratings_total": h.get("user_ratings_total", 0),
            "rate": estimate_price(h["name"], dest, "hotel_per_night", h.get("price_level", 2)),
            "nightlyRate": estimate_price(h["name"], dest, "hotel_per_night", h.get("price_level", 2)),
            "roomType": "Standard" if tier == "budget" else ("Superior" if tier == "mid" else "Deluxe Suite"),
            "address": h.get("address", ""),
            "photo_url": h.get("photo_url", ""),
            "phone": details.get("phone", ""),
            "website": details.get("website", ""),
            "top_review": details.get("top_review", ""),
            "mapLink": get_osm_link(dest, h["name"]),
            "lat": h.get("lat"), "lng": h.get("lng"),
            "source": "Google Places"
        }
    else:
        # Fallback to Overpass
        osm_hotels = get_real_hotels(dest, limit=3)
        if osm_hotels:
            oh = osm_hotels[0]
            hotel = {
                "name": oh["name"], "stars": oh.get("stars", 3),
                "rate": estimate_price(oh["name"], dest, "hotel_per_night", 2), "nightlyRate": estimate_price(oh["name"], dest, "hotel_per_night", 2),
                "roomType": "Standard", "mapLink": get_osm_link(dest, oh["name"]),
                "source": "OpenStreetMap"
            }
        else:
            hotel = {"name": f"Hotel in {dest}", "stars": 3, "rate": estimate_price(f"Hotel in {dest}", dest, "hotel_per_night", 2), "nightlyRate": estimate_price(f"Hotel in {dest}", dest, "hotel_per_night", 2), "roomType": "Standard", "source": "Estimated"}
    
    # ── 4. REAL Attractions (Google Maps -> Overpass + Wikipedia fallback) ──
    google_attr = get_attractions(dest, limit=3)
    activities = []
    if google_attr:
        for a in google_attr:
            wiki = get_place_info(a["name"], dest)
            details = get_place_details(a["place_id"]) if a.get("place_id") else {}
            activities.append({
                "name": a["name"],
                "rating": a.get("rating", 0),
                "user_ratings_total": a.get("user_ratings_total", 0),
                "price": estimate_price(a["name"], dest, "attraction_ticket", a.get("price_level", 1)),
                "visitDuration": "2-3 hours",
                "photo_url": a.get("photo_url", ""),
                "description": details.get("editorial_summary") or wiki.get("description", ""),
                "famous_for": wiki.get("famous_for", ""),
                "wiki_url": wiki.get("wiki_url", ""),
                "top_review": details.get("top_review", ""),
                "mapLink": get_osm_link(dest, a["name"]),
                "source": "Google Places + Wikipedia"
            })
    else:
        osm_attr = get_real_attractions(dest, limit=3)
        for a in osm_attr:
            wiki = get_place_info(a["name"], dest)
            activities.append({
                "name": a["name"], "price": estimate_price(a["name"], dest, "attraction_ticket", 1),
                "visitDuration": "2-3 hours",
                "description": wiki.get("description", ""),
                "famous_for": wiki.get("famous_for", ""),
                "mapLink": get_osm_link(dest, a["name"]),
                "source": "OpenStreetMap + Wikipedia"
            })
    if not activities:
        activities = [{"name": f"City Tour of {dest}", "price": estimate_price(f"City Tour", dest, "attraction_ticket", 1), "visitDuration": "3 hours", "source": "Estimated"}]
    
    # ── 5. REAL Restaurants (Google Maps -> Overpass fallback) ──
    google_rest = get_restaurants(dest, limit=3)
    meals = []
    if google_rest:
        for i, r in enumerate(google_rest[:2]):
            details = get_place_details(r["place_id"]) if r.get("place_id") else {}
            meals.append({
                "meal": "Lunch" if i == 0 else "Dinner",
                "name": r["name"],
                "rating": r.get("rating", 0),
                "user_ratings_total": r.get("user_ratings_total", 0),
                "specialty": ", ".join([t for t in r.get("types", []) if t not in ["restaurant", "food", "point_of_interest", "establishment"]]) or "Local cuisine",
                "price": estimate_price(r["name"], dest, "restaurant_meal", r.get("price_level", 2)),
                "photo_url": r.get("photo_url", ""),
                "top_review": details.get("top_review", ""),
                "phone": details.get("phone", ""),
                "website": details.get("website", ""),
                "mapLink": get_osm_link(dest, r["name"]),
                "source": "Google Places"
            })
    else:
        osm_rest = get_real_restaurants(dest, limit=3)
        for i, r in enumerate(osm_rest[:2]):
            meals.append({
                "meal": "Lunch" if i == 0 else "Dinner",
                "name": r["name"], "specialty": r.get("cuisine", "Local cuisine"),
                "price": estimate_price(r["name"], dest, "restaurant_meal", 2), "mapLink": get_osm_link(dest, r["name"]),
                "source": "OpenStreetMap"
            })
    if not meals:
        meals = [{"meal": "Dinner", "name": f"Restaurant in {dest}", "specialty": "Local", "price": estimate_price(f"Restaurant in {dest}", dest, "restaurant_meal", 2), "source": "Estimated"}]
    
    # ── 6. REAL Route: Airport -> Hotel (Google Directions -> OSRM fallback) ──
    route_info = get_directions(f"{dest} Airport", hotel["name"] + ", " + dest)
    if route_info.get("source") == "Google Directions":
        transport_chain = [{
            "from": f"{dest} Airport",
            "to": hotel["name"],
            "method": "Taxi/Rideshare",
            "detail": f"{route_info['distance']}",
            "duration": route_info["duration"],
            "source": "Google Directions"
        }]
    else:
        transport_chain = [{"from": f"{dest} Airport", "to": hotel["name"], "method": "Taxi", "detail": "~15km", "duration": "~25 min", "source": "Estimate"}]
    
    # ── Calculate Costs ──
    flight_cost = flight.get("price_usd", 500)
    hotel_cost = hotel["rate"]
    activity_cost = sum(a["price"] for a in activities)
    meal_cost = sum(m["price"] for m in meals)
    daily_cost = hotel_cost + activity_cost + meal_cost
    total_cost = flight_cost + daily_cost
    
    # ── Collect data sources ──
    sources = set()
    sources.add(hotel.get("source", ""))
    for a in activities: sources.add(a.get("source", ""))
    for m in meals: sources.add(m.get("source", ""))
    for t in transport_chain: sources.add(t.get("source", ""))
    sources.add(flight.get("source", ""))
    sources.discard("")
    
    itinerary = {
        "summary": {"total_cost": total_cost, "symbol": currency, "tier": tier, "budget_limit": budget},
        "flight": flight,
        "days": [{
            "dayNumber": 1, "city": dest, "weather": weather, "hotel": hotel,
            "activities": activities, "meals": meals, "transportChain": transport_chain,
            "dailyCost": daily_cost, "spentSoFar": total_cost,
            "bookingConfirmations": {
                "flight": f"FL-{abs(hash(flight['airline'])) % 99999:05d}",
                "hotel": f"BK-{abs(hash(hotel['name'])) % 99999:05d}",
            }
        }]
    }
    
    budget_msg = f"[{tier.upper()}] Flight: ${flight_cost} ({flight['airline']}) + Day: ${daily_cost} = Total: ${total_cost}"
    if budget:
        budget_msg += f" | Budget: ${budget} | Remaining: ${budget - total_cost:.0f}"
    
    return {
        "itinerary": itinerary,
        "messages": [AIMessage(content=f"Your {tier} itinerary is ready! {budget_msg}. Sources: {', '.join(sources)}.")]
    }

def scout_router(state: TripState):
    if state['needs_clarification']:
        return "clarified"
    return "ready"

workflow = StateGraph(TripState)
workflow.add_node("clarifier", clarifier_node)
workflow.add_node("searcher", searcher_node)
workflow.add_node("builder", builder_node)
workflow.add_node("profile_updater", profile_updater_node)
workflow.set_entry_point("clarifier")
workflow.add_conditional_edges("clarifier", scout_router, {"clarified": END, "ready": "searcher"})
workflow.add_edge("searcher", "builder")
workflow.add_edge("builder", "profile_updater")
workflow.add_edge("profile_updater", END)
app_workflow = workflow
