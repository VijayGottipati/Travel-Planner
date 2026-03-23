"""
Real Weather via Open-Meteo API — 100% free, no API key needed.
Falls back to OpenWeatherMap if OPENWEATHER_API_KEY is set.
Docs: https://open-meteo.com/en/docs
"""
import requests
from datetime import datetime
import os

def get_weather_forecast(city: str, date_str: str) -> dict:
    """Fetches REAL weather for a city+date. Returns dict with temp, description, icon."""
    
    # Parse date safely
    try:
        if not date_str or date_str == "null":
            date_str = datetime.now().strftime("%Y-%m-%d")
        target_date = datetime.strptime(date_str, "%Y-%m-%d")
    except Exception:
        target_date = datetime.now()
        date_str = target_date.strftime("%Y-%m-%d")
    
    # Try OpenWeatherMap first if key is available
    owm_key = os.getenv("OPENWEATHER_API_KEY", "")
    if owm_key and owm_key != "mock_key":
        result = _try_openweathermap(city, owm_key)
        if result:
            return result
    
    # Primary: Open-Meteo (free, no key)
    result = _try_open_meteo(city, date_str)
    if result:
        return result
    
    # Last resort: Nominatim geocode + Open-Meteo
    return {"temp": "~20C", "description": "Conditions unavailable", "source": "Unavailable"}


def _try_open_meteo(city: str, date_str: str) -> dict:
    """Uses Open-Meteo free API for weather forecast. No API key needed."""
    try:
        # Step 1: Geocode the city
        geo_r = requests.get("https://geocoding-api.open-meteo.com/v1/search", params={
            "name": city, "count": 1, "language": "en"
        }, timeout=5)
        geo_data = geo_r.json()
        
        if not geo_data.get("results"):
            return None
        
        lat = geo_data["results"][0]["latitude"]
        lon = geo_data["results"][0]["longitude"]
        
        # Step 2: Get weather forecast
        weather_r = requests.get("https://api.open-meteo.com/v1/forecast", params={
            "latitude": lat,
            "longitude": lon,
            "daily": "temperature_2m_max,temperature_2m_min,weathercode",
            "start_date": date_str,
            "end_date": date_str,
            "timezone": "auto"
        }, timeout=5)
        w_data = weather_r.json()
        
        if "daily" in w_data and w_data["daily"].get("temperature_2m_max"):
            t_max = w_data["daily"]["temperature_2m_max"][0]
            t_min = w_data["daily"]["temperature_2m_min"][0]
            code = w_data["daily"]["weathercode"][0]
            desc = _weather_code_to_text(code)
            
            return {
                "temp": f"{t_min:.0f}-{t_max:.0f}C",
                "temp_max": t_max,
                "temp_min": t_min,
                "description": desc,
                "weathercode": code,
                "source": "Open-Meteo"
            }
    except Exception as e:
        print(f"Open-Meteo Error: {e}")
    return None


def _try_openweathermap(city: str, api_key: str) -> dict:
    """Uses OpenWeatherMap with a valid API key."""
    try:
        url = f"http://api.openweathermap.org/data/2.5/forecast?q={city}&appid={api_key}&units=metric"
        r = requests.get(url, timeout=5)
        if r.status_code == 200:
            data = r.json()
            item = data['list'][0]
            cond = item['weather'][0]['main']
            temp = item['main']['temp']
            return {
                "temp": f"{temp:.0f}C",
                "description": cond,
                "source": "OpenWeatherMap"
            }
    except Exception as e:
        print(f"OpenWeatherMap Error: {e}")
    return None


def _weather_code_to_text(code: int) -> str:
    """Converts WMO weather codes to human-readable text."""
    codes = {
        0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
        45: "Foggy", 48: "Depositing rime fog",
        51: "Light drizzle", 53: "Moderate drizzle", 55: "Dense drizzle",
        61: "Slight rain", 63: "Moderate rain", 65: "Heavy rain",
        71: "Slight snow", 73: "Moderate snow", 75: "Heavy snow",
        80: "Slight rain showers", 81: "Moderate rain showers", 82: "Violent rain showers",
        95: "Thunderstorm", 96: "Thunderstorm with slight hail", 99: "Thunderstorm with heavy hail"
    }
    return codes.get(code, f"Weather code {code}")
