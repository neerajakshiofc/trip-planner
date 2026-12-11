"""Adds a city at run time. Location from Open-Meteo, sights from Gemini, prices are guesses."""
import os
import requests
from . import gemini
from .data import DESTINATIONS, COORDS, PLACES

INDIA = {"room": {"standard": 2000, "saver": 1100}, "food": {"standard": 600, "saver": 350},
         "auto": 800, "per_km": 18, "car_min": 2000, "pass": 0, "fee": 100}
ABROAD = {"room": {"standard": 9000, "saver": 5000}, "food": {"standard": 3500, "saver": 2000},
          "auto": 0, "per_km": 0, "car_min": 0, "pass": 1500, "fee": 1200}

def geocode(name):
    r = requests.get("https://geocoding-api.open-meteo.com/v1/search",
                     params={"name": name, "count": 1}, timeout=8)
    r.raise_for_status()
    return r.json()["results"][0]

def register(name):
    hit = geocode(name)
    base = name.title()
    rates = INDIA if hit.get("country_code") == "IN" else ABROAD
    note = (f"{base} matched to {hit['name']}, {hit.get('country', '?')}. Prices are generic guesses. "
            "Sights for unlisted cities come from Gemini and are unverified.")
    reason = "Gemini returned no sights"
    if not PLACES.get(base):
        COORDS[base] = (hit["latitude"], hit["longitude"])
        try:
            if not os.getenv("GEMINI_API_KEY"):
                reason = "GEMINI_API_KEY not found in .env"
                raise RuntimeError(reason)
            PLACES[base] = gemini.attractions(base, hit.get("country", ""), rates["fee"])
        except Exception as e:
            PLACES[base] = []
            code = getattr(getattr(e, "response", None), "status_code", None)
            if os.getenv("GEMINI_API_KEY"):
                reason = f"Gemini error {code or type(e).__name__}"
        if not PLACES[base]:
            note += f" No sights could be loaded ({reason}), so days are left free."
    DESTINATIONS[name] = {**rates, "bases": [base], "note": note, "retry": not PLACES[base]}
    return note