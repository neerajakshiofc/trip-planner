"""Adds a destination at run time. Coordinates and places are live; prices are generic guesses."""
import requests
from .data import DESTINATIONS, COORDS, PLACES, _a

# Very rough INR rates for places without a hand-built table
INDIA = {"room": {"standard": 2000, "saver": 1100}, "food": {"standard": 600, "saver": 350},
         "auto": 800, "per_km": 18, "car_min": 2000, "pass": 0, "fee": 100}
ABROAD = {"room": {"standard": 9000, "saver": 5000}, "food": {"standard": 3500, "saver": 2000},
          "auto": 0, "per_km": 0, "car_min": 0, "pass": 1500, "fee": 1200}
HEADERS = {"User-Agent": "trip-planner-student-project (https://github.com/neerajakshiofc/trip-planner)"}
SERVERS = ["https://overpass.private.coffee/api/interpreter", "https://overpass-api.de/api/interpreter"]

def geocode(name):
    r = requests.get("https://geocoding-api.open-meteo.com/v1/search",
                     params={"name": name, "count": 1}, timeout=8)
    r.raise_for_status()
    return r.json()["results"][0]

def attractions(lat, lon, fee):
    query = (f'[out:json][timeout:25];nwr(around:15000,{lat},{lon})'
             '["tourism"~"^(attraction|museum|viewpoint|gallery)$"]["name"];out tags 150;')
    for url in SERVERS:  # public servers are often busy, so try a second one
        try:
            r = requests.post(url, data={"data": query}, headers=HEADERS, timeout=30)
            r.raise_for_status()
            elements = r.json()["elements"]  # a busy server may send a non-JSON page
            break
        except Exception as e:
            error = e
    else:
        raise error
    tags = [e["tags"] for e in elements]
    tags.sort(key=lambda t: "wikidata" not in t)  # better-known places first
    found = {}
    for t in tags:
        name = t.get("name:en") or t["name"]
        found[name] = _a(name, fee, 2, indoor=t.get("tourism") in ("museum", "gallery"))
    return list(found.values())[:25]

def register(name):
    """Returns a note for the user, or raises if the place cannot be found."""
    hit = geocode(name)
    base = name.title()
    rates = INDIA if hit.get("country_code") == "IN" else ABROAD
    note = (f"{base} matched to {hit['name']}, {hit.get('country', '?')}. Prices and entry fees are "
            "generic guesses, not local data. Check that sights are open and suitable.")
    reason = "none found nearby"
    if not PLACES.get(base):
        COORDS[base] = (hit["latitude"], hit["longitude"])
        try:
            PLACES[base] = attractions(hit["latitude"], hit["longitude"], rates["fee"])
        except Exception as e:
            PLACES[base] = []
            code = getattr(getattr(e, "response", None), "status_code", None)
            reason = f"places server error {code or type(e).__name__}"
        if not PLACES[base]:
            note += f" No sights could be loaded ({reason}), so days are left free. Send the request again to retry."
    DESTINATIONS[name] = {**rates, "bases": [base], "note": note, "retry": not PLACES[base]}
    return note
