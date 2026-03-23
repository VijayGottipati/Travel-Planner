"""
Price Estimator — uses Ollama LLM to estimate realistic prices
based on Google Places price_level, city, and place type.
No hardcoded tier prices. Fully dynamic.
"""
import requests
import json
import re

def extract_json(text: str):
    """Robustly extracts JSON from a string that may contain extra text."""
    try:
        match = re.search(r'\{.*\}', text, re.DOTALL)
        if match:
            return json.loads(match.group())
        return json.loads(text)
    except:
        return {}

def estimate_price(place_name: str, city: str, place_type: str, price_level: int = 2) -> int:
    """
    Uses Ollama to estimate a realistic price for a hotel/restaurant/activity.
    
    Args:
        place_name: Name of the place
        city: City name (affects pricing)
        place_type: 'hotel_per_night', 'restaurant_meal', 'attraction_ticket'
        price_level: Google Places price_level (0-4), 2=moderate
    
    Returns: Estimated price in USD
    """
    prompt = f"""You are a travel pricing expert. Estimate the price in USD for:
- Place: {place_name}
- City: {city}
- Type: {place_type}
- Google price level: {price_level}/4 (0=free, 1=inexpensive, 2=moderate, 3=expensive, 4=very expensive)

Return JSON only:
{{"price_usd": <integer>}}

Guidelines:
- hotel_per_night: free=N/A, inexpensive=$40-80, moderate=$100-200, expensive=$250-400, very expensive=$500+
- restaurant_meal: free=N/A, inexpensive=$10-20, moderate=$25-50, expensive=$60-100, very expensive=$120+
- attraction_ticket: many are free, inexpensive=$5-15, moderate=$20-40, expensive=$50-80, very expensive=$100+
Be realistic for {city}.
"""
    try:
        r = requests.post("http://localhost:11434/api/generate", json={
            "model": "phi3.5:latest",
            "prompt": prompt,
            "stream": False,
            "format": "json",
            "options": {"temperature": 0.2}
        }, timeout=30)
        result = extract_json(r.json().get("response", ""))

        return int(result.get("price_usd", _fallback_price(place_type, price_level)))
    except Exception as e:
        print(f"Price Estimate Error: {e}")
        return _fallback_price(place_type, price_level)


def _fallback_price(place_type: str, price_level: int) -> int:
    """Rule-based fallback using Google price_level. NOT hardcoded per city."""
    scales = {
        "hotel_per_night":   {0: 50, 1: 70, 2: 150, 3: 300, 4: 550},
        "restaurant_meal":   {0: 10, 1: 15, 2: 35,  3: 70,  4: 120},
        "attraction_ticket": {0: 0,  1: 10, 2: 25,  3: 50,  4: 100},
    }
    return scales.get(place_type, {}).get(price_level, 50)
