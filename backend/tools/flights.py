"""
Flight Price Estimator using Ollama LLM.
No API key needed — uses local Ollama model to estimate realistic flight prices
based on route, season, and class.
"""
import requests
import json

def estimate_flight(departure_city: str, destination_city: str, date: str, travel_class: str = "economy") -> dict:
    """
    Uses Ollama to estimate a realistic flight price and duration.
    """
    prompt = f"""You are a travel pricing expert. Estimate a realistic flight for:
- From: {departure_city}
- To: {destination_city}
- Date: {date}
- Class: {travel_class}

Return JSON only:
{{
  "airline": "most likely airline name",
  "price_usd": estimated price as integer,
  "duration_hours": estimated flight duration as float,
  "stops": 0 or 1 or 2,
  "departure_time": "HH:MM",
  "arrival_time": "HH:MM"
}}
Be realistic based on actual market prices. Economy transatlantic is typically $400-800, domestic $100-300.
"""
    try:
        r = requests.post("http://localhost:11434/api/generate", json={
            "model": "phi3.5:latest",
            "prompt": prompt,
            "stream": False,
            "format": "json",
            "options": {"temperature": 0.3}
        }, timeout=15)
        result = json.loads(r.json()["response"])
        
        # Validate and clean
        return {
            "airline": str(result.get("airline", "Major Airline")),
            "price_usd": int(result.get("price_usd", 500)),
            "duration_hours": round(float(result.get("duration_hours", 8)), 1),
            "stops": int(result.get("stops", 0)),
            "departure_time": str(result.get("departure_time", "08:00")),
            "arrival_time": str(result.get("arrival_time", "16:00")),
            "source": "LLM Estimate (Ollama)"
        }
    except Exception as e:
        print(f"Flight Estimate Error: {e}")
        return {
            "airline": "Estimated Airline",
            "price_usd": 500,
            "duration_hours": 8.0,
            "stops": 0,
            "departure_time": "08:00",
            "arrival_time": "16:00",
            "source": "Fallback Estimate"
        }
